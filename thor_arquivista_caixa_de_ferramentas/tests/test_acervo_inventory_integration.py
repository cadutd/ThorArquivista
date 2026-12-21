# Copyright (C) 2025-2026 Carlos Eduardo Carvalho Amand; AGPL-3.0-or-later
"""Processos reais do Worker, pausa cooperativa e interface offline."""
import gc
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import Mock, patch

from core.config import AppConfig
from core.jobstore import JobStore
from core.scripts_map import _args_acervo_inventory
from core.worker import Worker
from scripts.inventory.engine import run_inventory
from scripts.inventory.query import executions, summary
from scripts.inventory.storage import add_root, create_inventory, identifier

PROJECT = Path(__file__).resolve().parents[1]


class InventoryWorkerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.root = self.base / "origem"
        self.root.mkdir()
        (self.root / "a.bin").write_bytes(b"a" * 1024)
        (self.root / "b.bin").write_bytes(b"b" * 262144)
        self.bank = self.base / "inventario.sqlite3"
        create_inventory(self.bank, "integracao")
        self.root_record = add_root(self.bank, "STORAGE", self.root)
        self.scripts = self.base / "scripts"
        self.scripts.mkdir()
        wrapper = """import sys
from pathlib import Path
from contextlib import contextmanager
sys.path.insert(0, PROJECT)
from scripts import inventory_acervos
from scripts.inventory import engine
original = engine.open_source
@contextmanager
def traced(root, relative, expected):
    if (Path(BASE) / 'deny').exists() and relative == 'b.bin':
        raise PermissionError('negado simulado')
    with original(root, relative, expected) as stream:
        class Proxy:
            def read(self, size):
                data = stream.read(size)
                if data:
                    with (Path(BASE) / 'reads').open('a') as log:
                        log.write(relative + '\\n')
                return data
            def fileno(self):
                return stream.fileno()
        yield Proxy()
engine.open_source = traced
raise SystemExit(inventory_acervos.main())
""".replace("PROJECT", repr(str(PROJECT))).replace("BASE", repr(str(self.base)))
        (self.scripts / "inventory_acervos.py").write_text(wrapper, encoding="utf-8")
        self.store = JobStore(self.base / "jobs.json")
        self.cfg = AppConfig(scripts_dir=str(self.scripts), premis_log=str(self.base / "premis.jsonl"), jobstore_path=self.store.path)
        self.worker = Worker(self.cfg, self.store)

    def tearDown(self):
        self.worker.stop()
        self.worker.join(timeout=8)
        self.assertFalse(self.worker.is_alive())
        self.temp.cleanup()

    def wait(self, condition, timeout=15):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if condition():
                return
            time.sleep(0.025)
        self.fail(str(self.store.list_jobs()))

    def start(self, **options):
        params = {"acao": "executar", "banco": str(self.bank), "ids_raizes": [self.root_record["id"]],
                  "modo": "incremental", "lote": 1, "mostrar_progresso": True, **options}
        jid = self.store.add_job("ACERVO_INVENTORY", params)
        self.worker.start()
        return jid

    def test_worker_generates_operation_before_launch_and_requeue_is_idempotent(self):
        jid = self.start()
        self.wait(lambda: self.store.get_job_status(jid) == "done")
        job = self.store.list_jobs()[0]
        self.assertTrue(job["params"]["id_operacao"])
        self.assertEqual(summary(self.bank)["presentes_com_hash"], 2)
        self.store.requeue_job(jid)
        self.wait(lambda: self.store.get_job_status(jid) == "done")
        self.assertEqual(len(executions(self.bank)), 1)
        self.assertTrue(self.cfg.premis_log and Path(self.cfg.premis_log).is_file())

    def test_cooperative_pause_stop_and_resume_preserve_sqlite_and_job_operation(self):
        (self.root / "b.bin").write_bytes(b"b" * (8 * 1048576))
        jid = self.start(limite_mib_s=4)
        reads = self.base / "reads"
        self.wait(lambda: reads.exists() and "b.bin" in reads.read_text())
        process = self.worker._process.process
        self.worker.pause()
        time.sleep(0.15)
        before = reads.read_text()
        time.sleep(0.2)
        self.assertEqual(reads.read_text(), before)
        self.assertEqual(summary(self.bank)["presentes_com_hash"], 0)
        self.worker.resume()
        self.assertIs(self.worker._process.process, process)
        self.worker.stop()
        self.worker.join(timeout=8)
        self.assertEqual(self.store.get_job_status(jid), "stopped")
        operation = self.store.list_jobs()[0]["params"]["id_operacao"]
        self.store.requeue_job(jid, params_update={"acao": "retomar"})
        self.worker.start()
        self.wait(lambda: self.store.get_job_status(jid) == "done")
        self.assertEqual(executions(self.bank)[0]["id_operacao"], operation)
        self.assertEqual(reads.read_text().splitlines().count("a.bin"), 1)
        self.assertEqual(summary(self.bank)["presentes_com_hash"], 2)

    def test_published_partial_is_explicit_worker_error_and_premis_warning(self):
        (self.base / "deny").touch()
        jid = self.start()
        self.wait(lambda: self.store.get_job_status(jid) == "error")
        job = self.store.list_jobs()[0]
        self.assertEqual(job["error_msg"], "Inventario publicado com erros")
        self.assertEqual(executions(self.bank)[0]["status"], "concluida_com_erros")
        events = [json.loads(line) for line in Path(self.cfg.premis_log).read_text(encoding="utf-8").splitlines()]
        self.assertEqual(events[-1]["eventOutcome"], "warning")

    def test_builder_rejects_invalid_selection_and_shell_is_not_used(self):
        with self.assertRaises(ValueError):
            _args_acervo_inventory({"banco": str(self.bank), "id_operacao": identifier()}, self.cfg)
        params = {"banco": str(self.bank), "id_operacao": identifier(), "ids_raizes": [self.root_record["id"]]}
        args = _args_acervo_inventory(params, self.cfg)
        self.assertIsInstance(args, list)
        self.assertIn(str(self.bank), args)
        with self.assertRaises(ValueError):
            _args_acervo_inventory(dict(params, limite_mib_s=float("nan")), self.cfg)


