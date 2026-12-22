"""Modo opcional sem diario por arquivo, com checkpoint cooperativo do Worker."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS)) if str(SCRIPTS) not in sys.path else None
from core.config import AppConfig
from core.jobstore import JobStore
from core.worker import Worker
from scripts.backup_plan import BackupRunner
from scripts.backup_runtime import freeze_plan
from ui.panels.preservation_backup import _enqueue_backup


class BackupGracefulModeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.source, self.dest = self.base / "source", self.base / "dest"
        self.source.mkdir()
        for name in ("a.txt", "b.txt"):
            (self.source / name).write_bytes(name.encode())
        self.plan = self.base / "plan.json"
        self.plan.write_text(json.dumps({"name": "safe", "destination": str(self.dest),
            "sources": [{"name": "docs", "path": str(self.source)}],
            "options": {"disable_abrupt_recovery": True}}), encoding="utf-8")
        self.worker = None

    def tearDown(self):
        (self.base / "release").touch()
        if self.worker:
            self.worker.stop()
            self.worker.join(timeout=12)
            self.assertFalse(self.worker.is_alive())
        self.temp.cleanup()

    def run_backup(self, resume=False):
        runner = BackupRunner(self.plan, resume=resume, premis_log=None, agent="tests", progress=False)
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            return runner.run()

    def state(self):
        return json.loads((self.dest / "thor-backup/checkpoints/safe.state.json").read_text(encoding="utf-8"))

    def wait(self, predicate):
        deadline = time.monotonic() + 12
        while time.monotonic() < deadline:
            if predicate():
                return
            time.sleep(.02)
        self.fail("Timeout aguardando checkpoint cooperativo")

    def start_worker(self, disable_abrupt_recovery=None):
        wrappers = self.base / "scripts"
        wrappers.mkdir()
        code = f"""
import sys,time
from pathlib import Path
sys.path[:0]=[{str(ROOT)!r},{str(SCRIPTS)!r}]
from scripts import backup_plan as module
base=Path({str(self.base)!r})
original=module.copy_file
def copy(source,target):
    original(source,target)
    with (base/'copies').open('a') as stream: stream.write(source.name+'\\n')
    if source.name=='b.txt':
        (base/'gate').touch()
        while not (base/'release').exists(): time.sleep(.02)
module.copy_file=copy
raise SystemExit(module.main())
"""
        (wrappers / "backup_plan.py").write_text(code, encoding="utf-8")
        self.store = JobStore(self.base / "jobs.json")
        self.worker = Worker(AppConfig(scripts_dir=str(wrappers), premis_log=str(self.base / "events.jsonl")), self.store)
        jid = _enqueue_backup(SimpleNamespace(worker=self.worker), self.store.add_job, self.plan, disable_abrupt_recovery=disable_abrupt_recovery)
        self.worker.start()
        self.wait(lambda: (self.base / "gate").exists())
        return jid

    def assert_no_per_file_checkpoints(self):
        self.assertFalse(list((self.dest / "thor-backup/checkpoints/operations").glob("*.json")))
        self.assertFalse(list((self.dest / "thor-backup/checkpoints").glob("*.sqlite3")))

    def test_disabled_mode_creates_no_operations_or_periodic_sqlite(self):
        self.assertEqual(self.run_backup(), 0)
        self.assert_no_per_file_checkpoints()
        self.assertEqual(self.state()["status"], "COMPLETED")
        self.assertFalse(self.state()["safe_checkpoint"])
        self.assertEqual(self.state()["summary"]["copied"], 2)

    def test_pause_waits_for_current_file_and_selected_resume_uses_checkpoint(self):
        jid = self.start_worker()
        self.worker.control_job(jid, "pause")
        self.assertEqual(self.store.get_job_status(jid), "running")
        self.assertIsNone(self.worker._process.process.poll())
        self.assertFalse(self.state()["safe_checkpoint"])
        (self.base / "release").touch()
        self.wait(lambda: self.store.get_job_status(jid) == "paused" and self.worker._active_job_id is None)
        execution = self.state()["run_id"]
        self.assertTrue(self.state()["safe_checkpoint"])
        self.worker.control_job(jid, "resume")
        self.wait(lambda: self.store.get_job_status(jid) == "done")
        self.assertEqual(self.state()["run_id"], execution)
        self.assertEqual((self.base / "copies").read_text().splitlines(), ["a.txt", "b.txt"])
        self.assert_no_per_file_checkpoints()

    def test_global_stop_waits_and_can_restart_without_recopies(self):
        jid = self.start_worker()
        self.worker.stop()
        self.assertTrue(self.worker.is_alive())
        self.assertEqual(self.store.get_job_status(jid), "running")
        (self.base / "release").touch()
        self.wait(lambda: not self.worker.is_alive())
        self.assertEqual(self.store.get_job_status(jid), "stopped")
        self.assertEqual(self.state()["status"], "STOPPED")
        self.assertTrue(self.state()["safe_checkpoint"])
        with self.assertRaisesRegex(ValueError, "Somente jobs pausados"):
            self.worker.control_job(jid, "resume")
        self.worker.control_job(jid, "restart")
        self.wait(lambda: self.store.get_job_status(jid) == "done")
        self.assertEqual(len((self.base / "copies").read_text().splitlines()), 2)


    def test_global_resume_waits_for_confirmed_paused_status(self):
        jid = self.start_worker()
        self.worker.pause()
        with self.assertRaisesRegex(ValueError, "confirmação da pausa"):
            self.worker.resume()
        (self.base / "release").touch()
        self.wait(lambda: self.store.get_job_status(jid) == "paused" and self.worker._active_job_id is None)
        self.worker.resume()
        self.wait(lambda: self.store.get_job_status(jid) == "done")
        self.assertEqual(len((self.base / "copies").read_text().splitlines()), 2)

    def test_restart_waits_for_safe_boundary_and_starts_new_execution(self):
        jid = self.start_worker()
        previous = self.state()["run_id"]
        self.worker.stop()
        self.worker.restart()
        self.assertEqual(self.store.get_job_status(jid), "running")
        (self.base / "release").touch()
        self.wait(lambda: self.store.get_job_status(jid) == "done")
        self.assertNotEqual(self.state()["run_id"], previous)
        self.assertEqual(len((self.base / "copies").read_text().splitlines()), 2)
        self.assert_no_per_file_checkpoints()

    def test_stop_already_paused_job_preserves_safe_checkpoint(self):
        jid = self.start_worker()
        self.worker.pause()
        (self.base / "release").touch()
        self.wait(lambda: self.store.get_job_status(jid) == "paused" and self.worker._active_job_id is None)
        self.worker.control_job(jid, "stop")
        self.assertEqual(self.store.get_job_status(jid), "stopped")
        self.assertEqual(self.state()["status"], "STOPPED")
        self.assertTrue(self.state()["safe_checkpoint"])
        with self.assertRaisesRegex(ValueError, "Somente jobs pausados"):
            self.worker.control_job(jid, "resume")
        self.worker.control_job(jid, "restart")
        self.wait(lambda: self.store.get_job_status(jid) == "done")


    def test_cancel_is_cooperative_and_restartable(self):
        jid = self.start_worker()
        self.worker.cancel_job(jid)
        self.assertEqual(self.store.get_job_status(jid), "running")
        (self.base / "release").touch()
        self.wait(lambda: self.store.get_job_status(jid) == "canceled" and self.worker._active_job_id is None)
        self.assertTrue(self.state()["safe_checkpoint"])
        with self.assertRaisesRegex(ValueError, "Somente jobs pausados"):
            self.worker.control_job(jid, "resume")
        self.worker.control_job(jid, "restart")
        self.wait(lambda: self.store.get_job_status(jid) == "done")


    def test_abrupt_exit_is_not_presented_as_safe_checkpoint(self):
        code = f"""
