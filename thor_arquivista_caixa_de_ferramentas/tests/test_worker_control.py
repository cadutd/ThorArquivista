"""Testes funcionais: fila isolada, processos reais e callbacks do painel."""
from __future__ import annotations

from pathlib import Path
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from core.config import AppConfig
from core.jobstore import JobStore
from core.worker import Worker
from ui.panels import worker_control as panel


FIXTURE = '''
import os, pathlib, subprocess, sys, time
root = pathlib.Path(sys.argv[1])
root.mkdir(exist_ok=True)
if len(sys.argv) > 2 and sys.argv[2] == "child":
    child = subprocess.Popen([sys.executable, __file__, str(root / "child")])
    (root / "child_pid").write_text(str(child.pid))
with (root / "starts").open("a") as stream:
    stream.write(str(os.getpid()) + "\\n")
while not (root / "finish").exists():
    with (root / "ticks").open("ab") as stream:
        stream.write(b".")
    print("working", flush=True)
    time.sleep(0.03)
sys.exit(2 if (root / "fail").exists() else 0)
'''


class WorkerControlTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "fixture.py").write_text(FIXTURE, encoding="utf-8")
        self.store = JobStore(self.root / "jobs.json")
        cfg = AppConfig(scripts_dir=str(self.root), premis_log=str(self.root / "premis.jsonl"))
        self.worker = Worker(cfg, self.store)
        self.worker._scripts = {
            "TEST": ("fixture.py", lambda p, cfg: [p["root"]] + (["child"] if p.get("child") else []))
        }
        self.app = SimpleNamespace(worker=self.worker, _status=Mock())

    def tearDown(self):
        self.worker.stop()
        self.worker.join(timeout=8)
        self.assertFalse(self.worker.is_alive(), "thread do worker não encerrou")
        self.temp.cleanup()

    def wait_for(self, predicate, timeout=6):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if predicate():
                return
            time.sleep(0.02)
        self.fail("Tempo esgotado aguardando a condição funcional")

    def job(self, name="job", *, child=False):
        root = self.root / name
        root.mkdir()
        jid = self.store.add_job("TEST", {"root": str(root), "child": child})
        return jid, root

    def running(self, *, child=False):
        jid, root = self.job(child=child)
        panel._start_worker(self.app)
        self.wait_for(lambda: (root / "ticks").exists())
        self.assertEqual(self.store.get_job_status(jid), "running")
        return jid, root

    def test_start_pending_jobs_and_complete_in_order(self):
        first, root = self.running()
        second, other = self.job("second")
        time.sleep(0.15)
        self.assertFalse((other / "starts").exists())
        (root / "finish").touch()
        (other / "finish").touch()
        self.wait_for(lambda: self.store.get_job_status(second) == "done")
        self.assertEqual(self.store.get_job_status(first), "done")
        self.assertTrue(self.store.get_logs(first))

    def test_stop_terminates_running_process_and_preserves_pending(self):
        jid, root = self.running()
        pending, _ = self.job("pending")
        process = self.worker._process.process
        panel._stop_worker(self.app)
        self.assertFalse(self.worker.is_alive())
        self.assertIsNotNone(process.poll())
        self.assertEqual(self.store.get_job_status(jid), "stopped")
        self.assertEqual(self.store.get_job_status(pending), "pending")
        ticks = (root / "ticks").stat().st_size
        time.sleep(0.15)
        self.assertEqual((root / "ticks").stat().st_size, ticks)

    def test_pause_suspends_running_process_and_resume_continues_same_pid(self):
        jid, root = self.running()
        process = self.worker._process.process
        panel._pause_worker(self.app)
        ticks = (root / "ticks").stat().st_size
        pending, other = self.job("pending")
        time.sleep(0.2)
        self.assertEqual((root / "ticks").stat().st_size, ticks)
        self.assertEqual(self.store.get_job_status(jid), "paused")
        self.assertEqual(self.store.counts_by_status()["paused"], 1)
        self.assertFalse((other / "starts").exists())
        panel._resume_worker(self.app)
        self.wait_for(lambda: (root / "ticks").stat().st_size > ticks)
        self.assertIs(self.worker._process.process, process)
        (root / "finish").touch()
        (other / "finish").touch()
        self.wait_for(lambda: self.store.get_job_status(pending) == "done")
        self.assertEqual(self.store.get_job_status(jid), "done")
        self.assertEqual(len((root / "starts").read_text().splitlines()), 1)

    def test_stop_paused_job_and_start_pending_queue(self):
        jid, root = self.running()
        panel._pause_worker(self.app)
        panel._stop_worker(self.app)
        self.assertEqual(self.store.get_job_status(jid), "stopped")
        pending, other = self.job("pending")
        (other / "finish").touch()
        panel._start_worker(self.app)
        self.wait_for(lambda: self.store.get_job_status(pending) == "done")
        self.assertFalse(self.worker.is_paused())

    def test_start_while_paused_resumes(self):
        jid, root = self.running()
        panel._pause_worker(self.app)
        (root / "finish").touch()
        panel._start_worker(self.app)
        self.wait_for(lambda: self.store.get_job_status(jid) == "done")

    def test_start_is_idempotent(self):
        _, root = self.running()
        thread = self.worker._thread
        for _ in range(5):
            panel._start_worker(self.app)
        self.assertIs(self.worker._thread, thread)
        self.assertEqual(len((root / "starts").read_text().splitlines()), 1)

    def test_restart_paused_job_starts_a_new_process(self):
        self.check_restart_active(paused=True)

    def test_restart_running_job_starts_a_new_process(self):
        self.check_restart_active(paused=False)

    def check_restart_active(self, *, paused):
        jid, root = self.running()
        old = self.worker._process.process
        if paused:
            panel._pause_worker(self.app)
        panel._restart_worker(self.app)
        self.wait_for(lambda: len((root / "starts").read_text().splitlines()) == 2)
        self.assertIsNotNone(old.poll())
        self.assertFalse(self.worker.is_paused())
        (root / "finish").touch()
        self.wait_for(lambda: self.store.get_job_status(jid) == "done")

    def test_restart_requeues_stopped_error_canceled_and_orphan_paused(self):
        jobs = []
        for status in ("stopped", "error", "canceled", "paused"):
            jid, root = self.job(status)
            self.store.set_status(jid, status, error_msg="erro anterior")
            (root / "finish").touch()
            jobs.append(jid)
        done, root = self.job("done")
        self.store.set_status(done, "done")
        panel._restart_worker(self.app)
        self.wait_for(lambda: all(self.store.get_job_status(jid) == "done" for jid in jobs))
        self.assertFalse((root / "starts").exists(), "Reiniciar não deve repetir jobs concluídos")
        self.assertTrue(all(j["error_msg"] is None for j in self.store.list_jobs()))

    def test_restart_retries_an_actual_failed_job(self):
        jid, root = self.job()
        (root / "fail").touch()
        (root / "finish").touch()
        panel._start_worker(self.app)
        self.wait_for(lambda: self.store.get_job_status(jid) == "error")
        (root / "fail").unlink()
        panel._restart_worker(self.app)
        self.wait_for(lambda: self.store.get_job_status(jid) == "done")
        self.assertEqual(len((root / "starts").read_text().splitlines()), 2)

    def test_cancel_running_job_is_not_overwritten_and_queue_continues(self):
        jid, _ = self.running()
        other, root = self.job("next")
        (root / "finish").touch()
        self.assertTrue(self.worker.cancel_job(jid))
        self.wait_for(lambda: self.store.get_job_status(other) == "done")
        self.assertEqual(self.store.get_job_status(jid), "canceled")

    def test_cancel_pending_then_restart(self):
        jid, root = self.job()
        self.assertTrue(self.worker.cancel_job(jid))
        (root / "finish").touch()
        panel._restart_worker(self.app)
        self.wait_for(lambda: self.store.get_job_status(jid) == "done")

    def test_requeue_all_keeps_active_paused_job_suspended(self):
        jid, root = self.running()
        self.worker.pause()
        size = (root / "ticks").stat().st_size
        self.assertEqual(self.worker.requeue_all(), 0)
        self.assertEqual(self.store.get_job_status(jid), "paused")
        time.sleep(0.15)
        self.assertEqual((root / "ticks").stat().st_size, size)
        self.worker.resume()
        (root / "finish").touch()
        self.wait_for(lambda: self.store.get_job_status(jid) == "done")
        self.assertEqual(len((root / "starts").read_text().splitlines()), 1)

    def test_cancel_paused_job_then_restart(self):
        jid, root = self.running()
        self.worker.pause()
        self.assertTrue(self.worker.cancel_job(jid))
        self.wait_for(lambda: self.worker._active_job_id is None)
        self.assertEqual(self.store.get_job_status(jid), "canceled")
        (root / "finish").touch()
        panel._restart_worker(self.app)
        self.wait_for(lambda: self.store.get_job_status(jid) == "done")
        self.assertEqual(len((root / "starts").read_text().splitlines()), 2)

    def test_pause_and_stop_include_child_processes(self):
        jid, root = self.running(child=True)
        ticks_file = root / "child" / "ticks"
        self.wait_for(ticks_file.exists)
        panel._pause_worker(self.app)
        size = ticks_file.stat().st_size
        time.sleep(0.2)
        self.assertEqual(ticks_file.stat().st_size, size)
        panel._resume_worker(self.app)
        self.wait_for(lambda: ticks_file.stat().st_size > size)
        panel._stop_worker(self.app)
        self.assertFalse(self.worker.is_alive())
        size = ticks_file.stat().st_size
        time.sleep(0.2)
        self.assertEqual(ticks_file.stat().st_size, size)
        self.assertEqual(self.store.get_job_status(jid), "stopped")

    def test_panel_buttons_operate_real_jobs_and_show_new_statuses(self):
        import gc
        import tkinter
        import ttkbootstrap as ttk
        self.addCleanup(gc.collect)
        try:
            window = ttk.Window()
        except tkinter.TclError as exc:
            self.skipTest(f"Interface gráfica indisponível: {exc}")
        window.withdraw()
        window.worker = self.worker
        window.jobstore = self.store
        window.cfg = self.worker.cfg
        window._main_nb = ttk.Notebook(window)
        window._status = ttk.Label(window)
        try:
            page = panel.create_panel(window, None)

            def descendants(widget):
                for child in widget.winfo_children():
                    yield child
                    yield from descendants(child)

            widgets = list(descendants(page))
            buttons = {str(w.cget("text")): w for w in widgets if isinstance(w, ttk.Button)}
            jid, root = self.job()
            buttons["Iniciar"].invoke()
            self.wait_for(lambda: (root / "ticks").exists())
            buttons["Pausar"].invoke()
            self.assertEqual(self.store.get_job_status(jid), "paused")
            buttons["Retomar"].invoke()
            self.assertEqual(self.store.get_job_status(jid), "running")
            buttons["Parar"].invoke()
            self.assertEqual(self.store.get_job_status(jid), "stopped")
            buttons["Reiniciar"].invoke()
            self.wait_for(lambda: len((root / "starts").read_text().splitlines()) == 2)
            (root / "finish").touch()
            self.wait_for(lambda: self.store.get_job_status(jid) == "done")
            tree = next(w for w in widgets if isinstance(w, ttk.Treeview))
            panel._refresh_jobs(window, tree, "todos")
            tree.selection_set(jid)
            panel._refresh_jobs(window, tree, "todos")
            self.assertEqual(tree.selection(), (jid,))
            self.assertEqual(tree.item(jid, "values")[2], "done")
            filters = [w for w in widgets if isinstance(w, ttk.Combobox)]
            self.assertTrue(any("paused" in w.cget("values") and "stopped" in w.cget("values")
                                for w in filters))
        finally:
            window.destroy()
            ttk.Style.instance = None
            from ttkbootstrap.publisher import Publisher
            Publisher.clear_subscribers()


if __name__ == "__main__":
    unittest.main()
