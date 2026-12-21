"""BagIt sem persistencia de checkpoint, preservando validacao e originais."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import gc
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from core.config import AppConfig
from core.jobstore import JobStore
from core.scripts_map import get_scripts_map
from core.worker import Worker
from scripts import build_bag as builder
from scripts import bagit_checkpoint as runtime
from scripts.manifest_checkpoint import ManifestCheckpoint
from scripts.validate_bag import validate_bag
from ui.panels import build_bag as panel

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/build_bag.py"


class BagWithoutCheckpointTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.src = self.base / "source"
        self.src.mkdir()
        self.dst = self.base / "packages/bag"
        self.files()

    def files(self):
        for name in ("a.txt", "b.txt"):
            (self.src / name).write_bytes(name.encode())

    def cli(self, *flags, rc=0):
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), str(self.src), str(self.dst), *flags],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20,
            env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        self.assertEqual(result.returncode, rc, result.stdout + result.stderr)
        return result

    def build(self, **options):
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            return builder.build_bag(self.src, self.dst, disable_abrupt_recovery=True, **options)

    def assert_no_checkpoint(self):
        self.assertFalse(list(self.dst.parent.glob("*.checkpoint.sqlite3*")))

    def test_copy_link_and_move_create_valid_bags_without_sqlite(self):
        for mode in ("copy", "link", "move"):
            with self.subTest(mode=mode):
                self.files()
                self.dst = self.base / "packages" / mode
                self.cli("--mode", mode, "--tagmanifest", "--disable-abrupt-recovery")
                self.assertTrue(validate_bag(self.dst).is_valid)
                self.assertTrue((self.dst / "tagmanifest-sha256.txt").is_file())
                for name in ("a.txt", "b.txt"):
                    self.assertEqual((self.dst / "data" / name).read_bytes(), name.encode())
                    self.assertEqual((self.src / name).exists(), mode != "move")
                self.assert_no_checkpoint()

    def test_failed_transfer_never_publishes_bag_or_removes_originals(self):
        def bad_copy(source, target):
            target.write_bytes(b"incomplete")
        with patch.object(runtime.shutil, "copyfile", bad_copy), self.assertRaisesRegex(RuntimeError, "integridade"):
            self.build(mode="move")
        self.assertFalse(self.dst.exists())
        for name in ("a.txt", "b.txt"):
            self.assertEqual((self.src / name).read_bytes(), name.encode())
        self.assert_no_checkpoint()

    def test_resume_and_occupied_destination_are_rejected_preserving_old_checkpoint(self):
        self.cli()
        checkpoint = Path(str(self.dst) + ".bagit.checkpoint.sqlite3")
        original, modified = checkpoint.read_bytes(), checkpoint.stat().st_mtime_ns
        package = {str(path.relative_to(self.dst)): path.read_bytes() for path in self.dst.rglob("*") if path.is_file()}
        self.assertIn("--restart", self.cli("--resume", "--disable-abrupt-recovery", rc=2).stderr)
        self.assertIn("vazio", self.cli("--restart", "--disable-abrupt-recovery", rc=2).stderr)
        self.assertEqual(checkpoint.read_bytes(), original)
        self.assertEqual(checkpoint.stat().st_mtime_ns, modified)
        self.assertEqual({str(path.relative_to(self.dst)): path.read_bytes() for path in self.dst.rglob("*") if path.is_file()}, package)

    def test_disabled_rebuild_ignores_existing_partial_checkpoint_without_updating_it(self):
        original = runtime.BagSession.transfer
        def interrupted(*args, **kwargs):
            original(*args, **kwargs)
            raise OSError("Interrupcao protegida simulada")
        with patch.object(runtime.BagSession, "transfer", interrupted), redirect_stdout(StringIO()), redirect_stderr(StringIO()), self.assertRaises(OSError):
            builder.build_bag(self.src, self.dst)
        checkpoint = Path(str(self.dst) + ".bagit.checkpoint.sqlite3")
        data, modified = checkpoint.read_bytes(), checkpoint.stat().st_mtime_ns
        result = self.cli("--restart", "--disable-abrupt-recovery")
        self.assertTrue(validate_bag(self.dst).is_valid)
        self.assertIn("Transferências reutilizadas: 0", result.stdout)
        self.assertEqual(checkpoint.read_bytes(), data)
        self.assertEqual(checkpoint.stat().st_mtime_ns, modified)

    def test_lock_blocks_concurrent_builds_in_both_modes(self):
        with ManifestCheckpoint(Path(str(self.dst) + ".bagit"), {}, resume=False, enabled=False):
            for flags in ([], ["--disable-abrupt-recovery"]):
                with self.subTest(flags=flags):
                    self.assertIn("ativa", self.cli(*flags, rc=2).stderr)
        self.assert_no_checkpoint()

    def test_abrupt_transfer_restart_uses_fresh_work_area_and_preserves_partial(self):
        code = f"""
