"""Regressão funcional de Gerar Manifesto: CLI, checkpoint, worker e painel."""
from __future__ import annotations

import hashlib
from contextlib import closing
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
from scripts import hash_files
from ui.panels import hash_manifest as panel
from ui.panels import worker_control as worker_panel

PROJECT = Path(__file__).resolve().parents[1]
SCRIPT = PROJECT / "scripts" / "hash_files.py"


class HashManifestTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.root = self.base / "origem"
        self.root.mkdir()
        self.output = self.root / "manifest-sha256.txt"

    def tearDown(self):
        self.temp.cleanup()

    def file(self, name, data=b"preservar"):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def run_cli(self, *options, rc=0):
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), "--raiz", str(self.root),
                                 "--saida", str(self.output), *options],
                                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
        self.assertEqual(result.returncode, rc, result.stdout + result.stderr)
        return result

    def entries(self):
        return dict(line.split("  ", 1)[::-1] for line in self.output.read_text(encoding="utf-8").splitlines())

    def test_all_algorithms_and_sorted_relative_paths(self):
        self.file("z.txt", b"z")
        self.file("sub/ação com espaços.txt", b"acao")
        self.file("a.bin", b"a")
        for algo in panel.ALGOS:
            with self.subTest(algo=algo):
                self.run_cli("--algo", algo, "--workers", "2", "--progress")
                entries = self.entries()
                self.assertEqual(list(entries), sorted(entries))
                self.assertEqual(len(entries), 3)
                for relative, digest in entries.items():
                    self.assertEqual(digest, hashlib.new(algo, (self.root / relative).read_bytes()).hexdigest())

    def test_empty_directory_and_output_artifacts_are_excluded(self):
        self.run_cli()
        self.assertEqual(self.output.read_bytes(), b"")
        Path(str(self.output) + ".partial").write_text("incompleto")
        self.run_cli("--resume")
        self.assertEqual(self.output.read_bytes(), b"")

    def test_hidden_extension_size_and_pattern_filters(self):
        self.file("sub/a.txt", b"1234")
        self.file("sub/large.txt", b"12345678")
        self.file("sub/tiny.txt", b"1")
        self.file("sub/photo.jpg", b"1234")
        self.file(".hidden/secret.txt", b"1234")
        self.run_cli("--include-ext", "txt", "--ignore-hidden", "--min-size", "2",
                     "--max-size", "6", "--pattern", "sub/*")
        self.assertEqual(set(self.entries()), {"sub/a.txt"})
        self.run_cli("--exclude-ext", "txt", "--ignore-hidden")
        self.assertEqual(set(self.entries()), {"sub/photo.jpg"})

    def test_resume_reuses_only_unchanged_files_and_drops_removed_paths(self):
        self.file("same.txt", b"same")
        self.file("change.txt", b"old")
        removed = self.file("remove.txt")
        self.run_cli()
        self.file("change.txt", b"new")  # same size, different metadata
        self.file("new.txt", b"new file")
        removed.unlink()
        result = self.run_cli("--resume")
        self.assertIn("hashes reutilizados: 1", result.stdout)
        self.assertEqual(set(self.entries()), {"same.txt", "change.txt", "new.txt"})
        self.assertEqual(self.entries()["change.txt"], hashlib.sha256(b"new").hexdigest())

    def test_restart_recalculates_every_file(self):
        self.file("a.txt")
        self.run_cli()
        self.assertIn("hashes reutilizados: 1", self.run_cli("--resume").stdout)
        self.assertIn("hashes reutilizados: 0", self.run_cli("--restart").stdout)

    def test_changed_configuration_invalidates_checkpoint(self):
        self.file("a.txt")
        self.run_cli()
        result = self.run_cli("--resume", "--algo", "sha512")
        self.assertIn("hashes reutilizados: 0", result.stdout)
        self.assertEqual(len(self.entries()["a.txt"]), 128)

    def test_hash_failure_preserves_previous_manifest_and_returns_error(self):
        self.file("a.txt")
        self.output.write_text("manifesto anterior", encoding="utf-8")
        with patch("sys.argv", [str(SCRIPT), "--raiz", str(self.root), "--saida", str(self.output)]), \
             patch.object(hash_files, "hash_file", side_effect=PermissionError("sem acesso")):
            self.assertEqual(hash_files.main(), 1)
        self.assertEqual(self.output.read_text(encoding="utf-8"), "manifesto anterior")

    def test_source_change_during_hash_fails_without_publishing(self):
        path = self.file("a.txt", b"old")
        self.output.write_text("anterior", encoding="utf-8")
        original = hash_files.hash_file

        def changing(file, algo):
            result = original(file, algo)
            file.write_bytes(b"changed")
            return result

        with patch("sys.argv", [str(SCRIPT), "--raiz", str(self.root), "--saida", str(self.output)]), \
             patch.object(hash_files, "hash_file", side_effect=changing):
            self.assertEqual(hash_files.main(), 1)
        self.assertEqual(self.output.read_text(encoding="utf-8"), "anterior")
        self.assertEqual(path.read_bytes(), b"changed")

    def test_invalid_source_preserves_output(self):
        self.output.write_text("anterior")
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), "--raiz", str(self.base / "missing"),
                                 "--saida", str(self.output)], capture_output=True, timeout=10)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.output.read_text(), "anterior")

    def test_scan_failure_does_not_publish_incomplete_manifest(self):
        self.output.write_text("anterior")
        with patch("sys.argv", [str(SCRIPT), "--raiz", str(self.root), "--saida", str(self.output)]), \
             patch.object(hash_files, "iter_files", side_effect=PermissionError("pasta indisponível")):
            self.assertEqual(hash_files.main(), 1)
        self.assertEqual(self.output.read_text(), "anterior")

    def test_failure_publishing_preserves_previous_manifest_and_checkpoint(self):
        self.file("a.txt")
        self.output.write_text("anterior")
        with patch("sys.argv", [str(SCRIPT), "--raiz", str(self.root), "--saida", str(self.output)]), \
             patch.object(hash_files.os, "fsync", side_effect=OSError("disco indisponível")):
            self.assertEqual(hash_files.main(), 1)
        self.assertEqual(self.output.read_text(), "anterior")
        self.assertIn("hashes reutilizados: 1", self.run_cli("--resume").stdout)


