# Copyright (C) 2025-2026 Carlos Eduardo Carvalho Amand; AGPL-3.0-or-later
"""Benchmark reproduzivel: SQLite sintetico + coleta real, sem acervo de producao."""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import platform
import sys
import tempfile
import time
import tracemalloc

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.inventory.engine import FILE_COLUMNS, run_inventory
from scripts.inventory.exports import export_csv
from scripts.inventory.query import files_page
from scripts.inventory.storage import add_root, connect, create_inventory, now, transaction


def peak_process_bytes():
    if os.name != "nt":
        import resource
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
    from ctypes import wintypes
    class Memory(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                    ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]
    kernel = ctypes.WinDLL("kernel32")
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    psapi = ctypes.WinDLL("psapi")
    psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(Memory), wintypes.DWORD]
    data = Memory()
    data.cb = ctypes.sizeof(data)
    if not psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(data), data.cb):
        raise ctypes.WinError()
    return data.PeakWorkingSetSize


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registros", type=int, default=1_000_000)
    parser.add_argument("--saida", type=Path, default=ROOT / "tests/reports/inventory_benchmark.json")
    args = parser.parse_args()
    if args.registros < 1:
        parser.error("registros deve ser positivo")
    tracemalloc.start()
    report = {"ambiente": platform.platform(), "python": sys.version, "data_utc": now(), "registros_sinteticos": args.registros,
              "observacao": "Dados sinteticos nao representam leitura de um acervo. Teste real usa somente arquivos temporarios locais."}
    with tempfile.TemporaryDirectory() as temporary:
        base = Path(temporary)
        source = base / "sintetico"
        source.mkdir()
        bank = base / "sintetico.sqlite3"
        create_inventory(bank, "Benchmark sintetico", "Ocorrencias artificiais para medir SQLite; nao e evidencia de conteudo coletado.")
        root = add_root(bank, "SINTETICO", source)
        run_inventory(bank, all_roots=True, mode="completo")
        started = time.perf_counter()
        print("[INFO] Inserindo registros sinteticos", flush=True)
        with connect(bank, writable=True) as db:
            execution = db.execute("SELECT id_ultima_publicacao FROM raizes").fetchone()[0]
            stamp = now()
            hashes = [hashlib.sha256(str(index).encode()).hexdigest() for index in range(1000)]
            sql = f"INSERT INTO arquivos({','.join(FILE_COLUMNS)}) VALUES ({','.join('?' for _ in FILE_COLUMNS)})"
            for start in range(0, args.registros, 5000):
                rows = []
                for index in range(start, min(start + 5000, args.registros)):
                    directory, name = f"projeto_{index//1000:04}", f"arquivo_{index:08}.bin"
                    relative = directory + "/" + name
                    rows.append((root["id"], relative, relative, directory, name, "bin", (index % 1000 + 1) * 128,
                                 None, None, None, None, None, None, hashes[index % 1000], "calculado", stamp, stamp, stamp, execution, "presente"))
                with transaction(db):
                    db.executemany(sql, rows)
        report["insercao_s"] = time.perf_counter() - started
        report["sqlite_bytes"] = bank.stat().st_size
        print("[INFO] Consultando agrupamento e pagina", flush=True)
        grouping = "SELECT sha256,tamanho_bytes,COUNT(*) AS ocorrencias FROM vw_arquivos_analisaveis GROUP BY sha256,tamanho_bytes HAVING COUNT(*)>1"
        started = time.perf_counter()
        with connect(bank) as db:
            report["grupos"] = sum(1 for _ in db.execute(grouping))
            report["plano_sql"] = [list(row) for row in db.execute("EXPLAIN QUERY PLAN " + grouping)]
        report["agrupamento_s"] = time.perf_counter() - started
        started = time.perf_counter()
        page = files_page(bank)
        following = files_page(bank, after=page["proximo_cursor"])
        report["duas_paginas_s"] = time.perf_counter() - started
        report["tamanhos_paginas"] = [len(page["registros"]), len(following["registros"])]
        print("[INFO] Exportando CSV em streaming", flush=True)
        started = time.perf_counter()
        exported = export_csv(bank, base / "milhao.csv")
        report["exportacao_s"] = time.perf_counter() - started
        report["registros_exportados"] = exported["registros"]
        report["csv_bytes"] = (base / "milhao.csv").stat().st_size
        report["pico_python_sintetico_bytes"] = tracemalloc.get_traced_memory()[1]
        report["pico_processo_bytes"] = peak_process_bytes()
        print("[INFO] Coleta real temporaria: pequenos + arquivo maior que bloco", flush=True)
        actual = base / "origem_real"
        actual.mkdir()
        small_count = 2000
        for index in range(small_count):
            directory = actual / f"projeto_{index//100}"
            directory.mkdir(exist_ok=True)
            (directory / f"documento_{index}.txt").write_bytes(b"a" * 1024)
        (actual / "grande.bin").write_bytes(b"b" * (8 * 1048576))
        real_bank = base / "coleta.sqlite3"
        create_inventory(real_bank, "Benchmark de coleta real")
        add_root(real_bank, "TEMPORARIO", actual)
        for name, limit in (("sem_limite", 0), ("limite_2_mib_s", 2)):
            started = time.perf_counter()
            result = run_inventory(real_bank, all_roots=True, mode="completo", limit_mib_s=limit)
            elapsed = time.perf_counter() - started
            if result["exit_code"]:
                raise RuntimeError("Coleta real do benchmark falhou.")
            total_bytes = small_count * 1024 + 8 * 1048576
            report[name] = {"arquivos": small_count + 1, "bytes": total_bytes, "duracao_s": elapsed,
                            "arquivos_s": (small_count + 1) / elapsed, "mib_s": total_bytes / 1048576 / elapsed}
        report["pico_python_total_bytes"] = tracemalloc.get_traced_memory()[1]
        report["pico_processo_bytes"] = peak_process_bytes()
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    args.saida.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
