#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import time
from pathlib import Path
from typing import Any

from backup_common import (
    append_premis,
    backup_report_summary,
    copy_file,
    destination,
    digest_file,
    ensure_repository,
    load_plan,
    normalize_sources,
    options,
    plan_name,
    read_json,
    read_source_manifests,
    run_id,
    source_manifest_path,
    validate_source_paths,
    write_json,
    write_source_manifests,
    write_backup_report,
    iter_files,
    utc_now,
)
from backup_manifest_build import build_manifest
from backup_manifest_diff import diff_manifests
try:
    from .backup_runtime import BackupTransactions, RepositoryLock, fingerprint, PAUSED_EXIT
except ImportError:
    from backup_runtime import BackupTransactions, RepositoryLock, fingerprint, PAUSED_EXIT
try:
    from .manifest_checkpoint import ManifestCheckpoint, signature
except ImportError:
    from manifest_checkpoint import ManifestCheckpoint, signature


def progress_marks(total: int) -> list[tuple[int, int]]:
    marks_by_count = {}
    for percent in range(5, 101, 5):
        mark = max(1, (total * percent + 99) // 100)
        marks_by_count[mark] = percent
    return sorted(marks_by_count.items())


def emit_progress(done: int, total: int, marks: list[tuple[int, int]], next_mark: int, label: str) -> int:
    while next_mark < len(marks) and done >= marks[next_mark][0]:
        percent = marks[next_mark][1]
        print(f"[INFO] {label} {percent}%: processados {done}/{total}; faltam {total - done}")
        next_mark += 1
    return next_mark


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Executa backup preservacional incremental com manifesto por origem.")
    p.add_argument("--config", required=True, help="Plano JSON do backup.")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--resume", action="store_true", help="Retoma a execução a partir do checkpoint.")
    mode.add_argument("--restart", action="store_true", help="Reavalia todas as origens em uma nova execução incremental.")
    p.add_argument("--job-id", help="Identificador do job do worker.")
    p.add_argument("--premis-log", help="Arquivo JSONL PREMIS. Padrão: thor-backup/logs/premis_events.jsonl.")
    p.add_argument("--agent", default="Thor Arquivista backup_plan.py", help="Agente PREMIS.")
    p.add_argument("--progress", action="store_true", help="Mostra progresso.")
    return p.parse_args()


class BackupRunner:
    def __init__(self, config_path: Path, *, resume: bool, premis_log: str | None, agent: str, progress: bool, job_id: str | None = None):
        self.config_path = config_path.resolve()
        self.plan = load_plan(self.config_path)
        self.name = plan_name(self.plan, self.config_path)
        self.dest = destination(self.plan)
        self.opts = options(self.plan)
        self.algo = str(self.opts.get("algo") or self.opts.get("algorithm") or "sha256").lower()
        self.ignore_hidden = bool(self.opts.get("ignore_hidden") or self.opts.get("ignorar_ocultos"))
        self.follow_symlinks = bool(self.opts.get("follow_symlinks") or self.opts.get("seguir_symlinks"))
        self.resume = resume
        self.job_id = job_id
        self.progress = progress
        self.agent = agent
        self.run_id = run_id()
        self.tb = self.dest / "thor-backup"
        self.state_path = self.tb / "checkpoints" / f"{self.name}.state.json"
        self.stop_path = self.tb / "checkpoints" / (f"STOP-{job_id}" if job_id else "STOP")
        self.sources: list[dict[str, str]] = []
        self.manifests_dir = self.tb / "manifests"
        self.premis_log = Path(premis_log).resolve() if premis_log else self.tb / "logs" / "premis_events.jsonl"
        self.state: dict[str, Any] = {}
        self.report_rows: list[dict[str, Any]] = []
        self.completed: set[str] = set()
        self.prepared = False
        self.transactions = BackupTransactions(self.dest, self.algo)
        self.source_signatures = {}
        self.hashes = None

    def emit(self, event_type: str, detail: str, outcome: str = "success") -> None:
        append_premis(self.premis_log, event_type, str(self.dest), detail, outcome, self.agent)

    def log(self, msg: str) -> None:
        if self.progress:
            print(msg)

    def save_state(self, status: str, extra: dict[str, Any] | None = None) -> None:
        self.state.update(
            {
                "backup": self.name,
                "operation": "BACKUP_PLAN",
                "job_id": self.job_id,
                "plan_fingerprint": fingerprint(self.plan),
                "rows": self.report_rows,
                "run_id": self.run_id,
                "status": status,
                "destination": str(self.dest),
                "layout_version": 2,
                "algorithm": self.algo,
                "sources": self.sources,
                "manifests": {s["name"]: str(source_manifest_path(self.dest, s["name"], self.algo)) for s in self.sources},
                "updated_at": utc_now(),
                "completed": sorted(self.completed),
                "summary": self.summary(),
            }
        )
        if extra:
            self.state.update(extra)
        write_json(self.state_path, self.state)

    def record_row(self, row):
        for index, previous in enumerate(self.report_rows):
            if previous.get("path") == row["path"]:
                if (self.resume and row["status"] == "same" and previous.get("status") in ("new", "changed")
                        and previous.get("digest_after") == row.get("digest_after")):
                    return
                self.report_rows[index] = row
                return
        self.report_rows.append(row)

    def check_stop(self):
        if self.stop_path.exists():
            self.save_state("PAUSED")
            self.emit("BACKUP_PAUSED", "Parada segura solicitada por marcador STOP.", "warning")
            raise StopRequested()

    def summary(self) -> dict[str, int]:
        out = {"new": 0, "changed": 0, "same": 0, "removed": 0, "copied": 0, "versioned": 0, "failed": 0}
        for row in self.report_rows:
            st = row.get("status")
            if st in out:
                out[st] += 1
            if st in ("new", "changed"):
                out["copied"] += 1
            if st == "changed":
                out["versioned"] += int(bool(row.get("version_path")))
        return out

    def prepare(self) -> None:
        if self.algo not in hashlib.algorithms_available:
            raise ValueError(f"Algoritmo não suportado: {self.algo}")
        self.sources = normalize_sources(self.plan)
        validate_source_paths(self.dest, self.sources)
        if any(self.dest.glob("manifest-*.txt")):
            raise ValueError("Destino com estrutura anterior incompatível. Escolha um novo destino; os arquivos existentes não serão convertidos.")
        checkpoint = read_json(self.state_path) if self.resume else {}
        if self.resume and not checkpoint and self.job_id:
            self.resume = False  # Job parado ainda na fila, antes de criar checkpoint.
        if self.resume:
            if not checkpoint:
                raise RuntimeError(f"Checkpoint não encontrado para retomada: {self.state_path}")
            if self.job_id and checkpoint.get("job_id") not in (None, self.job_id):
                raise RuntimeError("O checkpoint pertence a outro job. Reinicie para iniciar uma nova execução.")
            if checkpoint.get("layout_version") != 2 or checkpoint.get("algorithm") != self.algo or checkpoint.get("sources") != self.sources:
                raise RuntimeError("Checkpoint incompatível com a estrutura, algoritmo ou origens do plano.")
            if checkpoint.get("plan_fingerprint") not in (None, fingerprint(self.plan)):
                raise RuntimeError("O plano foi alterado. Retome com o plano original ou reinicie.")
            if checkpoint.get("destination") != str(self.dest) or checkpoint.get("status") not in {"RUNNING", "PAUSED", "STOPPED", "CANCELED", "FAILED"}:
                raise RuntimeError("Checkpoint não corresponde a uma execução interrompida neste destino.")
            for path in checkpoint.get("manifests", {}).values():
                if not Path(path).is_file():
                    raise RuntimeError(f"Manifesto do checkpoint não existe: {path}")
        ensure_repository(self.dest, self.algo, self.sources)
        recovered = self.transactions.recover()
        self.prepared = True
        if self.resume:
            self.state = checkpoint
            self.run_id = checkpoint["run_id"]
            self.report_rows = list(checkpoint.get("rows", []))
            self.completed = set(str(x) for x in self.state.get("completed", []))
            self.emit("BACKUP_RESUMED", f"Retomada com {len(self.completed)} arquivo(s) concluído(s).")
        else:
            self.state = {}
            self.completed = set()
            self.emit("BACKUP_STARTED", f"Backup iniciado pelo plano {self.config_path}.")
        for operation in recovered:
            if operation["execution"] == self.run_id:
                archive = operation.get("archive") or ""
                row = {"path": operation["relative"], "status": "changed" if operation.get("previous") else "new",
                       "source": operation.get("source", ""), "destination": str(self.dest / operation["relative"]),
                       "digest_before": operation.get("previous", ""), "digest_after": operation["expected"],
                       "version_path": archive if archive and Path(archive).is_relative_to(self.tb / "versoes") else "",
                       "detail": f"Operação recuperada; conteúdo anterior: {archive}"}
                self.record_row(row)
        if self.job_id:
            self.stop_path.unlink(missing_ok=True)
        write_json(self.tb / "configs" / f"{self.name}_{self.run_id}.json", self.plan)
        self.save_state("RUNNING")

    def source_for_payload_path(self, payload_path: str, sources: list[dict[str, str]]) -> Path:
        for source in sources:
            prefix = f"{source['name']}/"
            if payload_path.startswith(prefix):
                rel = payload_path[len(prefix):]
                return Path(source["path"]).resolve() / Path(rel)
        raise RuntimeError(f"Não foi possível resolver origem para {payload_path}")

    def apply_changes(self, diff: dict[str, list[str]], source_entries: dict[str, str], sources: list[dict[str, str]]) -> dict[str, str]:
        dest_entries = read_source_manifests(self.dest, self.algo)
        updated = dict(dest_entries)
        work = [("same", p) for p in diff["same"]] + [("new", p) for p in diff["new"]] + [("changed", p) for p in diff["changed"]]
        total = len(work)
        marks = progress_marks(total) if total else []
        next_mark = 0
        started_at = time.perf_counter()
        if self.progress:
            print(f"[INFO] Itens a processar no backup: {total}")

        for idx, (status, payload_path) in enumerate(work, 1):
            self.state["pasta_em_processamento"] = payload_path.split("/", 1)[0]
            self.state["ultimo_arquivo_concluido"] = None
            self.save_state("RUNNING")

            try:
                source_digest = source_entries[payload_path]
                current = self.dest / payload_path
                if status == "same" and (not current.is_file() or digest_file(current, self.algo) != source_digest):
                    status = "changed"
                if status == "same":
                    self.record_row({"path": payload_path, "status": "same", "digest_after": source_entries[payload_path]})
                    self.completed.add(payload_path)
                else:
                    src = self.source_for_payload_path(payload_path, sources)
                    dst = self.dest / Path(payload_path)
                    old_digest = updated.get(payload_path, "")
                    transaction, operation = self.transactions.apply(
                        src, payload_path, source_digest, old_digest, self.run_id, copy_file)
                    version_path = operation.get("archive") or ""
                    valid_version = version_path and Path(version_path).is_relative_to(self.tb / "versoes")
                    detail = (f"Versão anterior preservada em {version_path}" if valid_version else
                              f"Conteúdo anterior em quarentena: {version_path}" if version_path else "")
                    copied_digest = digest_file(dst, self.algo)
                    if copied_digest != source_entries[payload_path]:
                        raise RuntimeError(f"Hash divergente após cópia: {payload_path}")
                    updated[payload_path] = copied_digest
                    self.record_row(
                        {
                            "path": payload_path,
                            "status": status,
                            "source": str(src),
                            "destination": str(dst),
                            "digest_before": old_digest,
                            "digest_after": copied_digest,
                            "detail": detail,
                            "version_path": version_path if version_path and Path(version_path).is_relative_to(self.tb / "versoes") else "",
                        }
                    )
                    write_source_manifests(self.manifests_dir, updated, self.algo, (s["name"] for s in sources))
                    self.transactions.commit(transaction, operation)
                self.completed.add(payload_path)
                self.state["ultimo_arquivo_concluido"] = payload_path
                if self.progress:
                    next_mark = emit_progress(idx, total, marks, next_mark, "Backup")
                self.save_state("RUNNING")
            except Exception as e:
                self.record_row({"path": payload_path, "status": "failed", "detail": str(e)})
                self.save_state("FAILED", {"ultimo_erro": str(e)})
                raise

            self.check_stop()

        for payload_path in diff["removed"]:
            self.record_row(
                {
                    "path": payload_path,
                    "status": "removed",
                    "digest_before": dest_entries.get(payload_path, ""),
                    "detail": "Ausente na origem; preservado no backup e mantido no manifesto.",
                }
            )
            updated[payload_path] = dest_entries[payload_path]
        if self.progress:
            elapsed = time.perf_counter() - started_at
            avg = elapsed / total if total else 0.0
            print(
                f"[INFO] Backup finalizado: {total} item(ns) processado(s) em "
                f"{elapsed:.2f}s; média {avg:.4f}s/item"
            )
        return updated

    def run(self) -> int:
        try:
            sources = normalize_sources(self.plan)
            validate_source_paths(self.dest, sources)
            if any(self.dest.glob("manifest-*.txt")):
                raise ValueError("Destino com estrutura anterior incompatível.")
            with RepositoryLock(self.dest):
                with ManifestCheckpoint(self.tb / "checkpoints" / (self.name + ".source-hashes"),
                        {"plan": fingerprint(self.plan)}, resume=self.resume) as hashes:
                    self.hashes = hashes
                    return self._run()
        except Exception as exc:
            print(f"ERRO: {exc}", file=sys.stderr)
            return 2

    def _run(self) -> int:
        started_at = time.perf_counter()
        try:
            self.prepare()
            sources = self.sources
            source_entries: dict[str, str] = {}

            for source in sources:
                root = Path(source["path"]).resolve()
                if not root.exists() or not root.is_dir():
                    raise RuntimeError(f"Origem inválida: {root}")
                prefix = source["name"]
                entries = build_manifest(
                    root,
                    prefix=prefix,
                    algo=self.algo,
                    ignore_hidden=self.ignore_hidden,
                    follow_symlinks=self.follow_symlinks,
                    progress=self.progress,
                    checkpoint=self.hashes, signatures=self.source_signatures, stop_check=self.check_stop,
                )
                source_entries.update(entries)
            previous_entries = read_source_manifests(self.dest, self.algo)

            diff = diff_manifests(source_entries, previous_entries)
            history_dir = self.tb / "historico" / self.run_id
            diff_path = history_dir / "alteracoes.json"
            write_json(diff_path, diff)
            if previous_entries:
                self.emit("BACKUP_INCREMENTAL", f"Comparação incremental: {json.dumps({k: len(v) for k, v in diff.items()}, ensure_ascii=False)}")

            updated_entries = self.apply_changes(diff, source_entries, sources)
            if any(signature(Path(path)) != before for path, before in self.source_signatures.items()):
                raise RuntimeError("Origem alterada durante o backup. Retome para atualizar os arquivos.")
            current_paths = {f"{source['name']}/{path.relative_to(Path(source['path']).resolve()).as_posix()}"
                for source in sources for path in iter_files(Path(source["path"]).resolve(),
                    ignore_hidden=self.ignore_hidden, follow_symlinks=self.follow_symlinks)}
            if current_paths != set(source_entries):
                raise RuntimeError("A seleção da origem mudou durante o backup. Retome para atualizar.")
            names = [s["name"] for s in sources]
            write_source_manifests(self.manifests_dir, updated_entries, self.algo, names)
            write_source_manifests(history_dir, updated_entries, self.algo, names)

            elapsed = time.perf_counter() - started_at
            report_path = self.tb / "relatorios" / f"{self.name}_{self.run_id}_relatorio.txt"
            write_backup_report(
                report_path, self.report_rows, name=self.name, execution=self.run_id,
                config=self.config_path, dest=self.dest, algo=self.algo,
                sources=sources, elapsed=elapsed, resumed=self.resume,
            )
            self.save_state(
                "COMPLETED",
                {
                    "historico": str(history_dir),
                    "relatorio": str(report_path),
                },
            )
            self.emit("BACKUP_COMPLETED", f"Backup concluído. Relatório: {report_path}.")
            print(f"Backup concluído: {self.dest}")
            print("=== Resumo final do backup ===")
            for line in backup_report_summary(self.report_rows, elapsed):
                print(line)
            print(f"Relatório completo: {report_path}")
            return 0
        except StopRequested:
            print("Backup pausado por STOP.")
            return PAUSED_EXIT
        except Exception as e:
            if self.prepared:
                self.emit("BACKUP_FAILED", str(e), "failure")
                self.save_state("FAILED", {"ultimo_erro": str(e)})
            print(f"ERRO: {e}", file=sys.stderr)
            return 2


class StopRequested(Exception):
    pass


def main() -> int:
    args = parse_args()
    runner = BackupRunner(
        Path(args.config),
        resume=args.resume,
        premis_log=args.premis_log,
        agent=args.agent,
        progress=args.progress,
        job_id=args.job_id,
    )
    return runner.run()


if __name__ == "__main__":
    raise SystemExit(main())
