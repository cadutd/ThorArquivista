"""Contrato de consulta exclusivamente SQLite, sem resolver caminhos da origem."""
from __future__ import annotations

import json

from .storage import connect, roots

SELECT_FILES = """SELECT a.*,a.id AS id_arquivo,r.id_inventario,r.storage,r.rotulo,e.publicado_em,
 e.status AS status_execucao,e.enumeracao_completa FROM arquivos a JOIN raizes r ON r.id=a.id_raiz
 JOIN execucoes e ON e.id=a.id_execucao_publicacao WHERE a.id_execucao_publicacao=r.id_ultima_publicacao"""
SORTS = {"id": "a.id", "nome": "a.nome_arquivo", "tamanho": "COALESCE(a.tamanho_bytes,-1)", "caminho": "a.caminho_relativo"}


def file_sql(filters=None, *, after=None, order="id"):
    filters = dict(filters or {})
    allowed = {"id_raiz", "prefixo", "nome", "extensao", "status", "tamanho_min", "tamanho_max", "sha256"}
    if filters.keys() - allowed or order not in SORTS:
        raise ValueError("Filtro ou ordenacao nao permitido.")
    sql, values = SELECT_FILES, []
    for key, column in (("id_raiz", "a.id_raiz"), ("extensao", "a.extensao"), ("status", "a.status"), ("sha256", "a.sha256")):
        value = filters.get(key)
        if value not in (None, ""):
            sql += f" AND {column}=?"
            values.append(value.lstrip(".").casefold() if key == "extensao" else value)
    for key, column, prefix in (("prefixo", "a.caminho_relativo", True), ("nome", "a.nome_arquivo", False)):
        value = filters.get(key)
        if value:
            escaped = value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            sql += f" AND {column} LIKE ? ESCAPE '\\'"
            values.append(escaped + "%" if prefix else "%" + escaped + "%")
    for key, operator in (("tamanho_min", ">="), ("tamanho_max", "<=")):
        if filters.get(key) not in (None, ""):
            number = int(filters[key])
            if number < 0:
                raise ValueError("Tamanho nao pode ser negativo.")
            sql += f" AND a.tamanho_bytes{operator}?"
            values.append(number)
    expression = SORTS[order]
    if after is not None:
        if order == "id":
            sql += " AND a.id>?"
            values.append(int(after["id"]))
        else:
            sql += f" AND ({expression}>? OR ({expression}=? AND a.id>?))"
            values.extend((after["valor"], after["valor"], int(after["id"])))
    return sql + f" ORDER BY {expression},a.id", values


def files_page(database, filters=None, *, after=None, order="id", limit=200, cancel=None):
    if not 1 <= limit <= 1000:
        raise ValueError("Pagina deve conter entre 1 e 1000 registros.")
    sql, values = file_sql(filters, after=after, order=order)
    with connect(database, cancel=cancel) as db:
        rows = [dict(row) for row in db.execute(sql + " LIMIT ?", [*values, limit + 1])]
    more = len(rows) > limit
    rows = rows[:limit]
    cursor = None
    if more:
        last = rows[-1]
        key = {"nome": "nome_arquivo", "caminho": "caminho_relativo", "tamanho": "tamanho_bytes"}.get(order)
        cursor = {"id": last["id"], "valor": (last[key] if last[key] is not None else -1) if key else last["id"]}
    return {"registros": rows, "proximo_cursor": cursor}


def summary_connection(db):
    inventory = dict(db.execute("SELECT * FROM inventario").fetchone())
    publications, result = [], []
    for root in roots(db):
        current = db.execute("SELECT * FROM execucoes WHERE id=?", (root["id_ultima_publicacao"],)).fetchone()
        totals = {row["status"]: row["total"] for row in db.execute("SELECT status,COUNT(*) AS total FROM arquivos WHERE id_raiz=? GROUP BY status", (root["id"],))}
        valid = db.execute("SELECT COUNT(*),COALESCE(SUM(tamanho_bytes),0) FROM vw_arquivos_analisaveis WHERE id_raiz=?", (root["id"],)).fetchone()
        active = db.execute("SELECT id,id_operacao,status FROM execucoes WHERE id_raiz=? AND publicado_em IS NULL AND json_extract(parametros_json,'$.descartada') IS NOT 1 ORDER BY iniciado_em DESC LIMIT 1", (root["id"],)).fetchone()
        state = "Nao inventariado" if not current else "Publicado com erros" if current["status"] == "concluida_com_erros" else "Publicado"
        if active:
            state = "Em processamento" if active["status"] in ("pendente", "executando") else "Interrompido; publicacao anterior mantida"
        result.append({**root, "estado": state, "contagens_atuais": totals, "presentes_com_hash": valid[0], "volume_logico_bytes": valid[1],
                       "ultima_execucao": dict(current) if current else None,
                       "metricas_ultima_execucao": json.loads(current["contadores_json"]) if current else {},
                       "operacao_recuperavel": dict(active) if active else None})
        publications.append(current)
    pending = any(item is None for item in publications)
    partial = any(item is not None and (not item["enumeracao_completa"] or item["status"] != "concluida") for item in publications)
    dates = {item["publicado_em"] for item in publications if item is not None}
    return {"inventario": inventory, "raizes": result, "cobertura": "nao_inventariado" if not dates else "parcial" if pending or partial else "mista" if len(dates) > 1 else "completa",
            "presentes_com_hash": sum(root["presentes_com_hash"] for root in result),
            "volume_logico_bytes": sum(root["volume_logico_bytes"] for root in result),
            "observacao": "Datas e cobertura sao individuais por raiz; inventario nao e snapshot transacional da origem."}


def summary(database, *, cancel=None, integrity=False):
    with connect(database, integrity=integrity, cancel=cancel) as db:
        db.execute("BEGIN")
        return summary_connection(db)


def executions(database, *, root_id=None, limit=200, cancel=None):
    with connect(database, cancel=cancel) as db:
        return [dict(row) for row in db.execute("SELECT * FROM execucoes" + (" WHERE id_raiz=?" if root_id else "") + " ORDER BY iniciado_em DESC,id DESC LIMIT ?", ([root_id] if root_id else []) + [min(1000, max(1, limit))])]


def errors(database, *, execution_id=None, category=None, prefix=None, after=0, limit=200, cancel=None):
    clause, values = "", [after]
    for value, column in ((execution_id, "o.id_execucao"), (category, "o.categoria")):
        if value:
            clause += f" AND {column}=?"
            values.append(value)
    if prefix:
        clause += " AND substr(o.caminho_relativo,1,length(?))=?"
        values.extend((prefix, prefix))
    values.append(min(1000, max(1, limit)))
    with connect(database, cancel=cancel) as db:
        return [dict(row) for row in db.execute("SELECT o.*,e.id_passagem AS passagem_atual FROM ocorrencias_execucao o JOIN execucoes e ON e.id=o.id_execucao WHERE o.id>?" + clause + " ORDER BY o.id LIMIT ?", values)]


def file_detail(database, file_id, *, cancel=None):
    with connect(database, cancel=cancel) as db:
        db.execute("BEGIN")
        row = db.execute("SELECT * FROM arquivos WHERE id=?", (int(file_id),)).fetchone()
        if row is None:
            raise ValueError("Ocorrencia inexistente.")
        history = [dict(item) for item in db.execute("SELECT * FROM historico_alteracoes WHERE id_arquivo=? ORDER BY id DESC LIMIT 200", (int(file_id),))]
        return {"arquivo": dict(row), "historico": history, "limite_historico": 200}
