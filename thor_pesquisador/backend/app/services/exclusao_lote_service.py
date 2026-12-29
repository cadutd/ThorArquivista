"""Reversible, audited bulk deletion with durable background processing."""
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.orm import Session

from app.db.mongo import registros_collection
from app.models.editorial import EditorialRegistro, EventoEditorial
from app.models.exclusao_lote import ExclusaoLote, ExclusaoLoteItem
from app.models.instrumento import Instrumento
from app.models.user import Usuario
from app.schemas.editorial import ExclusaoLoteIn
from app.services.editorial_service import invalidar_publicacao
from app.services.permissao_service import require

PRAZO_DIAS = 30
TAMANHO_LOTE = 100
ATIVOS = {"PENDENTE", "EXCLUINDO", "FALHOU", "RESTAURANDO"}


def _saida(job, db=None):
    pending = 0
    if db is not None:
        pending = db.scalar(select(func.count()).select_from(ExclusaoLoteItem).where(
            ExclusaoLoteItem.lote_id == job.id,
            ExclusaoLoteItem.status.in_({"INTENCAO", "CONCLUIDO", "RESTAURACAO_INTENCAO"}))) or 0
    return {
        "id": str(job.id),
        "instrumento_id": str(job.instrumento_id),
        "modo": job.modo,
        "status": job.status,
        "total": job.total,
        "processados": job.processados,
        "ignorados": job.ignorados,
        "restaurados": job.restaurados,
        "expira_em": job.expira_em,
        "criado_em": job.criado_em,
        "erro": job.erro,
        "pode_restaurar": bool(
            job.status in {"CONCLUIDA", "FALHOU"}
            and (job.expira_em is None or job.expira_em > datetime.now(UTC))
            and pending > 0
        ),
    }


def listar(db: Session, instrumento_id: uuid.UUID):
    require(db, "registros_excluir", instrumento_id)
    instrumento = db.get(Instrumento, instrumento_id)
    if not instrumento:
        raise HTTPException(404, "Instrumento nao encontrado.")
    coll = registros_collection()
    total_elegiveis = coll.count_documents({
        "instrumento_id": str(instrumento_id), "status": {"$ne": "EXCLUIDO"}})
    jobs = db.scalars(select(ExclusaoLote).where(
        ExclusaoLote.instrumento_id == instrumento_id
    ).order_by(ExclusaoLote.criado_em.desc()).limit(20))
    return {"instrumento_nome": instrumento.nome, "total_elegiveis": total_elegiveis,
            "items": [_saida(job, db) for job in jobs]}


def solicitar(db: Session, instrumento_id: uuid.UUID, payload: ExclusaoLoteIn):
    usuario = require(db, "registros_excluir", instrumento_id)
    instrumento = db.scalar(select(Instrumento).where(
        Instrumento.id == instrumento_id).with_for_update())
    if not instrumento:
        raise HTTPException(404, "Instrumento nao encontrado.")
    if instrumento.status == "ARQUIVADO":
        raise HTTPException(409, "Instrumento arquivado.")
    existing = db.get(ExclusaoLote, payload.operacao_id)
    if existing:
        expected_mode = "INSTRUMENTO" if payload.todos else "SELECIONADOS"
        expected_ids = None if payload.todos else sorted(payload.registro_ids)
        if (existing.instrumento_id != instrumento_id or existing.usuario_id != usuario.id
                or existing.modo != expected_mode or existing.registro_ids != expected_ids):
            raise HTTPException(409, "Identificador de operacao reutilizado.")
        return _saida(existing, db)
    if payload.todos:
        if payload.confirmacao != instrumento.nome:
            raise HTTPException(422, "Digite o nome exato do instrumento para confirmar.")
        cutoff = datetime.now(UTC)
        query = {"instrumento_id": str(instrumento_id), "status": {"$ne": "EXCLUIDO"},
                 "$or": [{"criado_em": {"$lte": cutoff}}, {"criado_em": {"$exists": False}}]}
        total = registros_collection().count_documents(query)
        newest = next(iter(registros_collection().find(query, {"_id": 1})
                           .sort("_id", -1).limit(1)), None)
        if total == 0 or not newest:
            raise HTTPException(409, "Nao ha registros elegiveis para exclusao.")
        registro_ids, cursor_max, modo = None, newest["_id"], "INSTRUMENTO"
    else:
        if payload.confirmacao != "EXCLUIR":
            raise HTTPException(422, "Digite EXCLUIR para confirmar.")
        query = {"instrumento_id": str(instrumento_id),
                 "_id": {"$in": payload.registro_ids},
                 "status": {"$ne": "EXCLUIDO"}}
        found = [doc["_id"] for doc in registros_collection().find(query, {"_id": 1})]
        if len(found) != len(payload.registro_ids):
            raise HTTPException(409, "A selecao mudou. Atualize os registros e tente novamente.")
        total = len(found)
        registro_ids, cursor_max, modo = sorted(found), None, "SELECIONADOS"

    active = db.scalar(select(func.count()).select_from(ExclusaoLote).where(
        ExclusaoLote.instrumento_id == instrumento_id,
        ExclusaoLote.status.in_(ATIVOS))) or 0
    if active:
        raise HTTPException(409, "Ja existe uma operacao de exclusao ou restauracao em andamento.")

    job = ExclusaoLote(
        id=payload.operacao_id, instrumento_id=instrumento_id, usuario_id=usuario.id,
        agente=usuario.nome, modo=modo, registro_ids=registro_ids, cursor_max=cursor_max,
        criado_ate=cutoff if payload.todos else None,
        status="PENDENTE", total=total)
    db.add(job)
    instrumento.geracao_publica += 1
    db.commit()
    return _saida(job, db)