import os,sys
from pathlib import Path
sys.path[:0]=[{str(ROOT)!r},{str(SCRIPTS)!r}]
from scripts.backup_plan import BackupRunner
from scripts.backup_runtime import BackupTransactions
original=BackupTransactions.apply
def crash(*args,**kwargs):
    original(*args,**kwargs)
    os._exit(89)
BackupTransactions.apply=crash
BackupRunner(Path({str(self.plan)!r}),resume=False,premis_log=None,agent='tests',progress=False).run()
"""
        result = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, timeout=20)
        self.assertEqual(result.returncode, 89, result.stderr)
        self.assertFalse(self.state()["safe_checkpoint"])
        before = self.state()
        self.assertEqual(self.run_backup(resume=True), 2)
        self.assertEqual(self.state(), before)
        self.assert_no_per_file_checkpoints()

    def test_parameter_is_boolean_and_old_plans_keep_protection(self):
        from scripts.backup_runtime import graceful_only
        self.assertFalse(graceful_only({}))
        data = json.loads(self.plan.read_text())
        data["options"]["disable_abrupt_recovery"] = "false"
        self.plan.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "booleano"):
            freeze_plan(self.plan)

    def test_editor_checkbox_saves_loads_and_defaults_to_protection(self):
        import gc
        import tkinter
        import ttkbootstrap as ttk
        from ttkbootstrap.publisher import Publisher
        from ui.panels import backup_plan_editor as editor
        self.addCleanup(gc.collect)
        try:
            window = ttk.Window()
        except tkinter.TclError as exc:
            self.skipTest(str(exc))
        window.withdraw()
        window._main_nb = ttk.Notebook(window)
        def descendants(widget):
            for child in widget.winfo_children():
                yield child
                yield from descendants(child)
        try:
            page = editor.create_panel(window, None)
            widgets = list(descendants(page))
            checkbox = next(w for w in widgets if isinstance(w, ttk.Checkbutton) and str(w.cget("text")).startswith("Desabilitar"))
            buttons = {str(w.cget("text")): w for w in widgets if isinstance(w, ttk.Button)}
            output = next(w for w in widgets if isinstance(w, tkinter.Text))
            self.assertFalse(json.loads(output.get("1.0", "end"))["options"].get("disable_abrupt_recovery", False))
            with patch.object(editor.filedialog, "askopenfilename", return_value=str(self.plan)), patch.object(editor.messagebox, "showinfo"), patch.object(editor.messagebox, "showerror") as error:
                buttons["Abrir..."].invoke()
                self.assertTrue(window.getvar(checkbox.cget("variable")))
                buttons["Salvar"].invoke()
                self.assertTrue(json.loads(self.plan.read_text())["options"]["disable_abrupt_recovery"])
                error.assert_not_called()
            buttons["Novo"].invoke()
            self.assertFalse(window.getvar(checkbox.cget("variable")))
        finally:
            window.destroy()
            ttk.Style.instance = None
            Publisher.clear_subscribers()

    def test_execution_override_disables_recovery_without_plan_option(self):
        data = json.loads(self.plan.read_text())
        data["options"] = {"algo": "sha256"}
        self.plan.write_text(json.dumps(data))
        original = self.plan.read_bytes()
        jid = self.start_worker(disable_abrupt_recovery=True)
        params = self.store.list_jobs()[0]["params"]
        self.assertTrue(params["plan_snapshot"]["options"]["disable_abrupt_recovery"])
        self.worker.control_job(jid, "stop")
        (self.base / "release").touch()
        self.wait(lambda: self.store.get_job_status(jid) == "stopped" and self.worker._active_job_id is None)
        self.assertTrue(self.state()["safe_checkpoint"])
        self.assert_no_per_file_checkpoints()
        with self.assertRaisesRegex(ValueError, "Somente jobs pausados"):
            self.worker.control_job(jid, "resume")
        self.worker.control_job(jid, "restart")
        self.wait(lambda: self.store.get_job_status(jid) == "done")
        self.assertEqual(len((self.base / "copies").read_text().splitlines()), 2)
        self.assertEqual(self.plan.read_bytes(), original)

    def test_execution_override_can_restore_protection_without_editing_plan(self):
        from scripts.backup_runtime import fingerprint
        callback = Mock(return_value="job")
        original = self.plan.read_bytes()
        _enqueue_backup(None, callback, self.plan, disable_abrupt_recovery=False)
        params = callback.call_args.args[1]
        snapshot = params["plan_snapshot"]
        self.assertFalse(snapshot["options"]["disable_abrupt_recovery"])
        self.assertEqual(params["plan_fingerprint"], fingerprint(snapshot))
        effective = self.base / "effective.json"
        effective.write_text(json.dumps(snapshot))
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            result = BackupRunner(effective, resume=False, premis_log=None, agent="tests", progress=False).run()
        self.assertEqual(result, 0)
        self.assertTrue(list((self.dest / "thor-backup/checkpoints/operations").glob("*.json")))
        self.assertEqual(self.plan.read_bytes(), original)

    def test_execution_screen_checkbox_overrides_missing_or_existing_plan_option(self):
        import gc
        import tkinter
        import ttkbootstrap as ttk
        from ttkbootstrap.publisher import Publisher
        from ui.panels import preservation_backup as panel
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
            checkbox = next(w for w in widgets if isinstance(w, ttk.Checkbutton))
            buttons = {str(w.cget("text")): w for w in widgets if isinstance(w, ttk.Button)}
            entry = next(w for w in widgets if isinstance(w, ttk.Entry) and str(w.cget("state")) != "readonly")
            entry.insert(0, str(self.plan))
            data = json.loads(self.plan.read_text())
            data["options"] = {"algo": "sha256"}
            self.plan.write_text(json.dumps(data))
            original = self.plan.read_bytes()
            checkbox.invoke()
            with patch.object(panel.messagebox, "showinfo"), patch.object(panel.messagebox, "showerror") as error:
                buttons["Executar"].invoke()
                error.assert_not_called()
                self.assertTrue(enqueue.call_args.args[1]["plan_snapshot"]["options"]["disable_abrupt_recovery"])
                self.assertEqual(self.plan.read_bytes(), original)
                data["options"]["disable_abrupt_recovery"] = True
                self.plan.write_text(json.dumps(data))
                with patch.object(panel.filedialog, "askopenfilename", return_value=str(self.plan)):
                    buttons["Abrir..."].invoke()
                self.assertTrue(window.getvar(checkbox.cget("variable")))
                checkbox.invoke()
                buttons["Executar"].invoke()
                self.assertFalse(enqueue.call_args.args[1]["plan_snapshot"]["options"]["disable_abrupt_recovery"])
                self.assertTrue(json.loads(self.plan.read_text())["options"]["disable_abrupt_recovery"])
                error.assert_not_called()
        finally:
            window.destroy()
            ttk.Style.instance = None
            Publisher.clear_subscribers()

    def test_main_window_waits_for_safe_shutdown(self):
        from ui.main_window import MainApp
        worker = Mock(is_alive=lambda: True, graceful_backup_pending=lambda: True)
        app = SimpleNamespace(worker=worker, _status=Mock(), after=Mock(), destroy=Mock())
        MainApp.destroy(app)
        worker.stop.assert_called_once_with(preserve_paused=True)
        app.after.assert_called_once_with(200, app.destroy)
        self.assertTrue(app._waiting_safe_close)


if __name__ == "__main__":
    unittest.main()
