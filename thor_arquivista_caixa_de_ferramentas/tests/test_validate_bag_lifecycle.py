"""Regressão funcional de Validar BagIt: pacote real, checkpoint, worker e telas."""
from contextlib import closing, redirect_stdout, redirect_stderr
import hashlib
from io import StringIO
import os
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
from scripts.build_bag import build_bag
from scripts import validate_bag as validator
from ui.panels import validate_bag as panel
from ui.panels import worker_control

PROJECT = Path(__file__).resolve().parents[1]
SCRIPT = PROJECT / "scripts/validate_bag.py"


class BagValidationFunctionalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.source = self.base / "source"
        self.source.mkdir()
        (self.source / "a.txt").write_bytes(b"a")
        (self.source / "b.txt").write_bytes(b"b")
        self.bag = self.base / "bag"
        self.report = validator.default_report_path(self.bag)
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            build_bag(self.source, self.bag, tagmanifest=True)

    def tearDown(self):
        self.temp.cleanup()

    def cli(self, *options, rc=0):
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), str(self.bag), *options],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20,
            env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        self.assertEqual(result.returncode, rc, result.stdout + result.stderr)
        return result

    def snapshot(self):
        return {str(p.relative_to(self.bag)): p.read_bytes() for p in self.bag.rglob("*") if p.is_file()}

    def test_valid_package_report_and_read_only_validation(self):
        before = self.snapshot()
        result = self.cli()
        self.assertIn("Resultado: VÁLIDO", result.stdout)
        self.assertIn("Arquivos de payload verificados íntegros: 2", result.stdout)
        self.assertIn("Arquivos de tag verificados íntegros: 3", result.stdout)
        self.assertEqual(self.snapshot(), before)
        self.assertTrue(self.report.is_file())

    def test_resume_reuses_all_completed_hashes_and_restart_rechecks(self):
        self.cli()
        self.assertIn("Verificações reutilizadas: 5", self.cli("--resume").stdout)
        self.assertIn("Verificações reutilizadas: 0", self.cli("--restart").stdout)

    def test_payload_and_tag_corruption_and_missing_are_reported(self):
        before = self.snapshot()
        for relative, mutation, expected in (
            ("data/a.txt", b"corrupt", "data/a.txt :: MISMATCH"),
            ("data/b.txt", None, "Arquivos de payload ausentes: 1"),
            ("bag-info.txt", b"bad metadata", "bag-info.txt :: MISMATCH"),
            ("bag-info.txt", None, "Arquivos de tag ausentes: 1"),
        ):
            with self.subTest(relative=relative, mutation=mutation):
                target = self.bag / relative
                target.unlink() if mutation is None else target.write_bytes(mutation)
                self.assertIn(expected, self.cli("--resume", rc=2).stdout)
                for name, content in before.items():
                    (self.bag / name).write_bytes(content)

    def test_structure_and_extras_are_always_rechecked(self):
        self.cli()
        original_bagit = (self.bag / "bagit.txt").read_bytes()
        extra = self.bag / "data/extra.txt"
        extra.write_bytes(b"extra")
        (self.bag / "bagit.txt").unlink()
        result = self.cli("--resume", rc=2)
        self.assertIn("bagit.txt ausente", result.stdout)
        self.assertIn("data/extra.txt", result.stdout)
        extra.unlink()
        (self.bag / "bagit.txt").write_bytes(original_bagit)
        self.cli("--resume")

    def test_manifest_changes_invalidate_checkpoint(self):
        self.cli()
        manifest = self.bag / "manifest-sha256.txt"
        text = manifest.read_text().replace(hashlib.sha256(b"a").hexdigest(), hashlib.sha256(b"z").hexdigest())
        manifest.write_text(text)
        result = self.cli("--resume", rc=2)
        self.assertIn("Verificações reutilizadas: 0", result.stdout)
        self.assertIn("data/a.txt :: MISMATCH", result.stdout)

    def test_missing_and_access_error_are_not_reused(self):
        (self.bag / "data/b.txt").unlink()
        original = validator.digest_file
        def denied(path, algo):
            if path.name == "a.txt":
                raise PermissionError("denied")
            return original(path, algo)
        with patch.object(validator, "digest_file", side_effect=denied), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            self.assertEqual(validator.main([str(self.bag)]), 2)
        (self.bag / "data/b.txt").write_bytes(b"b")
        self.assertIn("Verificações reutilizadas: 3", self.cli("--resume").stdout)

    def test_report_failure_preserves_previous_report_and_cache(self):
        self.report.write_text("previous")
        with patch.object(validator.os, "fsync", side_effect=OSError("disk")), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            self.assertEqual(validator.main([str(self.bag)]), 3)
        self.assertEqual(self.report.read_text(), "previous")
        self.assertIn("Verificações reutilizadas: 5", self.cli("--resume").stdout)

    def test_report_inside_package_is_rejected_without_modifying_package(self):
        before = self.snapshot()
        self.cli("--report-file", str(self.bag / "data/report.txt"), rc=3)
        self.assertEqual(before, self.snapshot())

    def test_incomplete_extra_scan_invalidates_result(self):
        with patch.object(validator, "iter_data_files", side_effect=PermissionError("scan denied")), \
                redirect_stdout(StringIO()) as output, redirect_stderr(StringIO()):
            self.assertEqual(validator.main([str(self.bag)]), 2)
        self.assertIn("Busca de extras incompleta", output.getvalue())

    def test_duplicate_manifest_entries_are_invalid(self):
        manifest = self.bag / "manifest-sha256.txt"
        manifest.write_text(manifest.read_text() + manifest.read_text().splitlines()[0] + "\n")
        self.assertIn("caminho repetido", self.cli(rc=2).stdout)

    def test_algorithm_filter_and_unsupported_algorithm(self):
        self.cli("--algo", "sha256")
        self.assertIn("manifesto de payload ausente", self.cli("--algo", "sha512", rc=2).stdout)