def restaurar(db: Session, instrumento_id: uuid.UUID, lote_id: uuid.UUID):
    require(db, "registros_excluir", instrumento_id)
    job = db.scalar(select(ExclusaoLote).where(
        ExclusaoLote.id == lote_id, ExclusaoLote.instrumento_id == instrumento_id
    ).with_for_update())
    if not job:
        raise HTTPException(404, "Operacao de exclusao nao encontrada.")
    if job.expira_em and job.expira_em <= datetime.now(UTC):
        raise HTTPException(410, "O prazo de restauracao expirou.")
    if job.status not in {"CONCLUIDA", "FALHOU"}:
        raise HTTPException(409, "A operacao ainda nao pode ser restaurada.")
    pending = db.scalar(select(func.count()).select_from(ExclusaoLoteItem).where(
        ExclusaoLoteItem.lote_id == job.id,
        ExclusaoLoteItem.status.in_({"INTENCAO", "CONCLUIDO", "RESTAURACAO_INTENCAO"}))) or 0
    if not pending:
        raise HTTPException(409, "Nao ha registros pendentes de restauracao.")
    instrumento = db.scalar(select(Instrumento).where(
        Instrumento.id == instrumento_id).with_for_update())
    if not instrumento:
        raise HTTPException(404, "Instrumento nao encontrado.")
    if job.status == "CONCLUIDA":
        job.restauracao_cursor = None
        job.restaurados = 0
    job.status, job.erro = "RESTAURANDO", None
    instrumento.geracao_publica += 1
    db.commit()
    return _saida(job, db)


def _audit(db, job, actor, registro_id, acao, anterior, novo, versao, resultado):
    event_id = uuid.uuid5(uuid.NAMESPACE_URL, f"thor:{job.id}:{registro_id}:{acao}")
    if db.get(EventoEditorial, event_id):
        return
    db.add(EventoEditorial(
        id=event_id, instrumento_id=job.instrumento_id, registro_id=registro_id,
        usuario_id=actor.id, agente=job.agente, acao=acao, estado_anterior=anterior,
        estado_novo=novo, versao=versao, resultado={"lote_id": str(job.id), **resultado}))


def _claim(db, lote_id=None):
    now = datetime.now(UTC)
    query = select(ExclusaoLote).where(or_(
        ExclusaoLote.status == "PENDENTE",
        (ExclusaoLote.status.in_({"EXCLUINDO", "RESTAURANDO"}) &
         or_(ExclusaoLote.lease_ate.is_(None), ExclusaoLote.lease_ate < now))
    ))
    if lote_id:
        query = query.where(ExclusaoLote.id == lote_id)
    job = db.scalar(query.order_by(ExclusaoLote.criado_em)
                    .with_for_update(skip_locked=True).limit(1))
    if not job:
        return None
    token = uuid.uuid4()
    if job.status == "PENDENTE":
        job.status = "EXCLUINDO"
    job.lease_token, job.lease_ate = token, now + timedelta(minutes=3)
    db.commit()
    return job.id, token


def _intent_ids(db, job):
    return list(db.scalars(select(ExclusaoLoteItem.registro_id).where(
        ExclusaoLoteItem.lote_id == job.id,
        ExclusaoLoteItem.status == "INTENCAO"
    ).order_by(ExclusaoLoteItem.registro_id).limit(TAMANHO_LOTE)))


def _ids_to_delete(job):
    if job.modo == "SELECIONADOS":
        return [rid for rid in job.registro_ids if job.cursor is None or rid > job.cursor][:TAMANHO_LOTE]
    query = {"instrumento_id": str(job.instrumento_id),
             "status": {"$ne": "EXCLUIDO"},
             "_id": {"$lte": job.cursor_max}}
    if job.criado_ate:
        query["$or"] = [{"criado_em": {"$lte": job.criado_ate}},
                        {"criado_em": {"$exists": False}}]
    if job.cursor:
        query["_id"]["$gt"] = job.cursor
    return [doc["_id"] for doc in registros_collection().find(query, {"_id": 1})
            .sort("_id", 1).limit(TAMANHO_LOTE)]


