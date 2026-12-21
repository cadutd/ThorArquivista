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
build_bag.py — Constrói pacote BagIt (v0.97) com suporte a profiles de bag-info.

Uso básico:
  python scripts/build_bag.py ./fonte ./bag

Com profile (profiles/apesp-profileBagit.json):
  python scripts/build_bag.py ./fonte ./bag_apesp \
    --profile apesp \
    --organization "APESP" \
    --source-organization "Secretaria X" \
    --contact-name "Carlos Eduardo" \
    --contact-email "carlos@example.org" \
    --description "Transferência 2025-10-30 - Série Y" \
    --profile-param transfer_id=TRF-2025-001 \
    --profile-param transfer_desc="Recolhimento série Y, Unidade Z" \
    --tagmanifest
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import time
from datetime import date
from pathlib import Path
from typing import Iterable, Tuple, List, Dict, Optional

try:
    from .bagit_checkpoint import BagSession, validate_paths
    from .validate_bag import validate_bag
except ImportError:
    from bagit_checkpoint import BagSession, validate_paths
    from validate_bag import validate_bag

CHUNK = 1024 * 1024


def progress_marks(total: int) -> list[tuple[int, int]]:
    marks_by_count = {}
    for percent in range(5, 101, 5):
        mark = max(1, (total * percent + 99) // 100)
        marks_by_count[mark] = percent
    return sorted(marks_by_count.items())


def emit_progress(done: int, total: int, marks: list[tuple[int, int]], next_mark: int, label: str) -> int:
    while next_mark < len(marks) and done >= marks[next_mark][0]:
        percent = marks[next_mark][1]
        print(f"[INFO] {label} {percent}%: processados {done}/{total}; faltam {total - done}", file=sys.stderr)
        next_mark += 1
    return next_mark


# ==========================
# Utilidades de hash/IO
# ==========================
def digest_file(path: Path, algo: str = "sha256") -> str:
    algo = algo.lower()
    try:
        h = getattr(hashlib, algo)()
    except AttributeError as e:
        raise ValueError(f"Algoritmo de hash não suportado: {algo}") from e
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(CHUNK), b""):
            h.update(chunk)
    return h.hexdigest()


def iter_payload_files(
    src: Path,
    pattern: str,
    include_hidden: bool,
    follow_symlinks: bool,
) -> Iterable[Path]:
    visited = set()
    def failed(exc):
        raise exc
    for folder, dirs, files in os.walk(src, followlinks=follow_symlinks, onerror=failed):
        base = Path(folder)
        stat = base.stat()
        key = (stat.st_dev, stat.st_ino)
        if key in visited:
            dirs[:] = []
            continue
        visited.add(key)
        if not include_hidden:
            dirs[:] = [name for name in dirs if not name.startswith(".")]
        if not follow_symlinks:
            dirs[:] = [name for name in dirs if not (base / name).is_symlink()]
        for name in files:
            p = base / name
            relative = p.relative_to(src)
            if not include_hidden and any(part.startswith(".") for part in relative.parts):
                continue
            if not follow_symlinks and p.is_symlink():
                continue
            if relative.match(pattern) or (pattern.startswith("**/") and relative.match(pattern[3:])):
                if "\n" in str(relative) or "\r" in str(relative):
                    raise ValueError("Nome de arquivo incompatível com manifesto BagIt.")
                yield p


def relposix(base: Path, path: Path) -> str:
    """Caminho relativo com separador '/', como exige o padrão BagIt."""
    return path.relative_to(base).as_posix()


def ensure_empty_dir(p: Path):
    if p.exists():
        if p.is_file():
            raise RuntimeError(f"Caminho de destino existe como arquivo: {p}")
        if any(p.iterdir()):
            raise RuntimeError(f"Diretório de destino já existe e não está vazio: {p}")
    else:
        p.mkdir(parents=True, exist_ok=True)


def payload_oxum(files: Iterable[Path]) -> Tuple[int, int]:
    total_bytes = 0
    count = 0
    for f in files:
        s = f.stat()
        total_bytes += int(s.st_size)
        count += 1
    return total_bytes, count


def write_text(p: Path, content: str):
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8", newline="\n") as f:
        f.write(content)
        f.flush()
        os.fsync(f.fileno())


