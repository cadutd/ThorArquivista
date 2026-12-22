"""Compara manifestos pelo hash do conteúdo sem acessar os arquivos originais."""
from __future__ import annotations

import argparse
from collections import defaultdict
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import posixpath
import re
import sys

try:
    from .manifest_checkpoint import ManifestCheckpoint, signature
except ImportError:
    from manifest_checkpoint import ManifestCheckpoint, signature


@dataclass
class ManifestIndex:
    path: Path
    entries: dict[str, str]
    groups: dict[str, list[str]]
    stat: list[int]
    algorithm: str | None
    digest_length: int | None
    repeated_lines: int

    @property
    def duplicates(self):
        return {digest: paths for digest, paths in self.groups.items() if len(paths) > 1}

    @property
    def duplicate_count(self):
        return sum(len(paths) - 1 for paths in self.groups.values())


def _algorithm_hint(path):
    match = re.search(r"(?:tag)?manifest-([\w-]+)\.txt$", path.name, re.IGNORECASE)
    candidate = match.group(1) if match else path.suffix.lstrip(".")
    try:
        return hashlib.new(candidate.lower()).name
    except (ValueError, TypeError):
        return None


def read_manifest_index(path):
    path = Path(path).resolve()
    before = signature(path)
    entries, repeated, length = {}, 0, None
    algorithm = _algorithm_hint(path)
    expected = hashlib.new(algorithm).digest_size * 2 if algorithm else None
    def add_entry(digest, relative, number):
        nonlocal length, repeated
        if not isinstance(digest, str) or not re.fullmatch(r"[a-fA-F0-9]+", digest) or not isinstance(relative, str):
            raise ValueError(f"Hash ou caminho inválido em {path.name}:{number}.")
        digest = digest.lower()
        relative = posixpath.normpath(relative.replace("\\", "/"))
        if relative in ("", ".", "/") or len(digest) % 2 or (expected and len(digest) != expected):
            raise ValueError(f"Hash ou caminho inválido em {path.name}:{number}.")
        if length is not None and length != len(digest):
            raise ValueError(f"Tamanhos de hash diferentes em {path.name}:{number}.")
        length = len(digest)
        if relative in entries:
            if entries[relative] != digest:
                raise ValueError(f"Caminho com hashes conflitantes em {path.name}:{number}: {relative}")
            repeated += 1
            return
        entries[relative] = digest

    with path.open("r", encoding="utf-8-sig", newline=None) as stream:
        if path.suffix.lower() == ".json":
            data = json.load(stream)
            if not isinstance(data, dict) or data.get("version") != 1 or not isinstance(data.get("entries"), dict):
                raise ValueError("JSON não é um manifesto completo de origem do Thor (versão 1).")
            try:
                algorithm = hashlib.new(data["algorithm"]).name
                expected = hashlib.new(algorithm).digest_size * 2
            except (KeyError, TypeError, ValueError):
                raise ValueError("Algoritmo inválido no manifesto JSON.") from None
            for number, (relative, entry) in enumerate(data["entries"].items(), 1):
                if not isinstance(entry, dict):
                    raise ValueError("Entrada inválida no manifesto JSON.")
                add_entry(entry.get("digest"), relative, number)
        else:
            for number, raw in enumerate(stream, 1):
                line = raw.rstrip("\r\n")
                if not line.strip() or line.lstrip().startswith("#"):
                    continue
                match = re.fullmatch(r"([a-fA-F0-9]+)(  |[ \t])(.+)", line)
                if not match:
                    raise ValueError(f"Linha inválida em {path.name}:{number}; esperado '<hash>  <caminho>'.")
                digest, separator, relative = match.groups()
                if separator == " " and relative.startswith("*"):
                    relative = relative[1:]  # GNU binary checksum format.
                add_entry(digest, relative, number)
    if signature(path) != before:
        raise RuntimeError(f"Manifesto alterado durante a leitura: {path}")
    groups = defaultdict(list)
    for relative, digest in entries.items():
        groups[digest].append(relative)
    return ManifestIndex(path, entries, dict(groups), before, algorithm, length, repeated)


def compare_manifests(manifest_a, manifest_b):
    a, b = read_manifest_index(manifest_a), read_manifest_index(manifest_b)
    if a.entries and b.entries:
        if a.digest_length != b.digest_length or (a.algorithm and b.algorithm and a.algorithm != b.algorithm):
            raise ValueError("Os dois manifestos devem usar o mesmo algoritmo de hash.")
    only_b = sorted((path, digest) for path, digest in b.entries.items() if digest not in a.groups)
    only_a = sorted((path, digest) for path, digest in a.entries.items() if digest not in b.groups)
    return a, b, only_b, only_a


def default_report_path(manifest_b):
    path = Path(manifest_b).resolve()
    return path.with_name(path.stem + ".comparacao-manifestos.txt")