def _delete_chunk(db, job, token, instrument, actor):
    ids = _intent_ids(db, job)
    recovered_intents = bool(ids)
    if not ids:
        ids = _ids_to_delete(job)
    if not ids:
        job.status = "CONCLUIDA"
        job.lease_token = job.lease_ate = None
        job.expira_em = datetime.now(UTC) + timedelta(days=PRAZO_DIAS)
        job.ignorados = max(job.total - job.processados, 0)
        db.execute(update(EditorialRegistro).where(
            EditorialRegistro.instrumento_id == job.instrumento_id,
            EditorialRegistro.registro_id.in_(select(ExclusaoLoteItem.registro_id).where(
                ExclusaoLoteItem.lote_id == job.id,
                ExclusaoLoteItem.status == "CONCLUIDO"))
        ).values(retencao_bloqueada=False, reter_ate=job.expira_em))
        invalidar_publicacao(db, instrument)
        db.commit()
        return

    if not recovered_intents:
        eligible_docs = list(registros_collection().find({
            "instrumento_id": str(job.instrumento_id),
            "_id": {"$in": ids},
            "status": {"$ne": "EXCLUIDO"}}, {"_id": 1, "status": 1, "_revision": 1}))
        docs_by_id = {doc["_id"]: doc for doc in eligible_docs}
        for registro_id in ids:
            doc = docs_by_id.get(registro_id)
            if not doc:
                job.ignorados += 1
                continue
            row = db.scalar(select(EditorialRegistro).where(
                EditorialRegistro.instrumento_id == job.instrumento_id,
                EditorialRegistro.registro_id == registro_id).with_for_update())
            if row and row.status_operacional == "EXCLUIDO":
                job.ignorados += 1
                continue
            if not row:
                row = EditorialRegistro(
                    instrumento_id=job.instrumento_id, registro_id=registro_id,
                    status_editorial="RASCUNHO", status_operacional=doc["status"],
                    versao=doc.get("_revision", 1))
                db.add(row)
                db.flush()
            original = {
                "status_operacional": row.status_operacional,
                "status_editorial": row.status_editorial,
                "versao": row.versao,
                "snapshot_id": row.snapshot_id,
                "versao_publicada": row.versao_publicada,
                "aprovacao_hash": row.aprovacao_hash,
                "retencao_bloqueada": row.retencao_bloqueada,
                "reter_ate": row.reter_ate.isoformat() if row.reter_ate else None,
                "mongo_status": doc["status"],
            }
            row.status_operacional, row.status_editorial = "EXCLUIDO", "ARQUIVADO"
            row.snapshot_id = None
            row.retencao_bloqueada, row.reter_ate = True, None
            db.add(ExclusaoLoteItem(lote_id=job.id, registro_id=registro_id,
                                    status="INTENCAO", anterior=original))
            _audit(db, job, actor, registro_id, "excluir_lote", original["status_editorial"],
                   "ARQUIVADO", row.versao, {"status_operacional_anterior": original["status_operacional"]})
        db.commit()

    pending = list(db.scalars(select(ExclusaoLoteItem).where(
        ExclusaoLoteItem.lote_id == job.id, ExclusaoLoteItem.registro_id.in_(ids),
        ExclusaoLoteItem.status == "INTENCAO")))
    for item in pending:
        result = registros_collection().update_one({
            "_id": item.registro_id, "instrumento_id": str(job.instrumento_id)},
            {"$set": {"status": "EXCLUIDO", "atualizado_em": datetime.now(UTC)}})
        if result.matched_count != 1:
            raise RuntimeError("Registro desapareceu durante a exclusao em lote.")
    if pending:
        db.execute(update(ExclusaoLoteItem).where(
            ExclusaoLoteItem.lote_id == job.id,
            ExclusaoLoteItem.registro_id.in_([item.registro_id for item in pending]),
            ExclusaoLoteItem.status == "INTENCAO").values(status="CONCLUIDO"))
        job.processados += len(pending)
        for item in pending:
            from app.services.indexacao_service import enqueue_registro
            enqueue_registro(job.instrumento_id, item.registro_id, acao="delete")
    if ids:
        job.cursor = max(ids)
        job.lease_token = None
        job.lease_ate = datetime.now(UTC) - timedelta(seconds=1)
    db.commit()


