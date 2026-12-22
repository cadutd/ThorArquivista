"""Regressão de BagIt: conteúdo real, interrupções, modos e gestão exclusiva no worker."""
from contextlib import closing, redirect_stdout, redirect_stderr
import hashlib
from io import StringIO
import json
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
from core.scripts_map import _args_build_bag
from scripts import build_bag as builder
from scripts.bagit_checkpoint import BagSession
from scripts.validate_bag import validate_bag
from ui.panels import build_bag as panel
from ui.panels import worker_control

PROJECT = Path(__file__).resolve().parents[1]
SCRIPT = PROJECT / "scripts" / "build_bag.py"


class BagFunctionalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.src = self.base / "source"
        self.src.mkdir()
        self.dst = self.base / "packages" / "bag"
        self.files()

    def tearDown(self):
        self.temp.cleanup()

    def files(self):
        (self.src / "a.txt").write_bytes(b"a")
        (self.src / "b.txt").write_bytes(b"b")

    def cli(self, *options, rc=0):
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), str(self.src), str(self.dst), *options],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20,
            env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        self.assertEqual(result.returncode, rc, result.stdout + result.stderr)
        return result

    def build(self, **options):
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            return builder.build_bag(self.src, self.dst, **options)

    def valid(self):
        report = validate_bag(self.dst)
        self.assertTrue(report.is_valid, report)
        self.assertEqual((self.dst / "data/a.txt").read_bytes(), b"a")
        self.assertEqual((self.dst / "data/b.txt").read_bytes(), b"b")

    def test_copy_link_move_algorithms_and_tagmanifest(self):
        for mode in ("copy", "link", "move"):
            for algo in ("sha256", "sha512", "md5"):
                with self.subTest(mode=mode, algo=algo):
                    self.files()
                    self.dst = self.base / "packages" / f"bag-{mode}-{algo}"
                    self.cli("--mode", mode, "--algo", algo, "--tagmanifest")
                    self.valid()
                    manifest = (self.dst / f"manifest-{algo}.txt").read_text()
                    self.assertIn(hashlib.new(algo, b"a").hexdigest() + "  data/a.txt", manifest)
                    self.assertEqual((self.src / "a.txt").exists(), mode != "move")

    def test_profile_metadata_and_named_destination(self):
        profile = self.base / "profile.json"
        profile.write_text(json.dumps({"bag_info": {"Organization": "{organization}",
            "Identifier": "{transfer_id}", "Destination": "{dst}"}}), encoding="utf-8")
        self.cli("--profile", str(profile), "--organization", "Arquivo", "--profile-param", "transfer_id=TR1")
        self.valid()
        text = (self.dst / "bag-info.txt").read_text(encoding="utf-8")
        self.assertIn("Identifier: TR1", text)
        self.assertIn(f"Destination: {self.dst}", text)
        self.assertIn("Payload-Oxum: 2.2", text)
        args = _args_build_bag({"src": str(self.src), "dst": str(self.dst.parent), "bag_name": "bag"}, AppConfig())
        self.assertEqual(Path(args[1]), self.dst)

    def test_hidden_folders_and_glob_selection(self):
        hidden = self.src / ".hidden"
        hidden.mkdir()
        (hidden / "secret.txt").write_bytes(b"hidden")
        (self.src / "photo.jpg").write_bytes(b"jpg")
        self.cli("--pattern", "**/*.txt")
        self.valid()
        self.assertFalse((self.dst / "data/.hidden").exists())
        self.assertFalse((self.dst / "data/photo.jpg").exists())

    def test_unowned_destination_is_preserved(self):
        self.dst.mkdir(parents=True)
        sentinel = self.dst / "important.txt"
        sentinel.write_bytes(b"preserve")
        self.cli("--restart", rc=2)
        self.assertEqual(sentinel.read_bytes(), b"preserve")
        self.assertEqual((self.src / "a.txt").read_bytes(), b"a")

    def test_overlapping_source_and_destination_are_rejected(self):
        for destination in (self.src, self.src / "nested", self.base):
            with self.subTest(destination=destination):
                self.dst = destination
                self.cli(rc=2)
                self.assertEqual((self.src / "a.txt").read_bytes(), b"a")

    def test_copy_failure_does_not_publish_or_remove_move_sources(self):
        def bad_copy(source, target):
            Path(target).write_bytes(b"bad")
        with patch("scripts.bagit_checkpoint.shutil.copyfile", side_effect=bad_copy):
            with self.assertRaisesRegex(RuntimeError, "integridade"):
                self.build(mode="move")
        self.assertFalse(self.dst.exists())
        self.assertTrue((self.src / "a.txt").exists())
        self.cli("--mode", "move", "--resume")
        self.valid()

    def test_failure_writing_tags_resumes_transferred_payload(self):
        with patch.object(builder, "write_text", side_effect=OSError("disk")):
            with self.assertRaises(OSError):
                self.build()
        self.assertFalse(self.dst.exists())
        result = self.cli("--resume")
        self.assertIn("Transferências reutilizadas: 2", result.stdout)
        self.valid()

    def test_move_cleanup_interruption_resumes_and_restart_preserves_data(self):
        original = Path.unlink
        def interrupted(path, *args, **kwargs):
            if path == self.src / "b.txt":
                raise OSError("stop during source cleanup")
            return original(path, *args, **kwargs)
        with patch.object(Path, "unlink", interrupted), self.assertRaises(OSError):
            self.build(mode="move")
        self.valid()
        self.assertFalse((self.src / "a.txt").exists())
        self.assertTrue((self.src / "b.txt").exists())
        self.cli("--mode", "move", "--resume")
        self.assertFalse((self.src / "b.txt").exists())
        self.cli("--mode", "move", "--restart")
        self.valid()
        backups = list(self.dst.parent.glob("bag.bagit-previous-*"))
        self.assertEqual(len(backups), 1)
        self.assertEqual((backups[0] / "data/a.txt").read_bytes(), b"a")

    def test_restart_preserves_old_package_and_recovers_interrupted_publication(self):
        self.cli()
        (self.src / "b.txt").write_bytes(b"new")
        original = Path.rename
        def interrupted(path, target):
            if path.name.startswith(".bag.bagit-work-") and target == self.dst:
                raise OSError("stop during publication")
            return original(path, target)
        with patch.object(Path, "rename", interrupted), self.assertRaises(OSError):
            self.build(restart=True)
        backups = list(self.dst.parent.glob("bag.bagit-previous-*"))
        self.assertEqual((backups[0] / "data/b.txt").read_bytes(), b"b")
        self.cli("--resume")
        self.assertTrue(validate_bag(self.dst).is_valid)
        self.assertEqual((self.dst / "data/b.txt").read_bytes(), b"new")

    def test_recovery_after_rename_before_published_checkpoint(self):
        original = BagSession.save
        def interrupted(session):
            if session.state["phase"] == "published":
                raise OSError("stop after rename")
            return original(session)
        with patch.object(BagSession, "save", interrupted), self.assertRaises(OSError):
            self.build(mode="move")
        self.valid()
        self.assertTrue((self.src / "a.txt").exists())
        self.cli("--mode", "move", "--resume")
        self.assertFalse((self.src / "a.txt").exists())
        self.valid()

    def test_changed_move_source_after_publication_is_preserved(self):
        original = BagSession.finish
        def changed(session, validate):
            (self.src / "b.txt").write_bytes(b"new data")
            return original(session, validate)
        with patch.object(BagSession, "finish", changed), self.assertRaisesRegex(RuntimeError, "preservado"):
            self.build(mode="move")
        self.assertEqual((self.src / "b.txt").read_bytes(), b"new data")
        self.assertEqual((self.dst / "data/b.txt").read_bytes(), b"b")

    def test_move_restart_recovers_after_previous_package_was_renamed(self):
        self.cli("--mode", "move")
        original = Path.rename
        def interrupted(path, target):
            if path.name.startswith(".bag.bagit-work-") and target == self.dst:
                raise OSError("stop before replacement")
            return original(path, target)
        with patch.object(Path, "rename", interrupted), self.assertRaises(OSError):
            self.build(mode="move", restart=True)
        self.cli("--mode", "move", "--resume")
        self.valid()

    def test_hardlink_fallback_to_copy(self):
        with patch("scripts.bagit_checkpoint.os.link", side_effect=OSError("other volume")):
            self.build(mode="link")
        self.valid()
        self.assertEqual((self.src / "a.txt").read_bytes(), b"a")

    def test_source_files_sharing_inode_can_be_packaged_with_hardlinks(self):
        (self.src / "b.txt").unlink()
        os.link(self.src / "a.txt", self.src / "b.txt")
        self.cli("--mode", "link")
        self.assertTrue(validate_bag(self.dst).is_valid)
        self.assertEqual((self.dst / "data/b.txt").read_bytes(), b"a")


