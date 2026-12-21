"""Inventario com progresso volatil: banco real, quedas, worker e interface."""
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import gc
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
from core.config import AppConfig
from core.jobstore import JobStore
from core.scripts_map import _args_acervo_inventory
from core.worker import Worker
from scripts.inventory import engine
from scripts.inventory.engine import run_inventory, Cancelled
from scripts.inventory.query import executions, files_page
from scripts.inventory.storage import add_root, create_inventory, connect, identifier, WriterLock
PROJECT = Path(__file__).resolve().parents[1]

class InventoryWithoutCheckpointTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root = self.base / "source"
        self.root.mkdir()
        (self.root / "a.bin").write_bytes(b"a")
        (self.root / "b.bin").write_bytes(b"b")
        self.bank = self.base / "inventory.sqlite3"
        create_inventory(self.bank, "test")
        self.root_record = add_root(self.bank, "STORAGE", self.root)

    def run_inventory(self, **options):
        return run_inventory(self.bank, all_roots=True, disable_abrupt_recovery=True, **options)

    def published(self):
        return files_page(self.bank, limit=1000)["registros"]

    def test_collection_uses_memory_and_only_publishes_at_end(self):
        statements = []
        original = engine.Collector.collect
        def collect(collector):
            collector.db.set_trace_callback(statements.append)
            return original(collector)
        def fault(stage, relative):
            with connect(self.bank) as db:
                self.assertEqual(db.execute("SELECT count(*) FROM observacoes_execucao").fetchone()[0], 0)
                if stage in ("entrada", "apos_hash", "antes_publicacao"):
                    self.assertEqual(db.execute("SELECT count(*) FROM arquivos").fetchone()[0], 0)
        with patch.object(engine.Collector, "collect", collect):
            result = self.run_inventory(batch=1, fault=fault)
        self.assertEqual(result["exit_code"], 0)
        self.assertEqual(len(self.published()), 2)
        self.assertFalse(any("UPDATE execucoes SET atualizado_em=" in sql for sql in statements))
        with connect(self.bank, writable=True) as db:
            self.assertEqual(db.execute("PRAGMA synchronous").fetchone()[0], 2)
            self.assertEqual(db.execute("PRAGMA journal_mode").fetchone()[0], "wal")

    def test_publication_failure_rolls_back_and_requires_new_operation(self):
        self.run_inventory()
        before = self.published()
        (self.root / "a.bin").write_bytes(b"changed")
        operation = identifier()
        def fault(stage, relative):
            if stage == "durante_publicacao": raise OSError("commit failure")
        self.assertEqual(self.run_inventory(mode="completo", operation_id=operation, fault=fault)["exit_code"], 1)
        self.assertEqual(self.published(), before)
        for resume in (False, True):
            with self.assertRaisesRegex(ValueError, "sem checkpoint"):
                run_inventory(self.bank, operation_id=operation, resume=resume)
        self.assertEqual(self.run_inventory(mode="completo")["exit_code"], 0)
        with connect(self.bank) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM observacoes_execucao").fetchone()[0], 0)
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0], "ok")

    def test_incremental_reuses_published_inventory_not_interrupted_progress(self):
        self.run_inventory(mode="completo")
        with patch.object(engine.Collector, "hash_file", side_effect=AssertionError("unnecessary read")):
            self.assertEqual(self.run_inventory(mode="incremental")["exit_code"], 0)
        result = self.run_inventory(mode="verificacao")
        self.assertEqual(result["exit_code"], 0)
        latest = executions(self.bank)[0]
        self.assertEqual(json.loads(latest["contadores_json"])["hashes_calculados"], 2)

    def test_old_protected_staging_is_preserved(self):
        def fail(stage, relative):
            if stage == "antes_publicacao": raise OSError("interrupted")
        old = identifier()
        run_inventory(self.bank, all_roots=True, operation_id=old, batch=1, fault=fail)
        with connect(self.bank) as db:
            before = [tuple(r) for r in db.execute("SELECT * FROM observacoes_execucao")]
        self.assertEqual(len(before), 2)
        self.run_inventory()
        with connect(self.bank) as db:
            self.assertEqual([tuple(r) for r in db.execute("SELECT * FROM observacoes_execucao")], before)

    def test_cancel_discards_memory_and_cli_refuses_resume(self):
        operation = identifier()
        def cancel(stage, relative):
            if stage == "antes_publicacao": raise Cancelled("stop")
        self.assertEqual(self.run_inventory(operation_id=operation, batch=1, fault=cancel)["exit_code"], 130)
        result = subprocess.run([sys.executable, "-B", str(PROJECT / "scripts/inventory_acervos.py"), "retomar", "--banco", str(self.bank), "--id-operacao", operation], capture_output=True, timeout=20)
        self.assertEqual(result.returncode, 1)
        self.assertIn(b"sem checkpoint", result.stderr)
        self.assertEqual(self.published(), [])
        with connect(self.bank) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM observacoes_execucao").fetchone()[0], 0)

    def test_real_crash_keeps_previous_publication_and_database_integrity(self):
        self.run_inventory()
        before = self.published()
        (self.root / "a.bin").write_bytes(b"changed")
        operation = identifier()
        code = f"""
import sys,os
sys.path.insert(0,{str(PROJECT)!r})
from scripts.inventory.engine import run_inventory
def crash(stage,relative):
    if stage=='durante_publicacao': os._exit(89)
run_inventory({str(self.bank)!r},all_roots=True,mode='completo',operation_id={operation!r},disable_abrupt_recovery=True,batch=1,fault=crash)
"""
        child = subprocess.run([sys.executable,"-B","-c",code],capture_output=True,timeout=20)
        self.assertEqual(child.returncode,89,child.stderr)
        self.assertEqual(self.published(),before)
        with connect(self.bank) as db:
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0],"ok")
            self.assertEqual(db.execute("SELECT count(*) FROM observacoes_execucao").fetchone()[0],0)
        with self.assertRaisesRegex(ValueError,"sem checkpoint"):
            run_inventory(self.bank,operation_id=operation,resume=True)
        self.assertEqual(self.run_inventory(mode="completo")["exit_code"],0)

    def test_multiple_roots_publish_occurrences_without_staging_leak(self):
        other = self.base / "other"
        other.mkdir()
        (other / "c.bin").write_bytes(b"c")
        (self.root / "ignored.tmp").write_bytes(b"ignore")
        add_root(self.bank, "SECOND", other, policy={"exclude": ["*.tmp"]})
        def deny(collector, relative):
            collector.occurrence(relative, "hash", "erro_permissao", PermissionError("denied"))
            collector.counts["erros"] += 1
            return {"status":"inacessivel","sha256":None,"origem_hash":None,"hash_calculado_em":None}
        with patch.object(engine.Collector,"hash_file",deny):
            self.assertEqual(self.run_inventory(batch=1)["exit_code"],2)
        with connect(self.bank) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM ocorrencias_execucao WHERE categoria='erro_permissao'").fetchone()[0],4)
            self.assertEqual(db.execute("SELECT count(*) FROM observacoes_execucao").fetchone()[0],0)
        self.assertEqual(len(executions(self.bank)),2)

    def test_worker_pause_then_restart_creates_new_operation(self):
        (self.root / "b.bin").write_bytes(b"b" * (4 * 1048576))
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
        store = JobStore(self.base / "jobs.json")
        worker = Worker(AppConfig(scripts_dir=str(self.scripts), premis_log=str(self.base / "premis.jsonl")), store)
        def wait(predicate):
            deadline=time.monotonic()+15
            while time.monotonic()<deadline:
                if predicate(): return
                time.sleep(.025)
            self.fail(str(store.list_jobs()))
        try:
            jid=store.add_job("ACERVO_INVENTORY",{"acao":"executar","banco":str(self.bank),"ids_raizes":[self.root_record["id"]],"disable_abrupt_recovery":True,"limite_mib_s":4,"lote":1})
            worker.start()
            reads=self.base/"reads"
            wait(lambda: reads.exists() and "b.bin" in reads.read_text())
            process=worker._process.process
            worker.pause()
            time.sleep(.2)
            before=reads.read_text()
            time.sleep(.2)
            self.assertEqual(reads.read_text(),before)
            worker.resume()
            self.assertIs(worker._process.process,process)
            worker.stop();worker.join(timeout=8)
            old=store.list_jobs()[0]["params"]["id_operacao"]
            worker.restart()
            wait(lambda: store.get_job_status(jid)=="done")
            self.assertNotEqual(store.list_jobs()[0]["params"]["id_operacao"],old)
            self.assertEqual(len(self.published()),2)
            self.assertEqual(reads.read_text().splitlines().count("a.bin"),2)
        finally:
            worker.stop();worker.join(timeout=8)
            self.assertFalse(worker.is_alive())

    def test_real_ui_flag_and_history_block_disabled_resume(self):
        import tkinter as tk
        import ttkbootstrap as ttk
        from ttkbootstrap.publisher import Publisher
        from ui.panels.acervo_inventory import InventoryPanel
        self.addCleanup(gc.collect)
        try: window=ttk.Window()
        except tk.TclError as exc: self.skipTest(str(exc))
        window.withdraw()
        window._main_nb=ttk.Notebook(window)
        window.cfg=AppConfig()
        window.worker=Mock(list_jobs=lambda:[])
        enqueue=Mock(return_value="job")
        panel=InventoryPanel(window,enqueue)
        window._main_nb.add(panel.page, text="Inventario")
        try:
            self.assertFalse(panel.disable_abrupt_recovery.get())
            panel.bank.set(str(self.bank))
            root_id=self.root_record["id"]
            panel.root_tree.insert("","end",iid=root_id)
            panel.root_tree.selection_set(root_id)
            panel.disable_abrupt_recovery.set(True)
            panel.execute()
            params=enqueue.call_args.args[1]
            self.assertTrue(params["disable_abrupt_recovery"])
            self.assertIn("--disable-abrupt-recovery",_args_acervo_inventory(params,window.cfg))
            row={"id":"row","id_operacao":identifier(),"publicado_em":None,"parametros_json":json.dumps({"disable_abrupt_recovery":True})}
            panel.history_rows={"row":row}
            panel.history_tree.insert("","end",iid="row")
            panel.history_tree.selection_set("row")
            panel.update_resume()
            self.assertEqual(str(panel.resume_button.cget("state")),"disabled")
            panel.resume()
            self.assertEqual(enqueue.call_count,1)
        finally:
            panel.close();window.destroy();ttk.Style.instance=None;Publisher.clear_subscribers()

    def test_cli_flag_and_writer_lock_remain_effective(self):
        command=[sys.executable,"-B",str(PROJECT/"scripts/inventory_acervos.py"),"executar","--banco",str(self.bank),"--todas-raizes","--disable-abrupt-recovery","--lote","1"]
        with WriterLock(self.bank):
            child=subprocess.run(command,capture_output=True,timeout=20)
            self.assertEqual(child.returncode,1)
            self.assertIn(b"escritor ativo",child.stderr)
        child=subprocess.run(command,capture_output=True,timeout=20)
        self.assertEqual(child.returncode,0,child.stderr)
        self.assertTrue(json.loads(executions(self.bank)[0]["parametros_json"])["disable_abrupt_recovery"])
        self.assertEqual(len(self.published()),2)
