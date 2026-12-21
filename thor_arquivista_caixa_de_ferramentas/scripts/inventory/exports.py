"""Exportacao streaming e copia SQLite consistente. AGPL-3.0-or-later."""
from __future__ import annotations

import csv
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3

from .engine import Cancelled
from .paths import local_database, outside_roots
from .query import file_sql, summary_connection
from .storage import WriterLock, connect, identifier, roots

COLUMNS = ("id_inventario", "id_raiz", "storage", "rotulo", "id_arquivo", "caminho_relativo", "diretorio_relativo",
           "nome_arquivo", "extensao", "tamanho_bytes", "mtime_ns", "ctime_ns", "data_criacao_ns", "sha256", "origem_hash",
           "hash_calculado_em", "ultima_observacao_em", "status", "id_execucao_publicacao", "publicado_em", "status_execucao", "enumeracao_completa")


def target_path(db, database, output, overwrite):
    target = outside_roots(output, roots(db))
    source = Path(database).resolve()
    if target == source or (target.exists() and os.path.samefile(target, source)):
        raise ValueError("A saida nao pode sobrescrever o proprio inventario.")
    if target.exists() and not overwrite:
        raise FileExistsError("Saida ja existe; confirme --sobrescrever.")
    return target


def check_cancel(cancel):
    if cancel and cancel.is_set():
        raise Cancelled("Exportacao cancelada; saida anterior mantida.")


def iso_ns(value):
    return datetime.fromtimestamp(value / 1_000_000_000, timezone.utc).isoformat() if value is not None else ""


def export_csv(database, output, *, format="csv", filters=None, overwrite=False, allow_partial=False, cancel=None):
    if format not in ("csv", "csv-legado", "erros"):
        raise ValueError("Formato desconhecido.")
    with connect(database, cancel=cancel) as db:
        db.execute("BEGIN")
        target = target_path(db, database, output, overwrite)
        coverage = summary_connection(db)
        selection = dict(filters or {})
        metadata = None
        if format == "csv-legado":
            if not selection.get("id_raiz"):
                raise ValueError("CSV legado exige uma unica raiz explicita.")
            selected = next((root for root in coverage["raizes"] if root["id"] == selection["id_raiz"]), None)
            if selected is None or not selected["ultima_execucao"]:
                raise ValueError("Raiz nao publicada.")
            published = selected["ultima_execucao"]
            if (not published["enumeracao_completa"] or published["status"] != "concluida") and not allow_partial:
                raise ValueError("Publicacao parcial: confirme --aceitar-parcial para exportar legado.")
            selection["status"] = "presente"
            metadata = {"id_inventario": coverage["inventario"]["id"], "raiz": selected,
                        "aviso": "ctime e mtime em UTC ISO 8601; ctime nao significa criacao no Linux. Cobertura parcial nao representa todo o acervo."}
            if Path(str(target) + ".metadata.json").exists() and not overwrite:
                raise FileExistsError("Metadados de saida ja existem; confirme sobrescrita.")
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_name(target.name + "." + identifier() + ".partial")
        count = 0
        try:
            with temporary.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.writer(stream)
                if format == "erros":
                    names = ("id", "id_execucao", "caminho_relativo", "etapa", "categoria", "codigo_erro", "mensagem", "registrado_em", "id_passagem")
                    writer.writerow(names)
                    clause, values = " WHERE 1=1", []
                    if selection.keys() - {"id_execucao", "categoria", "prefixo", "ids"}:
                        raise ValueError("Filtro de erros desconhecido.")
                    for key, column in (("id_execucao", "id_execucao"), ("categoria", "categoria")):
                        if selection.get(key):
                            clause += f" AND {column}=?"
                            values.append(selection[key])
                    if selection.get("prefixo"):
                        clause += " AND substr(caminho_relativo,1,length(?))=?"
                        values.extend((selection["prefixo"], selection["prefixo"]))
                    if selection.get("ids"):
                        ids = [int(value) for value in selection["ids"]]
                        clause += " AND id IN (" + ",".join("?" for _ in ids) + ")"
                        values.extend(ids)
                    cursor = db.execute("SELECT * FROM ocorrencias_execucao" + clause + " ORDER BY id", values)
                else:
                    names = COLUMNS
                    writer.writerow(("sha256", "tamanho", "caminho_relativo", "ctime", "mtime") if metadata else names)
                    sql, values = file_sql(selection)
                    cursor = db.execute(sql, values)
                for row in cursor:
                    check_cancel(cancel)
                    if metadata:
                        if row["sha256"] is None or row["tamanho_bytes"] is None:
                            continue
                        relative = row["caminho_relativo"]
                        if relative != relative.strip() or "\\" in relative:
                            raise ValueError("Caminho nao representavel fielmente pelo consumidor legado; use CSV completo/SQLite.")
                        writer.writerow((row["sha256"], row["tamanho_bytes"], relative, iso_ns(row["ctime_ns"]), iso_ns(row["mtime_ns"])))
                    else:
                        writer.writerow([row[name] for name in names])
                    count += 1
                stream.flush()
                os.fsync(stream.fileno())
            check_cancel(cancel)
            temporary.replace(target)
            if metadata:
                metadata["quantidade"] = count
                meta_path = Path(str(target) + ".metadata.json")
                meta_temp = meta_path.with_name(meta_path.name + "." + identifier() + ".partial")
                try:
                    meta_temp.write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                    meta_temp.replace(meta_path)
                finally:
                    meta_temp.unlink(missing_ok=True)
            return {"saida": str(target), "registros": count, "cobertura": coverage["cobertura"]}
        finally:
            temporary.unlink(missing_ok=True)


def portable_copy(database, output, *, overwrite=False, cancel=None):
    database = local_database(database)
    with WriterLock(database), connect(database, integrity=True) as source:
        if source.execute("SELECT 1 FROM execucoes WHERE publicado_em IS NULL AND json_extract(parametros_json,'$.descartada') IS NOT 1 LIMIT 1").fetchone():
            raise ValueError("Ha operacoes recuperaveis; retome ou descarte antes de gerar copia portatil.")
        target = target_path(source, database, output, overwrite)
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_name(target.name + "." + identifier() + ".partial")
        try:
            destination = sqlite3.connect(temporary)
            try:
                source.backup(destination, pages=256, progress=lambda *args: check_cancel(cancel))
                if destination.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                    raise ValueError("Copia SQLite invalida.")
                if destination.execute("SELECT id FROM inventario").fetchone()[0] != source.execute("SELECT id FROM inventario").fetchone()[0]:
                    raise ValueError("Identidade do inventario nao corresponde.")
                destination.execute("PRAGMA journal_mode=DELETE")
            finally:
                destination.close()
            check_cancel(cancel)
            temporary.replace(target)
            return {"saida": str(target)}
        finally:
            temporary.unlink(missing_ok=True)
