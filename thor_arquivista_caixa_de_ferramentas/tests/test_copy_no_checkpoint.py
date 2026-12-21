"""Copiar sem checkpoint: arquivos, falhas, processos e interface reais."""
from contextlib import redirect_stdout, redirect_stderr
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
from scripts import replicate_storage as copier
from scripts.copy_checkpoint import CopyCheckpoint, control_directory
from scripts.manifest_checkpoint import signature
from ui.panels import replicate as panel
ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/replicate_storage.py"

class CopyWithoutCheckpointTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.source = self.base / "source"
        self.source.mkdir()
        (self.source / "a.txt").write_bytes(b"a")
        (self.source / "b.txt").write_bytes(b"b")
        self.destinations = [self.base / "one", self.base / "two"]

    def cli(self, *flags, rc=0):
        command = [sys.executable, "-B", str(SCRIPT), "--fonte", str(self.source)]
        for destination in self.destinations:
            command += ["--destino", str(destination)]
        result = subprocess.run(command + list(flags), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20, env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        self.assertEqual(result.returncode, rc, result.stdout + result.stderr)
        return result

    def assert_no_checkpoint(self):
        self.assertFalse(list(self.base.rglob("*.checkpoint.sqlite3*")))

    def test_multiple_destinations_without_sqlite_keep_manifest_and_extras(self):
        self.destinations[0].mkdir()
        (self.destinations[0] / "extra").write_bytes(b"extra")
        result = self.cli("--disable-abrupt-recovery")
        self.assertEqual(result.stdout.count("cópias reutilizadas: 0"), 2)
        for destination in self.destinations:
            for name in ("a.txt", "b.txt"):
                self.assertEqual((destination / name).read_bytes(), (self.source / name).read_bytes())
            self.assertIn("a.txt", (control_directory(destination) / "manifest-sha256.txt").read_text())
            self.assertIn("CONCLUÍDO", (control_directory(destination) / "copy-report.txt").read_text(encoding="utf-8"))
        self.assertEqual((self.destinations[0] / "extra").read_bytes(), b"extra")
        self.assert_no_checkpoint()

    def test_previous_checkpoint_is_ignored_and_preserved(self):
        self.cli()
        paths = list(self.base.rglob("*.checkpoint.sqlite3"))
        before = [(p.read_bytes(), p.stat().st_mtime_ns) for p in paths]
        self.cli("--disable-abrupt-recovery")
        self.assertEqual(before, [(p.read_bytes(), p.stat().st_mtime_ns) for p in paths])
        self.assertEqual(self.cli("--resume").stdout.count("cópias reutilizadas: 0"), 2)

    def test_resume_disabled_is_rejected_without_creating_files(self):
        self.assertIn("--restart", self.cli("--resume", "--disable-abrupt-recovery", rc=2).stderr)
        self.assertFalse(self.destinations[0].exists())
        self.assert_no_checkpoint()

    def test_lock_is_enforced_in_both_modes(self):
        with CopyCheckpoint(self.source, self.destinations[0], resume=False, checkpoint_enabled=False):
            for flags in ([], ["--disable-abrupt-recovery"]):
                self.assertIn("ativa", self.cli(*flags, rc=2).stderr)
        self.assert_no_checkpoint()

    def test_corrupt_transfer_preserves_old_file_and_cleans_own_temporary(self):
        destination = self.destinations[0]
        destination.mkdir()
        (destination / "a.txt").write_bytes(b"previous")
        with CopyCheckpoint(self.source, destination, resume=False, checkpoint_enabled=False) as session:
            with patch("scripts.copy_checkpoint.shutil.copyfileobj", side_effect=lambda src, dst, **kw: dst.write(b"bad")):
                with self.assertRaisesRegex(RuntimeError, "integridade"):
                    session.copy(self.source / "a.txt", "a.txt", copier.hash_file(self.source / "a.txt"), signature(self.source / "a.txt"), digest=copier.hash_file, signature=signature)
        self.assertEqual((destination / "a.txt").read_bytes(), b"previous")
        self.assertFalse(list(destination.glob(".thor-copy-*.partial")))
        self.assert_no_checkpoint()

    def test_abrupt_exit_leaves_untracked_temporary_and_restart_copies_all(self):
        destination = self.destinations[0]
        destination.mkdir()
        (destination / "b.txt").write_bytes(b"previous")
        code = f"""
import sys,os
sys.path.insert(0,{str(ROOT)!r})
from scripts import replicate_storage as module
import scripts.copy_checkpoint as cp
original=cp.shutil.copyfileobj
def transfer(source,output,**kwargs):
    if source.name.endswith('b.txt'):
        output.write(b'partial');output.flush();os._exit(89)
    return original(source,output,**kwargs)
cp.shutil.copyfileobj=transfer
module.main(['--fonte',{str(self.source)!r},'--destino',{str(destination)!r},'--disable-abrupt-recovery'])
"""
        child = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, timeout=20)
        self.assertEqual(child.returncode, 89, child.stderr)
        self.assertEqual((destination / "b.txt").read_bytes(), b"previous")
        partials = list(destination.glob(".thor-copy-*.partial"))
        self.assertEqual(len(partials), 1)
        self.assert_no_checkpoint()
        self.cli("--disable-abrupt-recovery", "--restart")
        self.assertEqual((destination / "b.txt").read_bytes(), b"b")
        self.assertTrue(partials[0].exists())
        self.assert_no_checkpoint()

    def test_worker_pause_same_process_and_restart_after_stop(self):
        scripts = self.base / "scripts"
        scripts.mkdir()
        code = f"""
import sys,time
from pathlib import Path
sys.path.insert(0,{str(ROOT)!r})
from scripts import replicate_storage as module
base=Path({str(self.base)!r})
payload=Path({str(self.source)!r})
original=module.hash_file
def read(path):
    if path.parent==payload:
        with (base/'attempts').open('a') as stream: stream.write(path.name+'\\n')
        if path.name=='b.txt':
            (base/'waiting').touch()
            while not (base/'release').exists(): time.sleep(.02)
    return original(path)
module.hash_file=read
raise SystemExit(module.main())
"""
        (scripts / "replicate_storage.py").write_text(code, encoding="utf-8")
        store = JobStore(self.base / "jobs.json")
        worker = Worker(AppConfig(scripts_dir=str(scripts), premis_log=str(self.base / "premis.jsonl")), store)
        def wait_for(predicate):
            deadline = time.monotonic() + 8
            while time.monotonic() < deadline:
                if predicate(): return
                time.sleep(.02)
            self.fail("Timeout aguardando copia")
        try:
            jid = panel._enqueue_copy(SimpleNamespace(worker=worker), store.add_job,
                {"fonte": str(self.source), "destinos": [str(self.destinations[0])], "disable_abrupt_recovery": True})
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
            self.assertEqual((self.destinations[0] / "b.txt").read_bytes(), b"b")
            self.assert_no_checkpoint()
        finally:
            (self.base / "release").touch()
            worker.stop()
            worker.join(timeout=8)
            self.assertFalse(worker.is_alive())

    def test_real_screen_option_reaches_cli_and_defaults_to_protected(self):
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
            page = panel.create_panel(window, enqueue)
            widgets = list(descendants(page))
            entry = next(widget for widget in widgets if isinstance(widget, ttk.Entry))
            entry.insert(0, str(self.source))
            next(widget for widget in widgets if isinstance(widget, tkinter.Text)).insert("1.0", str(self.destinations[0]))
            option = next(widget for widget in widgets if isinstance(widget, ttk.Checkbutton) and str(widget.cget("text")).startswith("Desabilitar"))
            self.assertFalse(window.getvar(option.cget("variable")))
            option.invoke()
            button = next(widget for widget in widgets if isinstance(widget, ttk.Button) and str(widget.cget("text")) == "Executar")
            button.invoke()
            params = enqueue.call_args.args[1]
            self.assertTrue(params["disable_abrupt_recovery"])
            self.assertFalse(params["resume"])
            _, builder = get_scripts_map()["REPLICATE"]
            self.assertIn("--disable-abrupt-recovery", builder(params, AppConfig()))
        finally:
            window.destroy()
            ttk.Style.instance = None
            Publisher.clear_subscribers()