import os,sys
from pathlib import Path
sys.path.insert(0,{str(ROOT)!r})
from scripts.build_bag import build_bag
from scripts.bagit_checkpoint import BagSession
original=BagSession.transfer
def interrupted(*args,**kwargs):
    original(*args,**kwargs)
    os._exit(89)
BagSession.transfer=interrupted
build_bag(Path({str(self.src)!r}),Path({str(self.dst)!r}),disable_abrupt_recovery=True)
"""
        process = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, timeout=20)
        self.assertEqual(process.returncode, 89, process.stderr)
        self.assertFalse(self.dst.exists())
        partials = [path for path in self.dst.parent.glob(".bag.bagit-work-*") if not path.name.endswith(".transfers")]
        self.assertEqual(len(partials), 1)
        self.assert_no_checkpoint()
        result = self.cli("--restart", "--disable-abrupt-recovery")
        self.assertIn("Transferências reutilizadas: 0", result.stdout)
        self.assertTrue(validate_bag(self.dst).is_valid)
        self.assertTrue(partials[0].is_dir())
        self.assert_no_checkpoint()

    def test_crash_after_publication_preserves_valid_bag_and_move_originals(self):
        code = f"""
import os,sys
from pathlib import Path
sys.path.insert(0,{str(ROOT)!r})
from scripts.build_bag import build_bag
from scripts.bagit_checkpoint import BagSession
BagSession.finish=lambda *args,**kwargs: os._exit(89)
build_bag(Path({str(self.src)!r}),Path({str(self.dst)!r}),mode='move',disable_abrupt_recovery=True)
"""
        process = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, timeout=20)
        self.assertEqual(process.returncode, 89, process.stderr)
        self.assertTrue(validate_bag(self.dst).is_valid)
        self.assertTrue((self.src / "a.txt").is_file())
        self.assertTrue((self.src / "b.txt").is_file())
        self.cli("--mode", "move", "--restart", "--disable-abrupt-recovery", rc=2)
        self.assertTrue(validate_bag(self.dst).is_valid)
        self.assert_no_checkpoint()

    def test_move_cleanup_failure_keeps_complete_valid_published_bag(self):
        original = Path.unlink
        def interrupted(path, *args, **kwargs):
            if path == self.src / "b.txt":
                raise OSError("Falha na remocao do segundo original")
            return original(path, *args, **kwargs)
        with patch.object(Path, "unlink", interrupted), self.assertRaises(OSError):
            self.build(mode="move")
        self.assertTrue(validate_bag(self.dst).is_valid)
        self.assertFalse((self.src / "a.txt").exists())
        self.assertEqual((self.src / "b.txt").read_bytes(), b"b.txt")
        self.assertEqual((self.dst / "data/a.txt").read_bytes(), b"a.txt")
        self.assert_no_checkpoint()

    def test_worker_pause_same_process_and_restart_after_stop_without_checkpoint(self):
        scripts = self.base / "scripts"
        scripts.mkdir()
        code = f"""