class BagValidationLifecycleTests(unittest.TestCase):
    cli = BagValidationFunctionalTests.cli
    snapshot = BagValidationFunctionalTests.snapshot

    def setUp(self):
        BagValidationFunctionalTests.setUp(self)
        self.report.write_text("previous", encoding="utf-8")
        self.store = JobStore(self.base / "jobs.json")
        scripts = self.base / "scripts"
        scripts.mkdir()
        runner = f'''import sys, time
from pathlib import Path
sys.path.insert(0, {str(PROJECT)!r})
from scripts import validate_bag
original = validate_bag.digest_file
def controlled(path, algo):
    with Path({str(self.base / "attempts")!r}).open("a") as log:
        log.write(path.name + "\\n")
    if path.name == "b.txt":
        Path({str(self.base / "waiting")!r}).touch()
        while not Path({str(self.base / "release")!r}).exists():
            time.sleep(0.02)
    return original(path, algo)
validate_bag.digest_file = controlled
raise SystemExit(validate_bag.main())
'''
        (scripts / "validate_bag.py").write_text(runner, encoding="utf-8")
        self.worker = Worker(AppConfig(scripts_dir=str(scripts), premis_log=str(self.base / "premis.jsonl")), self.store)
        self.app = SimpleNamespace(worker=self.worker, _status=Mock())

    def tearDown(self):
        self.worker.stop()
        self.worker.join(timeout=8)
        self.assertFalse(self.worker.is_alive())
        BagValidationFunctionalTests.tearDown(self)

    def wait_for(self, predicate):
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            if predicate():
                return
            time.sleep(0.02)
        self.fail("Tempo esgotado aguardando validação BagIt")

    def start(self):
        self.jid = panel._enqueue_validation(self.app, self.store.add_job, {"bag": str(self.bag)})
        self.worker.start()
        self.wait_for(lambda: (self.base / "waiting").exists())
        self.assertEqual(self.saved(), 1)

    def saved(self):
        with closing(sqlite3.connect(str(self.report) + ".checkpoint.sqlite3")) as connection:
            return connection.execute("SELECT COUNT(*) FROM hashes").fetchone()[0]

    def stop(self):
        self.worker.control_job(self.jid, "stop")
        self.wait_for(lambda: self.worker._active_job_id is None)
        self.assertEqual(self.store.get_job_status(self.jid), "stopped")
        self.assertEqual(self.report.read_text(), "previous")

    def finish(self, *, valid=True):
        (self.base / "release").touch()
        self.wait_for(lambda: self.store.get_job_status(self.jid) == ("done" if valid else "error"))
        text = self.report.read_text(encoding="utf-8")
        self.assertIn("Resultado: " + ("VÁLIDO" if valid else "INVÁLIDO"), text)

    def test_pause_and_resume_same_process(self):
        before = self.snapshot()
        self.start()
        process = self.worker._process.process
        self.worker.control_job(self.jid, "pause")
        (self.base / "release").touch()
        time.sleep(0.2)
        self.assertEqual(self.saved(), 1)
        self.assertEqual(self.store.get_job_status(self.jid), "paused")
        self.worker.control_job(self.jid, "resume")
        self.finish()
        self.assertEqual(process.returncode, 0)
        self.assertEqual(self.snapshot(), before)

    def test_stop_requires_restart_and_revalidates_files(self):
        self.start()
        self.stop()
        with self.assertRaisesRegex(ValueError, "Somente jobs pausados"):
            self.worker.control_job(self.jid, "resume")
        self.worker.control_job(self.jid, "restart")
        self.finish()
        self.assertEqual((self.base / "attempts").read_text().splitlines().count("a.txt"), 2)


    def test_restart_paused_job_rechecks_everything(self):
        self.start()
        self.worker.control_job(self.jid, "pause")
        self.worker.control_job(self.jid, "restart")
        self.finish()
        self.assertEqual((self.base / "attempts").read_text().splitlines().count("a.txt"), 2)

    def test_changed_file_while_paused_cannot_produce_valid_result(self):
        self.start()
        self.worker.control_job(self.jid, "pause")
        (self.bag / "data/a.txt").write_bytes(b"c")
        self.worker.control_job(self.jid, "resume")
        self.finish(valid=False)
        self.assertEqual((self.base / "attempts").read_text().splitlines().count("a.txt"), 2)

    def test_structure_changed_while_paused_is_rechecked_without_tagmanifest(self):
        (self.bag / "tagmanifest-sha256.txt").unlink()
        self.start()
        self.worker.control_job(self.jid, "pause")
        (self.bag / "bagit.txt").write_bytes(b"invalid header")
        self.worker.control_job(self.jid, "resume")
        self.finish(valid=False)
        self.assertIn("bagit.txt sem BagIt-Version", self.report.read_text(encoding="utf-8"))

    def test_invalid_job_can_restart_after_repair(self):
        self.start()
        self.stop()
        (self.bag / "data/a.txt").write_bytes(b"c")
        with self.assertRaisesRegex(ValueError, "Somente jobs pausados"):
            self.worker.control_job(self.jid, "resume")
        self.worker.control_job(self.jid, "restart")
        self.finish(valid=False)
        (self.bag / "data/a.txt").write_bytes(b"a")
        with self.assertRaisesRegex(ValueError, "Somente jobs pausados"):
            self.worker.control_job(self.jid, "resume")
        self.worker.control_job(self.jid, "restart")
        self.finish()


    def test_error_and_canceled_jobs_restart(self):
        self.start()
        self.stop()
        for status in ("error", "canceled"):
            self.store.set_status(self.jid, status)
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


    def test_global_restart_rechecks_restarted_validation(self):
        self.start()
        self.stop()
        with self.assertRaisesRegex(ValueError, "Somente jobs pausados"):
            self.worker.control_job(self.jid, "resume")
        self.worker.control_job(self.jid, "restart")
        self.wait_for(lambda: (self.base / "attempts").read_text().splitlines().count("b.txt") == 2)
        self.worker.restart()
        self.finish()
        self.assertEqual((self.base / "attempts").read_text().splitlines().count("a.txt"), 3)


    def test_duplicate_report_rejected_by_ui_and_script(self):
        self.start()
        with self.assertRaisesRegex(ValueError, "ativo"):
            panel._enqueue_validation(self.app, self.store.add_job, {"bag": str(self.bag)})
        self.cli("--restart", rc=3)
        self.finish()

    def test_pending_job_can_be_stopped_and_restarted(self):
        self.jid = panel._enqueue_validation(self.app, self.store.add_job, {"bag": str(self.bag)})
        self.stop()
        self.assertFalse((self.base / "waiting").exists())
        with self.assertRaisesRegex(ValueError, "Somente jobs pausados"):
            self.worker.control_job(self.jid, "resume")
        self.worker.control_job(self.jid, "restart")
        self.finish()


    def test_panel_rejects_invalid_inputs(self):
        for params in ({}, {"bag": str(self.bag), "algo": "bad"},
                       {"bag": str(self.bag), "report_file": str(self.bag / "report.txt")}):
            with self.subTest(params=params), self.assertRaises(ValueError):
                panel._enqueue_validation(self.app, self.store.add_job, params)
        self.assertEqual(self.store.list_jobs(), [])

    def test_actual_validation_screen_only_enqueues_and_worker_manages_job(self):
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
            entry = next(w for w in widgets if w.winfo_class() == "TEntry")
            entry.insert(0, str(self.bag))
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
