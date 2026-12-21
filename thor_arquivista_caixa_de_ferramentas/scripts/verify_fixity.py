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
import errno
import hashlib
import ntpath
import os
import re
import stat
import sys
import time
from pathlib import Path
from typing import Optional, List, Tuple

try:
    from .manifest_checkpoint import ManifestCheckpoint, artifacts
    from .fixity_checkpoint import verify_entries
except ImportError:
    from manifest_checkpoint import ManifestCheckpoint, artifacts
    from fixity_checkpoint import verify_entries

CHUNK = 1024 * 1024  # 1 MiB
# hash + whitespace + path (não vazio, mas pode ter espaços)
LINE_RE = re.compile(r"^([A-Fa-f0-9]+)\s+(.*?)\s*$")


def io_path(path: Path | str, *, windows: Optional[bool] = None) -> str:
    """Use caminhos absolutos estendidos somente nas operações de I/O do Windows."""
    value = os.fspath(path)
    use_windows = os.name == "nt" if windows is None else windows
    if use_windows:
        value = ntpath.abspath(value)
        if not value.startswith("\\\\?\\"):
            value = ("\\\\?\\UNC\\" + value[2:]) if value.startswith("\\\\") else "\\\\?\\" + value
    return value


def retry_io(operation, *, attempts: int = 3):
    """Repete falhas transitórias, inclusive ausência momentânea em compartilhamentos."""
    for attempt in range(attempts):
        try:
            return operation()
        except OSError as exc:
            transient = (
                exc.errno in {errno.ENOENT, errno.EIO, errno.EAGAIN, errno.EBUSY,
                              errno.ETIMEDOUT, errno.ECONNRESET, errno.ENETDOWN,
                              errno.ENETUNREACH, errno.EHOSTUNREACH}
                or getattr(exc, "winerror", None) in {2, 3, 32, 33, 53, 54, 59, 64, 67, 121, 1231, 1232}
            )
            if not transient or attempt + 1 == attempts:
                raise
            time.sleep(0.25 * (2 ** attempt))


def check_entry(root: Path, item: Tuple[str, str], algo: str) -> Tuple[str, str, str, str, str]:
    expected, rel = item
    path = root / Path(rel)
    try:
        actual = retry_io(lambda: hash_file(path, algo)).lower()
    except OSError as exc:
        # Preserve códigos nativos: falhas de rede e caminhos inválidos não são ausência.
        missing = isinstance(exc, FileNotFoundError) and getattr(exc, "winerror", None) in {None, 2, 3}
        if missing:
            try:
                retry_io(lambda: os.stat(io_path(root)))
            except OSError as root_exc:
                return rel, "ERROR", expected, "", f"Raiz inacessível: {root_exc}"
        detail = f"{exc}; caminho completo={path}; caracteres={len(str(path))}"
        return rel, "MISSING" if missing else "ERROR", expected, "", detail
    if actual != expected:
        return rel, "CORRUPT", expected, actual, "Hash gerado diferente do hash no manifesto"
    return rel, "OK", expected, actual, ""


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Verifica fixidez a partir de manifesto BagIt ('<hash>  <caminho/relativo>')."
    )
    p.add_argument("--raiz", required=True, help="Pasta raiz onde os arquivos esperados se encontram.")
    p.add_argument("--manifesto", required=True, help="Arquivo de manifesto (ex.: manifest-sha256.txt).")
    p.add_argument(
        "--algo",
        default=None,
        help="Algoritmo de hash. Se omitido, tenta inferir do nome do manifesto (manifest-<algo>.txt).",
    )
    p.add_argument("--workers", type=int, default=os.cpu_count() or 4, help="Threads de verificação.")
    p.add_argument("--progress", action="store_true", default=False, help="Mostra progresso no stderr.")
    p.add_argument("--disable-abrupt-recovery", action="store_true", help="Nao grava checkpoint por arquivo; apos parada ou queda, reinicie a verificacao.")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--resume", action="store_true", help="Retoma resultados válidos do checkpoint.")
    mode.add_argument("--restart", action="store_true", help="Verifica todos os arquivos novamente (padrão).")
    p.add_argument(
        "--strict-missing",
        action="store_true",
        default=False,
        help="Retorna erro se houver arquivos faltando (padrão: também retorna erro, mas essa flag deixa explícito).",
    )
    p.add_argument(
        "--report-extras",
        action="store_true",
        default=False,
        help="Compatibilidade: o relatório final sempre lista arquivos extras.",
    )
    p.add_argument(
        "--max-list-items",
        type=int,
        default=200,
        help="Máximo de itens por lista no stdout/log. Use 0 para listar tudo.",
    )
    p.add_argument(
        "--report-file",
        default=None,
        help="Arquivo TXT do relatório completo e estruturado. Se omitido, gera automaticamente.",
    )
    return p.parse_args()