class ManifestLifecycleTests(unittest.TestCase):
    file = HashManifestTests.file
    entries = HashManifestTests.entries
    run_cli = HashManifestTests.run_cli

    def setUp(self):
        HashManifestTests.setUp(self)
        self.store = JobStore(self.base / "jobs.json")
        scripts = self.base / "scripts"
        scripts.mkdir()
        # Timing barrier only; the real production hashing and CLI still run.
        runner = f'''import sys, time
from pathlib import Path
sys.path.insert(0, {str(PROJECT)!r})
from scripts import hash_files
original = hash_files.hash_file
def controlled(path, algo):
    with Path({str(self.base / "attempts")!r}).open("a") as log:
        log.write(path.name + "\\n")
    if path.name == "b.txt":
        Path({str(self.base / "waiting")!r}).touch()
        while not Path({str(self.base / "release")!r}).exists():
            time.sleep(0.02)
    return original(path, algo)
hash_files.hash_file = controlled
raise SystemExit(hash_files.main())
'''
        (scripts / "hash_files.py").write_text(runner, encoding="utf-8")
        self.worker = Worker(AppConfig(scripts_dir=str(scripts), premis_log=str(self.base / "premis.jsonl")), self.store)
        self.app = SimpleNamespace(worker=self.worker, _status=Mock())
        self.file("a.txt", b"a")
        self.file("b.txt", b"b")
        self.output.write_text("manifesto anterior", encoding="utf-8")

    def tearDown(self):
        self.worker.stop()
        self.worker.join(timeout=8)
        self.assertFalse(self.worker.is_alive())
        HashManifestTests.tearDown(self)

    def wait_for(self, condition):
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            if condition():
                return
            time.sleep(0.02)
        self.fail("Tempo esgotado aguardando a geração de manifesto")

    def start_manifest(self):
        self.jid = panel._enqueue_manifest(self.app, self.store.add_job, {
            "raiz": str(self.root), "saida": str(self.output), "algo": "sha256", "workers": 1,
        })
        self.worker.start()
        self.wait_for(lambda: (self.base / "waiting").exists())
        self.wait_for(lambda: self.saved() == 1)
        return self.jid

    def saved(self):
        with closing(sqlite3.connect(str(self.output) + ".checkpoint.sqlite3")) as connection:
            return connection.execute("SELECT COUNT(*) FROM hashes").fetchone()[0]

    def finish(self):
        (self.base / "release").touch()
        self.wait_for(lambda: self.store.get_job_status(self.jid) == "done")
        self.assertEqual(self.entries(), {"a.txt": hashlib.sha256(b"a").hexdigest(),
                                          "b.txt": hashlib.sha256(b"b").hexdigest()})

    def test_manifest_pause_and_resume_same_process(self):
        self.start_manifest()
        process = self.worker._process.process
        self.worker.control_manifest(self.jid, "pause")
        (self.base / "release").touch()
        time.sleep(0.2)
        self.assertEqual(self.saved(), 1)
        self.assertEqual(self.store.get_job_status(self.jid), "paused")
        self.assertEqual(self.output.read_text(), "manifesto anterior")
        self.worker.control_manifest(self.jid, "resume")
        self.finish()
        self.assertEqual(process.returncode, 0)

    def test_manifest_stop_requires_restart_and_recalculates(self):
        self.start_manifest()
        self.worker.control_manifest(self.jid, "stop")
        self.wait_for(lambda: self.worker._active_job_id is None)
        self.assertEqual(self.store.get_job_status(self.jid), "stopped")
        self.assertEqual(self.output.read_text(), "manifesto anterior")
        self.assertEqual(self.saved(), 1)
        with self.assertRaisesRegex(ValueError, "Somente jobs pausados"):
            self.worker.control_manifest(self.jid, "resume")
        self.worker.control_manifest(self.jid, "restart")
        self.finish()
        attempts = (self.base / "attempts").read_text().splitlines()
        self.assertEqual(attempts.count("a.txt"), 2)
        self.assertEqual(attempts.count("b.txt"), 2)


    def test_manifest_restart_discards_checkpoint(self):
        self.start_manifest()
        self.worker.control_manifest(self.jid, "pause")
        self.worker.control_manifest(self.jid, "restart")
        self.finish()
        self.assertEqual((self.base / "attempts").read_text().splitlines().count("a.txt"), 2)

    def test_manifest_stop_does_not_stop_other_jobs(self):
        self.start_manifest()
        other_root = self.base / "other"
        other_root.mkdir()
        (other_root / "c.txt").write_bytes(b"c")
        other = self.store.add_job("HASH_MANIFEST", {"raiz": str(other_root),
            "saida": str(self.base / "other-manifest.txt"), "workers": 1})
        self.worker.control_manifest(self.jid, "stop")
        self.wait_for(lambda: self.store.get_job_status(other) == "done")
        self.assertTrue(self.worker.is_alive())
        self.assertEqual(self.store.get_job_status(self.jid), "stopped")

    def test_duplicate_output_is_rejected_by_ui_and_script_lock(self):
        self.start_manifest()
        with self.assertRaisesRegex(ValueError, "ativo"):
            panel._enqueue_manifest(self.app, self.store.add_job, self.store.list_jobs()[0]["params"])
        self.run_cli(rc=1)
        self.assertEqual(self.output.read_text(), "manifesto anterior")
        self.finish()

    def test_panel_validates_required_fields(self):
        for params in ({}, {"raiz": str(self.root), "saida": ""},
                       {"raiz": str(self.root), "saida": str(self.output), "algo": "bad"}):
            with self.subTest(params=params), self.assertRaises(ValueError):
                panel._enqueue_manifest(self.app, self.store.add_job, params)

    def test_manifest_restart_error_and_canceled_from_checkpoint(self):
        self.start_manifest()
        self.worker.control_manifest(self.jid, "stop")
        self.wait_for(lambda: self.worker._active_job_id is None)
        for status in ("error", "canceled"):
            with self.subTest(status=status):
                self.store.set_status(self.jid, status, error_msg="interrompido")
                with self.assertRaisesRegex(ValueError, "Somente jobs pausados"):
                    self.worker.control_manifest(self.jid, "resume")
                self.worker.control_manifest(self.jid, "restart")
                self.wait_for(lambda: self.store.get_job_status(self.jid) == "running")
                self.worker.control_manifest(self.jid, "stop")
                self.wait_for(lambda: self.worker._active_job_id is None)
        with self.assertRaisesRegex(ValueError, "Somente jobs pausados"):
            self.worker.control_manifest(self.jid, "resume")
        self.worker.control_manifest(self.jid, "restart")
        self.finish()
        self.assertGreaterEqual((self.base / "attempts").read_text().splitlines().count("a.txt"), 2)


    def test_global_worker_restart_recalculates_restarted_manifest(self):
        self.start_manifest()
        self.worker.control_manifest(self.jid, "stop")
        self.wait_for(lambda: self.worker._active_job_id is None)
        with self.assertRaisesRegex(ValueError, "Somente jobs pausados"):
            self.worker.control_manifest(self.jid, "resume")
        self.worker.control_manifest(self.jid, "restart")
        self.wait_for(lambda: (self.base / "attempts").read_text().splitlines().count("b.txt") == 2)
        self.worker.restart()
        self.finish()
        self.assertEqual((self.base / "attempts").read_text().splitlines().count("a.txt"), 3)


    def test_actual_manifest_panel_buttons(self):
        import gc
        import tkinter
        import ttkbootstrap as ttk
        self.addCleanup(gc.collect)
        try:
            window = ttk.Window()
        except tkinter.TclError as exc:
            self.skipTest(f"Interface gráfica indisponível: {exc}")
        window.withdraw()
        window.worker = self.worker
        window.jobstore = self.store
        window.cfg = self.worker.cfg
        window._main_nb = ttk.Notebook(window)
        window._status = ttk.Label(window)
        try:
            page = panel.create_panel(window, self.store.add_job)

            def descendants(widget):
                for child in widget.winfo_children():
                    yield child
                    yield from descendants(child)

            widgets = list(descendants(page))
            entries = [w for w in widgets if w.winfo_class() == "TEntry"]
            entries[0].insert(0, str(self.root))
            entries[1].insert(0, str(self.output))
            buttons = {str(w.cget("text")): w for w in widgets if isinstance(w, ttk.Button)}
            for label in ("Pausar", "Parar", "Retomar", "Reiniciar"):
                self.assertNotIn(label, buttons, "A gestão do job deve existir somente no Controle do Worker")
            with patch.object(panel.messagebox, "showerror") as error:
                buttons["Executar"].invoke()
                error.assert_not_called()
                self.jid = self.store.list_jobs()[0]["_id"]
                self.worker.start()
                self.wait_for(lambda: (self.base / "waiting").exists())
                controls = worker_panel.create_panel(window, None)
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
                self.assertEqual(self.store.get_job_status(self.jid), "running")
                buttons["Parar"].invoke()
                self.assertEqual(self.store.get_job_status(self.jid), "stopped")
                self.wait_for(lambda: enabled("Reiniciar"))
                buttons["Reiniciar"].invoke()
                self.finish()
                error.assert_not_called()
        finally:
            window.destroy()
            # ttkbootstrap caches the Tk interpreter in a process-wide singleton.
            ttk.Style.instance = None
            from ttkbootstrap.publisher import Publisher
            Publisher.clear_subscribers()


if __name__ == "__main__":
    unittest.main()