# ==========================
# Profiles: carregar & renderizar
# ==========================
def _resolve_profile_path(profile: str) -> Path:
    """
    Se 'profile' for um caminho existente, usa direto.
    Caso contrário, procura em ../profiles/[profile]-profileBagit.json relativo a este script.
    """
    p = Path(profile)
    if p.exists():
        return p.resolve()
    here = Path(__file__).resolve().parent
    candidate = (here.parent / "profiles" / f"{profile}-profileBagit.json").resolve()
    if candidate.exists():
        return candidate
    raise FileNotFoundError(
        f"Profile não encontrado: {profile}\n"
        f"Tentativas:\n - {p}\n - {candidate}"
    )


def load_bagit_profile(profile: str) -> Dict:
    prof_path = _resolve_profile_path(profile)
    with prof_path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if "bag_info" not in data or not isinstance(data["bag_info"], dict):
        raise ValueError(f"Profile inválido: {prof_path} (faltando objeto 'bag_info')")
    data.setdefault("required_tags", [])
    if not isinstance(data["required_tags"], list):
        raise ValueError(f"'required_tags' deve ser lista no profile: {prof_path}")
    return data


class _Missing(dict):
    def __missing__(self, k):
        return "{" + k + "}"


def _safe_format(template: str, ctx: dict) -> str:
    """Formata preservando placeholders não resolvidos como {chave}."""
    return str(template).format_map(_Missing(**ctx))


def render_bag_info_from_profile(profile_data: dict, ctx: dict) -> List[str]:
    """
    Recebe profile e contexto e devolve linhas 'Tag: Valor' já renderizadas.
    Mantém ordem do JSON (dicts preservam ordem em Python 3.7+).
    """
    lines = []
    for tag, val in profile_data["bag_info"].items():
        if isinstance(val, (str, int, float)):
            rendered = _safe_format(val, ctx)
            if str(rendered).strip() != "":
                lines.append(f"{tag}: {rendered}")
    return lines


def parse_profile_params(kv_list: Optional[List[str]]) -> Dict[str, str]:
    """
    Converte ["k=v", "x=y", "flag"] em dict {"k":"v", "x":"y", "flag":"true"}.
    """
    res: Dict[str, str] = {}
    for item in kv_list or []:
        if "=" in item:
            k, v = item.split("=", 1)
            res[k.strip()] = v
        else:
            res[item.strip()] = "true"
    return res


def _warn_unresolved_placeholders(lines: List[str]) -> List[str]:
    """
    Retorna lista de tags com placeholders ainda não resolvidos {algo}.
    """
    unresolved = []
    for ln in lines:
        if "{" in ln and "}" in ln:
            unresolved.append(ln)
    return unresolved