def infer_algo_from_filename(path: Path) -> Optional[str]:
    # tenta achar manifest-<algo>.txt
    m = re.search(r"manifest-([A-Za-z0-9_]+)\.txt$", path.name)
    if m:
        return m.group(1).lower()
    return None


def hash_file(p: Path, algo: str) -> str:
    h = hashlib.new(algo)
    with open(io_path(p), "rb") as f:
        while True:
            chunk = f.read(CHUNK)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def list_section_lines(title: str, items: List[str], *, max_items: Optional[int] = None) -> tuple[list[str], bool]:
    lines = ["", f"-- {title} --"]
    if not items:
        lines.append("Nenhum")
        return lines, False
    limited = max_items is not None and max_items > 0 and len(items) > max_items
    shown = items[:max_items] if limited else items
    lines.extend(shown)
    if limited:
        lines.append(f"... {len(items) - len(shown)} item(s) omitidos nesta visualização.")
    return lines, limited


def build_report_lines(
    *,
    mani: Path,
    raiz: Path,
    algo: str,
    total: int,
    ok: int,
    corrupted: List[str],
    missing: List[str],
    mismatches: List[str],
    extras: List[str],
    verify_elapsed: float,
    avg_per_file: float,
    max_list_items: Optional[int] = None,
    full_report_path: Optional[Path] = None,
    structured_records: Optional[List[Tuple[str, str, str, str, str]]] = None,
) -> tuple[list[str], bool]:
    lines = [
        "=== Verificação de fixidez ===",
        f"Manifesto : {mani}",
        f"Raiz      : {raiz}",
        f"Algoritmo : {algo}",
        f"Total no manifesto: {total}",
        f"Arquivos verificados íntegros: {ok}",
        f"Arquivos verificados corrompidos: {len(corrupted)}",
        f"Erros de acesso ou leitura: {len(mismatches) - len(corrupted)}",
        f"Arquivos no manifesto ausentes na pasta analisada: {len(missing)}",
        f"Divergências: {len(mismatches)}",
        f"Arquivos na pasta analisada ausentes no manifesto: {len(extras)}",
        "Busca de extras: " + ("incompleta (a contagem não é conclusiva)" if any("Busca de extras incompleta:" in item for item in mismatches) else "concluída"),
    ]
    omitted = False
    for title, items in (
        ("Arquivos no manifesto ausentes na pasta analisada", missing),
        ("Arquivos verificados corrompidos ou com erro", mismatches),
        ("Arquivos na pasta analisada ausentes no manifesto", extras),
    ):
        section, section_omitted = list_section_lines(title, items, max_items=max_list_items)
        lines.extend(section)
        omitted = omitted or section_omitted

    if full_report_path:
        lines.extend(["", f"Relatório completo: {full_report_path}"])

    lines.extend(
        [
            "",
            "=== Resumo final da verificação ===",
            f"Total no manifesto: {total}",
            f"Arquivos verificados íntegros: {ok}",
            f"Arquivos verificados corrompidos: {len(corrupted)}",
            f"Erros de acesso ou leitura: {len(mismatches) - len(corrupted)}",
            f"Arquivos no manifesto ausentes na pasta analisada: {len(missing)}",
            f"Arquivos na pasta analisada ausentes no manifesto: {len(extras)}",
            f"Tempo de verificação: {verify_elapsed:.2f}s",
            f"Média por arquivo verificado: {avg_per_file:.4f}s/arquivo",
        ]
    )
    if structured_records is not None:
        lines.extend(
            [
                "",
                "=== Dados estruturados para backup incremental ===",
                "# Formato: TSV",
                "# Registros OK são omitidos para reduzir o tamanho do relatório.",
                "# Colunas: status\tpath\texpected_hash\tactual_hash\tdetail",
                "status\tpath\texpected_hash\tactual_hash\tdetail",
            ]
        )
        for status, path, expected_hash, actual_hash, detail in structured_records:
            lines.append(
                "\t".join(
                    [
                        status,
                        path.replace("\t", " "),
                        expected_hash,
                        actual_hash,
                        detail.replace("\t", " "),
                    ]
                )
            )
    return lines, omitted


def default_report_path(manifest: Path) -> Path:
    return manifest.parent / f"{manifest.stem}.fixity-report.txt"


