"""Retomada pelo botao superior: selecao real e backups protegidos/cooperativos."""
import gc
from types import SimpleNamespace
import unittest
from unittest.mock import Mock
import test_backup_graceful_mode as graceful
from ui.panels import worker_control as panel

class WorkerSelectedResumeTests(unittest.TestCase):
    setUp=graceful.BackupGracefulModeTests.setUp
    tearDown=graceful.BackupGracefulModeTests.tearDown
    start_worker=graceful.BackupGracefulModeTests.start_worker
    wait=graceful.BackupGracefulModeTests.wait
    state=graceful.BackupGracefulModeTests.state

    def screen(self):
        import tkinter
        import ttkbootstrap as ttk
        from ttkbootstrap.publisher import Publisher
        try: window=ttk.Window()
        except tkinter.TclError as exc: self.skipTest(str(exc))
        window.withdraw()
        window.worker=self.worker
        window.jobstore=self.store
        window.cfg=self.worker.cfg
        window._main_nb=ttk.Notebook(window)
        window._status=ttk.Label(window)
        window.report_callback_exception=Mock()
        page=panel.create_panel(window,None)
        def descend(widget):
            for child in widget.winfo_children():
                yield child
                yield from descend(child)
        widgets=list(descend(page))
        tree=next(w for w in widgets if isinstance(w,ttk.Treeview))
        buttons={str(w.cget("text")):w for w in widgets if isinstance(w,ttk.Button)}
        def close():
            window.destroy();ttk.Style.instance=None;Publisher.clear_subscribers();gc.collect()
        self.addCleanup(close)
        return window,tree,buttons

    def test_top_button_resumes_paused_graceful_backup_after_shutdown(self):
        jid=self.start_worker()
        window,tree,buttons=self.screen()
        buttons["Pausar"].invoke()
        self.assertEqual(str(buttons["Retomar"].cget("state")),"disabled")
        with self.assertRaisesRegex(ValueError,"Somente jobs pausados"):
            self.worker.control_job(jid,"resume")
        (self.base/"release").touch()
        self.wait(lambda:self.store.get_job_status(jid)=="paused" and self.worker._active_job_id is None)
        execution=self.state()["run_id"]
        self.worker.stop(preserve_paused=True);self.worker.join(timeout=8)
        self.assertEqual(self.store.get_job_status(jid),"paused")
        self.assertEqual(self.state()["status"],"PAUSED")
        self.assertTrue(self.state()["safe_checkpoint"])
        tree.selection_remove(tree.selection());tree.event_generate("<<TreeviewSelect>>");window.update()
        self.assertEqual(str(buttons["Retomar"].cget("state")),"disabled")
        tree.selection_set(jid);window.update()
        self.assertEqual(str(buttons["Retomar"].cget("state")),"normal")
        buttons["Retomar"].invoke()
        self.wait(lambda:self.store.get_job_status(jid)=="done")
        self.assertEqual(self.state()["run_id"],execution)
        self.assertEqual((self.base/"copies").read_text().splitlines(),["a.txt","b.txt"])
        window.report_callback_exception.assert_not_called()

    def test_top_button_resumes_paused_protected_backup_after_shutdown(self):
        jid=self.start_worker(disable_abrupt_recovery=False)
        window,tree,buttons=self.screen()
        buttons["Pausar"].invoke()
        self.assertEqual(self.store.get_job_status(jid),"paused")
        execution=self.state()["run_id"]
        self.worker.stop(preserve_paused=True);self.worker.join(timeout=8)
        self.assertFalse(self.worker.is_alive())
        self.assertEqual(self.store.get_job_status(jid),"paused")
        self.assertEqual(self.state()["status"],"PAUSED")
        (self.base/"release").touch()
        tree.selection_set(jid);window.update()
        self.assertEqual(str(buttons["Retomar"].cget("state")),"normal")
        buttons["Retomar"].invoke()
        self.wait(lambda:self.store.get_job_status(jid)=="done")
        self.assertEqual(self.state()["run_id"],execution)
        self.assertEqual((self.base/"copies").read_text().splitlines().count("a.txt"),1)
        window.report_callback_exception.assert_not_called()

    def test_selection_and_backend_refuse_nonpaused_jobs_and_restart_stopped(self):
        jid=self.start_worker()
        execution=self.state()["run_id"]
        self.worker.stop();(self.base/"release").touch();self.worker.join(timeout=8)
        other=self.store.add_job("HASH_MANIFEST",{"disable_abrupt_recovery":True})
        self.store.set_status(other,"paused")
        window,tree,buttons=self.screen()
        for status in ("stopped","error","canceled","done","pending"):
            self.store.set_status(jid,status)
            panel._refresh_jobs(window,tree,"Todos")
            tree.selection_set(jid);tree.event_generate("<<TreeviewSelect>>");window.update()
            self.assertEqual(str(buttons["Retomar"].cget("state")),"disabled")
            with self.assertRaisesRegex(ValueError,"Somente jobs pausados"):
                self.worker.control_job(jid,"resume")
        self.store.set_status(jid,"stopped")
        for selected in ([other],[jid,other],[]):
            tree.selection_set(selected);window.update()
            self.assertEqual(str(buttons["Retomar"].cget("state")),"disabled")
        self.worker.control_job(jid,"restart")
        self.wait(lambda:self.store.get_job_status(jid)=="done")
        self.assertNotEqual(self.state()["run_id"],execution)
        window.report_callback_exception.assert_not_called()

    def test_shutdown_during_pending_safe_pause_keeps_paused_checkpoint(self):
        jid=self.start_worker()
        self.worker.pause()
        self.worker.stop(preserve_paused=True)
        self.assertEqual(self.store.get_job_status(jid),"running")
        (self.base/"release").touch()
        self.worker.join(timeout=8)
        self.assertFalse(self.worker.is_alive())
        self.assertEqual(self.store.get_job_status(jid),"paused")
        self.assertEqual(self.state()["status"],"PAUSED")
        self.assertTrue(self.state()["safe_checkpoint"])

    def test_running_job_resume_is_refused_until_pause(self):
        jid=self.start_worker()
        with self.assertRaisesRegex(ValueError,"Somente jobs pausados"):
            self.worker.control_job(jid,"resume")
        self.worker.pause()
        (self.base/"release").touch()
        self.wait(lambda:self.store.get_job_status(jid)=="paused" and self.worker._active_job_id is None)
        self.worker.resume()
        self.wait(lambda:self.store.get_job_status(jid)=="done")

    def test_paused_worker_takes_priority_over_selected_stopped_job(self):
        worker=Mock(is_alive=lambda:True,is_paused=lambda:True,graceful_backup_pending=lambda:False)
        app=SimpleNamespace(worker=worker,_status=Mock())
        tree=Mock()
        panel._resume_worker(app,tree)
        worker.resume.assert_called_once_with()
        worker.control_job.assert_not_called()
        tree.selection.assert_not_called()
