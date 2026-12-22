"""Backup Preservacional: operações recuperáveis, estados e controle pelo worker."""
from contextlib import redirect_stdout, redirect_stderr
import hashlib
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
import subprocess
import sqlite3
from contextlib import closing
import time
from types import SimpleNamespace
from core.config import AppConfig
from core.jobstore import JobStore
from core.worker import Worker
from ui.panels.preservation_backup import _enqueue_backup
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
from scripts.backup_plan import BackupRunner
from scripts.backup_runtime import BackupTransactions
from scripts.backup_common import read_manifest


class BackupRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.source = self.base / "source"
        self.source.mkdir()
        (self.source / "a.txt").write_bytes(b"old")
        self.dest = self.base / "backup"
        self.plan = self.base / "plan.json"
        self.plan.write_text(json.dumps({"name": "test", "destination": str(self.dest),
            "sources": [{"name": "docs", "path": str(self.source)}]}), encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def run_backup(self, resume=False):
        runner = BackupRunner(self.plan, resume=resume, premis_log=None, agent="tests", progress=False)
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            return runner.run(), runner

    def test_interruption_at_each_transaction_phase_recovers_without_partial_versions(self):
        original = BackupTransactions.mark
        for phase in ("prepared", "copied", "verified", "versioned", "published", "committed"):
            with self.subTest(phase=phase):
                (self.source / "a.txt").write_bytes(b"old")
                self.assertEqual(self.run_backup()[0], 0)
                (self.source / "a.txt").write_bytes(b"new")
                raised = [False]
                def interrupted(session, path, operation, current):
                    original(session, path, operation, current)
                    if current == phase and not raised[0]:
                        raised[0] = True
                        raise OSError("simulated interruption")
                with patch.object(BackupTransactions, "mark", interrupted):
                    self.assertEqual(self.run_backup()[0], 2)
                self.assertIn((self.dest / "docs/a.txt").read_bytes(), (b"old", b"new"))
                self.assertEqual(self.run_backup(resume=True)[0], 0)
                self.assertEqual((self.dest / "docs/a.txt").read_bytes(), b"new")
                manifest = read_manifest(self.dest / "thor-backup/manifests/docs/manifest-sha256.txt")
                self.assertEqual(manifest["a.txt"], hashlib.sha256(b"new").hexdigest())
                self.assertFalse(list((self.dest / "thor-backup/versoes").rglob("*.partial")))

    def test_wrong_copy_preserves_live_file_and_does_not_version_partial(self):
        self.assertEqual(self.run_backup()[0], 0)
        (self.source / "a.txt").write_bytes(b"new")
        def bad_copy(source, target):
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(b"partial")
        with patch("scripts.backup_plan.copy_file", side_effect=bad_copy):
            self.assertEqual(self.run_backup()[0], 2)
        self.assertEqual((self.dest / "docs/a.txt").read_bytes(), b"old")
        self.assertEqual(self.run_backup(resume=True)[0], 0)
        versions = list((self.dest / "thor-backup/versoes").rglob("a.txt"))
        self.assertEqual([path.read_bytes() for path in versions], [b"old"])

    def test_unchanged_source_repairs_corrupt_or_missing_destination(self):
        self.assertEqual(self.run_backup()[0], 0)
        target = self.dest / "docs/a.txt"
        target.write_bytes(b"corrupt")
        self.assertEqual(self.run_backup()[0], 0)
        self.assertEqual(target.read_bytes(), b"old")
        self.assertEqual([p.read_bytes() for p in (self.dest / "thor-backup/quarentena").rglob("a.txt")], [b"corrupt"])
        target.unlink()
        self.assertEqual(self.run_backup()[0], 0)
        self.assertEqual(target.read_bytes(), b"old")


class BackupWorkerLifecycleTests(unittest.TestCase):
    setUp_data = BackupRecoveryTests.setUp
    run_backup = BackupRecoveryTests.run_backup

    def setUp(self):
        self.setUp_data()
        (self.source / "b.txt").write_bytes(b"second")
        self.store = JobStore(self.base / "jobs.json")
        wrappers = self.base / "scripts"
        wrappers.mkdir()
        project = str(SCRIPTS.parent)
        common = f"import sys,time\nfrom pathlib import Path\nsys.path[:0] = [{project!r}, {str(SCRIPTS)!r}]\nbase = Path({str(self.base)!r})\n"
        (wrappers / "backup_plan.py").write_text(common + """
from scripts import backup_plan as module
original = module.copy_file
def copy(source, target):
    original(source, target)
    with (base / 'copies').open('a') as stream:
        stream.write(source.name + '\\n')
    if source.name == 'b.txt':
        (base / 'gate').touch()
        while not (base / 'release').exists(): time.sleep(.02)
module.copy_file = copy
original_prepare = module.BackupRunner.prepare
def prepare(session):
    original_prepare(session)
    if '--resume' in sys.argv and (base / 'hold_resume').exists():
        (base / 'resume_gate').touch()
        while not (base / 'release_resume').exists(): time.sleep(.02)
module.BackupRunner.prepare = prepare
raise SystemExit(module.main())
""", encoding="utf-8")
        (wrappers / "verify_fixity.py").write_text(common + """
from scripts import verify_fixity as module
original = module.hash_file
def hash_file(path, algo):
    with (base / 'hashes').open('a') as stream:
        stream.write(path.name + '\\n')
    if path.name == 'b.txt':
        (base / 'gate').touch()
        while not (base / 'release').exists(): time.sleep(.02)
    return original(path, algo)
module.hash_file = hash_file
sys.argv += ['--workers', '1']
raise SystemExit(module.main())
""", encoding="utf-8")
        (wrappers / "backup_verify.py").write_text(common + f"from scripts import backup_verify as module\nmodule.VERIFY_SCRIPT = Path({str(wrappers / 'verify_fixity.py')!r})\nraise SystemExit(module.main())\n", encoding="utf-8")
        self.worker = Worker(AppConfig(scripts_dir=str(wrappers), premis_log=str(self.base / "events.jsonl")), self.store)
        self.app = SimpleNamespace(worker=self.worker)

    def tearDown(self):
        self.worker.stop()
        self.worker.join(timeout=8)
        self.assertFalse(self.worker.is_alive())
        self.temp.cleanup()

    def wait(self, predicate):
        deadline = time.monotonic() + 12
        while time.monotonic() < deadline:
            if predicate(): return
            time.sleep(.02)
        self.fail(str(self.store.list_jobs()))

    def state(self, jid=None):
        name = f"verify-{jid}" if jid else "test"
        return json.loads((self.dest / f"thor-backup/checkpoints/{name}.state.json").read_text(encoding="utf-8"))

    def start_backup(self):
        jid = _enqueue_backup(self.app, self.store.add_job, self.plan)
        self.worker.start()
        self.wait(lambda: (self.base / "gate").exists())
        return jid

    def finish(self, jid):
        (self.base / "release").touch()
        self.wait(lambda: self.store.get_job_status(jid) == "done")
        self.wait(lambda: self.worker._active_job_id is None)

    def test_copy_progress_is_visible_before_subprocess_finishes(self):
        jid = self.start_backup()
        def live_log():
            return "\n".join(row["msg"] for row in self.store.get_logs(jid))
        self.wait(lambda: "Backup 50%: processados 1/2; faltam 1 (50%)" in live_log()
                  and "Copiando arquivo 2 de um total de 2 arquivos: docs/b.txt" in live_log())
        self.assertIsNone(self.worker._process.process.poll())
        self.assertEqual(self.store.get_job_status(jid), "running")
        self.assertIn("docs/a.txt", live_log())
        self.assertNotIn("Backup 100%", live_log())
        self.assertIn("copias concluidas: 1/2 (50.0%)", live_log())
        self.assertNotIn("copias concluidas: 2/2 (100.0%)", live_log())
        self.finish(jid)
        self.assertIn("Backup 100%: processados 2/2; faltam 0 (0%)", live_log())
        self.assertIn("copias concluidas: 2/2 (100.0%)", live_log())

    def test_pause_resume_same_process_and_stop_restart_new_execution(self):
        jid = self.start_backup()
        execution = self.state()["run_id"]
        process = self.worker._process.process
        self.worker.control_job(jid, "pause")
        self.assertEqual(self.state()["status"], "PAUSED")
        self.assertEqual(self.store.get_job_status(jid), "paused")
        self.worker.control_job(jid, "resume")
        self.assertIs(self.worker._process.process, process)
        self.assertEqual(self.state()["status"], "RUNNING")
        self.worker.control_job(jid, "stop")
        self.assertEqual(self.state()["status"], "STOPPED")
        with self.assertRaisesRegex(ValueError, "Somente jobs pausados"):
            self.worker.control_job(jid, "resume")
        self.worker.control_job(jid, "restart")
        self.finish(jid)
        self.assertNotEqual(self.state()["run_id"], execution)
        self.assertEqual(self.state()["status"], "COMPLETED")
        self.assertEqual((self.base / "copies").read_text().splitlines().count("a.txt"), 1)
        self.assertEqual({row['path'] for row in self.state()['rows']}, {'docs/a.txt', 'docs/b.txt'})


    def test_cancel_requires_restart_and_keeps_job_id(self):
        jid = self.start_backup()
        execution = self.state()["run_id"]
        self.worker.cancel_job(jid)
        self.assertEqual(self.state()["status"], "CANCELED")
        (self.base / "hold_resume").touch()
        with self.assertRaisesRegex(ValueError, "Somente jobs pausados"):
            self.worker.control_job(jid, "resume")
        self.worker.control_job(jid, "restart")
        self.wait(lambda: self.state()["status"] == "RUNNING")
        self.assertEqual(self.state()["status"], "RUNNING")
        self.worker.control_job(jid, "restart")
        self.finish(jid)
        self.assertNotEqual(self.state()["run_id"], execution)
        self.assertEqual(len(self.store.list_jobs()), 1)


    def test_plan_snapshot_survives_edit_and_duplicate_destination_is_refused(self):
        jid = _enqueue_backup(self.app, self.store.add_job, self.plan)
        with self.assertRaises(ValueError): _enqueue_backup(self.app, self.store.add_job, self.plan)
        self.plan.unlink()
        self.worker.start()
        self.wait(lambda: (self.base / "gate").exists())
        self.finish(jid)
        self.assertEqual((self.dest / "docs/a.txt").read_bytes(), b"old")
        self.assertTrue((self.base / f".worker-plans/{jid}.json").exists())

    def test_repository_lock_blocks_backup_and_verification_without_state_change(self):
        jid = self.start_backup()
        before = self.state()
        for script, args in (("backup_plan.py", ["--config", str(self.plan)]), ("backup_verify.py", ["--destino", str(self.dest)])):
            result = subprocess.run([sys.executable, '-B', str(SCRIPTS / script), *args], capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertEqual(self.state(), before)
        self.finish(jid)

    def test_cooperative_pause_is_not_completed_and_scoped_stop_is_cleared_on_resume(self):
        jid = self.start_backup()
        (self.dest / f"thor-backup/checkpoints/STOP-{jid}").touch()
        (self.base / "release").touch()
        self.wait(lambda: self.store.get_job_status(jid) == "paused")
        self.assertEqual(self.state()["status"], "PAUSED")
        execution = self.state()["run_id"]
        self.worker.control_job(jid, "resume")
        self.finish(jid)
        self.assertEqual(self.state()["run_id"], execution)

    def test_pending_stopped_before_start_can_restart(self):
        jid = _enqueue_backup(self.app, self.store.add_job, self.plan)
        self.worker.control_job(jid, "stop")
        with self.assertRaisesRegex(ValueError, "Somente jobs pausados"):
            self.worker.control_job(jid, "resume")
        self.worker.control_job(jid, "restart")
        self.finish(jid)


    def test_pending_stopped_with_previous_completed_backup_can_start(self):
        self.assertEqual(self.run_backup()[0], 0)
        (self.source / "b.txt").write_bytes(b"new incremental")
        jid = _enqueue_backup(self.app, self.store.add_job, self.plan)
        self.worker.control_job(jid, "stop")
        with self.assertRaisesRegex(ValueError, "Somente jobs pausados"):
            self.worker.control_job(jid, "resume")
        self.worker.control_job(jid, "restart")
        self.finish(jid)
        self.assertEqual((self.dest / "docs/b.txt").read_bytes(), b"new incremental")


    def test_global_restart_starts_new_backup_execution(self):
        jid = self.start_backup()
        execution = self.state()["run_id"]
        self.worker.pause()
        self.worker.restart()
        self.finish(jid)
        self.assertNotEqual(self.state()["run_id"], execution)

    def start_verify(self):
        self.assertEqual(self.run_backup()[0], 0)
        jid = self.store.add_job("BACKUP_VERIFY", {"destino": str(self.dest), "resume": False})
        self.worker.start()
        self.wait(lambda: (self.base / "gate").exists())
        def first_result_saved():
            directory = Path(self.state(jid)["report_directory"])
            checkpoint = directory / "docs_manifest-sha256.txt.checkpoint.sqlite3"
            if not checkpoint.exists():
                return False
            with closing(sqlite3.connect(checkpoint)) as connection:
                return connection.execute("SELECT 1 FROM hashes WHERE path = 'a.txt'").fetchone() is not None
        self.wait(first_result_saved)
        return jid

    def test_verify_pause_stop_requires_restart_and_new_reports(self):
        jid = self.start_verify()
        initial = self.state(jid)
        self.worker.control_job(jid, "pause")
        self.assertEqual(self.state(jid)["status"], "PAUSED")
        self.worker.control_job(jid, "stop")
        self.assertEqual(self.state(jid)["status"], "STOPPED")
        with self.assertRaisesRegex(ValueError, "Somente jobs pausados"):
            self.worker.control_job(jid, "resume")
        self.worker.control_job(jid, "restart")
        self.finish(jid)
        self.assertNotEqual(self.state(jid)["run_id"], initial["run_id"])
        self.assertNotEqual(self.state(jid)["report_directory"], initial["report_directory"])
        self.assertEqual((self.base / "hashes").read_text().splitlines().count("a.txt"), 2)
        self.assertTrue(self.state(jid)["reports"])


    def test_verify_restart_changes_execution_and_rechecks_files(self):
        jid = self.start_verify()
        initial = self.state(jid)
        self.worker.control_job(jid, "restart")
        self.finish(jid)
        self.assertNotEqual(self.state(jid)["run_id"], initial["run_id"])
        self.assertEqual((self.base / "hashes").read_text().splitlines().count("a.txt"), 2)

    def test_verify_divergence_completes_with_warning(self):
        jid = self.start_verify()
        (self.dest / "docs/b.txt").write_bytes(b"corrupt")
        self.finish(jid)
        self.assertEqual(self.state(jid)["status"], "COMPLETED_WITH_DIVERGENCES")

    def test_failed_backup_can_restart_and_repair_changed_source(self):
        jid = self.start_backup()
        (self.source / "b.txt").write_bytes(b"changed during copy")
        (self.base / "release").touch()
        self.wait(lambda: self.store.get_job_status(jid) == "error")
        self.assertEqual(self.state()["status"], "FAILED")
        execution = self.state()["run_id"]
        with self.assertRaisesRegex(ValueError, "Somente jobs pausados"):
            self.worker.control_job(jid, "resume")
        self.worker.control_job(jid, "restart")
        self.finish(jid)
        self.assertNotEqual(self.state()["run_id"], execution)
        self.assertEqual((self.dest / "docs/b.txt").read_bytes(), b"changed during copy")


    def test_verify_invalid_origin_is_operational_error_and_can_restart(self):
        self.assertEqual(self.run_backup()[0], 0)
        (self.dest / "docs").rename(self.dest / "saved-docs")
        jid = self.store.add_job("BACKUP_VERIFY", {"destino": str(self.dest)})
        self.worker.start()
        self.wait(lambda: self.store.get_job_status(jid) == "error")
        self.assertEqual(self.state(jid)["status"], "FAILED")
        execution = self.state(jid)["run_id"]
        (self.dest / "saved-docs").rename(self.dest / "docs")
        with self.assertRaisesRegex(ValueError, "Somente jobs pausados"):
            self.worker.control_job(jid, "resume")
        self.worker.control_job(jid, "restart")
        self.finish(jid)
        self.assertNotEqual(self.state(jid)["run_id"], execution)


    def test_tampered_materialized_plan_is_rejected(self):
        jid = self.start_backup()
        self.worker.control_job(jid, "stop")
        path = self.base / f".worker-plans/{jid}.json"
        path.write_text('{}', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, "Somente jobs pausados"):
            self.worker.control_job(jid, "resume")
        self.worker.control_job(jid, "restart")
        self.wait(lambda: self.store.get_job_status(jid) == "error")
        self.assertEqual(self.state()["status"], "STOPPED")


    def actual_screen(self, verify=False):
        import gc
        import tkinter
        import ttkbootstrap as ttk
        from ui.panels import preservation_backup as panel, worker_control
        self.addCleanup(gc.collect)
        try:
            window = ttk.Window()
        except tkinter.TclError as exc:
            self.skipTest(str(exc))
        window.withdraw()
        window.worker, window.jobstore, window.cfg = self.worker, self.store, self.worker.cfg
        window._main_nb, window._status = ttk.Notebook(window), ttk.Label(window)
        def descendants(widget):
            for child in widget.winfo_children():
                yield child
                yield from descendants(child)
        try:
            page = panel.create_panel(window, self.store.add_job)
            widgets = list(descendants(page))
            entries = [w for w in widgets if w.winfo_class() == "TEntry"]
            self.assertEqual(sum(str(w.cget("state")) == "readonly" for w in entries), 2)
            entries[0].insert(0, str(self.plan))
            buttons = {str(w.cget("text")): w for w in widgets if isinstance(w, ttk.Button)}
            for label in ("Pausar", "Parar", "Retomar", "Reiniciar", "Pausar com STOP"):
                self.assertNotIn(label, buttons)
            with patch.object(panel.messagebox, "showinfo"), patch.object(panel.messagebox, "showerror") as error:
                if verify:
                    self.assertEqual(self.run_backup()[0], 0)
                    with patch.object(panel.filedialog, "askopenfilename", return_value=str(self.plan)):
                        buttons["Abrir..."].invoke()
                    buttons["Verificar integridade"].invoke()
                else:
                    buttons["Executar"].invoke()
                error.assert_not_called()
            jid = self.store.list_jobs()[0]["_id"]
            self.worker.start()
            self.wait(lambda: (self.base / "gate").exists())
            controls = worker_control.create_panel(window, None)
            widgets = list(descendants(controls))
            buttons = {str(w.cget("text")): w for w in widgets if isinstance(w, ttk.Button)}
            tree = next(w for w in widgets if isinstance(w, ttk.Treeview))
            tree.selection_set(jid)
            def enabled(label):
                window.update()
                return str(buttons[label].cget("state")) == "normal"
            for action in ("Pausar", "Retomar", "Parar", "Reiniciar"):
                self.wait(lambda: enabled(action))
                buttons[action].invoke()
            self.finish(jid)
        finally:
            window.update_idletasks()
            window.destroy()
            ttk.Style.instance = None
            from ttkbootstrap.publisher import Publisher
            Publisher.clear_subscribers()

    def test_actual_backup_screen_enqueues_and_worker_buttons_control(self):
        self.actual_screen()

    def test_actual_verify_screen_enqueues_and_worker_buttons_control(self):
        self.actual_screen(verify=True)


if __name__ == "__main__":
    unittest.main()
