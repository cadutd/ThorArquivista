"""Regressao de logs de backup com U+0303 sob console Windows cp1252."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from core.config import AppConfig
from core.jobstore import JobStore
from core.worker import Worker

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"


class BackupUnicodeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.source = self.base / "origem_日本語"
        self.source.mkdir()
        self.relative = "z_a\u0303udio_日本語.txt"
        (self.source / "a.txt").write_bytes(b"first")
        (self.source / self.relative).write_bytes(b"unicode data")
        self.plan = self.base / "plano.json"

    def configure(self, disabled=False):
        self.dest = self.base / ("destino_a\u0303_日本語_" + str(disabled))
        self.plan.write_text(json.dumps({"name": "unicode", "destination": str(self.dest),
            "sources": [{"name": "docs", "path": str(self.source)}],
            "options": {"disable_abrupt_recovery": disabled}}, ensure_ascii=False), encoding="utf-8")

    def cli(self, script, *args, rc=0):
        result = subprocess.run([sys.executable, "-B", str(SCRIPTS / script), *map(str, args)],
            capture_output=True, timeout=25,
            env=dict(os.environ, PYTHONIOENCODING="cp1252", PYTHONUTF8="0"))
        self.assertEqual(result.returncode, rc, (result.stdout + result.stderr).decode("utf-8", errors="backslashreplace"))
        result.stdout = result.stdout.decode("utf-8", errors="strict")
        result.stderr = result.stderr.decode("utf-8", errors="strict")
        self.assertNotIn("charmap", result.stdout + result.stderr)
        return result

    def assert_payload(self):
        self.assertEqual((self.dest / "docs" / self.relative).read_bytes(), b"unicode data")
        self.assertIn(self.relative, (self.dest / "thor-backup/manifests/docs/manifest-sha256.txt").read_text(encoding="utf-8"))
        self.assertEqual((self.source / self.relative).read_bytes(), b"unicode data")

    def test_cli_backup_preserves_decomposed_unicode_under_cp1252_in_both_modes(self):
        for disabled in (False, True):
            with self.subTest(disabled=disabled):
                self.configure(disabled)
                result = self.cli("backup_plan.py", "--config", self.plan, "--progress")
                self.assertIn(self.relative, result.stdout)
                self.assertIn(str(self.dest), result.stdout)
                self.assert_payload()
                state = json.loads((self.dest / "thor-backup/checkpoints/unicode.state.json").read_text(encoding="utf-8"))
                self.assertEqual(state["status"], "COMPLETED")

    def worker_case(self, disabled=False, verify=False):
        self.configure(disabled)
        store = JobStore(self.base / ("jobs-" + str(disabled) + str(verify) + ".json"))
        worker = Worker(AppConfig(scripts_dir=str(SCRIPTS), premis_log=str(self.base / "premis.jsonl")), store)
        def wait(jid):
            deadline = time.monotonic() + 15
            while time.monotonic() < deadline:
                if store.get_job_status(jid) in ("done", "error") and worker._active_job_id is None:
                    return
                time.sleep(.025)
            self.fail(str(store.list_jobs()))
        try:
            with patch.dict(os.environ, {"PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"}):
                jid = store.add_job("BACKUP_PLAN", {"config": str(self.plan), "progress": True})
                worker.start()
                wait(jid)
                self.assertEqual(store.get_job_status(jid), "done", store.get_logs(jid))
                self.assert_payload()
                logs = "\n".join(row["msg"] for row in store.get_logs(jid))
                self.assertIn(self.relative, logs)
                self.assertNotIn("\ufffd", logs)
                if verify:
                    (self.dest / "docs" / self.relative).write_bytes(b"corrupt")
                    jid = store.add_job("BACKUP_VERIFY", {"destino": str(self.dest), "progress": True})
                    wait(jid)
                    self.assertEqual(store.get_job_status(jid), "done", store.get_logs(jid))
                    logs = "\n".join(row["msg"] for row in store.get_logs(jid))
                    self.assertIn(self.relative, logs)
                    self.assertNotIn("charmap", logs)
                    self.assertNotIn("\ufffd", logs)
                    self.assertIn("divergências", logs)
        finally:
            worker.stop()
            worker.join(timeout=8)
            self.assertFalse(worker.is_alive())

    def test_real_worker_keeps_unicode_in_logs_under_cp1252_in_both_modes(self):
        for disabled in (False, True):
            with self.subTest(disabled=disabled):
                self.worker_case(disabled)

    def test_cli_verification_child_reports_unicode_corruption_under_cp1252(self):
        self.configure()
        self.cli("backup_plan.py", "--config", self.plan, "--progress")
        (self.dest / "docs" / self.relative).write_bytes(b"corrupt")
        result = self.cli("backup_verify.py", "--destino", self.dest, "--progress", rc=1)
        self.assertIn(self.relative, result.stdout)

    def test_worker_verification_decodes_unicode_from_child(self):
        self.worker_case(verify=True)

    def test_standalone_manifest_and_report_accept_cp1252_environment(self):
        self.configure()
        output = self.base / "manifesto_a\u0303_日本語.txt"
        result = self.cli("backup_manifest_build.py", "--raiz", self.source, "--saida", output)
        self.assertIn(str(output), result.stdout)
        self.assertIn(self.relative, output.read_text(encoding="utf-8"))
        self.cli("backup_plan.py", "--config", self.plan)
        result = self.cli("backup_report.py", "--destino", self.dest)
        self.assertEqual(json.loads(result.stdout)["destino"], str(self.dest))

    def test_failure_message_preserves_unicode_and_reports_real_error(self):
        self.configure()
        self.source.rename(self.base / "moved")
        result = self.cli("backup_plan.py", "--config", self.plan, "--progress", rc=2)
        self.assertIn(str(self.source), result.stderr)
        self.assertIn("Origem inválida", result.stderr)

    def test_restart_recovers_partial_backup_after_legacy_charmap_failure(self):
        for disabled in (False, True):
            with self.subTest(disabled=disabled):
                self.configure(disabled)
                code = f"""
import sys
from pathlib import Path
sys.path[:0]=[{str(ROOT)!r},{str(SCRIPTS)!r}]
from scripts.backup_plan import BackupRunner
sys.stdout.reconfigure(encoding='cp1252',errors='strict')
sys.stderr.reconfigure(encoding='cp1252',errors='backslashreplace')
raise SystemExit(BackupRunner(Path({str(self.plan)!r}),resume=False,premis_log=None,agent='legacy',progress=True).run())
"""
                result = subprocess.run([sys.executable,"-B","-c",code],capture_output=True,timeout=25)
                self.assertEqual(result.returncode,2,result.stdout+result.stderr)
                self.assertIn(b"charmap",result.stderr)
                self.assertEqual((self.dest/"docs/a.txt").read_bytes(),b"first")
                self.cli("backup_plan.py","--config",self.plan,"--restart","--progress")
                self.assert_payload()
