"""Comparacao offline por hash, relatorio atomico, Worker e Tk reais."""
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import gc
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from core.config import AppConfig
from core.jobstore import JobStore
from core.scripts_map import get_scripts_map
from core.worker import Worker
from scripts import compare_manifests as comparison
from scripts.manifest_checkpoint import ManifestCheckpoint
from ui.panels import compare_manifests as panel

ROOT = Path(__file__).resolve().parents[1]


class CompareManifestTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.a, self.b = self.base / "a.txt", self.base / "b.txt"
        self.report = self.base / "relatório-日本語.txt"
        self.h = [hashlib.sha256(str(i).encode()).hexdigest() for i in range(5)]
        self.write(self.a, [("original.txt", 0), ("dup-a.txt", 0), ("only-a.txt", 1), ("same-name.txt", 2)])
        self.write(self.b, [("renamed.txt", 0), ("new.txt", 3), ("dup-b.txt", 3), ("same-name.txt", 4)])

    def write(self, path, rows):
        path.write_text("".join(f"{self.h[index]}  {name}\n" for name, index in rows), encoding="utf-8")

    def cli(self, *flags, rc=0):
        result = subprocess.run([sys.executable, "-B", str(ROOT / "scripts/compare_manifests.py"),
            "--manifesto-a", str(self.a), "--manifesto-b", str(self.b), "--relatorio", str(self.report), *flags],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
        self.assertEqual(result.returncode, rc, result.stdout + result.stderr)
        return result

    def test_requested_counts_and_b_absence_use_content_not_paths(self):
        original = self.a.read_bytes(), self.b.read_bytes()
        result = self.cli()
        text = self.report.read_text(encoding="utf-8")
        for field in ("Total de arquivos no manifesto A: 4", "Total de arquivos no manifesto B: 4",
                "Total de arquivos no manifesto B que não existem no manifesto A: 3",
                "Total de arquivos no manifesto A que não existem no manifesto B: 2",
                "Total de duplicatas encontradas no manifesto A: 1", "Total de duplicatas encontradas no manifesto B: 1"):
            self.assertIn(field, text)
            self.assertIn(field, result.stdout)
        listing = text.split("=== Arquivos no manifesto B que não existem no manifesto A (3) ===")[1]
        self.assertNotIn("renamed.txt", listing)
        for name in ("new.txt", "dup-b.txt", "same-name.txt"):
            self.assertIn(name, listing)
        self.assertEqual((self.a.read_bytes(), self.b.read_bytes()), original)
        self.assertFalse(list(self.base.glob("*.sqlite3*")))

    def test_duplicate_lists_are_independent_and_off_by_default(self):
        for enabled_a, enabled_b in ((False, False), (True, False), (False, True), (True, True)):
            with self.subTest(a=enabled_a, b=enabled_b):
                flags = (["--listar-duplicatas-a"] if enabled_a else []) + (["--listar-duplicatas-b"] if enabled_b else [])
                self.cli(*flags)
                text = self.report.read_text(encoding="utf-8")
                self.assertEqual("=== Listagem de duplicatas do manifesto A ===" in text, enabled_a)
                self.assertEqual("=== Listagem de duplicatas do manifesto B ===" in text, enabled_b)
                self.assertIn("Total de duplicatas encontradas no manifesto A: 1", text)
                if enabled_a:
                    self.assertIn("  original.txt", text)
                    self.assertIn("  dup-a.txt", text)
                if enabled_b:
                    self.assertIn("  dup-b.txt", text)
                    self.assertIn("  new.txt", text)

    def test_duplicate_count_is_excess_copies_and_repeated_rows_are_not_files(self):
        self.write(self.a, [("one", 0), ("two", 0), ("three", 0), ("one", 0), ("four", 1)])
        self.cli("--listar-duplicatas-a")
        text = self.report.read_text(encoding="utf-8")
        self.assertIn("Total de arquivos no manifesto A: 4", text)
        self.assertIn("Total de duplicatas encontradas no manifesto A: 2", text)
        self.assertIn("Grupos de duplicatas no manifesto A: 1", text)
        self.assertIn("Arquivos em grupos de duplicatas no manifesto A: 3", text)
        self.assertIn("Linhas repetidas do mesmo caminho ignoradas em A: 1", text)

    def test_empty_bom_comments_and_checksum_syntax_without_originals(self):
        self.a.write_text("\ufeff# empty\n\n", encoding="utf-8")
        self.b.write_text(f"\ufeff# header\n{self.h[0].upper()}  ./sub/ação com espaços.txt\n{self.h[0]} *other.bin\n{self.h[1]}\tfolder\\file.txt\n", encoding="utf-8")
        a, b, only_b, only_a = comparison.compare_manifests(self.a, self.b)
        self.assertEqual(len(a.entries), 0)
        self.assertEqual(set(b.entries), {"sub/ação com espaços.txt", "other.bin", "folder/file.txt"})
        self.assertEqual((len(only_b), len(only_a), b.duplicate_count), (3, 0, 1))
        self.assertFalse((self.base / "sub").exists())
        self.cli()
        self.b.write_text("", encoding="utf-8")
        self.cli("--listar-duplicatas-a", "--listar-duplicatas-b")
        self.assertIn("Nenhuma duplicata encontrada", self.report.read_text(encoding="utf-8"))

    def test_malformed_conflicting_and_mixed_hash_rows_preserve_previous_report(self):
        self.report.write_text("previous")
        for content in ("invalid row\n", f"{self.h[0]}  path\n{self.h[1]}  path\n", f"{self.h[0]}  one\n{'a'*32}  two\n"):
            self.a.write_text(content)
            self.cli(rc=2)
            self.assertEqual(self.report.read_text(), "previous")
            self.assertEqual(self.a.read_text(), content)

    def test_incompatible_algorithms_are_rejected_even_when_digest_lengths_match(self):
        a = self.base / "manifest-sha256.txt"
        b = self.base / "manifest-blake2s.txt"
        a.write_bytes(self.a.read_bytes())
        b.write_bytes(self.b.read_bytes())
        with self.assertRaisesRegex(ValueError, "mesmo algoritmo"):
            comparison.compare_manifests(a, b)
        self.a.write_text("a"*32 + "  file\n")
        self.cli(rc=2)

    def test_report_and_auxiliaries_cannot_overwrite_inputs(self):
        original = self.a.read_bytes(), self.b.read_bytes()
        for destination in (self.a, self.base / "input", self.base / "lock-input"):
            source = self.a
            if destination != self.a:
                source = Path(str(destination) + (".partial" if destination.name == "input" else ".lock"))
                source.write_bytes(self.a.read_bytes())
            with self.assertRaisesRegex(ValueError, "substituir"):
                comparison.run_comparison(source, self.b, destination)
        hardlink = self.base / "hardlink-report"
        try:
            os.link(self.a, hardlink)
        except OSError:
            pass  # Path/auxiliary guards above still run on filesystems without hardlinks.
        else:
            with self.assertRaisesRegex(ValueError, "substituir"):
                comparison.run_comparison(self.a, self.b, hardlink)
        self.assertEqual((self.a.read_bytes(), self.b.read_bytes()), original)

    def test_publication_failure_or_changed_input_preserves_previous_report(self):
        self.report.write_text("previous")
        with patch.object(comparison.os, "fsync", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                comparison.run_comparison(self.a, self.b, self.report)
        self.assertEqual(self.report.read_text(), "previous")
        original = comparison.os.fsync
        def changed(fd):
            original(fd)
            with self.a.open("a") as stream:
                stream.write("# changed\n")
        with patch.object(comparison.os, "fsync", changed):
            with self.assertRaisesRegex(RuntimeError, "alterado"):
                comparison.run_comparison(self.a, self.b, self.report)
        self.assertEqual(self.report.read_text(), "previous")

    def test_real_output_lock_rejects_concurrent_execution(self):
        self.report.write_text("previous")
        with ManifestCheckpoint(self.report, {}, resume=False, enabled=False):
            result = self.cli(rc=2)
        self.assertIn("ativa", result.stderr)
        self.assertEqual(self.report.read_text(), "previous")

    def test_real_worker_creates_report_and_logs_comparison_event(self):
        store = JobStore(self.base / "jobs.json")
        cfg = AppConfig(scripts_dir=str(ROOT / "scripts"), premis_log=str(self.base / "premis.jsonl"))
        worker = Worker(cfg, store)
        try:
            jid, report = panel._enqueue_comparison(SimpleNamespace(worker=worker), store.add_job,
                {"manifesto_a": str(self.a), "manifesto_b": str(self.b), "report_file": str(self.report),
                 "list_duplicates_a": False, "list_duplicates_b": True})
            worker.start()
            deadline = time.monotonic() + 12
            while time.monotonic() < deadline and store.get_job_status(jid) not in ("done", "error"):
                time.sleep(.025)
            self.assertEqual(store.get_job_status(jid), "done", store.get_logs(jid))
            self.assertIn("Listagem de duplicatas do manifesto B", report.read_text(encoding="utf-8"))
            logs = "\n".join(row["msg"] for row in store.get_logs(jid))
            self.assertIn("Total de duplicatas encontradas no manifesto A: 1", logs)
            events = [json.loads(line) for line in Path(cfg.premis_log).read_text(encoding="utf-8").splitlines()]
            self.assertEqual(events[-1]["eventType"], "manifest comparison")
            self.assertEqual(events[-1]["linkingObjectIdentifier"], str(self.report))
        finally:
            worker.stop()
            worker.join(timeout=8)
            self.assertFalse(worker.is_alive())

    def test_real_screen_defaults_flags_off_and_reaches_cli_and_report_popup(self):
        import tkinter as tk
        import ttkbootstrap as ttk
        from ttkbootstrap.publisher import Publisher
        self.addCleanup(gc.collect)
        try:
            window = ttk.Window()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        window.withdraw()
        window._main_nb = ttk.Notebook(window)
        window.worker = Mock(list_jobs=lambda: [])
        enqueue = Mock(return_value="job")
        page = panel.create_panel(window, enqueue)
        window._main_nb.add(page, text="Comparar manifestos")
        def descend(widget):
            for child in widget.winfo_children():
                yield child
                yield from descend(child)
        try:
            widgets = list(descend(page))
            entries = [widget for widget in widgets if isinstance(widget, ttk.Entry)]
            for entry, value in zip(entries, (self.a, self.b, self.report)):
                entry.insert(0, str(value))
            options = [widget for widget in widgets if isinstance(widget, ttk.Checkbutton)]
            self.assertEqual(len(options), 2)
            self.assertTrue(all(not window.getvar(option.cget("variable")) for option in options))
            buttons = {str(widget.cget("text")): widget for widget in widgets if isinstance(widget, ttk.Button)}
            buttons["Executar"].invoke()
            params = enqueue.call_args.args[1]
            self.assertFalse(params["list_duplicates_a"])
            self.assertFalse(params["list_duplicates_b"])
            options[0].invoke()
            buttons["Executar"].invoke()
            params = enqueue.call_args.args[1]
            _, builder = get_scripts_map()["COMPARE_MANIFESTS"]
            self.assertIn("--listar-duplicatas-a", builder(params, AppConfig()))
            self.assertNotIn("--listar-duplicatas-b", builder(params, AppConfig()))
            self.cli()
            buttons["Ver relatório"].invoke()
            popups = [widget for widget in page.winfo_children() if isinstance(widget, tk.Toplevel)]
            self.assertEqual(len(popups), 1)
            texts = [widget for widget in descend(popups[0]) if isinstance(widget, tk.Text)]
            self.assertIn("Total de arquivos no manifesto A: 4", texts[0].get("1.0", "end"))
            self.assertEqual(str(texts[0].cget("state")), "disabled")
        finally:
            window.destroy()
            ttk.Style.instance = None
            Publisher.clear_subscribers()

    def test_real_menu_opens_new_comparison_tab(self):
        import tkinter as tk
        import ttkbootstrap as ttk
        from ttkbootstrap.publisher import Publisher
        from ui.main_window import MainApp
        self.addCleanup(gc.collect)
        cfg = AppConfig(scripts_dir=str(ROOT / "scripts"), jobstore_path=str(self.base / "menu-jobs.json"),
            premis_log=str(self.base / "menu-premis.jsonl"))
        app = None
        try:
            app = MainApp(cfg)
            app.withdraw()
            menubar = app.nametowidget(app.cget("menu"))
            tasks = app.nametowidget(menubar.entrycget(0, "menu"))
            tasks.invoke("Comparar manifestos")
            self.assertEqual(app._main_nb.tab(app._main_nb.select(), "text"), "Comparar manifestos")
            self.assertEqual(app.worker.list_jobs(), [])
        finally:
            if app is not None:
                app.destroy()
            ttk.Style.instance = None
            Publisher.clear_subscribers()

    def test_default_report_same_manifest_and_duplicate_job_validation(self):
        expected = comparison.default_report_path(self.b)
        worker = Mock(list_jobs=lambda: [])
        enqueue = Mock(return_value="job")
        params = {"manifesto_a": str(self.a), "manifesto_b": str(self.b)}
        jid, destination = panel._enqueue_comparison(SimpleNamespace(worker=worker), enqueue, params)
        self.assertEqual((jid, destination), ("job", expected))
        payload = enqueue.call_args.args[1]
        _, builder = get_scripts_map()["COMPARE_MANIFESTS"]
        self.assertNotIn("--listar-duplicatas-a", builder(payload, AppConfig()))
        self.assertNotIn("--listar-duplicatas-b", builder(payload, AppConfig()))
        worker.list_jobs = lambda: [{"job_type":"COMPARE_MANIFESTS","status":"pending","params":payload}]
        with self.assertRaisesRegex(ValueError,"ativo"):
            panel._enqueue_comparison(SimpleNamespace(worker=worker), enqueue, params)
        for method in (lambda: builder(dict(payload,list_duplicates_a="false"),AppConfig()),
                lambda: comparison.run_comparison(self.a,self.b,list_duplicates_a="false")):
            with self.assertRaisesRegex(ValueError,"booleanas"):
                method()
        report, summary = comparison.run_comparison(self.a, self.a)
        self.assertTrue(report.is_file())
        self.assertIn("Total de arquivos no manifesto B que não existem no manifesto A: 0",summary)
        self.assertIn("Total de arquivos no manifesto A que não existem no manifesto B: 0",summary)

    def test_complete_source_manifest_json_compares_with_text_and_rejects_bad_schema(self):
        source = self.base / "snapshot.source-manifest.json"
        source.write_text(json.dumps({"version":1,"algorithm":"sha256","entries":{
            "different/root.txt":{"digest":self.h[0],"signature":[1,2,3,4,5]}}}),encoding="utf-8")
        a,b,only_b,only_a = comparison.compare_manifests(source,self.b)
        self.assertEqual(len(a.entries),1)
        self.assertEqual(len(only_b),3)
        self.assertEqual(only_a,[])
        self.assertEqual(a.algorithm,"sha256")
        for data in ({"version":2,"algorithm":"sha256","entries":{}},
                     {"version":1,"algorithm":"unknown","entries":{}},
                     {"version":1,"algorithm":"sha256","entries":{"bad":{"digest":"not hex"}}}):
            source.write_text(json.dumps(data),encoding="utf-8")
            with self.assertRaises(ValueError):
                comparison.compare_manifests(source,self.b)