def run(args) -> int:
    protected = not getattr(args, "disable_abrupt_recovery", False)
    if args.resume and not protected:
        raise ValueError("Protecao desabilitada: nao existe retomada de checkpoint neste modo. Use --restart.")

    # remove aspas extras se algum chamador tiver passado com "..." literal
    args.raiz = args.raiz.strip('"').strip("'")
    args.manifesto = args.manifesto.strip('"').strip("'")

    raiz = Path(args.raiz).resolve()
    mani = Path(args.manifesto).resolve()

    try:
        if not stat.S_ISDIR(retry_io(lambda: os.stat(io_path(raiz))).st_mode):
            raise NotADirectoryError(str(raiz))
        if not stat.S_ISREG(retry_io(lambda: os.stat(io_path(mani))).st_mode):
            raise OSError(f"Manifesto não é arquivo regular: {mani}")
    except OSError as exc:
        print(f"[ERRO] Não foi possível acessar raiz ou manifesto: {exc}", file=sys.stderr)
        return 2

    algo = (args.algo or infer_algo_from_filename(mani) or "sha256").lower()
    if algo not in hashlib.algorithms_available:
        print(f"[ERRO] Algoritmo não suportado: {algo}", file=sys.stderr)
        return 2

    with open(io_path(mani), "rb") as manifest_stream:
        manifest_bytes = manifest_stream.read()
    manifest_digest = hashlib.sha256(manifest_bytes).hexdigest()
    entries = []
    seen = set()
    for ln, line in enumerate(manifest_bytes.decode("utf-8-sig").splitlines(), 1):
        if not line or line.lstrip().startswith("#"):
            continue
        match = LINE_RE.match(line)
        if not match or not match.group(2):
            raise ValueError(f"Linha inválida no manifesto: {ln}")
        digest, relative = match.group(1).lower(), match.group(2).replace("\\", "/")
        if relative.startswith("/") or Path(relative).is_absolute() or ntpath.splitdrive(relative)[0] or ".." in Path(relative).parts:
            raise ValueError(f"Caminho não relativo no manifesto: {relative}")
        relative = Path(relative).as_posix()
        if os.path.normcase(relative) in seen:
            raise ValueError(f"Caminho repetido no manifesto: {relative}")
        seen.add(os.path.normcase(relative))
        entries.append((digest, relative))

    if not entries:
        print("[ERRO] Manifesto sem entradas válidas.", file=sys.stderr)
        return 2

    report_path = Path(args.report_file).resolve() if args.report_file else default_report_path(mani)
    if report_path == mani or report_path in {(raiz / relative).resolve() for _, relative in entries}:
        raise ValueError("O relatório não pode sobrescrever o manifesto ou os arquivos verificados.")
    config = {"operation": "VERIFY_FIXITY", "root": str(raiz), "manifest": str(mani),
              "manifest_digest": manifest_digest, "algorithm": algo}
    with ManifestCheckpoint(Path(io_path(report_path)), config, resume=args.resume, enabled=protected) as checkpoint:
        if not protected:
            print("[INFO] Protecao contra interrupcao abrupta desabilitada; resultados nao serao salvos em checkpoint.", flush=True)
        return verify(args, raiz, mani, algo, entries, checkpoint, report_path, manifest_digest)


