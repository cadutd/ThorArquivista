"""Validacao BagIt sem checkpoint, sempre com relatorio externo ao pacote."""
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
from scripts.build_bag import build_bag
from scripts import validate_bag as validator
from scripts.manifest_checkpoint import ManifestCheckpoint
from ui.panels import validate_bag as panel

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/validate_bag.py"


class BagValidationWithoutCheckpointTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.source = self.base / "source"
        self.source.mkdir()
        (self.source / "a.txt").write_bytes(b"a")
        (self.source / "b.txt").write_bytes(b"b")
        self.bag = self.base / "bag"
        self.report = validator.default_report_path(self.bag)
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            build_bag(self.source, self.bag, tagmanifest=True, disable_abrupt_recovery=True)

    def cli(self, *flags, rc=0):
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), str(self.bag), "--report-file", str(self.report), *flags],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20,
            env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        self.assertEqual(result.returncode, rc, result.stdout + result.stderr)
        return result

    def snapshot(self):
        return {str(path.relative_to(self.bag)): path.read_bytes() for path in self.bag.rglob("*") if path.is_file()}

    def assert_no_checkpoint(self):
        self.assertFalse(list(self.base.rglob("*.checkpoint.sqlite3*")))

    def test_valid_and_invalid_bag_reports_without_sqlite_or_package_changes(self):
        before = self.snapshot()
        self.cli("--disable-abrupt-recovery")
        self.assertEqual(self.snapshot(), before)
        self.assertIn("Resultado: VÁLIDO", self.report.read_text(encoding="utf-8"))
        (self.bag / "data/a.txt").write_bytes(b"corrupt")
        (self.bag / "data/b.txt").unlink()
        (self.bag / "data/extra.txt").write_bytes(b"extra")
        (self.bag / "bag-info.txt").write_bytes(b"wrong")
        before = self.snapshot()
        self.cli("--disable-abrupt-recovery", rc=2)
        text = self.report.read_text(encoding="utf-8")
        for item in ("Resultado: INVÁLIDO", "data/a.txt :: MISMATCH", "Arquivos de payload ausentes: 1", "Arquivos extras em data/ ausentes nos manifestos: 1", "bag-info.txt :: MISMATCH"):
            self.assertIn(item, text)
        self.assertEqual(self.snapshot(), before)
        self.assert_no_checkpoint()

    def test_disabled_mode_rechecks_and_preserves_existing_checkpoint(self):
        self.cli()
        checkpoint = Path(str(self.report) + ".checkpoint.sqlite3")
        original, modified = checkpoint.read_bytes(), checkpoint.stat().st_mtime_ns
        with patch.object(validator, "digest_file", wraps=validator.digest_file) as calculate, redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            self.assertEqual(validator.main([str(self.bag), "--report-file", str(self.report), "--disable-abrupt-recovery"]), 0)
            self.assertEqual(calculate.call_count, 5)
        self.assertEqual(checkpoint.read_bytes(), original)
        self.assertEqual(checkpoint.stat().st_mtime_ns, modified)
        self.assertIn("Verificações reutilizadas: 5", self.cli("--resume").stdout)

    def test_resume_without_protection_returns_operational_error(self):
        self.report.write_text("previous")
        result = self.cli("--resume", "--disable-abrupt-recovery", rc=3)
        self.assertIn("--restart", result.stderr)
        self.assertEqual(self.report.read_text(), "previous")
        self.assert_no_checkpoint()

    def test_report_failure_preserves_previous_report_and_package(self):
        self.report.write_text("previous")
        before = self.snapshot()
        with patch.object(validator.os, "fsync", side_effect=OSError("Disco indisponivel")), redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            result = validator.main([str(self.bag), "--report-file", str(self.report), "--disable-abrupt-recovery"])
        self.assertEqual(result, 3)
        self.assertEqual(self.report.read_text(), "previous")
        self.assertEqual(self.snapshot(), before)
        self.assert_no_checkpoint()

    def test_report_lock_remains_active_in_both_modes(self):
        with ManifestCheckpoint(self.report, {}, resume=False, enabled=False):
            for flags in ([], ["--disable-abrupt-recovery"]):
                with self.subTest(flags=flags):
                    self.assertIn("ativa", self.cli(*flags, rc=3).stderr)
        self.assert_no_checkpoint()

    def test_report_inside_package_is_rejected_even_without_protection(self):
        before = self.snapshot()
        result = self.cli("--report-file", str(self.bag / "inside.txt"), "--disable-abrupt-recovery", rc=3)
        self.assertIn("fora do pacote", result.stderr)
        self.assertEqual(self.snapshot(), before)
        self.assert_no_checkpoint()

    def test_abrupt_exit_preserves_report_and_restart_revalidates_all(self):
        self.report.write_text("previous")
        before = self.snapshot()
        code = f"""
import os,sys
sys.path.insert(0,{str(ROOT)!r})
from scripts import validate_bag as module
original=module.digest_file
def read(path,algo):
    digest=original(path,algo)
    if path.name=='b.txt': os._exit(89)
    return digest
module.digest_file=read
raise SystemExit(module.main([{str(self.bag)!r},'--report-file',{str(self.report)!r},'--disable-abrupt-recovery']))
"""
        child = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, timeout=20)
        self.assertEqual(child.returncode, 89, child.stderr)
        self.assertEqual(self.report.read_text(), "previous")
        self.assert_no_checkpoint()
        result = self.cli("--restart", "--disable-abrupt-recovery")
        self.assertIn("Verificações reutilizadas: 0", result.stdout)
        self.assertIn("Resultado: VÁLIDO", result.stdout)
        self.assertEqual(self.snapshot(), before)

    def test_worker_pause_same_process_and_restart_after_stop(self):
        scripts = self.base / "scripts"
        scripts.mkdir()
        code = f"""
import sys,time
from pathlib import Path
sys.path.insert(0,{str(ROOT)!r})
from scripts import validate_bag as module
base=Path({str(self.base)!r})
payload=Path({str(self.bag / 'data')!r})
original=module.digest_file
def read(path,algo):
    if path.parent==payload:
        with (base/'attempts').open('a') as stream: stream.write(path.name+'\\n')
        if path.name=='b.txt':
            (base/'waiting').touch()
            while not (base/'release').exists(): time.sleep(.02)
    return original(path,algo)
module.digest_file=read
raise SystemExit(module.main())
"""
        (scripts / "validate_bag.py").write_text(code, encoding="utf-8")
        store = JobStore(self.base / "jobs.json")
        worker = Worker(AppConfig(scripts_dir=str(scripts), premis_log=str(self.base / "premis.jsonl")), store)
        self.report.write_text("previous")
        before = self.snapshot()
        def wait_for(predicate):
            deadline = time.monotonic() + 8
            while time.monotonic() < deadline:
                if predicate(): return
                time.sleep(.02)
            self.fail("Timeout aguardando validacao")
        try:
            jid = panel._enqueue_validation(SimpleNamespace(worker=worker), store.add_job,
                {"bag": str(self.bag), "report_file": str(self.report), "disable_abrupt_recovery": True})
            worker.start()
            wait_for(lambda: (self.base / "waiting").exists())
            process = worker._process.process
            worker.control_job(jid, "pause")
            worker.control_job(jid, "resume")
            self.assertIs(worker._process.process, process)
            worker.control_job(jid, "stop")
            wait_for(lambda: worker._active_job_id is None)
            self.assertEqual(self.report.read_text(), "previous")
            with self.assertRaisesRegex(ValueError, "Reiniciar"):
                worker.control_job(jid, "resume")
            (self.base / "release").touch()
            worker.control_job(jid, "restart")
            wait_for(lambda: store.get_job_status(jid) == "done")
            self.assertEqual((self.base / "attempts").read_text().splitlines().count("a.txt"), 2)
            self.assertEqual(self.snapshot(), before)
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
            entry.insert(0, str(self.bag))
            option = next(widget for widget in widgets if isinstance(widget, ttk.Checkbutton) and str(widget.cget("text")).startswith("Desabilitar"))
            self.assertFalse(window.getvar(option.cget("variable")))
            option.invoke()
            button = next(widget for widget in widgets if isinstance(widget, ttk.Button) and str(widget.cget("text")) == "Executar")
            button.invoke()
            params = enqueue.call_args.args[1]
            self.assertTrue(params["disable_abrupt_recovery"])
            self.assertFalse(params["resume"])
            _, builder = get_scripts_map()["VALIDATE_BAG"]
            self.assertIn("--disable-abrupt-recovery", builder(params, AppConfig()))
        finally:
            window.destroy()
            ttk.Style.instance = None
            Publisher.clear_subscribers()


if __name__ == "__main__":
    unittest.main()
