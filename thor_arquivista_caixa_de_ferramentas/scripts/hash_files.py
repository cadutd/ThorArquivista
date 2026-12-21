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
from __future__ import annotations

import argparse
import hashlib
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from datetime import datetime
from fnmatch import fnmatch
from pathlib import Path
from typing import Optional

try:
    from .manifest_checkpoint import ManifestCheckpoint, artifacts, signature
except ImportError:
    from manifest_checkpoint import ManifestCheckpoint, artifacts, signature

CHUNK = 1024 * 1024  # 1 MiB


def progress_marks(total: int) -> list[tuple[int, int]]:
    marks_by_count = {}
    for percent in range(5, 101, 5):
        mark = max(1, (total * percent + 99) // 100)
        marks_by_count[mark] = percent
    return sorted(marks_by_count.items())


def emit_progress(done: int, total: int, marks: list[tuple[int, int]], next_mark: int) -> int:
    while next_mark < len(marks) and done >= marks[next_mark][0]:
        percent = marks[next_mark][1]
        print(f"[INFO] Progresso {percent}%: processados {done}/{total}; faltam {total - done}", file=sys.stderr)
        next_mark += 1
    return next_mark


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Gera manifesto BagIt: '<hash>  <caminho/relativo>'."
    )
    p.add_argument("--raiz", required=True, help="Pasta raiz para varredura.")
    p.add_argument("--saida", required=True, help="Arquivo de saída do manifesto (ex.: manifest-sha256.txt).")
    p.add_argument("--algo", default="sha256", choices=sorted(hashlib.algorithms_available),
                   help="Algoritmo de hash (padrão: sha256).")
    p.add_argument("--include-ext", nargs="*", default=[],
                   help="Extensões a incluir (sem ponto) ex.: pdf jpg png. Vazio = todas.")
    p.add_argument("--exclude-ext", nargs="*", default=[],
                   help="Extensões a excluir (sem ponto).")
    p.add_argument("--min-size", type=int, default=None, help="Tamanho mínimo (bytes).")
    p.add_argument("--max-size", type=int, default=None, help="Tamanho máximo (bytes).")
    p.add_argument("--modified-after", type=str, default=None, help="YYYY-MM-DD.")
    p.add_argument("--modified-before", type=str, default=None, help="YYYY-MM-DD.")
    p.add_argument("--pattern", type=str, default=None, help="Glob relativo (ex.: **/*.pdf).")
    p.add_argument("--ignore-hidden", action="store_true", default=False, help="Ignora itens ocultos (prefixo .).")
    p.add_argument("--follow-symlinks", action="store_true", default=False, help="Segue links simbólicos.")
    p.add_argument("--workers", type=int, default=os.cpu_count() or 4, help="Threads (padrão: núcleos da máquina).")
    p.add_argument("--progress", action="store_true", default=False, help="Mostra progresso no stderr.")
    p.add_argument("--disable-abrupt-recovery", action="store_true", help="Nao grava checkpoint por arquivo; apos parada ou queda, reinicie o calculo.")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--resume", action="store_true", help="Reutiliza hashes válidos do checkpoint.")
    mode.add_argument("--restart", action="store_true", help="Recalcula todos os hashes (padrão).")
    return p.parse_args()


def is_hidden(path: Path) -> bool:
    return any(part.startswith(".") for part in path.parts)


def dt_from_yyyy_mm_dd(s: Optional[str]) -> Optional[float]:
    if not s:
        return None
    return datetime.strptime(s, "%Y-%m-%d").timestamp()


def iter_files(raiz: Path, follow_symlinks: bool, ignore_hidden_flag: bool):
    def failed(error):
        raise error
    visited = set()
    for root, dirs, files in os.walk(raiz, followlinks=follow_symlinks, onerror=failed):
        root_path = Path(root)
        identity = root_path.stat()
        key = (identity.st_dev, identity.st_ino)
        if key in visited:
            dirs[:] = []
            continue
        visited.add(key)
        if ignore_hidden_flag:
            dirs[:] = [d for d in dirs if not d.startswith(".")]
        for name in files:
            p = root_path / name
            rel = p.relative_to(raiz)
            if ignore_hidden_flag and is_hidden(rel):
                continue
            if not follow_symlinks and p.is_symlink():
                continue
            if p.is_file():
                yield p


def ext_of(p: Path) -> str:
    return (p.suffix[1:] if p.suffix.startswith(".") else p.suffix).lower()


def pass_filters(p: Path,
                 raiz: Path,
                 include_ext: list[str],
                 exclude_ext: list[str],
                 min_size: Optional[int],
                 max_size: Optional[int],
                 mod_after_ts: Optional[float],
                 mod_before_ts: Optional[float],
                 pattern: Optional[str]) -> bool:
    rel = p.relative_to(raiz).as_posix()
    if pattern and not fnmatch(rel, pattern):
        return False

    e = ext_of(p)
    if include_ext and e not in [x.lower() for x in include_ext]:
        return False
    if exclude_ext and e in [x.lower() for x in exclude_ext]:
        return False

    st = p.stat()

    if (min_size is not None) and st.st_size < min_size:
        return False
    if (max_size is not None) and st.st_size > max_size:
        return False

    if (mod_after_ts is not None) and st.st_mtime <= mod_after_ts:
        return False
    if (mod_before_ts is not None) and st.st_mtime >= mod_before_ts:
        return False

    return True