def verify(args, raiz, mani, algo, entries, checkpoint, report_path, manifest_digest):
    total = len(entries)
    progress_marks_by_count = {}
    for percent in range(5, 101, 5):
        mark = max(1, (total * percent + 99) // 100)
        progress_marks_by_count[mark] = percent
    progress_marks = sorted(progress_marks_by_count.items())
    next_mark_index = 0
    if args.progress:
        print(f"[INFO] Arquivos a verificar: {total} (algo={algo})", file=sys.stderr)
        print("[INFO] Iniciando verificação de arquivos...", file=sys.stderr)

    mismatches: List[str] = []
    corrupted: List[str] = []
    missing: List[str] = []
    structured_records: List[Tuple[str, str, str, str, str]] = []
    ok = 0

    def progress(done, total):
        nonlocal next_mark_index
        while next_mark_index < len(progress_marks) and done >= progress_marks[next_mark_index][0]:
            percent = progress_marks[next_mark_index][1]
            print(f"[INFO] Progresso {percent}%: verificados {done}/{total}; faltam {total - done}",
                  file=sys.stderr, flush=True)
            next_mark_index += 1

    results, verify_elapsed = verify_entries(
        raiz, entries, algo, checkpoint=checkpoint, check_entry=check_entry, io_path=io_path,
        workers=args.workers, progress=progress if args.progress else None,
    )
    with open(io_path(mani), "rb") as manifest_stream:
        if hashlib.sha256(manifest_stream.read()).hexdigest() != manifest_digest:
            action = "Reinicie" if getattr(args, "disable_abrupt_recovery", False) else "Retome"
            raise RuntimeError(f"Manifesto alterado durante a verificação. {action} para verificar novamente.")
    for rel, status, expected_hash, actual_hash, detail in results:
        if status == "OK":
            ok += 1
        else:
            structured_records.append((status, rel, expected_hash, actual_hash, detail))
            if status == "MISSING":
                missing.append(rel)
            elif status == "CORRUPT":
                corrupted.append(rel)
                mismatches.append(f"{rel} :: MISMATCH expected={expected_hash} got={actual_hash}")
            else:
                mismatches.append(f"{rel} :: ERROR {detail}")

    avg_per_file = verify_elapsed / total
    if args.progress:
        print(
            f"[INFO] Verificação finalizada: {total} arquivo(s) verificado(s) em "
            f"{verify_elapsed:.2f}s; média {avg_per_file:.4f}s/arquivo",
            file=sys.stderr,
        )

    # Extras (arquivos em disco não listados)
    extras: List[str] = []
    if args.progress:
        print("[INFO] Procurando arquivos extras em disco...", file=sys.stderr)

    # usa conjunto de strings POSIX para evitar sutilezas de Path
    in_manifest = {rel for _, rel in entries}
    excluded = artifacts(mani) | artifacts(report_path)
    excluded_relative = set()
    for artifact in excluded:
        try:
            excluded_relative.add(artifact.relative_to(raiz).as_posix())
        except ValueError:
            pass
    def scan_extras():
        found = []
        scan_root = io_path(raiz)

        def onerror(exc):
            raise exc

        for root, dirs, files in os.walk(scan_root, onerror=onerror):
            for name in files:
                rel_posix = Path(os.path.relpath(os.path.join(root, name), scan_root)).as_posix()
                if rel_posix not in excluded_relative and rel_posix not in in_manifest:
                    found.append(rel_posix)
        return found

    try:
        extras = retry_io(scan_extras)
    except OSError as exc:
        detail = f"Busca de extras incompleta: {exc}"
        mismatches.append(f"{raiz} :: ERROR {detail}")
        # Erro de enumeração não é um arquivo a restaurar no backup incremental.
        structured_records.append(("SCAN_ERROR", ".", "", "", detail))
    for rel_posix in extras:
        structured_records.append(("EXTRA", rel_posix, "", "", "Arquivo presente na pasta analisada e ausente no manifesto"))
    extras.sort()
    missing.sort()
    corrupted.sort()
    mismatches.sort()
    structured_records.sort(key=lambda item: (item[0], item[1]))

    max_list_items = max(0, int(args.max_list_items))
    full_lines, _ = build_report_lines(
        mani=mani,
        raiz=raiz,
        algo=algo,
        total=total,
        ok=ok,
        corrupted=corrupted,
        missing=missing,
        mismatches=mismatches,
        extras=extras,
        verify_elapsed=verify_elapsed,
        avg_per_file=avg_per_file,
        max_list_items=None,
        structured_records=structured_records,
    )
    os.makedirs(io_path(report_path.parent), exist_ok=True)
    temporary = Path(str(report_path) + ".partial")
    with open(io_path(temporary), "w", encoding="utf-8", newline="\n") as report:
        report.write("\n".join(full_lines) + "\n")
        report.flush()
        os.fsync(report.fileno())
    os.replace(io_path(temporary), io_path(report_path))

    compact_lines, omitted = build_report_lines(
        mani=mani,
        raiz=raiz,
        algo=algo,
        total=total,
        ok=ok,
        corrupted=corrupted,
        missing=missing,
        mismatches=mismatches,
        extras=extras,
        verify_elapsed=verify_elapsed,
        avg_per_file=avg_per_file,
        max_list_items=max_list_items or None,
        full_report_path=report_path,
    )

    print("\n".join(compact_lines))

    # Exit code: 0 se tudo ok; 1 se houve mismatch/missing
    return 0 if (not mismatches and not missing) else 1


def main() -> int:
    args = parse_args()
    try:
        return run(args)
    except KeyboardInterrupt:
        message = ("Verificação interrompida sem checkpoint; use --restart para verificar novamente."
                   if getattr(args, "disable_abrupt_recovery", False)
                   else "Verificação interrompida; checkpoint preservado. Use --resume.")
        print("[INFO] " + message, file=sys.stderr)
        return 130
    except Exception as exc:
        print(f"[ERRO] {exc}; relatório anterior preservado.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