def validate_paths(manifest_a, manifest_b, report_file=None):
    inputs = [Path(value).resolve() for value in (manifest_a, manifest_b)]
    if any(not path.is_file() for path in inputs):
        raise ValueError("Selecione dois arquivos de manifesto existentes.")
    report = Path(report_file).resolve() if report_file else default_report_path(inputs[1])
    if report.is_dir():
        raise ValueError("O relatório deve ser um arquivo TXT.")
    for output in (report, Path(str(report) + ".partial"), Path(str(report) + ".lock")):
        for source in inputs:
            if output.resolve() == source or (output.exists() and output.samefile(source)):
                raise ValueError("O relatório e seus auxiliares não podem substituir os manifestos de entrada.")
    return *inputs, report


def summary_lines(a, b, only_b, only_a):
    return [
        f"Total de arquivos no manifesto A: {len(a.entries)}",
        f"Total de arquivos no manifesto B: {len(b.entries)}",
        f"Total de arquivos no manifesto B que não existem no manifesto A: {len(only_b)}",
        f"Total de arquivos no manifesto A que não existem no manifesto B: {len(only_a)}",
        f"Total de duplicatas encontradas no manifesto A: {a.duplicate_count}",
        f"Total de duplicatas encontradas no manifesto B: {b.duplicate_count}",
    ]


def render_report(a, b, only_b, only_a, *, list_duplicates_a=False, list_duplicates_b=False):
    lines = ["=== Comparação de manifestos ===", f"Manifesto A: {a.path}", f"Manifesto B: {b.path}",
        "Critério de existência: hash do conteúdo; o caminho pode ser diferente.",
        f"Algoritmo A: {a.algorithm or 'não identificado pelo nome'}",
        f"Algoritmo B: {b.algorithm or 'não identificado pelo nome'}",
        "Os manifestos devem usar o mesmo algoritmo. A comparação não acessa os arquivos originais.",
        "Duplicatas são cópias excedentes por hash: um grupo de N caminhos tem N-1 duplicatas.", "",
        *summary_lines(a, b, only_b, only_a)]
    for label, index in (("A", a), ("B", b)):
        groups = index.duplicates
        lines += [f"Grupos de duplicatas no manifesto {label}: {len(groups)}",
            f"Arquivos em grupos de duplicatas no manifesto {label}: {sum(map(len, groups.values()))}",
            f"Linhas repetidas do mesmo caminho ignoradas em {label}: {index.repeated_lines}"]
    lines += ["", f"=== Arquivos no manifesto B que não existem no manifesto A ({len(only_b)}) ==="]
    lines.extend(f"{digest}  {path}" for path, digest in only_b)
    if not only_b:
        lines.append("Nenhum arquivo.")
    for label, index, enabled in (("A", a, list_duplicates_a), ("B", b, list_duplicates_b)):
        lines.append("")
        if not enabled:
            lines.append(f"Listagem de duplicatas do manifesto {label}: não solicitada.")
            continue
        lines.append(f"=== Listagem de duplicatas do manifesto {label} ===")
        for digest, paths in sorted(index.duplicates.items()):
            lines.append(f"Hash: {digest} | Arquivos: {len(paths)} | Duplicatas adicionais: {len(paths)-1}")
            lines.extend(f"  {path}" for path in sorted(paths))
        if not index.duplicates:
            lines.append("Nenhuma duplicata encontrada.")
    return "\n".join(lines) + "\n"


def run_comparison(manifest_a, manifest_b, report_file=None, *, list_duplicates_a=False, list_duplicates_b=False):
    if type(list_duplicates_a) is not bool or type(list_duplicates_b) is not bool:
        raise ValueError("As opções de listagem devem ser booleanas.")
    manifest_a, manifest_b, report = validate_paths(manifest_a, manifest_b, report_file)
    with ManifestCheckpoint(report, {}, resume=False, enabled=False):
        validate_paths(manifest_a, manifest_b, report)
        a, b, only_b, only_a = compare_manifests(manifest_a, manifest_b)
        text = render_report(a, b, only_b, only_a,
            list_duplicates_a=list_duplicates_a, list_duplicates_b=list_duplicates_b)
        temporary = Path(str(report) + ".partial")
        with temporary.open("w", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        if signature(a.path) != a.stat or signature(b.path) != b.stat:
            raise RuntimeError("Manifesto alterado durante a comparação; execute novamente.")
        temporary.replace(report)
    return report, summary_lines(a, b, only_b, only_a)


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifesto-a", required=True, type=Path)
    parser.add_argument("--manifesto-b", required=True, type=Path)
    parser.add_argument("--relatorio", type=Path)
    parser.add_argument("--listar-duplicatas-a", action="store_true")
    parser.add_argument("--listar-duplicatas-b", action="store_true")
    args = parser.parse_args(argv)
    try:
        report, summary = run_comparison(args.manifesto_a, args.manifesto_b, args.relatorio,
            list_duplicates_a=args.listar_duplicatas_a, list_duplicates_b=args.listar_duplicatas_b)
        print("\n".join(summary), flush=True)
        print(f"Relatório completo: {report}", flush=True)
        return 0
    except KeyboardInterrupt:
        print("Comparação interrompida; execute novamente. Relatório anterior preservado.", file=sys.stderr)
        return 130
    except Exception as exc:
        print(f"ERRO: {exc}; relatório anterior preservado.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
