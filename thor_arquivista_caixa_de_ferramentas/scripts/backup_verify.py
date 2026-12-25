#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

try:
    from .backup_common import configure_utf8_output, append_premis, read_json, read_manifest, run_id, write_json, utc_now, safe_name
    from .backup_runtime import RepositoryLock
except ImportError:
    from backup_common import configure_utf8_output, append_premis, read_json, read_manifest, run_id, write_json, utc_now, safe_name
    from backup_runtime import RepositoryLock

VERIFY_SCRIPT = Path(__file__).resolve().with_name("verify_fixity.py")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Verifica os manifestos por origem do backup preservacional.")
    p.add_argument("--destino", required=True, help="Pasta de destino do backup.")
    p.add_argument("--algo", help="Filtra o algoritmo; por padrão identifica os manifestos de todas as origens.")
    p.add_argument("--progress", action="store_true", help="Mostra progresso.")
    p.add_argument("--premis-log", help="Arquivo JSONL PREMIS.")
    p.add_argument("--agent", default="Thor Arquivista backup_verify.py", help="Agente PREMIS.")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--resume", action="store_true")
    mode.add_argument("--restart", action="store_true")
    p.add_argument("--job-id")
    return p.parse_args()


def main() -> int:
    configure_utf8_output()
    args = parse_args()
    dest = Path(args.destino).resolve()
    try:
        if not dest.is_dir():
            raise ValueError(f"Destino inválido: {dest}")
        with RepositoryLock(dest):
            return verify_backup(args, dest)
    except Exception as exc:
        print(f"[ERRO] {exc}", file=sys.stderr)
        return 2


def verify_backup(args, dest):
    token = safe_name(args.job_id or ("default-" + (args.algo or "all")))
    state_path = dest / "thor-backup/checkpoints" / f"verify-{token}.state.json"
    previous = read_json(state_path) if args.resume else {}
    if previous and (previous.get("destination") != str(dest) or previous.get("algorithm") != args.algo):
        raise ValueError("Checkpoint de verificação incompatível.")
    execution = previous.get("run_id") or run_id()
    report_dir = dest / "thor-backup/relatorios" / f"verificacao_{execution}"
    report_dir.mkdir(parents=True, exist_ok=True)
    state = {"operation": "BACKUP_VERIFY", "job_id": args.job_id, "run_id": execution,
        "destination": str(dest), "algorithm": args.algo, "status": "RUNNING",
        "updated_at": utc_now(), "report_directory": str(report_dir), "reports": {}}
    write_json(state_path, state)
    try:
        result = verify_origins(args, dest, report_dir, state_path, state)
    except Exception as exc:
        state.update(status="FAILED", error=str(exc), updated_at=utc_now())
        write_json(state_path, state)
        raise
    state.update(status="COMPLETED" if result == 0 else "COMPLETED_WITH_DIVERGENCES" if result == 1 else "FAILED", updated_at=utc_now())
    write_json(state_path, state)
    write_json(report_dir / "summary.json", state)
    print(f"Relatórios da verificação: {report_dir}")
    return result


def verify_origins(args, dest, report_dir, state_path, state):
    for journal in (dest / "thor-backup/checkpoints/operations").glob("*.json"):
        if read_json(journal).get("phase") not in ("committed", "aborted"):
            raise RuntimeError("Backup com operações pendentes. Retome o backup antes de verificar.")
    manifests = sorted((dest / "thor-backup" / "manifests").glob("*/manifest-*.txt"))
    expected = set()
    try:
        for checkpoint in (dest / "thor-backup" / "checkpoints").glob("*.state.json"):
            backup_state = read_json(checkpoint)
            if backup_state.get("layout_version") == 2:
                algo = backup_state.get("algorithm", "sha256")
                if not args.algo or args.algo.lower() == algo:
                    expected.update(dest / "thor-backup" / "manifests" / name / f"manifest-{algo}.txt" for name in backup_state.get("manifests", {}))
    except (OSError, ValueError) as exc:
        print(f"[ERRO] Não foi possível ler os checkpoints: {exc}", file=sys.stderr)
        return 2
    if args.algo:
        manifests = [p for p in manifests if p.name == f"manifest-{args.algo.lower()}.txt"]
    if not manifests:
        print("[ERRO] Nenhum manifesto por origem encontrado no destino para o algoritmo solicitado.", file=sys.stderr)
        return 2
    verify = VERIFY_SCRIPT
    missing_manifests = expected.difference(manifests)
    for manifest in sorted(missing_manifests):
        print(f"[ERRO] Manifesto esperado não encontrado: {manifest}", file=sys.stderr)
    result = 2 if missing_manifests else 0
    for manifest in manifests:
        source_name = manifest.parent.name
        root = dest / source_name
        report = report_dir / f"{source_name}_{manifest.stem}.txt"
        print(f"Verificando origem: {source_name}", flush=True)
        try:
            if root.is_symlink() or not root.resolve().is_relative_to(dest) or not root.is_dir():
                raise ValueError(f"Pasta de origem no destino inválida: {root}")
            entries = read_manifest(manifest)
            for rel in entries:
                if Path(rel).is_absolute() or ".." in Path(rel).parts or ":" in rel:
                    raise ValueError(f"Caminho inválido no manifesto: {rel}")
            if entries:
                cmd = [sys.executable, "-B", str(verify), "--raiz", str(root), "--manifesto", str(manifest), "--report-file", str(report)]
                cmd.append("--resume" if args.resume else "--restart")
                if args.progress:
                    cmd.append("--progress")
                rc = subprocess.call(cmd, env=dict(os.environ, PYTHONIOENCODING="utf-8"))
            else:
                extras = sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())
                text = f"Origem: {source_name}\nTotal no manifesto: 0\nArquivos extras: {len(extras)}\n" + "\n".join(extras)
                report.write_text(text + "\n", encoding="utf-8")
                print(text)
                rc = 0
        except (OSError, ValueError) as exc:
            print(f"[ERRO] {source_name}: {exc}", file=sys.stderr)
            rc = 2
        state["reports"][manifest.parent.name + "/" + manifest.name] = {"path": str(report), "exit_code": rc}
        state["updated_at"] = utc_now()
        write_json(state_path, state)
        if args.premis_log:
            append_premis(
                Path(args.premis_log), "FIXITY_CHECK", str(manifest),
                f"Verificação da origem {source_name} concluída com exit code {rc}.",
                "success" if rc == 0 else "failure", args.agent,
            )
        result = max(result, rc)
    return result


if __name__ == "__main__":
    raise SystemExit(main())
