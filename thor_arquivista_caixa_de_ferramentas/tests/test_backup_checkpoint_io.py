"""Escrita limitada de metadados e recuperacao do Backup Preservacional."""
from contextlib import closing, redirect_stderr, redirect_stdout
from io import StringIO
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
from scripts import backup_plan as module, backup_runtime as runtime
from scripts.backup_common import read_manifest
from scripts.backup_progress import BackupProgress
from scripts.manifest_checkpoint import ManifestCheckpoint


class BackupCheckpointIoTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.source, self.dest = self.base / "source", self.base / "dest"
        self.source.mkdir()
        self.plan = self.base / "plan.json"
        self.plan.write_text(json.dumps({"name": "io", "destination": str(self.dest),
            "sources": [{"name": "docs", "path": str(self.source)}]}), encoding="utf-8")

    def run_backup(self, resume=False):
        runner = module.BackupRunner(self.plan, resume=resume, premis_log=None, agent="tests", progress=False)
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            result = runner.run()
        return result, runner

    def state(self):
        return json.loads((self.dest / "thor-backup/checkpoints/io.state.json").read_text(encoding="utf-8"))

    def test_metadata_writes_do_not_grow_per_file(self):
        for index in range(200):
            (self.source / f"{index:04}.txt").write_bytes(b"x" * 128)
        states, manifests = [], []
        original_json, original_manifests = module.write_json, module.write_source_manifests
        def write_state(path, data):
            original_json(path, data)
            if str(path).endswith(".state.json"):
                states.append(json.loads(path.read_text(encoding="utf-8")))
        def write_manifests(base, entries, algo, names):
            manifests.append(str(base))
            original_manifests(base, entries, algo, names)
        with patch.object(module, "write_json", write_state), patch.object(module, "write_source_manifests", write_manifests):
            result, runner = self.run_backup()
        self.assertEqual(result, 0)
        self.assertLessEqual(len(states), 5)  # Preparacao, conclusao e eventual intervalo de tempo.
        self.assertEqual(len(manifests), 2)  # Atuais + historico; nao uma publicacao por arquivo.
        for state in states:
            if state["status"] == "RUNNING":
                self.assertNotIn("rows", state)
                self.assertNotIn("completed", state)
                self.assertLess(len(json.dumps(state)), 5000)
        self.assertEqual(len(self.state()["rows"]), 200)
        self.assertEqual(runner.summary()["copied"], 200)
        with closing(sqlite3.connect(self.state()["progress_database"])) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM progress_rows").fetchone()[0], 200)

    def test_hash_cache_batches_commits_and_flushes_on_close(self):
        output = self.base / "cache"
        cache_path = Path(str(output) + ".checkpoint.sqlite3")
        with ManifestCheckpoint(output, {}, resume=False, batch_size=500) as cache:
            for index in range(500):
                cache.save(str(index), [index], "a" * 64)
                if index == 498:
                    with closing(sqlite3.connect(cache_path)) as reader:
                        self.assertEqual(reader.execute("SELECT COUNT(*) FROM hashes").fetchone()[0], 0)
            with closing(sqlite3.connect(cache_path)) as reader:
                self.assertEqual(reader.execute("SELECT COUNT(*) FROM hashes").fetchone()[0], 500)
            cache.save("last", [501], "b" * 64)
            self.assertEqual(cache.get("last", [501]), "b" * 64)
        with ManifestCheckpoint(output, {}, resume=True, batch_size=500) as cache:
            self.assertEqual(cache.get("last", [501]), "b" * 64)

    def test_time_limit_flushes_pending_cache_and_progress(self):
        with ManifestCheckpoint(self.base / "cache", {}, resume=False, batch_size=500) as cache:
            cache.save("a", [1], "a" * 64)
            with patch("time.monotonic", return_value=cache.last_flush + 6):
                cache.flush()
            self.assertFalse(cache.pending)
        progress = BackupProgress(self.base / "progress.sqlite3", "run", "plan")
        try:
            progress.save({"path": "a", "status": "same"})
            self.assertTrue(progress.pending)
            with patch("time.monotonic", return_value=progress.last_flush + 6):
                progress.flush()
            self.assertFalse(progress.pending)
            self.assertEqual(len(progress.rows()), 1)
        finally:
            progress.close()

    def test_process_crash_before_manifest_publication_recovers_without_recopies(self):
        (self.source / "a").write_bytes(b"old")
        self.assertEqual(self.run_backup()[0], 0)
        (self.source / "a").write_bytes(b"changed")
        code = f"""
import os,sys
from pathlib import Path
sys.path[:0] = [{str(ROOT)!r}, {str(SCRIPTS)!r}]
from scripts.backup_plan import BackupRunner
from scripts.backup_runtime import BackupTransactions
original = BackupTransactions.apply
def crash(*args, **kwargs):
    original(*args, **kwargs)
    os._exit(89)
BackupTransactions.apply = crash
BackupRunner(Path({str(self.plan)!r}),resume=False,premis_log=None,agent='crash-test',progress=False).run()
"""
        process = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, timeout=20)
        self.assertEqual(process.returncode, 89, process.stderr)
        manifest = self.dest / "thor-backup/manifests/docs/manifest-sha256.txt"
        self.assertEqual(read_manifest(manifest)["a"], hashlib.sha256(b"old").hexdigest())
        self.assertEqual((self.dest / "docs/a").read_bytes(), b"changed")
        with patch.object(module, "copy_file", side_effect=AssertionError("Copia ja publicada foi repetida")):
            self.assertEqual(self.run_backup(resume=True)[0], 0)
        self.assertEqual(read_manifest(manifest)["a"], hashlib.sha256(b"changed").hexdigest())
        self.assertEqual([p.read_bytes() for p in (self.dest / "thor-backup/versoes").rglob("a")], [b"old"])
        self.assertEqual(self.state()["summary"]["copied"], 1)

    def test_failure_between_root_manifests_is_recoverable(self):
        second = self.base / "second"
        second.mkdir()
        plan = json.loads(self.plan.read_text(encoding="utf-8"))
        plan["sources"].append({"name": "images", "path": str(second)})
        self.plan.write_text(json.dumps(plan), encoding="utf-8")
        (self.source / "a").write_bytes(b"a")
        (second / "b").write_bytes(b"b")
        original = module.write_source_manifests
        def interrupted(base, entries, algo, names):
            first = sorted(names)[0]
            original(base, {key: value for key, value in entries.items() if key.startswith(first + "/")}, algo, [first])
            raise OSError("Falha entre publicacoes de raizes")
        with patch.object(module, "write_source_manifests", interrupted):
            self.assertEqual(self.run_backup()[0], 2)
        with patch.object(module, "copy_file", side_effect=AssertionError("Copia repetida")):
            self.assertEqual(self.run_backup(resume=True)[0], 0)
        self.assertEqual(self.state()["summary"]["copied"], 2)
        for name, relative in (("docs", "a"), ("images", "b")):
            self.assertIn(relative, read_manifest(self.dest / f"thor-backup/manifests/{name}/manifest-sha256.txt"))

    def test_legacy_json_checkpoint_resumes_with_incremental_rows(self):
        (self.source / "a").write_bytes(b"a")
        self.assertEqual(self.run_backup()[0], 0)
        state = self.state()
        Path(state.pop("progress_database")).unlink()
        state["status"] = "STOPPED"
        state_path = self.dest / "thor-backup/checkpoints/io.state.json"
        state_path.write_text(json.dumps(state), encoding="utf-8")
        with patch.object(module, "copy_file", side_effect=AssertionError("Copia repetida")):
            self.assertEqual(self.run_backup(resume=True)[0], 0)
        self.assertEqual(self.state()["run_id"], state["run_id"])
        self.assertEqual(self.state()["summary"]["copied"], 1)

    def test_progress_commit_failure_is_reported_and_can_resume(self):
        (self.source / "a").write_bytes(b"a")
        original = BackupProgress.flush
        failures = []
        def fail_once(progress, *, force=False):
            if force and progress.pending and not failures:
                failures.append(True)
                raise OSError("Disco cheio simulado no checkpoint")
            return original(progress, force=force)
        with patch.object(BackupProgress, "flush", fail_once):
            self.assertEqual(self.run_backup()[0], 2)
        self.assertEqual(self.state()["status"], "FAILED")
        self.assertEqual(self.run_backup(resume=True)[0], 0)
        self.assertEqual((self.dest / "docs/a").read_bytes(), b"a")


if __name__ == "__main__":
    unittest.main()