class BagLifecycleTests(unittest.TestCase):
    files = BagFunctionalTests.files
    cli = BagFunctionalTests.cli
    valid = BagFunctionalTests.valid

    def setUp(self):
        BagFunctionalTests.setUp(self)
        self.store = JobStore(self.base / "jobs.json")
        scripts = self.base / "scripts"
        scripts.mkdir()
        runner = f'''import sys, time
from pathlib import Path
sys.path.insert(0, {str(PROJECT)!r})
from scripts import build_bag
original = build_bag.digest_file
def controlled(path, algo="sha256"):
    if path.parent == Path({str(self.src)!r}):
        with Path({str(self.base / "attempts")!r}).open("a") as log:
            log.write(path.name + "\\n")
        if path.name == "b.txt":
            Path({str(self.base / "waiting")!r}).touch()
            while not Path({str(self.base / "release")!r}).exists():
                time.sleep(0.02)
    return original(path, algo)
build_bag.digest_file = controlled
build_bag.main()
'''
        (scripts / "build_bag.py").write_text(runner, encoding="utf-8")
        self.worker = Worker(AppConfig(scripts_dir=str(scripts), premis_log=str(self.base / "premis.jsonl")), self.store)
        self.app = SimpleNamespace(worker=self.worker, _status=Mock())

    def tearDown(self):
        self.worker.stop()
        self.worker.join(timeout=8)
        self.assertFalse(self.worker.is_alive())
        BagFunctionalTests.tearDown(self)

    def wait_for(self, condition):
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            if condition():
                return
            time.sleep(0.02)
        self.fail("Tempo esgotado aguardando construção BagIt")

    def start(self, mode="copy"):
        self.jid = panel._enqueue_bag(self.app, self.store.add_job, {"src": str(self.src),
            "dst": str(self.dst.parent), "bag_name": self.dst.name, "mode": mode, "tagmanifest": True})
        self.worker.start()
        self.wait_for(lambda: (self.base / "waiting").exists())
        self.assertEqual(self.saved(), 1)

    def saved(self):
        with closing(sqlite3.connect(str(self.dst) + ".bagit.checkpoint.sqlite3")) as connection:
            return connection.execute("SELECT COUNT(*) FROM bag_files").fetchone()[0]

    def stop(self):
        self.worker.control_job(self.jid, "stop")
        self.wait_for(lambda: self.worker._active_job_id is None)
        self.assertEqual(self.store.get_job_status(self.jid), "stopped")
        self.assertFalse(self.dst.exists())

    def finish(self):
        (self.base / "release").touch()
        self.wait_for(lambda: self.store.get_job_status(self.jid) == "done")
        self.valid()

    def test_pause_and_resume_same_process(self):
        self.start()
        process = self.worker._process.process
        self.worker.control_job(self.jid, "pause")
        (self.base / "release").touch()
        time.sleep(0.2)
        self.assertEqual(self.saved(), 1)
        self.assertFalse(self.dst.exists())
        self.worker.control_job(self.jid, "resume")
        self.finish()
        self.assertEqual(process.returncode, 0)

    def test_stop_and_restart_move_preserves_source_until_completion(self):
        self.start("move")
        self.stop()
        self.assertTrue((self.src / "a.txt").exists())
        with self.assertRaisesRegex(ValueError, "Somente jobs pausados"):
            self.worker.control_job(self.jid, "resume")
        self.worker.control_job(self.jid, "restart")
        self.finish()
        self.assertFalse((self.src / "a.txt").exists())
        self.assertEqual((self.base / "attempts").read_text().splitlines().count("a.txt"), 2)


    def test_restart_paused_job_rebuilds(self):
        self.start()
        self.worker.control_job(self.jid, "pause")
        self.worker.control_job(self.jid, "restart")
        self.finish()
        self.assertEqual((self.base / "attempts").read_text().splitlines().count("a.txt"), 2)

    def test_restart_rebuilds_changed_or_damaged_file(self):
        self.start()
        self.stop()
        stage = next(self.dst.parent.glob(".bag.bagit-work-*"))
        (stage / "data/a.txt").write_bytes(b"damaged")
        with self.assertRaisesRegex(ValueError, "Somente jobs pausados"):
            self.worker.control_job(self.jid, "resume")
        self.worker.control_job(self.jid, "restart")
        self.finish()
        self.assertEqual((self.base / "attempts").read_text().splitlines().count("a.txt"), 2)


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


    def test_duplicate_destination_rejected_by_ui_and_script(self):
        self.start()
        with self.assertRaisesRegex(ValueError, "ativo"):
            panel._enqueue_bag(self.app, self.store.add_job, self.store.list_jobs()[0]["params"])
        self.cli("--restart", rc=2)
        self.finish()

    def test_global_restart_rebuilds_restarted_bag(self):
        self.start()
        self.stop()
        with self.assertRaisesRegex(ValueError, "Somente jobs pausados"):
            self.worker.control_job(self.jid, "resume")
        self.worker.control_job(self.jid, "restart")
        self.wait_for(lambda: (self.base / "attempts").read_text().splitlines().count("b.txt") == 2)
        self.worker.restart()
        self.finish()
        self.assertEqual((self.base / "attempts").read_text().splitlines().count("a.txt"), 3)


    def test_actual_bag_screen_only_enqueues_and_worker_controls_job(self):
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
            with patch.object(panel, "_find_profiles", return_value=[]):
                page = panel.create_panel(window, self.store.add_job)
            widgets = list(descendants(page))
            entries = [w for w in widgets if w.winfo_class() == "TEntry"]
            for entry, value in zip(entries, (self.src, self.dst.name, self.dst.parent)):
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
