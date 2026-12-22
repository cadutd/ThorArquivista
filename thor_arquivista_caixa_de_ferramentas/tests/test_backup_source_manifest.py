"""Manifesto completo de origem reutilizado e progresso das copias reais."""
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts")) if str(ROOT / "scripts") not in sys.path else None
from scripts import backup_plan as module
from scripts.backup_common import read_manifest
import backup_manifest_build as builder


class BackupSourceManifestTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.source, self.dest = self.base / "source", self.base / "dest"
        self.source.mkdir()
        for name in ("a", "b", "c"):
            (self.source / (name + ".txt")).write_bytes(name.encode())
        self.plan = self.base / "plan.json"
        self.plan.write_text(json.dumps({"name": "snapshot", "destination": str(self.dest),
            "sources": [{"name": "docs", "path": str(self.source)}],
            "options": {"disable_abrupt_recovery": True}}), encoding="utf-8")
        self.control = self.dest / "thor-backup/checkpoints"
        self.snapshot = self.control / "snapshot.source-manifest.json"
        self.state_path = self.control / "snapshot.state.json"

    def state(self):
        return json.loads(self.state_path.read_text(encoding="utf-8"))

    def run_backup(self, resume=False):
        runner = module.BackupRunner(self.plan, resume=resume, premis_log=None, agent="tests", progress=True)
        output = StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            code = runner.run()
        return code, runner, output.getvalue()

    def paused(self):
        original = module.copy_file
        def copy(source, target):
            original(source, target)
            (self.control / "STOP").touch()
        with patch.object(module, "copy_file", copy):
            result, runner, output = self.run_backup()
        self.assertEqual(result, 75, output)
        self.assertEqual(self.state()["status"], "PAUSED")
        (self.control / "STOP").unlink()
        return runner

    def assert_copies(self):
        for path in self.source.iterdir():
            self.assertEqual((self.dest / "docs" / path.name).read_bytes(), path.read_bytes())

    def test_complete_manifest_is_saved_before_copy_and_resume_skips_source_hashes(self):
        previous = self.paused()
        data = json.loads(self.snapshot.read_text(encoding="utf-8"))
        self.assertEqual(len(data["entries"]), 3)
        self.assertEqual(len(read_manifest(self.dest / "thor-backup/manifests/docs/manifest-sha256.txt")), 1)
        raw, modified = self.snapshot.read_bytes(), self.snapshot.stat().st_mtime_ns
        self.assertEqual(hashlib.sha256(raw).hexdigest(), self.state()["source_manifest"]["sha256"])
        with patch.object(builder, "digest_file", side_effect=AssertionError("source content must not be read")):
            code, runner, output = self.run_backup(True)
        self.assertEqual(code, 0, output)
        self.assertEqual(runner.run_id, previous.run_id)
        self.assertIn("hashes reutilizados: 3; hashes recalculados: 0", output)
        self.assertIn("Copiando arquivo 1 de um total de 2 arquivos", output)
        self.assertIn("Copiando arquivo 2 de um total de 2 arquivos", output)
        self.assertEqual((self.snapshot.read_bytes(), self.snapshot.stat().st_mtime_ns), (raw, modified))
        self.assertFalse(list(self.control.glob("*.sqlite3*")))
        self.assertFalse(list((self.control / "operations").glob("*.json")))
        self.assert_copies()

    def test_changed_new_and_removed_sources_refresh_only_required_hashes(self):
        self.paused()
        (self.source / "b.txt").write_bytes(b"changed")
        (self.source / "c.txt").unlink()
        (self.source / "d.txt").write_bytes(b"new")
        with patch.object(builder, "digest_file", wraps=builder.digest_file) as digest:
            code, _, output = self.run_backup(True)
        self.assertEqual(code, 0, output)
        self.assertEqual({call.args[0].name for call in digest.call_args_list}, {"b.txt", "d.txt"})
        self.assertEqual(digest.call_count, 2)
        self.assertEqual(set(json.loads(self.snapshot.read_text())["entries"]), {"docs/a.txt", "docs/b.txt", "docs/d.txt"})
        self.assert_copies()

    def test_corrupted_manifest_is_rejected_and_source_is_recalculated(self):
        self.paused()
        self.snapshot.write_bytes(b"corrupted")
        with patch.object(builder, "digest_file", wraps=builder.digest_file) as digest:
            code, _, output = self.run_backup(True)
        self.assertEqual(code, 0, output)
        self.assertEqual(digest.call_count, 3)
        self.assertIn("checksum divergente", output)
        self.assert_copies()

    def test_missing_manifest_and_legacy_checkpoint_fall_back_safely(self):
        self.paused()
        self.snapshot.unlink()
        state = self.state()
        state.pop("source_manifest")
        self.state_path.write_text(json.dumps(state), encoding="utf-8")
        with patch.object(builder, "digest_file", wraps=builder.digest_file) as digest:
            code, _, output = self.run_backup(True)
        self.assertEqual(code, 0, output)
        self.assertEqual(digest.call_count, 3)
        self.assertIn("manifesto completo nao registrado", output)
        self.assert_copies()

    def test_valid_checksum_cannot_reuse_manifest_from_another_execution(self):
        self.paused()
        data = json.loads(self.snapshot.read_text(encoding="utf-8"))
        data["execution"] = "other"
        self.snapshot.write_text(json.dumps(data), encoding="utf-8")
        state = self.state()
        state["source_manifest"]["sha256"] = hashlib.sha256(self.snapshot.read_bytes()).hexdigest()
        self.state_path.write_text(json.dumps(state), encoding="utf-8")
        with patch.object(builder, "digest_file", wraps=builder.digest_file) as digest:
            code, _, output = self.run_backup(True)
        self.assertEqual(code, 0, output)
        self.assertEqual(digest.call_count, 3)
        self.assertIn("incompativel", output)
        self.assert_copies()

    def test_protected_resume_uses_manifest_even_if_sqlite_cache_is_missing(self):
        plan = json.loads(self.plan.read_text())
        plan["options"]["disable_abrupt_recovery"] = False
        self.plan.write_text(json.dumps(plan))
        self.paused()
        for path in self.control.glob("snapshot.source-hashes.checkpoint.sqlite3*"):
            path.unlink()
        with patch.object(builder, "digest_file", side_effect=AssertionError("no source rehash")):
            code, _, output = self.run_backup(True)
        self.assertEqual(code, 0, output)
        self.assertIn("hashes recalculados: 0", output)
        self.assert_copies()

    def test_restart_recalculates_instead_of_using_previous_execution(self):
        previous = self.paused()
        with patch.object(builder, "digest_file", wraps=builder.digest_file) as digest:
            code, runner, output = self.run_backup(False)
        self.assertEqual(code, 0, output)
        self.assertNotEqual(runner.run_id, previous.run_id)
        self.assertEqual(digest.call_count, 3)
        self.assert_copies()

    def test_snapshot_publication_failure_prevents_any_copy(self):
        with patch("scripts.backup_source_manifest.write_json", side_effect=OSError("disk full")), patch.object(module, "copy_file") as copy:
            code, _, output = self.run_backup()
        self.assertEqual(code, 2, output)
        copy.assert_not_called()
        self.assertFalse(self.snapshot.exists())
        self.assertEqual(self.state()["status"], "FAILED")

    def test_copy_ordinals_include_repairs_and_percentage_counts_confirmed_copies(self):
        self.assertEqual(self.run_backup()[0], 0)
        (self.source / "b.txt").write_bytes(b"new")
        (self.dest / "docs/a.txt").write_bytes(b"corrupt")
        code, _, output = self.run_backup()
        self.assertEqual(code, 0, output)
        self.assertIn("Copiando arquivo 1 de um total de 2 arquivos: docs/a.txt", output)
        self.assertIn("Copiando arquivo 2 de um total de 2 arquivos: docs/b.txt", output)
        self.assertIn("copias concluidas: 0/2 (0.0%)", output)
        self.assertIn("copias concluidas: 1/2 (50.0%)", output)
        self.assertIn("copias concluidas: 2/2 (100.0%); faltam 0", output)
        self.assertNotIn("Copiando arquivo 3", output)
        self.assert_copies()

    def test_unchanged_destination_needs_no_copy_and_still_gets_verified(self):
        self.assertEqual(self.run_backup()[0], 0)
        with patch.object(module, "copy_file", side_effect=AssertionError("no copies expected")):
            code, _, output = self.run_backup()
        self.assertEqual(code, 0, output)
        self.assertIn("Arquivos a copiar nesta etapa: 0", output)
        self.assertIn("Conferencia destino 100%", output)
        self.assertNotIn("Copiando arquivo", output)

    def test_source_change_during_resumed_copy_is_detected_after_manifest_reuse(self):
        self.paused()
        original = module.copy_file
        def copy(source, target):
            original(source, target)
            if source.name == "b.txt":
                (self.source / "a.txt").write_bytes(b"changed during resume")
        with patch.object(module, "copy_file", copy), patch.object(builder, "digest_file", side_effect=AssertionError("no initial source rehash")):
            code, _, output = self.run_backup(True)
        self.assertEqual(code, 2, output)
        self.assertIn("Origem alterada durante o backup", output)
        self.assertEqual(self.state()["status"], "FAILED")

    def test_multiple_roots_and_empty_source_reuse_complete_manifest(self):
        for path in self.source.iterdir():
            path.unlink()
        other = self.base / "other"
        other.mkdir()
        (other / "exposição.txt").write_bytes(b"image")
        plan = json.loads(self.plan.read_text())
        plan["sources"].append({"name": "imagens", "path": str(other)})
        self.plan.write_text(json.dumps(plan))
        self.paused()
        with patch.object(builder, "digest_file", side_effect=AssertionError("no source rehash")):
            code, _, output = self.run_backup(True)
        self.assertEqual(code, 0, output)
        self.assertIn("hashes reutilizados: 1; hashes recalculados: 0", output)
        self.assertIn("Arquivos a copiar nesta etapa: 0", output)
        self.assertEqual((self.dest / "imagens/exposição.txt").read_bytes(), b"image")

    def test_rounded_percentage_never_says_complete_while_files_remain(self):
        self.assertEqual(f"{module.copy_progress_percent(39999, 40000):.1f}%", "99.9%")
        self.assertEqual(f"{module.copy_progress_percent(40000, 40000):.1f}%", "100.0%")
        self.assertEqual(f"{module.copy_progress_percent(0, 40000):.1f}%", "0.0%")
