"""Geracao opcional sem checkpoint, mantendo integridade e trava de saida."""
import gc
import hashlib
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
from scripts import hash_files
from scripts.manifest_checkpoint import ManifestCheckpoint
from ui.panels import hash_manifest as panel

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/hash_files.py"


class ManifestWithoutCheckpointTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.source = self.base / "source"
        self.source.mkdir()
        for name in ("a.txt", "b.txt"):
            (self.source / name).write_bytes(name.encode())
        self.output = self.source / "manifest-sha256.txt"

    def cli(self, *options, rc=0):
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), "--raiz", str(self.source),
            "--saida", str(self.output), "--workers", "1", *options], capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, rc, result.stdout + result.stderr)
        return result

    def assert_no_checkpoint(self):
        self.assertFalse(list(self.source.glob("*.checkpoint.sqlite3*")))

    def test_cli_without_protection_creates_correct_manifest_without_sqlite(self):
        self.cli("--disable-abrupt-recovery")
        rows = dict(line.split("  ", 1)[::-1] for line in self.output.read_text().splitlines())
        self.assertEqual(list(rows), ["a.txt", "b.txt"])
        for name, digest in rows.items():
            self.assertEqual(digest, hashlib.sha256((self.source / name).read_bytes()).hexdigest())
        self.assert_no_checkpoint()

    def test_disabled_mode_ignores_and_preserves_existing_checkpoint(self):
        self.cli()
        checkpoint = Path(str(self.output) + ".checkpoint.sqlite3")
        original = checkpoint.read_bytes()
        modified = checkpoint.stat().st_mtime_ns
        argv = [str(SCRIPT), "--raiz", str(self.source), "--saida", str(self.output),
                "--workers", "1", "--disable-abrupt-recovery"]
        with patch("sys.argv", argv), patch.object(hash_files, "hash_file", wraps=hash_files.hash_file) as calculate:
            self.assertEqual(hash_files.main(), 0)
            self.assertEqual(calculate.call_count, 2)
        self.assertEqual(checkpoint.read_bytes(), original)
        self.assertEqual(checkpoint.stat().st_mtime_ns, modified)
        self.assertIn("hashes reutilizados: 2", self.cli("--resume").stdout)

    def test_resume_without_protection_is_rejected_and_preserves_previous_output(self):
        self.output.write_text("anterior")
        result = self.cli("--disable-abrupt-recovery", "--resume", rc=1)
        self.assertIn("--restart", result.stderr)
        self.assertEqual(self.output.read_text(), "anterior")
        self.assert_no_checkpoint()

    def test_failures_preserve_previous_output_without_creating_checkpoint(self):
        for component in ("hash", "publication"):
            with self.subTest(component=component):
                self.output.write_text("anterior")
                target, attribute = (hash_files, "hash_file") if component == "hash" else (hash_files.os, "fsync")
                argv = [str(SCRIPT), "--raiz", str(self.source), "--saida", str(self.output),
                        "--workers", "1", "--disable-abrupt-recovery"]
                with patch("sys.argv", argv), patch.object(target, attribute, side_effect=OSError("Falha simulada")):
                    self.assertEqual(hash_files.main(), 1)
                self.assertEqual(self.output.read_text(), "anterior")
                self.assert_no_checkpoint()

    def test_output_lock_remains_effective_between_protected_and_unprotected_modes(self):
        with ManifestCheckpoint(self.output, {}, resume=False, enabled=False):
            for flags in ([], ["--disable-abrupt-recovery"]):
                with self.subTest(flags=flags):
                    result = self.cli(*flags, rc=1)
                    self.assertIn("ativa", result.stderr)
        self.assert_no_checkpoint()

    def test_abrupt_exit_requires_full_restart_and_preserves_previous_manifest(self):
        self.output.write_text("anterior")
        code = f"""
import os,sys
sys.path.insert(0,{str(ROOT)!r})
from scripts import hash_files
original=hash_files.hash_file
def hash_file(path,algo):
    digest=original(path,algo)
    if path.name=='b.txt': os._exit(89)
    return digest
hash_files.hash_file=hash_file
sys.argv=['hash_files.py','--raiz',{str(self.source)!r},'--saida',{str(self.output)!r},'--workers','1','--disable-abrupt-recovery']
raise SystemExit(hash_files.main())
"""
        child = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, timeout=20)
        self.assertEqual(child.returncode, 89, child.stderr)
        self.assertEqual(self.output.read_text(), "anterior")
        self.assert_no_checkpoint()
        self.assertIn("hashes reutilizados: 0", self.cli("--restart", "--disable-abrupt-recovery").stdout)
        self.assertEqual(len(self.output.read_text().splitlines()), 2)

    def test_worker_pauses_same_process_but_stopped_job_requires_restart(self):
        scripts = self.base / "scripts"
        scripts.mkdir()
        code = f"""
import sys,time
from pathlib import Path
sys.path.insert(0,{str(ROOT)!r})
from scripts import hash_files
base=Path({str(self.base)!r})
original=hash_files.hash_file
def hash_file(path,algo):
    with (base/'attempts').open('a') as stream: stream.write(path.name+'\\n')
    if path.name=='b.txt':
        (base/'waiting').touch()
        while not (base/'release').exists(): time.sleep(.02)
    return original(path,algo)
hash_files.hash_file=hash_file
raise SystemExit(hash_files.main())
"""
        (scripts / "hash_files.py").write_text(code, encoding="utf-8")
        store = JobStore(self.base / "jobs.json")
        worker = Worker(AppConfig(scripts_dir=str(scripts), premis_log=str(self.base / "premis.jsonl")), store)
        def wait_for(predicate):
            deadline = time.monotonic() + 8
            while time.monotonic() < deadline:
                if predicate(): return
                time.sleep(.02)
            self.fail("Timeout aguardando Worker")
        try:
            jid = panel._enqueue_manifest(SimpleNamespace(worker=worker), store.add_job,
                {"raiz": str(self.source), "saida": str(self.output), "algo": "sha256", "workers": 1,
                 "disable_abrupt_recovery": True})
            worker.start()
            wait_for(lambda: (self.base / "waiting").exists())
            process = worker._process.process
            worker.control_job(jid, "pause")
            self.assertEqual(store.get_job_status(jid), "paused")
            worker.control_job(jid, "resume")
            self.assertIs(worker._process.process, process)
            worker.control_job(jid, "stop")
            wait_for(lambda: worker._active_job_id is None)
            self.assertTrue(any("sem checkpoint" in row["msg"] for row in store.get_logs(jid)))
            with self.assertRaisesRegex(ValueError, "Reiniciar"):
                worker.control_job(jid, "resume")
            (self.base / "release").touch()
            worker.control_job(jid, "restart")
            wait_for(lambda: store.get_job_status(jid) == "done")
            self.assertEqual((self.base / "attempts").read_text().splitlines().count("a.txt"), 2)
            self.assert_no_checkpoint()
        finally:
            (self.base / "release").touch()
            worker.stop()
            worker.join(timeout=8)
            self.assertFalse(worker.is_alive())

    def test_real_screen_exposes_option_and_passes_flag_to_script(self):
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
            entries = [widget for widget in widgets if isinstance(widget, ttk.Entry)]
            entries[0].insert(0, str(self.source))
            entries[1].insert(0, str(self.output))
            option = next(widget for widget in widgets if isinstance(widget, ttk.Checkbutton) and str(widget.cget("text")).startswith("Desabilitar"))
            self.assertFalse(window.getvar(option.cget("variable")))
            option.invoke()
            execute = next(widget for widget in widgets if isinstance(widget, ttk.Button) and str(widget.cget("text")) == "Executar")
            execute.invoke()
            params = enqueue.call_args.args[1]
            self.assertTrue(params["disable_abrupt_recovery"])
            self.assertFalse(params["resume"])
            _, builder = get_scripts_map()["HASH_MANIFEST"]
            self.assertIn("--disable-abrupt-recovery", builder(params, AppConfig()))
        finally:
            window.destroy()
            ttk.Style.instance = None
            Publisher.clear_subscribers()


if __name__ == "__main__":
    unittest.main()
