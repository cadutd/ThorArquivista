"""Reconciliacao da fila na inicializacao sem executar novamente jobs orfaos."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

from core.config import AppConfig
from core.jobstore import JobStore
from core.worker import Worker
from core.worker_process import process_identity, process_matches


class WorkerStartupRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.store = JobStore(self.base / "jobs.json")
        self.cfg = AppConfig(scripts_dir=str(self.base), premis_log=str(self.base / "premis.jsonl"))

    def idle_start(self):
        worker = Worker(self.cfg, self.store)
        worker._loop = Mock()
        worker.start()
        worker.join(timeout=3)
        self.assertFalse(worker.is_alive())
        worker._loop.assert_called_once()
        return worker

    def process(self):
        process = subprocess.Popen([sys.executable, "-B", "-c", "import time; time.sleep(60)"])
        def cleanup():
            if process.poll() is None:
                process.terminate()
            process.wait(timeout=5)
        self.addCleanup(cleanup)
        identity = process_identity(process.pid)
        self.assertIsNotNone(identity)
        return process, identity

    def running_job(self, execution):
        jid = self.store.add_job("TEST", {"original": "preservar"})
        self.store.pop_next_pending(execution=execution)
        return jid

    def wait(self, predicate):
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            if predicate():
                return
            time.sleep(.02)
        self.fail("Timeout aguardando Worker real")

    def test_startup_changes_legacy_running_to_error_and_preserves_other_states(self):
        jobs = {}
        for status in ("running", "pending", "paused", "stopped", "canceled", "done", "error"):
            jobs[status] = self.store.add_job("TEST", {"original": status})
            self.store.set_status(jobs[status], status)
        jid = jobs["running"]
        self.store.add_log(jid, "Log anterior")
        original = next(job for job in self.store.list_jobs() if job["_id"] == jid)
        self.idle_start()
        persisted = JobStore(self.base / "jobs.json")
        for status, other_id in jobs.items():
            self.assertEqual(persisted.get_job_status(other_id), "error" if status == "running" else status)
        job = next(job for job in persisted.list_jobs() if job["_id"] == jid)
        self.assertEqual(job["params"], original["params"])
        self.assertEqual(job["created_at"], original["created_at"])
        self.assertIn("interrompida", job["error_msg"])
        logs = persisted.get_logs(jid)
        self.assertEqual(logs[0]["msg"], "Log anterior")
        self.assertEqual(logs[-1]["level"], "ERROR")
        self.assertIn("inicializacao", logs[-1]["msg"])

    def test_dead_child_becomes_error_even_if_owner_process_is_alive(self):
        process, identity = self.process()
        jid = self.running_job({"owner": process_identity(os.getpid()), "process": identity})
        process.terminate()
        process.wait(timeout=5)
        self.assertFalse(process_matches(identity))
        self.idle_start()
        self.assertEqual(self.store.get_job_status(jid), "error")

    def test_alive_child_is_preserved_and_not_terminated_or_reenqueued(self):
        process, identity = self.process()
        jid = self.running_job({"owner": None, "process": identity})
        self.idle_start()
        self.assertEqual(self.store.get_job_status(jid), "running")
        self.assertEqual(self.store.get_logs(jid), [])
        self.assertIsNone(process.poll())

    def test_reused_pid_identity_does_not_protect_stale_job(self):
        process, identity = self.process()
        stale = dict(identity, started=identity["started"] + "-anterior")
        jid = self.running_job({"process": stale})
        self.idle_start()
        self.assertEqual(self.store.get_job_status(jid), "error")
        self.assertIsNone(process.poll())

    def test_owner_preserves_job_while_child_is_still_being_prepared(self):
        jid = self.running_job({"owner": process_identity(os.getpid()), "process": None})
        self.idle_start()
        self.assertEqual(self.store.get_job_status(jid), "running")

    def test_access_denied_is_inconclusive_and_does_not_mark_error(self):
        process, identity = self.process()
        jid = self.running_job({"process": identity})
        with patch("core.worker_process.process_identity", side_effect=PermissionError("Sem acesso")):
            self.idle_start()
        self.assertEqual(self.store.get_job_status(jid), "running")
        self.assertIsNone(process.poll())

    def test_repeated_startup_is_idempotent_and_does_not_duplicate_error_log(self):
        jid = self.store.add_job("TEST", {"original": "preservar"})
        self.store.set_status(jid, "running")
        self.idle_start()
        before = json.loads((self.base / "jobs.json").read_text(encoding="utf-8"))
        self.idle_start()
        after = json.loads((self.base / "jobs.json").read_text(encoding="utf-8"))
        self.assertEqual(after, before)
        self.assertEqual(len(self.store.get_logs(jid)), 1)

    def test_real_worker_records_identity_and_second_start_preserves_live_job(self):
        (self.base / "fixture.py").write_text("import pathlib,sys,time\np=pathlib.Path(sys.argv[1])\nwhile not p.exists(): time.sleep(.02)\n", encoding="utf-8")
        finish = self.base / "finish"
        worker = Worker(self.cfg, self.store)
        worker._scripts = {"TEST": ("fixture.py", lambda params, cfg: [str(finish)])}
        jid = self.store.add_job("TEST", {})
        def cleanup():
            finish.touch()
            worker.stop()
            worker.join(timeout=8)
        self.addCleanup(cleanup)
        worker.start()
        self.wait(lambda: bool(self.store.list_jobs()[0].get("execution", {}).get("process")))
        execution = self.store.list_jobs()[0]["execution"]
        self.assertEqual(execution["process"]["pid"], worker._process.process.pid)
        self.assertTrue(process_matches(execution["process"]))
        thread = worker._thread
        worker.start()
        self.assertIs(worker._thread, thread)
        self.idle_start()
        self.assertEqual(self.store.get_job_status(jid), "running")
        finish.touch()
        self.wait(lambda: self.store.get_job_status(jid) == "done")


if __name__ == "__main__":
    unittest.main()
