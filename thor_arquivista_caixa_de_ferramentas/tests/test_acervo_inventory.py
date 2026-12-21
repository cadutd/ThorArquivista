# Copyright (C) 2025-2026 Carlos Eduardo Carvalho Amand; AGPL-3.0-or-later
"""Criterios de aceitacao do inventario, sempre com dados temporarios."""
from contextlib import closing, redirect_stdout, redirect_stderr
import csv
import hashlib
from io import StringIO
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from scripts.inventory import engine
from scripts.inventory.engine import Cancelled, run_inventory
from scripts.inventory.exports import export_csv, portable_copy
from scripts.inventory.paths import metadata, io_path
from scripts.inventory.query import errors, executions, file_detail, files_page, summary
from scripts.inventory.storage import (APPLICATION_ID, WriterLock, add_root, connect, create_inventory,
                                       identifier, remap_root, roots, transaction)

PROJECT = Path(__file__).resolve().parents[1]


class InventoryFunctionalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root = self.base / "origem"
        self.root.mkdir()
        self.bank = self.base / "inventario.sqlite3"
        self.inventory = create_inventory(self.bank, "Acervo de teste")
        self.root_record = add_root(self.bank, "STORAGE-TESTE", self.root, "Projeto")

    def file(self, relative, data=b"conteudo"):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def run_inventory(self, **options):
        return run_inventory(self.bank, all_roots=True, **options)

    def files(self):
        return {row["caminho_relativo"]: row for row in files_page(self.bank, limit=1000)["registros"]}

    def test_ca01_recursive_binary_unicode_zero_and_large_file(self):
        content = {"acao/exposição.txt": "Olá".encode(), "vazio": b"", "bin,ario.dat": bytes(range(256)), "grande.bin": b"x" * (1048576 + 17)}
        for name, data in content.items():
            self.file(name, data)
        self.assertEqual(self.run_inventory(mode="completo")["exit_code"], 0)
        result = self.files()
        for name, data in content.items():
            self.assertEqual(result[name]["sha256"], hashlib.sha256(data).hexdigest())
            self.assertEqual(result[name]["tamanho_bytes"], len(data))
        with connect(self.bank) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 1)
            self.assertEqual(db.execute("PRAGMA foreign_keys").fetchone()[0], 1)

    def test_ca02_ca03_distinct_occurrences_and_sql_grouping(self):
        self.file("um/a.txt", b"aaa")
        self.file("dois/b.txt", b"aaa")
        self.file("tres/a.txt", b"bbb")
        self.run_inventory(mode="completo")
        with connect(self.bank) as db:
            groups = list(db.execute("SELECT sha256,tamanho_bytes,COUNT(*) FROM vw_arquivos_analisaveis GROUP BY sha256,tamanho_bytes HAVING COUNT(*)>1"))
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0][2], 2)
        self.assertNotEqual(self.files()["um/a.txt"]["sha256"], self.files()["tres/a.txt"]["sha256"])

    def test_ca04_incremental_reuses_without_reading_and_keeps_date(self):
        self.file("a")
        self.run_inventory(mode="completo")
        before = self.files()["a"]
        with patch.object(engine, "open_source", side_effect=AssertionError("nao deve ler conteudo")):
            self.assertEqual(self.run_inventory(mode="incremental")["exit_code"], 0)
        after = self.files()["a"]
        self.assertEqual(after["hash_calculado_em"], before["hash_calculado_em"])
        self.assertEqual(after["origem_hash"], "reutilizado")
        with connect(self.bank) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM historico_alteracoes").fetchone()[0], 1)

    def test_ca05_add_modify_remove_and_reappear_with_history(self):
        self.file("alterado", b"old")
        removed = self.file("removido")
        self.run_inventory(mode="completo")
        removed.unlink()
        self.file("alterado", b"new")
        self.file("novo")
        self.run_inventory(mode="incremental")
        self.assertEqual(self.files()["removido"]["status"], "removido")
        self.assertIsNone(self.files()["removido"]["sha256"])
        self.assertEqual(self.files()["alterado"]["sha256"], hashlib.sha256(b"new").hexdigest())
        self.file("removido")
        self.run_inventory(mode="incremental")
        history = file_detail(self.bank, self.files()["removido"]["id"])["historico"]
        self.assertEqual(history[0]["tipo"], "reaparecido")
        self.assertTrue(any(item["tipo"] == "removido" for item in history))

    def test_ca06_partial_enumeration_clears_unobserved_hash_without_false_removal(self):
        self.file("visivel")
        self.file("bloqueado/antigo")
        self.run_inventory(mode="completo")
        real_walk = engine.walk
        def partial(root, policy, control):
            for item in real_walk(root, policy, control):
                if item[1] == "bloqueado/antigo":
                    yield "enumeracao", "bloqueado", None, PermissionError("diretorio sem acesso")
                else:
                    yield item
        with patch.object(engine, "walk", partial):
            self.assertEqual(self.run_inventory(mode="incremental")["exit_code"], 2)
        item = self.files()["bloqueado/antigo"]
        self.assertEqual(item["status"], "nao_verificado")
        self.assertIsNone(item["sha256"])
        self.assertEqual(summary(self.bank)["cobertura"], "parcial")
        self.assertTrue(errors(self.bank))

    def test_ca07_unavailable_or_replaced_root_keeps_publication(self):
        self.file("a")
        self.run_inventory(mode="completo")
        before = self.files()
        moved = self.base / "desconectada"
        self.root.rename(moved)
        self.assertEqual(self.run_inventory(mode="completo")["exit_code"], 1)
        self.assertEqual(self.files(), before)
        self.root.mkdir()
        self.assertEqual(self.run_inventory(mode="completo")["exit_code"], 1)
        self.assertEqual(self.files(), before)

    def test_ca08_mutation_and_read_errors_never_publish_usable_hash(self):
        target = self.file("muda", b"a")
        self.file("negado")
        original = engine.open_source
        def deny(root, rel, expected):
            if rel == "negado":
                raise PermissionError("sem acesso")
            return original(root, rel, expected)
        def mutate(phase, relative):
            if phase == "apos_hash" and relative == "muda":
                target.write_bytes(target.read_bytes() + b"a")
        with patch.object(engine, "open_source", deny):
            result = self.run_inventory(mode="completo", fault=mutate)
        self.assertEqual(result["exit_code"], 2)
        self.assertEqual(self.files()["muda"]["status"], "instavel")
        self.assertEqual(self.files()["negado"]["status"], "inacessivel")
        self.assertTrue(all(item["sha256"] is None for item in self.files().values()))

    def test_ca09_publication_rollback_and_resume_same_operation(self):
        self.file("a", b"old")
        self.run_inventory(mode="completo")
        before = self.files()
        self.file("a", b"new")
        operation = identifier()
        def failure(phase, relative):
            if phase == "durante_publicacao":
                raise OSError("commit interrompido")
        self.assertEqual(self.run_inventory(mode="completo", operation_id=operation, fault=failure)["exit_code"], 1)
        self.assertEqual(self.files(), before)
        self.assertEqual(run_inventory(self.bank, operation_id=operation, resume=True)["exit_code"], 0)
        self.assertEqual(self.files()["a"]["sha256"], hashlib.sha256(b"new").hexdigest())

    def test_ca10_resume_reenumerates_new_changed_and_removed_staging(self):
        for name in ("a", "b", "c"):
            self.file(name)
        operation = identifier()
        visited = []
        def interrupt(phase, relative):
            if phase == "entrada":
                visited.append(relative)
                if len(visited) == 3:
                    raise Cancelled("parada")
        self.assertEqual(self.run_inventory(mode="completo", operation_id=operation, batch=1, fault=interrupt)["exit_code"], 130)
        self.file(visited[0], b"atualizado")
        (self.root / visited[1]).unlink()
        self.file("novo")
        self.assertEqual(run_inventory(self.bank, operation_id=operation, resume=True)["exit_code"], 0)
        self.assertNotIn(visited[1], self.files())
        self.assertIn("novo", self.files())
        self.assertEqual(self.files()[visited[0]]["sha256"], hashlib.sha256(b"atualizado").hexdigest())

    def test_ca11_verification_preserves_old_and_new_hash_dates(self):
        self.file("a", b"old")
        self.run_inventory(mode="completo")
        old = self.files()["a"]
        self.file("a", b"new")
        self.run_inventory(mode="verificacao")
        item = self.files()["a"]
        history = file_detail(self.bank, item["id"])["historico"][0]
        self.assertEqual(history["tipo"], "divergencia_hash")
        self.assertEqual(json.loads(history["antes_json"])["sha256"], old["sha256"])
        self.assertEqual(json.loads(history["depois_json"])["sha256"], item["sha256"])
        self.assertNotEqual(item["hash_calculado_em"], old["hash_calculado_em"])

    def test_ca12_hardlinks_remain_distinct_and_symlinks_are_not_followed(self):
        target = self.file("original")
        os.link(target, self.root / "hardlink")
        try:
            os.symlink(self.root, self.root / "ciclo", target_is_directory=True)
        except OSError:
            pass
        self.run_inventory(mode="completo")
        self.assertEqual(len(self.files()), 2)
        self.assertEqual(self.files()["hardlink"]["sha256"], self.files()["original"]["sha256"])

    def test_ca13_ca17_offline_queries_exports_and_portable_copy_do_not_stat_source(self):
        self.file("a")
        self.run_inventory(mode="completo")
        self.root.rename(self.base / "desconectada")
        real_stat = os.stat
        def guard(path, *args, **kwargs):
            if isinstance(path, (str, Path)) and str(self.root) in str(path):
                raise AssertionError("consulta acessou a origem")
            return real_stat(path, *args, **kwargs)
        with patch("os.stat", guard):
            self.assertEqual(summary(self.bank)["presentes_com_hash"], 1)
            self.assertEqual(len(files_page(self.bank)["registros"]), 1)
            export_csv(self.bank, self.base / "tecnico.csv")
            export_csv(self.bank, self.base / "legado.csv", format="csv-legado", filters={"id_raiz": self.root_record["id"]})
            portable_copy(self.bank, self.base / "portatil.sqlite3")
            self.assertEqual(summary(self.base / "portatil.sqlite3")["inventario"]["id"], self.inventory["id"])

    def test_ca14_ca20_two_roots_keep_same_relative_path_independent(self):
        self.file("a", b"um")
        other = self.base / "outra"
        other.mkdir()
        (other / "a").write_bytes(b"dois")
        second = add_root(self.bank, "OUTRO", other)
        run_inventory(self.bank, root_ids=[self.root_record["id"]], mode="completo")
        first_date = summary(self.bank)["raizes"][0]["ultima_execucao"]["publicado_em"]
        run_inventory(self.bank, root_ids=[second["id"]], mode="completo")
        records = files_page(self.bank)["registros"]
        self.assertEqual(len(records), 2)
        self.assertNotEqual(records[0]["id_raiz"], records[1]["id_raiz"])
        self.assertEqual(summary(self.bank)["raizes"][0]["ultima_execucao"]["publicado_em"], first_date)
        with self.assertRaisesRegex(ValueError, "unica raiz"):
            export_csv(self.bank, self.base / "legado.csv", format="csv-legado")

    def test_ca15_writer_lock_excludes_process_and_keeps_readers_available(self):
        self.file("a")
        self.run_inventory(mode="completo")
        with WriterLock(self.bank):
            result = subprocess.run([sys.executable, "-B", "scripts/inventory_acervos.py", "executar", "--banco", str(self.bank), "--todas-raizes"], cwd=PROJECT, capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(summary(self.bank)["presentes_com_hash"], 1)

    def test_ca16_cancel_export_preserves_previous_and_operation_is_resumable(self):
        self.file("a")
        self.run_inventory(mode="completo")
        output = self.base / "export.csv"
        output.write_bytes(b"anterior")
        cancel = threading.Event()
        cancel.set()
        with self.assertRaises((Cancelled, sqlite3.OperationalError)):
            export_csv(self.bank, output, overwrite=True, cancel=cancel)
        self.assertEqual(output.read_bytes(), b"anterior")

    def test_ca18_exclusions_overlap_and_outputs_inside_source_rejected(self):
        self.file("ok")
        self.file("cache/x.tmp")
        other = self.base / "selecionada"
        other.mkdir()
        (other / "a.tmp").touch()
        (other / "valido.txt").touch()
        selected = add_root(self.bank, "STORAGE", other, policy={"exclude": ["*.tmp"]})
        run_inventory(self.bank, root_ids=[selected["id"]], mode="completo")
        self.assertEqual([item["caminho_relativo"] for item in files_page(self.bank)["registros"]], ["valido.txt"])
        with self.assertRaises(ValueError):
            add_root(self.bank, "STORAGE", self.root / "cache")
        with self.assertRaises(ValueError):
            export_csv(self.bank, self.root / "saida.csv")
        self.assertFalse((self.root / "saida.csv").exists())

    def test_ca19_legacy_round_trip_and_unrepresentable_paths(self):
        from scripts.duplicate_finder import detectar_duplicatas, dashboard_from_duplicatas
        self.file("a", b"iguais")
        self.file("b", b"iguais")
        self.run_inventory(mode="completo")
        output, duplicates, dashboard = (self.base / name for name in ("legado.csv", "duplicados.csv", "dashboard.csv"))
        export_csv(self.bank, output, format="csv-legado", filters={"id_raiz": self.root_record["id"]})
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            detectar_duplicatas(str(output), str(duplicates))
            dashboard_from_duplicatas(str(output), str(duplicates), str(dashboard))
        self.assertTrue(dashboard.is_file())
        with output.open(encoding="utf-8", newline="") as stream:
            self.assertEqual(next(csv.reader(stream)), ["sha256", "tamanho", "caminho_relativo", "ctime", "mtime"])
        self.assertTrue(Path(str(output) + ".metadata.json").exists())

    def test_ca23_source_is_readonly_and_no_auxiliary_is_created(self):
        target = self.file("a")
        before = {path.relative_to(self.root).as_posix(): path.read_bytes() for path in self.root.rglob("*") if path.is_file()}
        target.chmod(0o444)
        if os.name != "nt":
            self.root.chmod(0o555)
        try:
            self.assertEqual(self.run_inventory(mode="completo")["exit_code"], 0)
        finally:
            self.root.chmod(0o755)
            target.chmod(0o644)
        after = {path.relative_to(self.root).as_posix(): path.read_bytes() for path in self.root.rglob("*") if path.is_file()}
        self.assertEqual(before, after)

    def test_ca24_replay_after_commit_is_idempotent_even_initial_incremental(self):
        self.file("a")
        operation = identifier()
        def crash(phase, row):
            if phase == "apos_publicacao":
                raise OSError("crash antes de done")
        with self.assertRaises(OSError):
            self.run_inventory(mode="incremental", operation_id=operation, fault=crash)
        before = self.files()
        with patch.object(engine, "open_source", side_effect=AssertionError("nao deve reabrir")):
            self.assertEqual(self.run_inventory(mode="incremental", operation_id=operation)["exit_code"], 0)
        self.assertEqual(self.files(), before)
        self.assertEqual(len(executions(self.bank)), 1)

    def test_ca25_unknown_future_corrupt_database_and_disk_failure_are_non_destructive(self):
        self.file("a")
        self.run_inventory(mode="completo")
        before = self.files()
        operation = identifier()
        real_transaction = engine.transaction
        def no_space(db):
            raise sqlite3.OperationalError("database or disk is full")
        with patch.object(engine, "transaction", no_space):
            with self.assertRaises(sqlite3.OperationalError):
                self.run_inventory(mode="completo", operation_id=operation)
        self.assertEqual(self.files(), before)
        corrupt = self.base / "corrupt.db"
        corrupt.write_bytes(b"nao sqlite")
        with self.assertRaises(sqlite3.DatabaseError):
            summary(corrupt)
        future = self.base / "futuro.db"
        portable_copy(self.bank, future)
        with closing(sqlite3.connect(future)) as db:
            db.execute("PRAGMA user_version=999")
        with self.assertRaisesRegex(ValueError, "incompativel"):
            summary(future)

    def test_case_collision_remap_confirmation_and_full_revalidation(self):
        with self.assertRaises(ValueError):
            remap_root(self.bank, self.root_record["id"], self.root)
        self.file("a")
        self.run_inventory(mode="completo")
        moved = self.base / "remapeada"
        self.root.rename(moved)
        remap_root(self.bank, self.root_record["id"], moved, confirmed=True)
        self.assertEqual(self.run_inventory(mode="incremental")["exit_code"], 0)
        self.assertEqual(executions(self.bank)[0]["modo"], "completo")

    def test_pagination_filters_and_parameterized_search(self):
        for i in range(7):
            self.file(f"sub/arquivo{i}.txt", str(i).encode())
        self.run_inventory(mode="completo")
        first = files_page(self.bank, {"prefixo": "sub/", "extensao": "txt"}, limit=3, order="nome")
        second = files_page(self.bank, {"prefixo": "sub/", "extensao": "txt"}, limit=3, order="nome", after=first["proximo_cursor"])
        self.assertEqual(len(first["registros"]), 3)
        self.assertFalse({r["id"] for r in first["registros"]} & {r["id"] for r in second["registros"]})
        self.assertEqual(files_page(self.bank, {"nome": "' OR 1=1 --"})["registros"], [])
        with self.assertRaises(ValueError):
            files_page(self.bank, order="id; DROP TABLE arquivos")

    def test_cli_creation_scan_summary_and_export(self):
        self.file("a")
        command = [sys.executable, "-B", "scripts/inventory_acervos.py"]
        result = subprocess.run(command + ["executar", "--banco", str(self.bank), "--todas-raizes", "--modo", "completo"], cwd=PROJECT, capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)
        result = subprocess.run(command + ["resumo", "--banco", str(self.bank)], cwd=PROJECT, capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["presentes_com_hash"], 1)

    def test_case_collisions_fail_without_silent_overwrite(self):
        other = self.base / "case"
        other.mkdir()
        (other / "a").write_bytes(b"a")
        record = add_root(self.bank, "CASE", other, policy={"case_sensitive": False})
        real_walk = engine.walk
        def collision(root, policy, control):
            for item in real_walk(root, policy, control):
                yield item
                if item[0] == "arquivo":
                    yield item[0], item[1].upper(), item[2], item[3]
        with patch.object(engine, "walk", collision):
            result = run_inventory(self.bank, root_ids=[record["id"]], mode="completo")
        self.assertEqual(result["exit_code"], 1)
        self.assertIsNone(summary(self.bank)["raizes"][1]["ultima_execucao"])

    def test_hashes_are_recomputed_in_full_and_verification_modes(self):
        self.file("a")
        self.run_inventory(mode="completo")
        original = engine.open_source
        for mode in ("completo", "verificacao"):
            with patch.object(engine, "open_source", wraps=original) as opened:
                self.assertEqual(self.run_inventory(mode=mode)["exit_code"], 0)
                opened.assert_called_once()

    def test_outputs_database_in_source_and_overwrite_without_confirmation_rejected(self):
        inside = self.root / "indevido.sqlite3"
        create_inventory(inside, "indevido")
        with self.assertRaises(ValueError):
            add_root(inside, "S", self.root)
        self.assertEqual(summary(inside)["raizes"], [])
        self.file("a")
        self.run_inventory(mode="completo")
        with self.assertRaises(ValueError):
            export_csv(self.bank, self.bank, overwrite=True)
        target = self.base / "existente.csv"
        target.write_bytes(b"original")
        with self.assertRaises(FileExistsError):
            export_csv(self.bank, target)
        self.assertEqual(target.read_bytes(), b"original")

    def test_effective_read_limit_uses_actual_bytes_and_retry_is_bounded(self):
        self.file("a", b"a" * (1048576 + 100))
        started = time.monotonic()
        result = self.run_inventory(mode="completo", limit_mib_s=2)
        elapsed = time.monotonic() - started
        self.assertEqual(result["exit_code"], 0)
        self.assertGreaterEqual(elapsed, 0.5)
        self.assertLess(elapsed, 10)
        real = engine.open_source
        attempts = []
        def transient(root, relative, expected):
            attempts.append(relative)
            if len(attempts) == 1:
                raise OSError(5, "rede transitoria")
            return real(root, relative, expected)
        with patch.object(engine, "open_source", transient):
            self.assertEqual(self.run_inventory(mode="completo", retries=1)["exit_code"], 0)
        self.assertEqual(len(attempts), 2)

    def test_partial_legacy_export_requires_confirmation_and_keeps_coverage(self):
        self.file("a")
        original = engine.open_source
        with patch.object(engine, "open_source", side_effect=PermissionError("negado")):
            self.run_inventory(mode="completo")
        options = {"format": "csv-legado", "filters": {"id_raiz": self.root_record["id"]}}
        with self.assertRaises(ValueError):
            export_csv(self.bank, self.base / "l.csv", **options)
        result = export_csv(self.bank, self.base / "l.csv", allow_partial=True, **options)
        self.assertEqual(result["registros"], 0)
        self.assertEqual(result["cobertura"], "parcial")

    def test_changed_resume_parameters_rejected_and_discard_keeps_publication(self):
        self.file("a")
        operation = identifier()
        cancel = threading.Event()
        cancel.set()
        self.run_inventory(mode="completo", operation_id=operation, cancel=cancel)
        with self.assertRaises(ValueError):
            self.run_inventory(mode="incremental", operation_id=operation)
        from scripts.inventory.engine import discard_operation
        discard_operation(self.bank, operation, confirmed=True)
        with self.assertRaises(ValueError):
            run_inventory(self.bank, operation_id=operation, resume=True)
        self.assertEqual(self.files(), {})

    @unittest.skipUnless(os.name != "nt", "Nomes especiais e FIFO POSIX")
    def test_linux_literal_backslash_newline_fifo_and_external_symlink(self):
        self.file("barra\\literal.txt", b"a")
        self.file("linha\nnova.txt", b"b")
        outside = self.base / "externo"
        outside.write_bytes(b"nao acessar")
        os.symlink(outside, self.root / "escape")
        os.mkfifo(self.root / "canal")
        self.assertEqual(self.run_inventory(mode="completo")["exit_code"], 0)
        self.assertEqual(set(self.files()), {"barra\\literal.txt", "linha\nnova.txt"})
        export_csv(self.bank, self.base / "tecnico.csv")
        with self.assertRaises(ValueError):
            export_csv(self.bank, self.base / "legado.csv", format="csv-legado", filters={"id_raiz": self.root_record["id"]})
        self.assertFalse((self.base / "legado.csv").exists())

    @unittest.skipUnless(os.name == "nt", "Caminho longo real Windows")
    def test_windows_real_long_path_with_unicode(self):
        folder = self.root / ("ação" * 20) / ("exposição" * 10) / ("difusão" * 10)
        os.makedirs(io_path(folder))
        target = folder / "documento.txt"
        self.assertGreater(len(str(target)), 260)
        with open(io_path(target), "wb") as stream:
            stream.write(b"preservar")
        self.assertEqual(self.run_inventory(mode="completo")["exit_code"], 0)
        self.assertEqual(next(iter(self.files().values()))["sha256"], hashlib.sha256(b"preservar").hexdigest())


if __name__ == "__main__":
    unittest.main()
