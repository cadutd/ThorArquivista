"""Regressão funcional de Copiar: arquivos reais, múltiplos destinos, worker e telas."""
from contextlib import closing
import hashlib
import os
from pathlib import Path
import sqlite3
import stat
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
from scripts import replicate_storage as copier
from scripts.copy_checkpoint import CopyCheckpoint, control_directory
from ui.panels import replicate as panel
from ui.panels import worker_control

PROJECT = Path(__file__).resolve().parents[1]
SCRIPT = PROJECT / "scripts/replicate_storage.py"


class CopyFunctionalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.source = self.base / "source"
        self.source.mkdir()
        self.destinations = [self.base / "copy-one", self.base / "copy-two"]
        (self.source / "a.txt").write_bytes(b"a")
        (self.source / "b.txt").write_bytes(b"b")

    def tearDown(self):
        self.temp.cleanup()

    def cli(self, *options, rc=0):
        command = [sys.executable, "-B", str(SCRIPT), "--fonte", str(self.source)]
        for destination in self.destinations:
            command += ["--destino", str(destination)]
        result = subprocess.run(command + list(options), capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=20, env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        self.assertEqual(result.returncode, rc, result.stdout + result.stderr)
        return result

    def assert_copies(self):
        for destination in self.destinations:
            for path in self.source.rglob("*"):
                if path.is_file():
                    self.assertEqual((destination / path.relative_to(self.source)).read_bytes(), path.read_bytes())
            manifest = control_directory(destination) / "manifest-sha256.txt"
            for line in manifest.read_text(encoding="utf-8").splitlines():
                digest, relative = line.split("  ", 1)
                self.assertEqual(hashlib.sha256((destination / relative).read_bytes()).hexdigest(), digest)

    def test_multiple_destinations_unicode_hidden_and_empty_directories(self):
        (self.source / "sub").mkdir()
        (self.source / "sub/ação com espaços.txt").write_bytes(b"document")
        (self.source / ".hidden").write_bytes(b"hidden")
        (self.source / "empty").mkdir()
        self.cli()
        self.assert_copies()
        for destination in self.destinations:
            self.assertTrue((destination / "empty").is_dir())
            self.assertIn("Resultado: CONCLUÍDO", (control_directory(destination) / "copy-report.txt").read_text(encoding="utf-8"))

    def test_resume_reuses_files_and_restart_copies_again(self):
        self.cli()
        inode = (self.destinations[0] / "a.txt").stat().st_ino
        result = self.cli("--resume")
        self.assertEqual(result.stdout.count("cópias reutilizadas: 2"), 2)
        self.assertEqual((self.destinations[0] / "a.txt").stat().st_ino, inode)
        self.assertEqual(self.cli("--restart").stdout.count("cópias reutilizadas: 0"), 2)

    def test_resume_rechecks_source_and_repairs_changed_destination(self):
        self.cli()
        (self.source / "a.txt").write_bytes(b"changed")
        (self.destinations[1] / "b.txt").write_bytes(b"damaged")
        result = self.cli("--resume")
        self.assertIn("cópias reutilizadas: 1", result.stdout)
        self.assertIn("cópias reutilizadas: 0", result.stdout)
        self.assert_copies()

    def test_existing_manifest_in_source_is_copied_without_collision(self):
        (self.source / "manifest-sha256.txt").write_bytes(b"source manifest")
        self.cli()
        self.assert_copies()
        for destination in self.destinations:
            self.assertEqual((destination / "manifest-sha256.txt").read_bytes(), b"source manifest")

    def test_extra_destination_files_and_deleted_source_files_are_preserved(self):
        self.cli()
        (self.source / "b.txt").unlink()
        for destination in self.destinations:
            (destination / "important.txt").write_bytes(b"keep")
        self.cli("--resume")
        for destination in self.destinations:
            self.assertEqual((destination / "b.txt").read_bytes(), b"b")
            self.assertEqual((destination / "important.txt").read_bytes(), b"keep")
            self.assertIn("Arquivos extras preservados: 2", (control_directory(destination) / "copy-report.txt").read_text(encoding="utf-8"))

    def test_overlap_and_invalid_source_are_rejected_before_creating_destinations(self):
        pairs = [[self.source / "inside"], [self.base], [self.base / "same", self.base / "same/sub"]]
        for destinations in pairs:
            with self.subTest(destinations=destinations), self.assertRaises(ValueError):
                copier.replicate(self.source, destinations)
        self.assertFalse((self.source / "inside").exists())
        self.assertFalse((self.base / "same").exists())
        with self.assertRaises(ValueError):
            copier.replicate(self.base / "missing", self.destinations)
        self.assertFalse(self.destinations[0].exists())

    def test_duplicate_destinations_are_deduplicated(self):
        self.destinations.append(self.destinations[0])
        result = self.cli()
        self.assertEqual(result.stdout.count("Destino:"), 2)

    def test_partial_copy_failure_preserves_old_file_and_resume_cleans_temporary(self):
        self.destinations[0].mkdir()
        target = self.destinations[0] / "a.txt"
        target.write_bytes(b"old")
        def interrupted(original, output, **kwargs):
            output.write(b"partial")
            raise OSError("copy interrupted")
        with patch("scripts.copy_checkpoint.shutil.copyfileobj", side_effect=interrupted), self.assertRaises(OSError):
            copier.replicate(self.source, self.destinations)
        self.assertEqual(target.read_bytes(), b"old")
        self.assertTrue(list(self.destinations[0].glob(".thor-copy-*.partial")))
        self.cli("--resume")
        self.assert_copies()
        self.assertFalse(list(self.destinations[0].glob(".thor-copy-*.partial")))

    def test_wrong_bytes_fail_hash_check_without_replacing_old_file(self):
        self.destinations[0].mkdir()
        target = self.destinations[0] / "a.txt"
        target.write_bytes(b"old")
        def corrupt(original, output, **kwargs):
            output.write(b"wrong bytes")
        with patch("scripts.copy_checkpoint.shutil.copyfileobj", side_effect=corrupt), self.assertRaisesRegex(RuntimeError, "integridade"):
            copier.replicate(self.source, self.destinations)
        self.assertEqual(target.read_bytes(), b"old")

    def test_checkpoint_is_independent_for_each_destination(self):
        original = CopyCheckpoint.copy
        def fail_second(session, *args, **kwargs):
            if session.destination == self.destinations[1]:
                raise OSError("second disk unavailable")
            return original(session, *args, **kwargs)
        with patch.object(CopyCheckpoint, "copy", fail_second), self.assertRaises(OSError):
            copier.replicate(self.source, self.destinations)
        first_inode = (self.destinations[0] / "a.txt").stat().st_ino
        self.cli("--resume")
        self.assertEqual((self.destinations[0] / "a.txt").stat().st_ino, first_inode)
        self.assert_copies()

    def test_manifest_and_report_are_preserved_if_source_changes_mid_copy(self):
        self.cli()
        reports = {destination: (control_directory(destination) / "copy-report.txt").read_bytes() for destination in self.destinations}
        original = CopyCheckpoint.copy
        def changed(session, *args, **kwargs):
            result = original(session, *args, **kwargs)
            (self.source / "new.txt").write_bytes(b"new")
            return result
        with patch.object(CopyCheckpoint, "copy", changed), self.assertRaisesRegex(RuntimeError, "origem mudou"):
            copier.replicate(self.source, self.destinations, resume=True)
        for destination in self.destinations:
            self.assertEqual((control_directory(destination) / "copy-report.txt").read_bytes(), reports[destination])

    def test_unrecognized_control_directory_is_preserved(self):
        control = control_directory(self.destinations[0])
        control.mkdir()
        (control / "important").write_bytes(b"keep")
        self.cli(rc=2)
        self.assertEqual((control / "important").read_bytes(), b"keep")
        self.assertFalse(self.destinations[0].exists())

    def test_readonly_files_can_be_copied_restarted_and_recovered(self):
        source = self.source / "a.txt"
        source.chmod(source.stat().st_mode & ~stat.S_IWRITE)
        self.cli()
        self.cli("--restart")
        self.assert_copies()
        self.assertFalse(source.stat().st_mode & stat.S_IWRITE)
        original = CopyCheckpoint.copy
        def interrupted(session, *args, **kwargs):
            with patch("scripts.copy_checkpoint.Path.replace", side_effect=OSError("before publish")):
                return original(session, *args, **kwargs)
        with patch.object(CopyCheckpoint, "copy", interrupted), self.assertRaises(OSError):
            copier.replicate(self.source, self.destinations)
        self.cli("--resume")
        self.assert_copies()


class CopyLifecycleTests(unittest.TestCase):
    cli = CopyFunctionalTests.cli
    assert_copies = CopyFunctionalTests.assert_copies

    def setUp(self):
        CopyFunctionalTests.setUp(self)
        self.store = JobStore(self.base / "jobs.json")
        scripts = self.base / "scripts"
        scripts.mkdir()
        runner = f'''import sys, time
from pathlib import Path
sys.path.insert(0, {str(PROJECT)!r})
from scripts import replicate_storage
original = replicate_storage.hash_file
def controlled(path):
    if path.parent == Path({str(self.source)!r}):
        with Path({str(self.base / "attempts")!r}).open("a") as log:
            log.write(path.name + "\\n")
        if path.name == "b.txt":
            Path({str(self.base / "waiting")!r}).touch()
            while not Path({str(self.base / "release")!r}).exists():
                time.sleep(0.02)
    return original(path)
replicate_storage.hash_file = controlled
raise SystemExit(replicate_storage.main())
'''
        (scripts / "replicate_storage.py").write_text(runner, encoding="utf-8")
        self.worker = Worker(AppConfig(scripts_dir=str(scripts), premis_log=str(self.base / "premis.jsonl")), self.store)
        self.app = SimpleNamespace(worker=self.worker, _status=Mock())

    def tearDown(self):
        self.worker.stop()
        self.worker.join(timeout=8)
        self.assertFalse(self.worker.is_alive())
        CopyFunctionalTests.tearDown(self)

    def wait_for(self, predicate):
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            if predicate():
                return
            time.sleep(0.02)
        self.fail("Tempo esgotado aguardando cópia")

    def start(self):
        self.jid = panel._enqueue_copy(self.app, self.store.add_job, {"fonte": str(self.source),
            "destinos": [str(destination) for destination in self.destinations]})
        self.worker.start()
        self.wait_for(lambda: (self.base / "waiting").exists())
        for destination in self.destinations:
            with closing(sqlite3.connect(control_directory(destination) / "copy.checkpoint.sqlite3")) as db:
                self.assertEqual(db.execute("SELECT COUNT(*) FROM hashes WHERE path LIKE 'copy:%'").fetchone()[0], 1)

    def stop(self):
        self.worker.control_job(self.jid, "stop")
        self.wait_for(lambda: self.worker._active_job_id is None)
        self.assertEqual(self.store.get_job_status(self.jid), "stopped")

    def finish(self):
        (self.base / "release").touch()
        self.wait_for(lambda: self.store.get_job_status(self.jid) == "done")
        self.assert_copies()

    def test_pause_resume_same_process(self):
        self.start()
        process = self.worker._process.process
        self.worker.control_job(self.jid, "pause")
        (self.base / "release").touch()
        time.sleep(0.2)
        self.assertEqual(self.store.get_job_status(self.jid), "paused")
        self.assertFalse((self.destinations[0] / "b.txt").exists())
        self.worker.control_job(self.jid, "resume")
        self.finish()
        self.assertEqual(process.returncode, 0)

    def test_stop_requires_restart_and_copies_again(self):
        self.start()
        first_inode = (self.destinations[0] / "a.txt").stat().st_ino
        self.stop()
        with self.assertRaisesRegex(ValueError, "Somente jobs pausados"):
            self.worker.control_job(self.jid, "resume")
        self.worker.control_job(self.jid, "restart")
        self.finish()
        self.assertNotEqual((self.destinations[0] / "a.txt").stat().st_ino, first_inode)
        self.assertEqual((self.base / "attempts").read_text().splitlines().count("a.txt"), 2)


    def test_restart_paused_job_copies_again(self):
        self.start()
        self.worker.control_job(self.jid, "pause")
        self.worker.control_job(self.jid, "restart")
        self.finish()
        self.assertEqual((self.base / "attempts").read_text().splitlines().count("a.txt"), 2)

    def test_restart_detects_modified_source_and_destination(self):
        self.start()
        self.stop()
        (self.source / "a.txt").write_bytes(b"changed")
        (self.destinations[1] / "a.txt").write_bytes(b"damaged")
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


    def test_global_restart_repeats_individual_copy_restart(self):
        self.start()
        self.stop()
        with self.assertRaisesRegex(ValueError, "Somente jobs pausados"):
            self.worker.control_job(self.jid, "resume")
        self.worker.control_job(self.jid, "restart")
        self.wait_for(lambda: (self.base / "attempts").read_text().splitlines().count("b.txt") == 2)
        self.worker.restart()
        self.finish()
        self.assertEqual((self.base / "attempts").read_text().splitlines().count("a.txt"), 3)


    def test_duplicate_paths_rejected_by_ui_and_script_lock(self):
        self.start()
        with self.assertRaisesRegex(ValueError, "ativo"):
            panel._enqueue_copy(self.app, self.store.add_job, self.store.list_jobs()[0]["params"])
        self.cli("--resume", rc=2)
        self.finish()

    def test_invalid_form_does_not_enqueue(self):
        for payload in ({}, {"fonte": str(self.source), "destinos": []},
                        {"fonte": str(self.source), "destinos": [str(self.source / "inside")]}):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                panel._enqueue_copy(self.app, self.store.add_job, payload)
        self.assertEqual(self.store.list_jobs(), [])

    def test_actual_copy_screen_only_enqueues_and_worker_controls(self):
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
            next(w for w in widgets if w.winfo_class() == "TEntry").insert(0, str(self.source))
            next(w for w in widgets if isinstance(w, tkinter.Text)).insert("1.0", "\n".join(map(str, self.destinations)))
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
            window.update_idletasks()
            window.destroy()
            ttk.Style.instance = None
            from ttkbootstrap.publisher import Publisher
            Publisher.clear_subscribers()


if __name__ == "__main__":
    unittest.main()