def _restore_chunk(db, job, instrument, actor):
    intents = list(db.scalars(select(ExclusaoLoteItem).where(
        ExclusaoLoteItem.lote_id == job.id,
        ExclusaoLoteItem.status == "RESTAURACAO_INTENCAO"
    ).order_by(ExclusaoLoteItem.registro_id).limit(TAMANHO_LOTE)))
    pending = list(db.scalars(select(ExclusaoLoteItem).where(
        ExclusaoLoteItem.lote_id == job.id,
        or_(ExclusaoLoteItem.status == "INTENCAO",
            (ExclusaoLoteItem.status == "CONCLUIDO")
            & (ExclusaoLoteItem.registro_id > (job.restauracao_cursor or "")))
    ).order_by(ExclusaoLoteItem.registro_id).limit(TAMANHO_LOTE)))
    items = intents + pending
    if not items:
        job.status, job.lease_token, job.lease_ate = "RESTAURADA", None, None
        invalidar_publicacao(db, instrument)
        db.commit()
        return
    for item in items:
        if item.status in {"INTENCAO", "CONCLUIDO"}:
            item.status = "RESTAURACAO_INTENCAO"
    db.commit()

    for item in items:
        status = item.anterior["mongo_status"]
        result = registros_collection().update_one(
            {"_id": item.registro_id, "instrumento_id": str(job.instrumento_id),
             "status": {"$in": ["EXCLUIDO", status]}},
            {"$set": {"status": status, "atualizado_em": datetime.now(UTC)}})
        if result.matched_count != 1:
            raise RuntimeError("Registro nao pode ser restaurado; interrompi a operacao.")
    for item in items:
        row = db.scalar(select(EditorialRegistro).where(
            EditorialRegistro.instrumento_id == job.instrumento_id,
            EditorialRegistro.registro_id == item.registro_id).with_for_update())
        if not row or row.status_operacional != "EXCLUIDO":
            raise RuntimeError("Registro excluido foi alterado fora do lote.")
        before = item.anterior
        row.status_operacional = before["status_operacional"]
        row.status_editorial = before["status_editorial"]
        row.versao = before["versao"]
        row.snapshot_id = before["snapshot_id"]
        row.versao_publicada = before["versao_publicada"]
        row.aprovacao_hash = before["aprovacao_hash"]
        row.retencao_bloqueada = before["retencao_bloqueada"]
        row.reter_ate = datetime.fromisoformat(before["reter_ate"]) if before["reter_ate"] else None
        item.status = "RESTAURADO"
        _audit(db, job, actor, item.registro_id, "restaurar_lote", "ARQUIVADO",
               before["status_editorial"], before["versao"],
               {"status_operacional_restaurado": before["status_operacional"]})
    job.restaurados += len(items)
    if pending:
        job.restauracao_cursor = max(item.registro_id for item in pending)
    job.lease_token = None
    job.lease_ate = datetime.now(UTC) - timedelta(seconds=1)
    db.commit()
    for item in items:
        from app.services.indexacao_service import enqueue_registro
        enqueue_registro(job.instrumento_id, item.registro_id)


def processar_pendente(db: Session, lote_id=None):
    claim = _claim(db, lote_id)
    if not claim:
        return False
    lote_id, token = claim
    try:
        job = db.get(ExclusaoLote, lote_id)
        if not job or job.lease_token != token:
            return True
        instrument = db.scalar(select(Instrumento).where(
            Instrumento.id == job.instrumento_id).with_for_update())
        actor = db.get(Usuario, job.usuario_id)
        if not instrument or not actor:
            raise RuntimeError("Instrumento ou agente da operacao indisponivel.")
        db.info["usuario"] = actor
        if job.status == "RESTAURANDO":
            _restore_chunk(db, job, instrument, actor)
        else:
            _delete_chunk(db, job, token, instrument, actor)
    except Exception:
        db.rollback()
        job = db.get(ExclusaoLote, lote_id)
        if job:
            job.status, job.erro = "FALHOU", "Falha na operacao; restaure os itens concluidos ou solicite suporte."
            job.lease_token = job.lease_ate = None
            db.commit()
    return True


def limpar_expirados(db: Session):
    now = datetime.now(UTC)
    jobs = list(db.scalars(select(ExclusaoLote).where(
        ExclusaoLote.backup_limpo_em.is_(None),
        or_(ExclusaoLote.status == "RESTAURADA",
            (ExclusaoLote.status == "CONCLUIDA") & (ExclusaoLote.expira_em <= now))
    ).with_for_update(skip_locked=True).limit(50)))
    if not jobs:
        return False
    for job in jobs:
        db.execute(delete(ExclusaoLoteItem).where(ExclusaoLoteItem.lote_id == job.id))
        job.backup_limpo_em = now
        if job.status == "CONCLUIDA":
            job.status = "EXPIRADA"
    db.commit()
    return True
