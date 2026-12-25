#!/usr/bin/env python3
from __future__ import annotations

import argparse
from contextlib import nullcontext
import hashlib
import json
import shutil
import sys
import time
from pathlib import Path
from typing import Any

from backup_common import (
    append_premis,
    configure_utf8_output,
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
try:
    from .backup_progress import BackupProgress, BATCH_SIZE, FLUSH_SECONDS
except ImportError:
    from backup_progress import BackupProgress, BATCH_SIZE, FLUSH_SECONDS

from backup_manifest_build import build_manifest
from backup_manifest_diff import diff_manifests
try:
    from .backup_source_manifest import SourceManifest
except ImportError:
    from backup_source_manifest import SourceManifest
try:
    from .backup_runtime import BackupTransactions, RepositoryLock, fingerprint, PAUSED_EXIT, graceful_only
except ImportError:
    from backup_runtime import BackupTransactions, RepositoryLock, fingerprint, PAUSED_EXIT, graceful_only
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
        percent = 100 * done / total if total else 100.0
        print(f"[INFO] {label} {percent:g}%: processados {done}/{total}; faltam {total - done} ({100 - percent:g}%)", flush=True)
        next_mark += 1
    return next_mark


def copy_progress_percent(done: int, total: int) -> float:
    # A rounded percentage must not say 100% while a copy is still pending.
    if not total or done >= total:
        return 100.0
    return min(99.9, 100 * done / total)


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
        self.disable_abrupt_recovery = graceful_only(self.plan)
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
        self.transactions = BackupTransactions(self.dest, self.algo, journal=not self.disable_abrupt_recovery)
        self.control_path = self.state_path.with_name(self.state_path.name + ".control-" + str(job_id) + ".json")
        self.source_signatures = {}
        self.hashes = None
        self.progress_db = None
        self.row_indices = {}
        self.counts = {key: 0 for key in ("new", "changed", "same", "removed", "copied", "versioned", "failed")}
        self.state_pending = 0
        self.state_saved_at = time.monotonic()
        self.manifest_entries = None
        self.dirty_roots, self.pending_operations = set(), []

    def emit(self, event_type: str, detail: str, outcome: str = "success") -> None:
        append_premis(self.premis_log, event_type, str(self.dest), detail, outcome, self.agent)

    def log(self, msg: str) -> None:
        if self.progress:
            print(msg, flush=True)

    def save_state(self, status: str, extra: dict[str, Any] | None = None, *, force=True) -> None:
        if self.disable_abrupt_recovery and not force:
            return
        if not force:
            self.state_pending += 1
            if self.state_pending < BATCH_SIZE and time.monotonic() - self.state_saved_at < FLUSH_SECONDS:
                return
        if self.progress_db:
            self.progress_db.flush(force=True)
        self.state.update(
            {
                "backup": self.name,
                "operation": "BACKUP_PLAN",
                "job_id": self.job_id,
                "plan_fingerprint": fingerprint(self.plan),
                "run_id": self.run_id,
                "status": status,
                "destination": str(self.dest),
                "layout_version": 2,
                "algorithm": self.algo,
                "sources": self.sources,
                "manifests": {s["name"]: str(source_manifest_path(self.dest, s["name"], self.algo)) for s in self.sources},
                "updated_at": utc_now(),
                "summary": self.summary(),
            }
        )
        # As listas crescentes ficam em linhas SQLite, nao no JSON periodico.
        self.state.pop("rows", None)
        self.state.pop("completed", None)
        if self.disable_abrupt_recovery:
            self.state.pop("progress_database", None)
            self.state["safe_checkpoint"] = status in ("PAUSED", "STOPPED", "CANCELED")
            self.state["disable_abrupt_recovery"] = True
        else:
            self.state["progress_database"] = str(self.tb / "checkpoints" / (self.name + ".progress.sqlite3"))
        if status == "COMPLETED" or (self.disable_abrupt_recovery and self.state["safe_checkpoint"]):
            self.state.update(rows=self.report_rows, completed=sorted(self.completed))
        if extra:
            self.state.update(extra)
        write_json(self.state_path, self.state)
        self.state_pending, self.state_saved_at = 0, time.monotonic()

    def record_row(self, row, *, persist=True):
        index = self.row_indices.get(row["path"])
        if index is not None:
            previous = self.report_rows[index]
            if (self.resume and row["status"] == "same" and previous.get("status") in ("new", "changed")
                    and previous.get("digest_after") == row.get("digest_after")):
                return
            self.count_row(previous, -1)
            self.report_rows[index] = row
        else:
            self.row_indices[row["path"]] = len(self.report_rows)
            self.report_rows.append(row)
        self.count_row(row, 1)
        if self.progress_db and persist:
            self.progress_db.save(row)

    def count_row(self, row, delta):
        status = row["status"]
        if status in self.counts:
            self.counts[status] += delta
        if status in ("new", "changed"):
            self.counts["copied"] += delta
        if status == "changed" and row.get("version_path"):
            self.counts["versioned"] += delta

    def flush_manifests(self, *, force=False):
        # O diario publicado e duravel. Materializar so em limites seguros
        # evita reescrever um manifesto crescente a cada lote de arquivos.
        if not self.pending_operations or not force:
            return
        entries = {key: value for key, value in self.manifest_entries.items()
                   if key.split("/", 1)[0] in self.dirty_roots}
        write_source_manifests(self.manifests_dir, entries, self.algo, self.dirty_roots)
        for path, operation in self.pending_operations:
            self.transactions.commit(path, operation)
        self.pending_operations.clear()
        self.dirty_roots.clear()

    def check_stop(self):
        if self.disable_abrupt_recovery and self.control_path.exists():
            request = read_json(self.control_path)
            action = request.get("action")
            if action in ("pause", "stop", "cancel", "restart"):
                self.flush_manifests(force=True)
                status = {"pause": "PAUSED", "stop": "STOPPED", "cancel": "CANCELED", "restart": "STOPPED"}[action]
                self.save_state(status)
                self.emit("BACKUP_" + status, "Checkpoint seguro solicitado pelo Worker.", "warning")
                raise StopRequested()
        if self.hashes:
            self.hashes.flush()
        if self.stop_path.exists():
            if self.hashes:
                self.hashes.flush(force=True)
            self.flush_manifests(force=True)
            self.save_state("PAUSED")
            self.emit("BACKUP_PAUSED", "Parada segura solicitada por marcador STOP.", "warning")
            raise StopRequested()

    def summary(self) -> dict[str, int]:
        return dict(self.counts)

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
            if self.disable_abrupt_recovery and not checkpoint.get("safe_checkpoint"):
                raise RuntimeError("Sem checkpoint seguro: este plano desabilita recuperacao abrupta. Reinicie o backup.")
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
        # Reconcilia diarios de execucoes protegidas anteriores sem gerar novos.
        recovered = BackupTransactions(self.dest, self.algo).recover()
        self.prepared = True
        if self.resume:
            self.state = checkpoint
            self.run_id = checkpoint["run_id"]
            self.report_rows = []
            self.completed = set(str(x) for x in self.state.get("completed", []))
            self.emit("BACKUP_RESUMED", f"Retomada com {len(self.completed)} arquivo(s) concluído(s).")
        else:
            self.state = {}
            self.completed = set()
            self.emit("BACKUP_STARTED", f"Backup iniciado pelo plano {self.config_path}.")
        if not self.disable_abrupt_recovery:
            self.progress_db = BackupProgress(self.tb / "checkpoints" / (self.name + ".progress.sqlite3"),
                                              self.run_id, fingerprint(self.plan))
        if self.resume:
            # Importa checkpoints anteriores sem apagar a evidencia original.
            for row in checkpoint.get("rows", []):
                self.record_row(row)
            for row in self.progress_db.rows() if self.progress_db else []:
                self.record_row(row, persist=False)
            self.completed.update(row["path"] for row in self.report_rows if row["status"] in ("new", "changed", "same"))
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
        if self.disable_abrupt_recovery:
            self.log("[INFO] Protecao contra interrupcao abrupta desabilitada; checkpoint somente em pausa/parada segura.")
        self.check_stop()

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
        self.manifest_entries = updated
        work = []
        verified = {}
        verify_total = len(diff["same"])
        verify_marks, verify_mark = progress_marks(verify_total), 0
        if verify_total:
            self.log(f"[INFO] Conferindo integridade no destino: {verify_total} arquivos antes de definir o total de copias.")
        for verify_index, payload_path in enumerate(diff["same"], 1):
            self.check_stop()
            try:
                current = self.dest / payload_path
                status = "changed"
                if current.is_file():
                    before = signature(current)
                    actual = digest_file(current, self.algo)
                    if signature(current) != before:
                        raise RuntimeError(f"Destino alterado durante conferencia: {payload_path}")
                    if actual == source_entries[payload_path]:
                        status = "same"
                        verified[payload_path] = before
                work.append((status, payload_path))
            except Exception as exc:
                self.record_row({"path": payload_path, "status": "failed", "detail": str(exc)})
                raise
            if self.progress:
                verify_mark = emit_progress(verify_index, verify_total, verify_marks, verify_mark, "Conferencia destino")
            self.check_stop()
        work += [("new", p) for p in diff["new"]] + [("changed", p) for p in diff["changed"]]
        total_copies = sum(status != "same" for status, _ in work)
        copied_now = 0
        self.log(f"[INFO] Arquivos a copiar nesta etapa: {total_copies}; inalterados conferidos: {len(verified)}.")
        total = len(work)
        marks = progress_marks(total) if total else []
        next_mark = 0
        started_at = time.perf_counter()
        if self.progress:
            print(f"[INFO] Itens a processar no backup: {total} (percentual por arquivos, incluindo conferência dos inalterados)", flush=True)
            self.log(f"[INFO] Backup {0 if total else 100}%: processados 0/{total}; faltam {total} ({100 if total else 0}%)")

        for idx, (status, payload_path) in enumerate(work, 1):
            self.state["pasta_em_processamento"] = payload_path.split("/", 1)[0]
            self.state["ultimo_arquivo_concluido"] = None
            try:
                source_digest = source_entries[payload_path]
                current = self.dest / payload_path
                if status == "same" and (not current.is_file() or signature(current) != verified[payload_path]):
                    raise RuntimeError(f"Destino alterado apos conferencia: {payload_path}")
                if status == "same":
                    self.record_row({"path": payload_path, "status": "same", "digest_after": source_entries[payload_path]})
                    self.completed.add(payload_path)
                else:
                    src = self.source_for_payload_path(payload_path, sources)
                    dst = self.dest / Path(payload_path)
                    old_digest = updated.get(payload_path, "")
                    percent = copy_progress_percent(copied_now, total_copies)
                    self.log(f"[INFO] Copiando arquivo {copied_now + 1} de um total de {total_copies} arquivos: {payload_path} | copias concluidas: {copied_now}/{total_copies} ({percent:.1f}%)")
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
                    self.dirty_roots.add(payload_path.split("/", 1)[0])
                    self.pending_operations.append((transaction, operation))
                    self.flush_manifests()
                    copied_now += 1
                    percent = copy_progress_percent(copied_now, total_copies)
                    self.log(f"[INFO] Cópia confirmada e verificada: {payload_path} | copias concluidas: {copied_now}/{total_copies} ({percent:.1f}%); faltam {total_copies - copied_now}.")
                self.completed.add(payload_path)
                self.state["ultimo_arquivo_concluido"] = payload_path
                if self.progress:
                    next_mark = emit_progress(idx, total, marks, next_mark, "Backup")
                self.save_state("RUNNING", force=False)
            except Exception as e:
                self.record_row({"path": payload_path, "status": "failed", "detail": str(e)})
                self.save_state("FAILED", {"ultimo_erro": str(e)})
                raise

            self.check_stop()

        self.flush_manifests(force=True)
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
                f"{elapsed:.2f}s; média {avg:.4f}s/item", flush=True
            )
        return updated

    def run(self) -> int:
        try:
            sources = normalize_sources(self.plan)
            validate_source_paths(self.dest, sources)
            if any(self.dest.glob("manifest-*.txt")):
                raise ValueError("Destino com estrutura anterior incompatível.")
            with RepositoryLock(self.dest):
                cache = (nullcontext(None) if self.disable_abrupt_recovery else
                         ManifestCheckpoint(self.tb / "checkpoints" / (self.name + ".source-hashes"),
                            {"plan": fingerprint(self.plan)}, resume=self.resume,
                            batch_size=BATCH_SIZE, flush_seconds=FLUSH_SECONDS))
                with cache as hashes:
                    self.hashes = hashes
                    try:
                        return self._run()
                    finally:
                        if self.progress_db:
                            self.progress_db.close()
                            self.progress_db = None
        except Exception as exc:
            print(f"ERRO: {exc}", file=sys.stderr)
            return 2

    def _run(self) -> int:
        started_at = time.perf_counter()
        try:
            self.prepare()
            sources = self.sources
            source_entries: dict[str, str] = {}
            source_stats = {}
            source_manifest = SourceManifest(
                self.state_path.with_name(self.name + ".source-manifest.json"),
                execution=self.run_id, plan=fingerprint(self.plan), algorithm=self.algo,
                reference=self.state.get("source_manifest") if self.resume else None, fallback=self.hashes)
            if self.resume:
                if source_manifest.reference is not None:
                    self.log("[INFO] Manifesto de origem integro carregado; reutilizando hashes dos arquivos com metadados inalterados.")
                else:
                    reason = source_manifest.problem or "manifesto completo nao registrado nesta execucao"
                    self.log(f"[WARN] Manifesto de origem indisponivel para reutilizacao ({reason}); reavaliando origem.")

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
                    checkpoint=source_manifest, signatures=self.source_signatures, stop_check=self.check_stop,
                )
                source_entries.update(entries)
                source_stats.update({key: self.source_signatures[str(root / key[len(prefix) + 1:])] for key in entries})
            if self.hashes:
                self.hashes.flush(force=True)
            self.state["source_manifest"] = source_manifest.publish(source_entries, source_stats)
            self.save_state("RUNNING")
            self.log(f"[INFO] Manifesto de origem pronto: {len(source_entries)} arquivos; hashes reutilizados: {source_manifest.reused}; hashes recalculados: {source_manifest.calculated}.")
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
            print("Backup interrompido em ponto seguro.", flush=True)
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
    configure_utf8_output()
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