class InventoryUiTests(unittest.TestCase):
    def setUp(self):
        import tkinter
        import ttkbootstrap as ttk
        from ui.panels.acervo_inventory import create_panel
        self.addCleanup(gc.collect)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root = self.base / "origem"
        self.root.mkdir()
        (self.root / "a").write_bytes(b"a")
        self.bank = self.base / "inventario.sqlite3"
        create_inventory(self.bank, "interface")
        self.root_record = add_root(self.bank, "STORAGE", self.root)
        try:
            self.window = ttk.Window()
        except tkinter.TclError as exc:
            self.skipTest(str(exc))
        self.window.withdraw()
        self.window._main_nb = ttk.Notebook(self.window)
        self.window.cfg = AppConfig()
        self.window.worker = Mock(list_jobs=lambda: [])
        self.window.report_callback_exception = self.error = Mock()
        self.enqueue = Mock(return_value="job")
        self.page = create_panel(self.window, self.enqueue)
        self.window._main_nb.add(self.page, text="Inventario")
        self.controller = self.page._inventory_controller
        self.addCleanup(self.close_window)
        self.controller.bank.set(str(self.bank))

    def close_window(self):
        import ttkbootstrap as ttk
        from ttkbootstrap.publisher import Publisher
        self.controller.close()
        self.window.update_idletasks()
        self.window.destroy()
        ttk.Style.instance = None
        Publisher.clear_subscribers()

    def wait(self, predicate):
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            self.window.update()
            if predicate():
                self.error.assert_not_called()
                return
            time.sleep(0.02)
        self.fail("interface nao atualizou")

    def test_real_ui_opens_and_queries_offline_and_exports_in_background(self):
        from ui.panels import acervo_inventory as panel
        run_inventory(self.bank, all_roots=True, mode="completo")
        self.root.rename(self.base / "desconectada")
        self.controller.refresh()
        self.wait(lambda: len(self.controller.root_tree.get_children()) == 1)
        self.controller.search()
        self.wait(lambda: len(self.controller.files_tree.get_children()) == 1)
        output = self.base / "export.csv"
        with patch.object(panel.filedialog, "asksaveasfilename", return_value=str(output)):
            self.controller.export("csv")
        self.wait(output.exists)
        self.assertIn("sha256", output.read_text(encoding="utf-8"))
        self.enqueue.assert_not_called()

    def test_ui_enqueues_new_uuid_and_resumes_recoverable_operation(self):
        self.controller.refresh()
        self.wait(lambda: len(self.controller.root_tree.get_children()) == 1)
        self.controller.root_tree.selection_set(self.root_record["id"])
        self.controller.execute()
        self.assertEqual(self.enqueue.call_args.args[0], "ACERVO_INVENTORY")
        params = self.enqueue.call_args.args[1]
        self.assertTrue(params["id_operacao"])
        cancel = threading.Event()
        cancel.set()
        run_inventory(self.bank, operation_id=params["id_operacao"], root_ids=params["ids_raizes"], mode=params["modo"], cancel=cancel)
        self.controller.history()
        self.wait(lambda: len(self.controller.history_tree.get_children()) == 1)
        self.controller.history_tree.selection_set(self.controller.history_tree.get_children()[0])
        self.controller.update_resume()
        self.assertEqual(str(self.controller.resume_button.cget("state")), "normal")
        self.controller.resume_button.invoke()
        self.assertEqual(self.enqueue.call_args.args[1]["acao"], "retomar")
        self.assertEqual(self.enqueue.call_args.args[1]["id_operacao"], params["id_operacao"])


if __name__ == "__main__":
    unittest.main()
