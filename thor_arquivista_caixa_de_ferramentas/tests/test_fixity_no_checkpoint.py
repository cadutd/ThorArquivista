"""Fixidez opcional sem checkpoint, mantendo verificacao completa e relatorio."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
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
from scripts import verify_fixity as vf
from scripts.manifest_checkpoint import ManifestCheckpoint
from ui.panels import verify_fixity as panel

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/verify_fixity.py"


class FixityWithoutCheckpointTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.source = self.base / "source"
        self.source.mkdir()
        self.manifest = self.base / "manifest-sha256.txt"
        self.report = self.source / "report.txt"
        lines = []
        for name in ("a.txt", "b.txt"):
            content = name.encode()
            (self.source / name).write_bytes(content)
            lines.append(f"{hashlib.sha256(content).hexdigest()}  {name}\n")
        self.manifest.write_text("".join(lines), encoding="utf-8")

    def cli(self, *flags, rc=0):
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), "--raiz", str(self.source),
            "--manifesto", str(self.manifest), "--report-file", str(self.report), "--workers", "1", *flags],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
        self.assertEqual(result.returncode, rc, result.stdout + result.stderr)
        return result

    def assert_no_checkpoint(self):
        self.assertFalse(list(self.source.glob("*.checkpoint.sqlite3*")))

    def test_complete_verification_and_divergence_report_without_sqlite(self):
        original = self.manifest.read_bytes()
        self.cli("--disable-abrupt-recovery")
        self.assertIn("Arquivos verificados íntegros: 2", self.report.read_text(encoding="utf-8"))
        (self.source / "a.txt").unlink()
        (self.source / "b.txt").write_bytes(b"wrong")
        (self.source / "extra.txt").write_bytes(b"extra")
        self.cli("--disable-abrupt-recovery", rc=1)
        report = self.report.read_text(encoding="utf-8")
        for item in ("MISSING\ta.txt\t", "CORRUPT\tb.txt\t", "EXTRA\textra.txt\t"):
            self.assertIn(item, report)
        self.assertNotIn("EXTRA\treport.txt", report)
        self.assertNotIn("EXTRA\treport.txt.lock", report)
        self.assertEqual(self.manifest.read_bytes(), original)
        self.assert_no_checkpoint()

    def test_disabled_mode_ignores_and_preserves_existing_checkpoint(self):
        self.cli()
        checkpoint = Path(str(self.report) + ".checkpoint.sqlite3")
        original, modified = checkpoint.read_bytes(), checkpoint.stat().st_mtime_ns
        argv = [str(SCRIPT), "--raiz", str(self.source), "--manifesto", str(self.manifest),
                "--report-file", str(self.report), "--workers", "1", "--disable-abrupt-recovery"]
        with patch("sys.argv", argv), patch.object(vf, "hash_file", wraps=vf.hash_file) as calculate, redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            self.assertEqual(vf.main(), 0)
            self.assertEqual(calculate.call_count, 2)
        self.assertEqual(checkpoint.read_bytes(), original)
        self.assertEqual(checkpoint.stat().st_mtime_ns, modified)
        self.assertIn("Resultados reutilizados: 2", self.cli("--resume").stdout)

    def test_resume_without_protection_is_operational_error(self):
        self.report.write_text("anterior")
        result = self.cli("--resume", "--disable-abrupt-recovery", rc=2)
        self.assertIn("--restart", result.stderr)
        self.assertEqual(self.report.read_text(), "anterior")
        self.assert_no_checkpoint()

    def test_publication_failure_preserves_previous_report_and_input_files(self):
        self.report.write_text("anterior")
        original = {path: path.read_bytes() for path in (self.manifest, self.source / "a.txt", self.source / "b.txt")}
        argv = [str(SCRIPT), "--raiz", str(self.source), "--manifesto", str(self.manifest),
                "--report-file", str(self.report), "--workers", "1", "--disable-abrupt-recovery"]
        with patch("sys.argv", argv), patch.object(vf.os, "fsync", side_effect=OSError("Disco indisponivel")), redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            self.assertEqual(vf.main(), 2)
        self.assertEqual(self.report.read_text(), "anterior")
        for path, data in original.items():
            self.assertEqual(path.read_bytes(), data)
        self.assert_no_checkpoint()

    def test_output_lock_remains_active_for_both_modes(self):
        with ManifestCheckpoint(self.report, {}, resume=False, enabled=False):
            for flags in ([], ["--disable-abrupt-recovery"]):
                with self.subTest(flags=flags):
                    self.assertIn("ativa", self.cli(*flags, rc=2).stderr)
        self.assert_no_checkpoint()

    def test_abrupt_exit_preserves_report_and_requires_full_restart(self):
        self.report.write_text("anterior")
        code = f"""