# ==========================
# Construção do Bag
# ==========================
def build_bag(
    src: Path,
    dst: Path,
    *,
    algo: str = "sha256",
    mode: str = "copy",  # copy | link | move
    include_hidden: bool = False,
    follow_symlinks: bool = False,
    pattern: str = "*",
    organization: str | None = None,
    contact_name: str | None = None,
    contact_email: str | None = None,
    external_description: str | None = None,
    source_organization: str | None = None,
    bag_software_agent: str | None = "ThorArquivista build_bag.py",
    tagmanifest: bool = False,
    profile: str | None = None,
    profile_params: dict | None = None,
    resume: bool = False,
    restart: bool = False,
    disable_abrupt_recovery: bool = False,
) -> Path:
    if not isinstance(disable_abrupt_recovery, bool):
        raise ValueError("disable_abrupt_recovery deve ser booleano.")
    if resume and disable_abrupt_recovery:
        raise ValueError("Protecao desabilitada: nao existe retomada neste modo. Use --restart.")
    src = Path(src).resolve()
    raw_dst = Path(dst).absolute()
    if raw_dst.is_symlink():
        raise ValueError("Destino não pode ser um link simbólico.")
    dst = raw_dst.resolve()
    validate_paths(src, dst)
    if not src.is_dir():
        raise RuntimeError(f"Pasta fonte inválida: {src}")
    algo = algo.lower()
    digest_file_algorithm = hashlib.new(algo)
    if not digest_file_algorithm.digest_size:
        raise ValueError("Algoritmo requer tamanho de digest explícito.")
    if mode not in ("copy", "link", "move"):
        raise ValueError("mode deve ser copy, link ou move.")
    if resume and restart:
        raise ValueError("Use somente resume ou restart.")
    profile_data = load_bagit_profile(profile) if profile else None
    profile_params = profile_params or {}
    configuration = dict(algo=algo, mode=mode, pattern=pattern, include_hidden=include_hidden,
        follow_symlinks=follow_symlinks, organization=organization, contact_name=contact_name,
        contact_email=contact_email, external_description=external_description,
        source_organization=source_organization, bag_software_agent=bag_software_agent,
        tagmanifest=tagmanifest, profile=profile_data, profile_params=profile_params)
    def select():
        return [relposix(src, p) for p in iter_payload_files(src, pattern, include_hidden, follow_symlinks)]
    with BagSession(src, dst, configuration, resume=resume, restart=restart,
                    select=select, digest=digest_file, checkpoint_enabled=not disable_abrupt_recovery) as session:
        if disable_abrupt_recovery:
            print("[INFO] Protecao contra interrupcao abrupta desabilitada; registros de transferencia somente em memoria.", flush=True)
        if session.state["phase"] != "building":
            session.finish(validate_bag)
            return dst
        work = session.work
        data_dir = work / "data"
        data_dir.mkdir(exist_ok=True)
        files_src = [src / rel for rel in session.state["inventory"]]
        print(f"[1/6] Transferindo {len(files_src)} arquivo(s) (mode={mode})...", flush=True)
        transferred = []
        reused = 0
        transfer_marks = progress_marks(len(files_src))
        transfer_next_mark = 0
        for i, p in enumerate(files_src, 1):
            target, cached = session.transfer(relposix(src, p))
            transferred.append(target)
            reused += int(cached)
            transfer_next_mark = emit_progress(i, len(files_src), transfer_marks, transfer_next_mark, "Transferência")
        print(f"[INFO] Transferências reutilizadas: {reused}", flush=True)

        # 3) Calcula manifest do payload
        print("[2/6] Gerando manifest do payload...")
        manifest_path = work / f"manifest-{algo.lower()}.txt"
        transferred_sorted = sorted(transferred, key=lambda x: relposix(data_dir, x))
        manifest_marks = progress_marks(len(transferred_sorted))
        manifest_next_mark = 0
        manifest_start = time.perf_counter()
        with manifest_path.open("w", encoding="utf-8", newline="\n") as mf:
            for i, f in enumerate(transferred_sorted, 1):
                dig = session.record(relposix(data_dir, f))["digest"]
                # caminho relativo ao ROOT do bag, ex.: "data/dir/arquivo.ext"
                path_in_bag = relposix(work, f)
                mf.write(f"{dig}  {path_in_bag}\n")
                manifest_next_mark = emit_progress(i, len(transferred_sorted), manifest_marks, manifest_next_mark, "Manifest")
            mf.flush()
            os.fsync(mf.fileno())
        manifest_elapsed = time.perf_counter() - manifest_start
        print(
            f"[INFO] Manifest finalizado: {len(transferred_sorted)} arquivo(s) em "
            f"{manifest_elapsed:.2f}s; média {manifest_elapsed / len(transferred_sorted):.4f}s/arquivo",
            file=sys.stderr,
        )

        # 4) bagit.txt
        print("[3/6] Escrevendo bagit.txt...")
        bagit_txt = "BagIt-Version: 0.97\nTag-File-Character-Encoding: UTF-8\n"
        write_text(work / "bagit.txt", bagit_txt)

        # 5) bag-info.txt via profile
        print("[4/6] Escrevendo bag-info.txt...")
        total_bytes, count = payload_oxum(transferred)

        # contexto para templates
        ctx = {
            # calculadas
            "bagging_date": date.today().isoformat(),
            "payload_oxum": f"{total_bytes}.{count}",
            "algo": algo.lower(),
            "total_bytes": total_bytes,
            "file_count": count,
            "src": str(src),
            "dst": str(dst),
            # passadas por CLI (mantém nomes simples)
            "organization": organization,
            "source_organization": source_organization,
            "contact_name": contact_name,
            "contact_email": contact_email,
            "external_description": external_description,
            "bag_software_agent": bag_software_agent,
        }
        if profile_params:
            ctx.update(profile_params)

        profile_lines: List[str] = []
        required_tags: List[str] = []

        if profile:
            prof = profile_data
            required_tags = list(prof.get("required_tags", []))
            profile_lines = render_bag_info_from_profile(prof, ctx)

            # valida tags obrigatórias: checar se foram produzidas e não vazias/placeholder
            missing_required = []
            produced_tags = {ln.split(":")[0] for ln in profile_lines if ":" in ln}
            for tag in required_tags:
                if tag not in produced_tags:
                    missing_required.append(tag)

            if missing_required:
                print(
                    "AVISO: as seguintes 'required_tags' do profile não foram geradas:",
                    ", ".join(missing_required),
                    file=sys.stderr,
                )

        # Linhas base: sempre incluímos as tags canônicas
        lines: List[str] = []
        lines.append(f"Bagging-Date: {ctx['bagging_date']}")
        lines.append(f"Payload-Oxum: {ctx['payload_oxum']}")
        if bag_software_agent:
            lines.append(f"Bag-Software-Agent: {bag_software_agent}")

        # Linhas do profile (já formatadas)
        lines.extend(profile_lines)

        # Avisar se sobraram placeholders não resolvidos
        unresolved = _warn_unresolved_placeholders(lines)
        if unresolved:
            print(
                "AVISO: alguns campos em bag-info.txt contêm placeholders não resolvidos {chave}:",
                *("\n  - " + ln for ln in unresolved),
                sep="\n",
                file=sys.stderr,
            )

        write_text(work / "bag-info.txt", "\n".join(lines) + "\n")

        # 6) tagmanifest (opcional)
        if tagmanifest:
            print("[5/6] Gerando tagmanifest...")
            tag_paths = [
                work / "bagit.txt",
                work / "bag-info.txt",
                manifest_path,
            ]
            tagmanifest_path = work / f"tagmanifest-{algo.lower()}.txt"
            with tagmanifest_path.open("w", encoding="utf-8", newline="\n") as tf:
                for p in tag_paths:
                    dig = digest_file(p, algo=algo)
                    tf.write(f"{dig}  {relposix(work, p)}\n")
                tf.flush()
                os.fsync(tf.fileno())

        session.check_stable()
        if not validate_bag(work).is_valid:
            raise RuntimeError("Pacote incompleto ou inválido; origem preservada.")
        session.publish()
        session.finish(validate_bag)
        print("[6/6] Bag construído em:", dst)
        return dst


