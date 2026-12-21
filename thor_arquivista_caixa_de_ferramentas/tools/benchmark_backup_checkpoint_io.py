# Thor Arquivista - Copyright (C) 2025-2026 Carlos Eduardo Carvalho Amand
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Mede bytes logicos de metadados em backup temporario, nunca desgaste NAND."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import argparse
import json
from pathlib import Path
import platform
import sys
import tempfile
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from scripts import backup_plan as module, backup_runtime as runtime


def benchmark(files=200):
    with tempfile.TemporaryDirectory() as temporary:
        base = Path(temporary)
        source = base / "source"
        source.mkdir()
        for index in range(files):
            (source / f"{index:04}.txt").write_bytes(b"x" * 128)
        plan = base / "plan.json"
        plan.write_text(json.dumps({"name": "io", "destination": str(base / "dest"),
            "sources": [{"name": "docs", "path": str(source)}]}), encoding="utf-8")
        metrics = dict(files=files, state_writes=0, state_bytes=0,
                       manifest_publications=0, manifest_bytes=0, journal_writes=0)
        original_json, original_manifests = module.write_json, module.write_source_manifests
        original_journal = runtime.write_json
        def state(path, data):
            original_json(path, data)
            if str(path).endswith(".state.json"):
                metrics["state_writes"] += 1
                metrics["state_bytes"] += path.stat().st_size
        def manifests(base, entries, algo, names):
            original_manifests(base, entries, algo, names)
            metrics["manifest_publications"] += 1
            metrics["manifest_bytes"] += sum(path.stat().st_size for path in base.glob("*/manifest-*.txt"))
        def journal(path, data):
            original_journal(path, data)
            metrics["journal_writes"] += 1
        started = time.perf_counter()
        with patch.object(module, "write_json", state), patch.object(module, "write_source_manifests", manifests), \
                patch.object(runtime, "write_json", journal), redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            result = module.BackupRunner(plan, resume=False, premis_log=None, agent="io-test", progress=False).run()
        if result:
            raise RuntimeError(f"Backup falhou: {result}")
        metrics["duration_s"] = time.perf_counter() - started
        metrics["progress_database_bytes"] = (base / "dest/thor-backup/checkpoints/io.progress.sqlite3").stat().st_size
        return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arquivos", type=int, default=200)
    parser.add_argument("--saida", type=Path, required=True)
    args = parser.parse_args()
    if args.arquivos < 1:
        parser.error("Quantidade deve ser positiva.")
    result = {"ambiente": platform.platform(), "python": platform.python_version(),
              "observacao": "Somente arquivos temporarios. Bytes logicos de JSON/manifestos, nao escrita fisica NAND nem total SQLite/FS.",
              "resultado": benchmark(args.arquivos)}
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    args.saida.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
