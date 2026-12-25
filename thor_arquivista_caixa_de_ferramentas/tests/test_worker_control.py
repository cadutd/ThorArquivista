"""Testes funcionais: fila isolada, processos reais e callbacks do painel."""
from __future__ import annotations

from pathlib import Path
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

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
            self.assertEqual(tree.item(jid, "values")[2], "Concluído")
            filters = [w for w in widgets if isinstance(w, ttk.Combobox)]
            self.assertTrue(any("Pausados" in w.cget("values") and "Parados" in w.cget("values")
                                for w in filters))
        finally:
            window.destroy()
            ttk.Style.instance = None
            from ttkbootstrap.publisher import Publisher
            Publisher.clear_subscribers()


class WorkerEnvironmentUiTests(unittest.TestCase):
    wait_for = WorkerControlTests.wait_for
    job = WorkerControlTests.job

    def setUp(self):
        import gc
        import tkinter
        import ttkbootstrap as ttk
        WorkerControlTests.setUp(self)
        self.addCleanup(WorkerControlTests.tearDown, self)
        self.addCleanup(gc.collect)
        try:
            self.window = ttk.Window()
        except tkinter.TclError as exc:
            self.skipTest(f"Interface gráfica indisponível: {exc}")
        self.addCleanup(self.close_window)
        self.window.withdraw()
        self.window.worker, self.window.jobstore, self.window.cfg = self.worker, self.store, self.worker.cfg
        self.window._main_nb, self.window._status = ttk.Notebook(self.window), ttk.Label(self.window)
        self.window.report_callback_exception = self.callback_error = Mock()
        self.page = panel.create_panel(self.window, None)
        self.buttons = {str(w.cget("text")): w for w in self.descendants(self.page) if isinstance(w, ttk.Button)}

    def close_window(self):
        import ttkbootstrap as ttk
        from ttkbootstrap.publisher import Publisher
        self.window.update_idletasks()
        self.window.destroy()
        ttk.Style.instance = None
        Publisher.clear_subscribers()

    def descendants(self, widget):
        for child in widget.winfo_children():
            yield child
            yield from self.descendants(child)

    def environment(self):
        import tkinter
        self.buttons["Ambiente"].invoke()
        self.callback_error.assert_not_called()
        return next(w for w in self.window.winfo_children()
                    if isinstance(w, tkinter.Toplevel) and w.title() == "Ambiente do Worker")

    def counter(self, popup, label):
        import ttkbootstrap as ttk
        box = next(w for w in self.descendants(popup) if isinstance(w, ttk.Labelframe)
                   and str(w.cget("text")) == "Contagem por status")
        caption = next(w for w in box.winfo_children() if isinstance(w, ttk.Label)
                       and str(w.cget("text")) == label + ":")
        return next(w for w in box.grid_slaves(row=1, column=int(caption.grid_info()["column"]))
                    if isinstance(w, ttk.Entry)).get()

    def state(self, popup):
        import ttkbootstrap as ttk
        label = next(w for w in self.descendants(popup) if isinstance(w, ttk.Label)
                     and str(w.cget("textvariable")))
        return self.window.getvar(str(label.cget("textvariable")))

    def test_main_panel_keeps_top_controls_and_moves_environment_out(self):
        import ttkbootstrap as ttk
        expected = ("Iniciar", "Parar", "Pausar", "Retomar", "Reiniciar", "Ambiente", "Fechar aba")
        bar = self.buttons["Ambiente"].master
        for label in expected:
            self.assertIs(self.buttons[label].master, bar)
        self.assertEqual(self.buttons["Ambiente"].pack_info()["side"], "right")
        self.assertEqual(self.buttons["Ambiente"].cget("style"), self.buttons["Reiniciar"].cget("style"))
        widgets = list(self.descendants(self.page))
        labels = [str(w.cget("text")) for w in widgets if isinstance(w, (ttk.Label, ttk.Labelframe))]
        self.assertNotIn("Estado:", labels)
        self.assertNotIn("Intervalo de atualização (ms):", labels)
        self.assertNotIn("Contagem por status", labels)
        self.assertNotIn("Gestão do job selecionado", labels)
        self.assertFalse(any(isinstance(w, ttk.Spinbox) for w in widgets))
        for label in ("Pausar selecionado", "Parar selecionado", "Retomar selecionado", "Reiniciar selecionado", "Fechar"):
            self.assertNotIn(label, self.buttons)

    def test_environment_shows_paths_and_translated_counts_without_duplicates(self):
        import tkinter
        import ttkbootstrap as ttk
        for total, status in enumerate(panel.STATUS_LABELS, 1):
            for _ in range(total):
                jid = self.store.add_job("TEST", {})
                self.store.set_status(jid, status)
        popup = self.environment()
        widgets = list(self.descendants(popup))
        labels = [str(w.cget("text")) for w in widgets if isinstance(w, (ttk.Label, ttk.Labelframe))]
        for title in ("Estado:", "Intervalo de atualização (ms):", "Ambiente", "Contagem por status"):
            self.assertIn(title, labels)
        for path in (self.store.path, self.worker.cfg.scripts_dir, self.worker.cfg.premis_log):
            self.assertIn(str(Path(path).resolve()), labels)
        for total, label in enumerate(("Pendentes", "Em execução", "Pausados", "Parados", "Concluídos", "Com erro", "Cancelados"), 1):
            self.assertEqual(self.counter(popup, label), str(total))
        filters = next(w for w in self.descendants(self.page) if isinstance(w, ttk.Combobox)
                       and "Todos" in w.cget("values"))
        self.assertEqual(tuple(filters.cget("values")),
                         ("Pendentes", "Em execução", "Pausados", "Parados", "Concluídos", "Com erro", "Cancelados", "Todos"))
        tree = next(w for w in self.descendants(self.page) if isinstance(w, ttk.Treeview))
        for total, (status, label) in enumerate(panel.STATUS_LABELS.items(), 1):
            filters.set(label)
            self.buttons["Atualizar"].invoke()
            self.assertEqual(len(tree.get_children()), total)
            self.assertTrue(all(tree.item(item, "values")[2] == panel.STATUS_ROW_LABELS[status] for item in tree.get_children()))
        filters.set("Todos")
        self.buttons["Atualizar"].invoke()
        self.assertEqual(len(tree.get_children()), 28)
        self.assertIs(self.environment(), popup)
        self.assertEqual(sum(isinstance(w, tkinter.Toplevel) for w in self.window.winfo_children()), 1)

    def test_environment_updates_during_real_worker_controls(self):
        popup = self.environment()
        jid, root = self.job()
        self.buttons["Iniciar"].invoke()
        def running():
            self.window.update()
            return self.state(popup) == "Em execução" and self.counter(popup, "Em execução") == "1"
        self.wait_for(running)
        self.buttons["Pausar"].invoke()
        self.assertEqual(self.state(popup), "Pausado")
        self.assertEqual(self.counter(popup, "Pausados"), "1")
        self.buttons["Retomar"].invoke()
        self.assertEqual(self.state(popup), "Em execução")
        self.buttons["Parar"].invoke()
        self.assertEqual(self.state(popup), "Parado")
        self.assertEqual(self.counter(popup, "Parados"), "1")
        self.assertEqual(self.store.get_job_status(jid), "stopped")
        self.callback_error.assert_not_called()

    def test_refresh_interval_survives_reopen_and_popup_closes_with_panel(self):
        import ttkbootstrap as ttk
        popup = self.environment()
        spin = next(w for w in self.descendants(popup) if isinstance(w, ttk.Spinbox))
        spin.set("200")
        self.assertEqual(self.window._worker_refresh_var.get(), 200)
        popup.destroy()
        popup = self.environment()
        spin = next(w for w in self.descendants(popup) if isinstance(w, ttk.Spinbox))
        self.assertEqual(spin.get(), "200")
        self.store.add_job("TEST", {})
        def updated():
            self.window.update()
            return self.counter(popup, "Pendentes") == "1"
        self.wait_for(updated)
        self.window._main_nb.add(self.page, text="Controle do Worker")
        self.buttons["Fechar aba"].invoke()
        self.window.update()
        self.assertFalse(self.page.winfo_exists())
        self.assertEqual(self.window._main_nb.tabs(), ())
        self.assertFalse(popup.winfo_exists())
        self.callback_error.assert_not_called()

    def test_batch_cleanup_offers_all_statuses_and_removes_only_matching_jobs(self):
        import ttkbootstrap as ttk
        by_status = {}
        for status in panel.STATUS_LABELS:
            ids = [self.store.add_job("TEST", {}) for _ in range(2)]
            for jid in ids:
                self.store.set_status(jid, status)
                self.store.add_log(jid, "retained until cleanup")
            by_status[status] = ids
        marker = self.root / "preserved-file.txt"
        marker.write_text("data")
        combo = next(w for w in self.descendants(self.page) if isinstance(w,ttk.Combobox) and "Limpar pendentes" in w.cget("values"))
        expected = {"Limpar pendentes":"pending", "Limpar em execução":"running", "Limpar pausados":"paused",
            "Limpar parados":"stopped", "Limpar concluídos":"done", "Limpar com erro":"error", "Limpar cancelados":"canceled"}
        self.assertEqual(set(expected.values()),set(panel.STATUS_LABELS))
        self.assertTrue(set(expected).issubset(set(combo.cget("values"))))
        for action,status in expected.items():
            with self.subTest(status=status),patch.object(panel.messagebox,"askyesno",return_value=True):
                previous = {j["_id"] for j in self.store.list_jobs()}
                combo.set(action)
                self.buttons["Executar"].invoke()
                remaining = {j["_id"] for j in self.store.list_jobs()}
                self.assertEqual(previous-remaining,set(by_status[status]))
                for jid in by_status[status]:self.assertEqual(self.store.get_logs(jid),[])
                self.assertEqual(marker.read_text(),"data")
        self.callback_error.assert_not_called()

    def test_canceling_cleanup_preserves_paused_stopped_records_and_logs(self):
        import ttkbootstrap as ttk
        combo = next(w for w in self.descendants(self.page) if isinstance(w,ttk.Combobox) and "Limpar pausados" in w.cget("values"))
        for status,label in (("paused","Limpar pausados"),("stopped","Limpar parados")):
            jid=self.store.add_job("TEST",{})
            self.store.set_status(jid,status)
            self.store.add_log(jid,"keep")
            before=self.store.get_logs(jid)
            with patch.object(panel.messagebox,"askyesno",return_value=False) as confirm:
                combo.set(label);self.buttons["Executar"].invoke()
                confirm.assert_called_once()
            self.assertEqual(self.store.get_job_status(jid),status)
            self.assertEqual(self.store.get_logs(jid),before)
        self.callback_error.assert_not_called()

    def test_clear_paused_preserves_suspended_process_and_resets_safe_pause_reference(self):
        jid,root=WorkerControlTests.running(self)
        self.worker.pause()
        process=self.worker._process.process
        self.assertEqual(self.worker.clear_paused(),0)
        self.assertEqual(self.store.get_job_status(jid),"paused")
        self.assertIsNone(process.poll())
        self.worker.resume()
        (root/"finish").touch()
        self.wait_for(lambda:self.store.get_job_status(jid)=="done" and self.worker._active_job_id is None)
        inactive=self.store.add_job("TEST",{})
        self.store.set_status(inactive,"paused")
        self.worker._backup_paused_job=inactive
        self.worker._pause_event.set()
        self.assertEqual(self.worker.clear_paused(),1)
        self.assertIsNone(self.worker._backup_paused_job)
        self.assertIsNone(self.store.get_job_status(inactive))
        self.worker.resume()
        self.assertFalse(self.worker.is_paused())


if __name__ == "__main__":
    unittest.main()
