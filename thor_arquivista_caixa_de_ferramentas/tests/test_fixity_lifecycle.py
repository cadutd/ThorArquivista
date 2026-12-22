"""Regressão funcional de Verificar Fixidez: CLI, checkpoint, processo e telas."""
from __future__ import annotations

from contextlib import closing, redirect_stdout, redirect_stderr
import hashlib
from io import StringIO
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from core.config import AppConfig
from core.jobstore import JobStore
from core.worker import Worker
from scripts import verify_fixity as vf
from ui.panels import verify_fixity as panel
from ui.panels import worker_control

PROJECT = Path(__file__).resolve().parents[1]
SCRIPT = PROJECT / "scripts" / "verify_fixity.py"


class FixityFunctionalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.root = self.base / "data"
        self.root.mkdir()
        self.manifest = self.base / "manifest-sha256.txt"
        self.report = self.root / "report.txt"
        self.write_manifest({"a.txt": b"a", "sub/ação com espaços.txt": b"b"})

    def tearDown(self):
        self.temp.cleanup()

    def write_manifest(self, files, algo="sha256"):
        lines = []
        for relative, content in files.items():
            path = self.root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
            lines.append(f"{hashlib.new(algo, content).hexdigest()}  {relative}\n")
        self.manifest.write_text("".join(lines), encoding="utf-8")

    def run_cli(self, *options, rc=0):
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), "--raiz", str(self.root),
            "--manifesto", str(self.manifest), "--report-file", str(self.report),
            "--workers", "1", *options], capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=20)
        self.assertEqual(result.returncode, rc, result.stdout + result.stderr)
        return result

    def test_resume_reuses_only_unchanged_files_and_rescans_extras(self):
        self.run_cli()
        first = self.run_cli("--resume")
        self.assertIn("Resultados reutilizados: 2", first.stdout)
        (self.root / "a.txt").write_bytes(b"c")
        (self.root / "extra.txt").write_bytes(b"extra")
        result = self.run_cli("--resume", rc=1)
        self.assertIn("Resultados reutilizados: 1", result.stdout)
        text = self.report.read_text(encoding="utf-8")
        self.assertIn("CORRUPT\ta.txt\t", text)
        self.assertIn("EXTRA\textra.txt\t", text)
        self.assertNotIn("EXTRA\treport.txt", text)
        (self.root / "extra.txt").unlink()
        self.run_cli("--resume", rc=1)
        self.assertNotIn("EXTRA\textra.txt", self.report.read_text(encoding="utf-8"))

    def test_restart_rechecks_all_files(self):
        self.run_cli()
        self.assertIn("Resultados reutilizados: 2", self.run_cli("--resume").stdout)
        self.assertIn("Resultados reutilizados: 0", self.run_cli("--restart").stdout)

    def test_changed_manifest_invalidates_checkpoint(self):
        self.run_cli()
        text = self.manifest.read_text(encoding="utf-8")
        self.manifest.write_text(text.replace(hashlib.sha256(b"a").hexdigest(), hashlib.sha256(b"c").hexdigest()), encoding="utf-8")
        result = self.run_cli("--resume", rc=1)
        self.assertIn("Resultados reutilizados: 0", result.stdout)
        self.assertIn("CORRUPT\ta.txt\t", self.report.read_text(encoding="utf-8"))

    def test_missing_and_access_errors_are_retried_after_resume(self):
        argv = [str(SCRIPT), "--raiz", str(self.root), "--manifesto", str(self.manifest),
                "--report-file", str(self.report), "--workers", "1"]
        original = vf.hash_file
        def read(path, algo):
            if path.name == "a.txt":
                raise PermissionError("sem acesso")
            return original(path, algo)
        (self.root / "sub/ação com espaços.txt").unlink()
        with patch("sys.argv", argv), patch.object(vf, "hash_file", side_effect=read), \
                patch.object(vf.time, "sleep"), redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            self.assertEqual(vf.main(), 1)
        (self.root / "sub/ação com espaços.txt").write_bytes(b"b")
        result = self.run_cli("--resume")
        self.assertIn("Resultados reutilizados: 0", result.stdout)
        self.assertIn("Arquivos verificados íntegros: 2", self.report.read_text(encoding="utf-8"))

    def test_report_publish_failure_preserves_existing_report_and_checkpoint(self):
        self.report.write_text("anterior")
        with patch("sys.argv", [str(SCRIPT), "--raiz", str(self.root), "--manifesto", str(self.manifest),
            "--report-file", str(self.report)]), patch.object(vf.os, "fsync", side_effect=OSError("disco")), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            self.assertEqual(vf.main(), 2)
        self.assertEqual(self.report.read_text(), "anterior")
        self.assertIn("Resultados reutilizados: 2", self.run_cli("--resume").stdout)

    def test_default_report_and_generation_artifacts_are_not_extras(self):
        self.manifest = self.root / "manifest-sha256.txt"
        generation = subprocess.run([sys.executable, "-B", str(PROJECT / "scripts" / "hash_files.py"),
            "--raiz", str(self.root), "--saida", str(self.manifest)], capture_output=True, timeout=10)
        self.assertEqual(generation.returncode, 0, generation.stderr)
        command = [sys.executable, "-B", str(SCRIPT), "--raiz", str(self.root), "--manifesto", str(self.manifest)]
        for mode in ("--restart", "--resume"):
            result = subprocess.run(command + [mode], capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
        report = vf.default_report_path(self.manifest)
        self.assertIn("ausentes no manifesto: 0", report.read_text(encoding="utf-8"))

    def test_malformed_and_nonrelative_manifest_preserve_report(self):
        self.report.write_text("anterior")
        for line in ("invalid", "abc  ../outside", "abc  C:/outside", "abc  /outside",
                     "abc  a.txt\nabc  a.txt"):
            with self.subTest(line=line):
                self.manifest.write_text(line)
                self.run_cli(rc=2)
                self.assertEqual(self.report.read_text(), "anterior")

    def test_report_cannot_overwrite_manifest_or_source(self):
        for target in (self.manifest, self.root / "a.txt"):
            with self.subTest(target=target):
                before = target.read_bytes()
                result = subprocess.run([sys.executable, "-B", str(SCRIPT), "--raiz", str(self.root),
                    "--manifesto", str(self.manifest), "--report-file", str(target)], capture_output=True, timeout=10)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(target.read_bytes(), before)


class FixityLifecycleTests(unittest.TestCase):
    run_cli = FixityFunctionalTests.run_cli
    write_manifest = FixityFunctionalTests.write_manifest

    def setUp(self):
        FixityFunctionalTests.setUp(self)
        (self.root / "sub/ação com espaços.txt").unlink()
        self.write_manifest({"a.txt": b"a", "b.txt": b"b"})
        self.report.write_text("relatorio anterior", encoding="utf-8")
        self.store = JobStore(self.base / "jobs.json")
        scripts = self.base / "scripts"
        scripts.mkdir()
        # Only timing is controlled: hashing, checkpoint and reporting are production code.
        runner = f'''import sys, time
from pathlib import Path
sys.path.insert(0, {str(PROJECT)!r})
from scripts import verify_fixity
original = verify_fixity.hash_file
def controlled(path, algo):
    with Path({str(self.base / "attempts")!r}).open("a") as log:
        log.write(path.name + "\\n")
    if path.name == "b.txt":
        Path({str(self.base / "waiting")!r}).touch()
        while not Path({str(self.base / "release")!r}).exists():
            time.sleep(0.02)
    return original(path, algo)
verify_fixity.hash_file = controlled
raise SystemExit(verify_fixity.main())
'''
        (scripts / "verify_fixity.py").write_text(runner, encoding="utf-8")
        self.worker = Worker(AppConfig(scripts_dir=str(scripts), premis_log=str(self.base / "premis.jsonl")), self.store)
        self.app = SimpleNamespace(worker=self.worker, _status=Mock())

    def tearDown(self):
        self.worker.stop()
        self.worker.join(timeout=8)
        self.assertFalse(self.worker.is_alive())
        FixityFunctionalTests.tearDown(self)

    def wait_for(self, condition):
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            if condition():
                return
            time.sleep(0.02)
        self.fail("Tempo esgotado aguardando Verificar Fixidez")

    def saved(self):
        with closing(sqlite3.connect(str(self.report) + ".checkpoint.sqlite3")) as connection:
            return connection.execute("SELECT COUNT(*) FROM hashes").fetchone()[0]

    def start_verification(self):
        self.jid = panel._enqueue_verification(self.app, self.store.add_job, {
            "raiz": str(self.root), "manifesto": str(self.manifest),
            "report_file": str(self.report), "workers": 1,
        })
        self.worker.start()
        self.wait_for(lambda: (self.base / "waiting").exists())
        self.wait_for(lambda: self.saved() == 1)

    def finish(self, *, corrupt=False):
        (self.base / "release").touch()
        self.wait_for(lambda: self.store.get_job_status(self.jid) == "done")
        report = self.report.read_text(encoding="utf-8")
        self.assertIn("Arquivos verificados íntegros: " + ("1" if corrupt else "2"), report)
        self.assertIn("Arquivos verificados corrompidos: " + ("1" if corrupt else "0"), report)

    def stop(self):
        self.worker.control_job(self.jid, "stop")
        self.wait_for(lambda: self.worker._active_job_id is None)
        self.assertEqual(self.store.get_job_status(self.jid), "stopped")
        self.assertEqual(self.report.read_text(), "relatorio anterior")

    def test_pause_and_resume_same_process(self):
        self.start_verification()
        process = self.worker._process.process
        self.worker.control_job(self.jid, "pause")
        (self.base / "release").touch()
        time.sleep(0.2)
        self.assertEqual(self.saved(), 1)
        self.assertEqual(self.store.get_job_status(self.jid), "paused")
        self.worker.control_job(self.jid, "resume")
        self.finish()
        self.assertEqual(process.returncode, 0)

    def test_stop_requires_restart_and_rechecks_files(self):
        self.start_verification()
        self.stop()
        with self.assertRaisesRegex(ValueError, "Somente jobs pausados"):
            self.worker.control_job(self.jid, "resume")
        self.worker.control_job(self.jid, "restart")
        self.finish()
        attempts = (self.base / "attempts").read_text().splitlines()
        self.assertEqual(attempts.count("a.txt"), 2)
        self.assertEqual(attempts.count("b.txt"), 2)


    def test_restart_paused_job_rechecks_all_files(self):
        self.start_verification()
        self.worker.control_job(self.jid, "pause")
        self.worker.control_job(self.jid, "restart")
        self.finish()
        self.assertEqual((self.base / "attempts").read_text().splitlines().count("a.txt"), 2)

    def test_file_changed_while_paused_is_checked_again(self):
        self.start_verification()
        self.worker.control_job(self.jid, "pause")
        (self.root / "a.txt").write_bytes(b"c")
        self.worker.control_job(self.jid, "resume")
        self.finish(corrupt=True)
        self.assertEqual((self.base / "attempts").read_text().splitlines().count("a.txt"), 2)

    def test_restart_stopped_job_rechecks_changed_file(self):
        self.start_verification()
        self.stop()
        (self.root / "a.txt").write_bytes(b"c")
        with self.assertRaisesRegex(ValueError, "Somente jobs pausados"):
            self.worker.control_job(self.jid, "resume")
        self.worker.control_job(self.jid, "restart")
        self.finish(corrupt=True)
        self.assertEqual((self.base / "attempts").read_text().splitlines().count("a.txt"), 2)


    def test_restart_error_and_canceled_job(self):
        self.start_verification()
        self.stop()
        for state in ("error", "canceled"):
            with self.subTest(state=state):
                self.store.set_status(self.jid, state)
                with self.assertRaisesRegex(ValueError, "Somente jobs pausados"):
                    self.worker.control_job(self.jid, "resume")
                self.worker.control_job(self.jid, "restart")
                self.wait_for(lambda: self.store.get_job_status(self.jid) == "running")
                self.stop()
        with self.assertRaisesRegex(ValueError, "Somente jobs pausados"):
            self.worker.control_job(self.jid, "resume")
        self.worker.control_job(self.jid, "restart")
        self.finish()
        self.assertGreaterEqual((self.base / "attempts").read_text().splitlines().count("a.txt"), 2)


    def test_global_restart_rechecks_restarted_job(self):
        self.start_verification()
        self.stop()
        with self.assertRaisesRegex(ValueError, "Somente jobs pausados"):
            self.worker.control_job(self.jid, "resume")
        self.worker.control_job(self.jid, "restart")
        self.wait_for(lambda: (self.base / "attempts").read_text().splitlines().count("b.txt") == 2)
        self.worker.restart()
        self.finish()
        self.assertEqual((self.base / "attempts").read_text().splitlines().count("a.txt"), 3)


    def test_duplicate_report_rejected_by_ui_and_script(self):
        self.start_verification()
        with self.assertRaisesRegex(ValueError, "ativo"):
            panel._enqueue_verification(self.app, self.store.add_job, self.store.list_jobs()[0]["params"])
        self.run_cli(rc=2)
        self.assertEqual(self.report.read_text(), "relatorio anterior")
        self.finish()

    def test_panel_validates_inputs_without_enqueuing(self):
        for params in ({}, {"raiz": str(self.root), "manifesto": str(self.manifest), "max_list_items": -1},
                       {"raiz": str(self.root), "manifesto": str(self.manifest), "report_file": str(self.manifest)}):
            with self.subTest(params=params), self.assertRaises(ValueError):
                panel._enqueue_verification(self.app, self.store.add_job, params)
        self.assertEqual(self.store.list_jobs(), [])

    def test_only_worker_screen_manages_verification_job(self):
        import gc
        import tkinter
        import ttkbootstrap as ttk
        self.addCleanup(gc.collect)
        try:
            window = ttk.Window()
        except tkinter.TclError as exc:
            self.skipTest(f"Interface gráfica indisponível: {exc}")
        window.withdraw()
        window.worker, window.jobstore, window.cfg = self.worker, self.store, self.worker.cfg
        window._main_nb, window._status = ttk.Notebook(window), ttk.Label(window)
        try:
            def descendants(widget):
                for child in widget.winfo_children():
                    yield child
                    yield from descendants(child)
            page = panel.create_panel(window, self.store.add_job)
            widgets = list(descendants(page))
            entries = [w for w in widgets if w.winfo_class() == "TEntry"]
            for entry, value in zip(entries, (self.root, self.manifest, self.report)):
                entry.insert(0, str(value))
            buttons = {str(w.cget("text")): w for w in widgets if isinstance(w, ttk.Button)}
            for label in ("Pausar", "Parar", "Retomar", "Reiniciar"):
                self.assertNotIn(label, buttons)
            with patch.object(panel.messagebox, "showerror") as error:
                buttons["Executar"].invoke()
                error.assert_not_called()
            self.jid = self.store.list_jobs()[0]["_id"]
            self.worker.start()
            self.wait_for(lambda: (self.base / "waiting").exists())
            controls = worker_control.create_panel(window, None)
            widgets = list(descendants(controls))
            buttons = {str(w.cget("text")): w for w in widgets if isinstance(w, ttk.Button)}
            tree = next(w for w in widgets if isinstance(w, ttk.Treeview))
            tree.selection_set(self.jid)
            def enabled(label):
                window.update()
                return str(buttons[label].cget("state")) == "normal"
            self.wait_for(lambda: enabled("Pausar"))
            buttons["Pausar"].invoke()
            self.assertEqual(self.store.get_job_status(self.jid), "paused")
            self.wait_for(lambda: enabled("Retomar"))
            buttons["Retomar"].invoke()
            buttons["Parar"].invoke()
            self.assertEqual(self.store.get_job_status(self.jid), "stopped")
            self.wait_for(lambda: enabled("Reiniciar"))
            buttons["Reiniciar"].invoke()
            self.finish()
        finally:
            window.destroy()
            ttk.Style.instance = None
            from ttkbootstrap.publisher import Publisher
            Publisher.clear_subscribers()


if __name__ == "__main__":
    unittest.main()