# ==========================
# CLI
# ==========================
def parse_args(argv=None):
    ap = argparse.ArgumentParser(
        description="Constrói um BagIt (v0.97) a partir de uma pasta fonte."
    )
    ap.add_argument("src", type=Path, help="Pasta fonte (payload)")
    ap.add_argument("dst", type=Path, help="Pasta destino (bag será criado aqui)")
    ap.add_argument("--algo", default="sha256", help="Algoritmo de hash (padrão: sha256)")
    ap.add_argument(
        "--mode",
        choices=["copy", "link", "move"],
        default="copy",
        help="Como transferir os arquivos para data/ (padrão: copy)",
    )
    ap.add_argument("--pattern", default="*", help="Glob de seleção dos arquivos do payload (padrão: *)")
    ap.add_argument("--include-hidden", action="store_true", help="Inclui arquivos ocultos")
    ap.add_argument("--follow-symlinks", action="store_true", help="Segue symlinks")
    ap.add_argument("--tagmanifest", action="store_true", help="Gera tagmanifest do(s) arquivo(s) de tag")
    ap.add_argument("--disable-abrupt-recovery", action="store_true", help="Nao grava checkpoint SQLite; apos parada ou queda, reconstrua em area nova.")
    execution = ap.add_mutually_exclusive_group()
    execution.add_argument("--resume", action="store_true", help="Retoma o checkpoint da construção.")
    execution.add_argument("--restart", action="store_true", help="Reconstrói usando uma nova área de trabalho.")
    # metadados básicos (podem alimentar profiles)
    ap.add_argument("--organization", default=None)
    ap.add_argument("--source-organization", default=None)
    ap.add_argument("--contact-name", default=None)
    ap.add_argument("--contact-email", default=None)
    ap.add_argument("--description", default=None, help="External-Description")
    # profiles
    ap.add_argument("--profile", default=None, help="Nome lógico (profiles/[nome]-profileBagit.json) ou caminho para JSON")
    ap.add_argument(
        "--profile-param",
        action="append",
        default=None,
        help="Parâmetro extra para o profile no formato CHAVE=VALOR (pode repetir)",
    )
    return ap.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    try:
        build_bag(
            src=args.src,
            resume=args.resume,
            restart=args.restart,
            disable_abrupt_recovery=args.disable_abrupt_recovery,
            dst=args.dst,
            algo=args.algo,
            mode=args.mode,
            include_hidden=args.include_hidden,
            follow_symlinks=args.follow_symlinks,
            pattern=args.pattern,
            organization=args.organization,
            source_organization=args.source_organization,
            contact_name=args.contact_name,
            contact_email=args.contact_email,
            external_description=args.description,
            tagmanifest=args.tagmanifest,
            profile=args.profile,
            profile_params=parse_profile_params(args.profile_param),
        )
    except Exception as e:
        print(f"ERRO: {e}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