import os,sys
sys.path.insert(0,{str(ROOT)!r})
from scripts import verify_fixity as module
original=module.hash_file
def read(path,algo):
    digest=original(path,algo)
    if path.name=='b.txt': os._exit(89)
    return digest
module.hash_file=read
sys.argv=['verify_fixity.py','--raiz',{str(self.source)!r},'--manifesto',{str(self.manifest)!r},'--report-file',{str(self.report)!r},'--workers','1','--disable-abrupt-recovery']
raise SystemExit(module.main())
"""
        process = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, timeout=20)
        self.assertEqual(process.returncode, 89, process.stderr)
        self.assertEqual(self.report.read_text(), "anterior")
        self.assert_no_checkpoint()
        self.assertIn("Resultados reutilizados: 0", self.cli("--restart", "--disable-abrupt-recovery").stdout)
        self.assertIn("Arquivos verificados íntegros: 2", self.report.read_text(encoding="utf-8"))

    def test_worker_pause_keeps_process_and_stop_requires_restart(self):
        scripts = self.base / "scripts"
        scripts.mkdir()
        code = f"""
import sys,time
from pathlib import Path
sys.path.insert(0,{str(ROOT)!r})
from scripts import verify_fixity as module
base=Path({str(self.base)!r})
original=module.hash_file
def read(path,algo):
    with (base/'attempts').open('a') as stream: stream.write(path.name+'\\n')
    if path.name=='b.txt':
        (base/'waiting').touch()
        while not (base/'release').exists(): time.sleep(.02)
    return original(path,algo)
module.hash_file=read
raise SystemExit(module.main())
"""
        (scripts / "verify_fixity.py").write_text(code, encoding="utf-8")
        store = JobStore(self.base / "jobs.json")
        worker = Worker(AppConfig(scripts_dir=str(scripts), premis_log=str(self.base / "premis.jsonl")), store)
        def wait_for(predicate):
            deadline = time.monotonic() + 8
            while time.monotonic() < deadline:
                if predicate(): return
                time.sleep(.02)
            self.fail("Timeout aguardando verificacao")
        try:
            jid = panel._enqueue_verification(SimpleNamespace(worker=worker), store.add_job,
                {"raiz": str(self.source), "manifesto": str(self.manifest), "report_file": str(self.report),
                 "workers": 1, "disable_abrupt_recovery": True})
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

    def test_real_screen_sends_disabled_option_to_worker_and_cli(self):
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
            entries[1].insert(0, str(self.manifest))
            option = next(widget for widget in widgets if isinstance(widget, ttk.Checkbutton) and str(widget.cget("text")).startswith("Desabilitar"))
            self.assertFalse(window.getvar(option.cget("variable")))
            option.invoke()
            execute = next(widget for widget in widgets if isinstance(widget, ttk.Button) and str(widget.cget("text")) == "Executar")
            execute.invoke()
            params = enqueue.call_args.args[1]
            self.assertTrue(params["disable_abrupt_recovery"])
            self.assertFalse(params["resume"])
            _, builder = get_scripts_map()["VERIFY_FIXITY"]
            self.assertIn("--disable-abrupt-recovery", builder(params, AppConfig()))
        finally:
            window.destroy()
            ttk.Style.instance = None
            Publisher.clear_subscribers()


if __name__ == "__main__":
    unittest.main()
