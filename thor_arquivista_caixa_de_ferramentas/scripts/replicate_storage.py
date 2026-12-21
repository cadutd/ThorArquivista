# Thor Arquivista – Caixa de Ferramentas de Preservação Digital
# Copyright (C) 2025  Carlos Eduardo Carvalho Amand
#
# Este programa é software livre: você pode redistribuí-lo e/ou modificá-lo
# sob os termos da Licença Pública Geral Affero GNU (GNU AGPL), conforme publicada
# pela Free Software Foundation, na versão 3 da Licença, ou (a seu critério)
# qualquer versão posterior.
#
# Este programa é distribuído na esperança de que seja útil,
# mas SEM QUALQUER GARANTIA; sem mesmo a garantia implícita de
# COMERCIALIZAÇÃO ou ADEQUAÇÃO A UM PROPÓSITO PARTICULAR.
# Veja a Licença Pública Geral Affero GNU para mais detalhes.
#
# Você deve ter recebido uma cópia da GNU AGPL junto com este programa.
# Caso contrário, veja <https://www.gnu.org/licenses/>.

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
replicate_storage.py — Replica arquivos para múltiplos destinos e valida com manifesto BagIt.
"""
from __future__ import annotations
import argparse
from contextlib import ExitStack
import hashlib
import os
from pathlib import Path
import sys
import time

try:
    from .pd_common import add_common_args, load_config
    from .manifest_checkpoint import signature
    from .copy_checkpoint import CopyCheckpoint, atomic_text, validate_paths
except ImportError:
    from pd_common import add_common_args, load_config
    from manifest_checkpoint import signature
    from copy_checkpoint import CopyCheckpoint, atomic_text, validate_paths

MANIFEST_NAME = "manifest-sha256.txt"


def hash_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def scan(root):
    files, folders = [], []
    def failed(exc):
        raise exc
    for folder, dirs, names in os.walk(root, onerror=failed):
        base = Path(folder)
        dirs[:] = [name for name in dirs if not (base / name).is_symlink()]
        folders.append(base.relative_to(root).as_posix())
        for name in names:
            path = base / name
            if not path.is_file():
                raise ValueError(f"Arquivo indisponível ou não regular: {path}")
            relative = path.relative_to(root).as_posix()
            if "\n" in relative or "\r" in relative:
                raise ValueError(f"Nome incompatível com manifesto: {relative}")
            files.append(relative)
    return sorted(files), sorted(folders)


def progress(done, total, previous, label):
    percent = done * 100 // total if total else 100
    mark = min(100, percent // 5 * 5)
    if mark > previous:
        print(f"[INFO] {label} {mark}%: processados {done}/{total}; faltam {total - done}", file=sys.stderr, flush=True)
    return max(mark, previous)


def replicate(source, destinations, *, resume=False, quiet=False, disable_abrupt_recovery=False):
    if not isinstance(disable_abrupt_recovery, bool):
        raise ValueError("disable_abrupt_recovery deve ser booleano.")
    if resume and disable_abrupt_recovery:
        raise ValueError("Protecao desabilitada: use --restart para copiar novamente.")
    source, destinations = validate_paths(source, destinations)
    files, folders = scan(source)
    signatures = {relative: signature(source / relative) for relative in files}
    expected = {}
    action = "Reinicie" if disable_abrupt_recovery else "Retome"
    started = time.perf_counter()
    with ExitStack() as stack:
        sessions = [stack.enter_context(CopyCheckpoint(source, destination, resume=resume, checkpoint_enabled=not disable_abrupt_recovery))
                    for destination in sorted(destinations)]
        if disable_abrupt_recovery:
            print("[INFO] Protecao contra interrupcao abrupta desabilitada; sem checkpoint por arquivo.", flush=True)
        reused = {session.destination: 0 for session in sessions}
        for session in sessions:
            for folder in folders:
                session.target(folder).mkdir(parents=True, exist_ok=True)
        total = len(files) * len(sessions)
        done, mark = 0, 0
        for relative in files:
            path = source / relative
            before = signatures[relative]
            digest = next((cached for session in sessions
                           if (cached := session.store.get("source:" + relative, before)) is not None), None)
            if digest is None:
                digest = hash_file(path)
            if signature(path) != before:
                raise RuntimeError(f"Origem alterada durante a leitura: {path}")
            expected[relative] = digest
            for session in sessions:
                session.store.save("source:" + relative, before, digest)
                reused[session.destination] += int(session.copy(path, relative, digest, before,
                                                               digest=hash_file, signature=signature))
                done += 1
                if not quiet:
                    mark = progress(done, total, mark, "Cópia")
        # Every completed destination is checked independently, including resumed copies.
        done, mark = 0, 0
        verified_signatures = {}
        for session in sessions:
            for relative in files:
                target = session.target(relative)
                before = signature(target)
                if hash_file(target) != expected[relative] or signature(target) != before:
                    raise RuntimeError(f"Verificação de hash falhou: {target}")
                verified_signatures[target] = before
                done += 1
                if not quiet:
                    mark = progress(done, total, mark, "Verificação")
        if scan(source) != (files, folders) or any(signature(source / relative) != signatures[relative] for relative in files):
            raise RuntimeError(f"A origem mudou durante a cópia. {action} para atualizar os arquivos.")
        for session in sessions:
            extra_files, _ = scan(session.destination)
            if any(signature(session.target(relative)) != verified_signatures[session.target(relative)] for relative in files):
                raise RuntimeError(f"O destino mudou durante a verificação. {action} a cópia.")
            extras = sorted(set(extra_files) - set(files))
            manifest = "".join(f"{expected[relative]}  {relative}\n" for relative in files)
            atomic_text(session.directory / MANIFEST_NAME, manifest)
            lines = ["=== Cópia verificada ===", f"Origem: {source}", f"Destino: {session.destination}",
                     f"Arquivos copiados e verificados: {len(files)}",
                     f"Cópias reutilizadas: {reused[session.destination]}",
                     f"Arquivos extras preservados: {len(extras)}", *extras,
                     f"Tempo: {time.perf_counter() - started:.2f}s", "Resultado: CONCLUÍDO"]
            atomic_text(session.directory / "copy-report.txt", "\n".join(lines) + "\n")
            print(f"Destino: {session.destination}; cópias reutilizadas: {reused[session.destination]}; "
                  f"relatório: {session.directory / 'copy-report.txt'}", flush=True)
    print("Cópia concluída e verificada.", flush=True)
    return 0


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Copiar arquivos para múltiplos destinos com checkpoint e verificação SHA-256.")
    parser.add_argument("--fonte", required=True)
    parser.add_argument("--destino", required=True, action="append")
    parser.add_argument("--verificar-hash", action="store_true", help="Compatibilidade: hashes são sempre verificados.")
    parser.add_argument("--disable-abrupt-recovery", action="store_true", help="Nao grava checkpoints por arquivo; apos parada ou queda, use --restart.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--resume", action="store_true")
    mode.add_argument("--restart", action="store_true")
    add_common_args(parser)
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    try:
        load_config(args.config)
        return replicate(Path(args.fonte), args.destino, resume=args.resume, quiet=args.quiet, disable_abrupt_recovery=args.disable_abrupt_recovery)
    except KeyboardInterrupt:
        message = ("Cópia interrompida sem checkpoint. Use --restart." if args.disable_abrupt_recovery
                   else "Cópia interrompida; checkpoint preservado. Use --resume.")
        print(message, file=sys.stderr)
        return 130
    except Exception as exc:
        detail = ("sem checkpoint; use --restart" if args.disable_abrupt_recovery else "checkpoint e cópias confirmadas preservados")
        print(f"[ERRO] {exc}; {detail}.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