def hash_file(p: Path, algo: str) -> str:
    h = hashlib.new(algo)
    with p.open("rb") as f:
        while True:
            chunk = f.read(CHUNK)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def generate(args) -> int:
    protected = not getattr(args, "disable_abrupt_recovery", False)
    if args.resume and not protected:
        raise ValueError("Protecao desabilitada: nao existe retomada de checkpoint neste modo. Use --restart.")
    raiz = Path(args.raiz).resolve()
    saida = Path(args.saida).resolve()
    if not raiz.is_dir():
        raise ValueError(f"Pasta raiz inválida: {raiz}")
    excluded = artifacts(saida)
    mod_after_ts = dt_from_yyyy_mm_dd(args.modified_after)
    mod_before_ts = dt_from_yyyy_mm_dd(args.modified_before)
    config = {key: value for key, value in vars(args).items()
              if key not in ("resume", "restart", "workers", "progress", "saida", "disable_abrupt_recovery")}
    config["raiz"] = str(raiz)

    def scan():
        paths = []
        for path in iter_files(raiz, args.follow_symlinks, args.ignore_hidden):
            if path.resolve() in excluded:
                continue
            if pass_filters(path, raiz, args.include_ext, args.exclude_ext,
                            args.min_size, args.max_size, mod_after_ts,
                            mod_before_ts, args.pattern):
                if "\n" in str(path) or "\r" in str(path):
                    raise ValueError(f"Nome de arquivo incompatível com manifesto: {path}")
                paths.append(path)
        return sorted(paths, key=lambda path: path.relative_to(raiz).as_posix())

    with ManifestCheckpoint(saida, config, resume=args.resume, enabled=protected) as checkpoint:
        if not protected:
            print("[INFO] Protecao contra interrupcao abrupta desabilitada; hashes nao serao salvos em checkpoint.", flush=True)
        candidates = scan()
        total = len(candidates)
        signatures = {path: signature(path) for path in candidates}
        results = {}
        reused = 0
        todo = []
        for path in candidates:
            rel = path.relative_to(raiz).as_posix()
            digest = checkpoint.get(rel, signatures[path])
            if digest is not None:
                results[path] = digest
                reused += 1
            else:
                todo.append(path)
        if args.progress:
            print(f"[INFO] Arquivos a processar: {total}; hashes reutilizados: {reused}",
                  file=sys.stderr, flush=True)
        marks = progress_marks(total) if total else []
        next_mark = emit_progress(reused, total, marks, 0) if args.progress else 0
        started_at = time.perf_counter()
        workers = max(1, int(args.workers))
        # Bound in-flight work; checkpoints are committed as files finish.
        iterator = iter(todo)
        with ThreadPoolExecutor(max_workers=workers) as executor:
            pending = {}
            def fill():
                while len(pending) < workers * 2:
                    path = next(iterator, None)
                    if path is None:
                        break
                    pending[executor.submit(hash_file, path, args.algo)] = path
            fill()
            while pending:
                completed, _ = wait(pending, return_when=FIRST_COMPLETED)
                for future in completed:
                    path = pending.pop(future)
                    digest = future.result()
                    if signature(path) != signatures[path]:
                        raise RuntimeError(f"Arquivo mudou durante o cálculo: {path}")
                    rel = path.relative_to(raiz).as_posix()
                    checkpoint.save(rel, signatures[path], digest)
                    results[path] = digest
                    if args.progress:
                        next_mark = emit_progress(len(results), total, marks, next_mark)
                fill()
        # A resume must discard deleted entries and rehash changed/new files.
        if scan() != candidates or any(signature(path) != signatures[path] for path in candidates):
            action = "Retome" if protected else "Reinicie"
            raise RuntimeError(f"A origem mudou durante a geração. {action} para atualizar os hashes.")
        temporary = Path(str(saida) + ".partial")
        with temporary.open("w", encoding="utf-8", newline="\n") as output:
            for path in candidates:
                output.write(f"{results[path]}  {path.relative_to(raiz).as_posix()}\n")
            output.flush()
            os.fsync(output.fileno())
        temporary.replace(saida)
        elapsed = time.perf_counter() - started_at
        print(f"[INFO] Manifesto gerado em: {saida}; arquivos: {total}; "
              f"hashes reutilizados: {reused}; tempo: {elapsed:.2f}s", flush=True)
    return 0


def main() -> int:
    args = parse_args()
    try:
        return generate(args)
    except KeyboardInterrupt:
        message = ("Geração interrompida sem checkpoint; use --restart para recalcular." if getattr(args, "disable_abrupt_recovery", False)
                   else "Geração interrompida; checkpoint preservado. Use --resume.")
        print("[INFO] " + message, file=sys.stderr)
        return 130
    except Exception as exc:
        print(f"[ERRO] {exc}; manifesto anterior preservado.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