import sys,time
from pathlib import Path
sys.path.insert(0,{str(ROOT)!r})
from scripts import build_bag as module
base=Path({str(self.base)!r})
source=Path({str(self.src)!r})
original=module.digest_file
def digest(path,*args,**kwargs):
    if path.parent==source:
        with (base/'attempts').open('a') as stream: stream.write(path.name+'\\n')
        if path.name=='b.txt':
            (base/'waiting').touch()
            while not (base/'release').exists(): time.sleep(.02)
    return original(path,*args,**kwargs)
module.digest_file=digest
raise SystemExit(module.main())
"""
        (scripts / "build_bag.py").write_text(code, encoding="utf-8")
        store = JobStore(self.base / "jobs.json")
        worker = Worker(AppConfig(scripts_dir=str(scripts), premis_log=str(self.base / "premis.jsonl")), store)
        def wait_for(predicate):
            deadline = time.monotonic() + 8
            while time.monotonic() < deadline:
                if predicate(): return
                time.sleep(.02)
            self.fail("Timeout aguardando BagIt")
        try:
            jid = panel._enqueue_bag(SimpleNamespace(worker=worker), store.add_job,
                {"src": str(self.src), "dst": str(self.dst.parent), "bag_name": self.dst.name,
                 "mode": "copy", "disable_abrupt_recovery": True})
            worker.start()
            wait_for(lambda: (self.base / "waiting").exists())
            process = worker._process.process
            worker.control_job(jid, "pause")
            worker.control_job(jid, "resume")
            self.assertIs(worker._process.process, process)
            worker.control_job(jid, "stop")
            wait_for(lambda: worker._active_job_id is None)
            with self.assertRaisesRegex(ValueError, "Reiniciar"):
                worker.control_job(jid, "resume")
            (self.base / "release").touch()
            worker.control_job(jid, "restart")
            wait_for(lambda: store.get_job_status(jid) == "done")
            self.assertEqual((self.base / "attempts").read_text().splitlines().count("a.txt"), 2)
            self.assertTrue(validate_bag(self.dst).is_valid)
            self.assert_no_checkpoint()
        finally:
            (self.base / "release").touch()
            worker.stop()
            worker.join(timeout=8)
            self.assertFalse(worker.is_alive())

    def test_real_screen_option_is_off_by_default_and_reaches_cli(self):
        import tkinter
        import ttkbootstrap as ttk
        from ttkbootstrap.publisher import Publisher
        self.addCleanup(gc.collect)
        try:
            window = ttk.Window()
        except tkinter.TclError as exc:
            self.skipTest(str(exc))
        window.withdraw()
        window._main_nb = ttk.Notebook(window)
        window.worker = Mock(list_jobs=lambda: [])
        enqueue = Mock(return_value="job")
        def descendants(widget):
            for child in widget.winfo_children():
                yield child
                yield from descendants(child)
        try:
            with patch.object(panel, "_find_profiles", return_value=[]):
                page = panel.create_panel(window, enqueue)
            widgets = list(descendants(page))
            entries = [widget for widget in widgets if widget.winfo_class() == "TEntry"]
            for entry, value in zip(entries, (self.src, self.dst.name, self.dst.parent)):
                entry.insert(0, str(value))
            option = next(widget for widget in widgets if isinstance(widget, ttk.Checkbutton) and str(widget.cget("text")).startswith("Desabilitar"))
            self.assertFalse(window.getvar(option.cget("variable")))
            option.invoke()
            button = next(widget for widget in widgets if isinstance(widget, ttk.Button) and str(widget.cget("text")) == "Executar")
            with patch.object(panel.messagebox, "showerror") as error:
                button.invoke()
                error.assert_not_called()
            params = enqueue.call_args.args[1]
            self.assertTrue(params["disable_abrupt_recovery"])
            _, build = get_scripts_map()["BUILD_BAG"]
            self.assertIn("--disable-abrupt-recovery", build(params, AppConfig()))
        finally:
            window.destroy()
            ttk.Style.instance = None
            Publisher.clear_subscribers()


if __name__ == "__main__":
    unittest.main()
