from __future__ import annotations

import base64
import hashlib
import json
import logging
import secrets
import uuid
import hmac
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from urllib.parse import urlencode, urlsplit

import httpx
from fastapi import HTTPException, status
from jose import jwt
from jose.exceptions import JWTError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.observability import request_id_context
from app.models.user import Sessao, Usuario
from app.services.cpf import normalizar_cpf

logger = logging.getLogger(__name__)


@dataclass
class Visitante:
    cpf_consultivo: str
    nome: str
    id: None = None
    email: None = None
    cpf: None = None


def identidade_chave(cpf):
    return hmac.new(settings.app_session_secret.encode(), cpf.encode(), hashlib.sha256).hexdigest()


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def build_authentication_url(state: str) -> str:
    params = {
        "appkey": settings.govbr_appkey,
        "customerId": settings.govbr_customer_id,
        "username": settings.govbr_username,
        "iwa": "false",
        "submitUsername": "true",
        "state": state,
    }
    parts = urlsplit(settings.govbr_authentication_url)
    if parts.scheme != "https" or not parts.netloc or parts.path.rstrip("/") != "/run":
        raise HTTPException(status_code=503, detail="Configuracao do endpoint CyberArk /run invalida.")
    query = urlencode(params)
    if parts.query:
        query = parts.query + "&" + query
    return f"{parts.scheme}://{parts.netloc}{parts.path}?{query}"


def build_authorization_url(state: str) -> str:
    parts = urlsplit(settings.govbr_authorize_url)
    if (parts.scheme != "https" or not parts.netloc
            or not parts.path.rstrip("/").startswith("/OAuth2/Authorize/")):
        raise HTTPException(status_code=503, detail="Configuracao do endpoint CyberArk /OAuth2/Authorize invalida.")
    params = {
        "response_type": "code",
        "client_id": settings.govbr_client_id,
        "redirect_uri": settings.govbr_redirect_uri,
        "scope": "openid",
        "state": state,
    }
    query = urlencode(params)
    if parts.query:
        query = parts.query + "&" + query
    return f"{parts.scheme}://{parts.netloc}{parts.path}?{query}"


def random_urlsafe(size: int = 32) -> str:
    return base64.urlsafe_b64encode(secrets.token_bytes(size)).decode("ascii").rstrip("=")


async def exchange_code_for_claims(code: str) -> dict:
    if not code:
        raise HTTPException(400, "Codigo de autenticacao CyberArk ausente.")
    try:
        return await _exchange_code_for_claims(code)
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code in {400, 401, 403}:
            raise HTTPException(401, "Autenticacao CyberArk recusada. Reinicie o login ou confira a credencial cadastrada.") from None
        raise HTTPException(502, "Servico CyberArk indisponivel. Tente novamente.") from None
    except (httpx.RequestError, ValueError, TypeError, KeyError):
        raise HTTPException(502, "Nao foi possivel validar a resposta do CyberArk. Tente novamente.") from None


async def _exchange_code_for_claims(code: str) -> dict:
    async with httpx.AsyncClient(timeout=15) as client:
        token_data = {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": settings.govbr_redirect_uri,
            "client_id": settings.govbr_client_id,
            "client_secret": settings.govbr_client_secret.get_secret_value(),
        }
        token_response = await _cyberark_request(
            client,
            "POST",
            settings.govbr_token_url,
            "token",
            data=token_data,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        payload = token_response.json()
        access_token = payload.get("access_token")
        id_token = payload.get("id_token")

        if settings.govbr_jwks_url:
            if not id_token:
                raise HTTPException(status_code=400, detail="CyberArk nao retornou token.")
            jwks_response = await _cyberark_request(
                client, "GET", settings.govbr_jwks_url, "jwks"
            )
            claims = validate_jwt(id_token, jwks_response.json())
        else:
            if not access_token:
                raise HTTPException(status_code=400, detail="CyberArk nao retornou token de acesso.")
            userinfo_response = await _cyberark_request(
                client,
                "POST",
                settings.govbr_userinfo_url,
                "userinfo",
                headers={"Authorization": f"Bearer {access_token}"},
            )
            claims = userinfo_response.json()

        if not isinstance(claims, dict):
            raise HTTPException(status_code=400, detail="CyberArk nao retornou dados de identidade.")
        return claims


async def _cyberark_request(client, method: str, url: str, stage: str, **kwargs) -> httpx.Response:
    try:
        response = await client.request(method, url, **kwargs)
        response.raise_for_status()
        return response
    except httpx.HTTPStatusError as exc:
        _log_cyberark_request_failure(stage, status=exc.response.status_code)
        raise
    except httpx.RequestError as exc:
        _log_cyberark_request_failure(stage, error_type=type(exc).__name__)
        raise


def _log_cyberark_request_failure(
    stage: str, status: int | None = None, error_type: str | None = None
) -> None:
    event = {
        "evento": "cyberark_requisicao_falhou",
        "request_id": request_id_context.get(),
        "etapa": stage,
    }
    if status is not None:
        event["status_provedor"] = status
    if error_type is not None:
        event["erro_tipo"] = error_type
    logger.warning(json.dumps(event, separators=(",", ":")))


def validate_jwt(token: str, jwks: dict, expected_nonce: str | None = None) -> dict:
    try:
        if not isinstance(token, str) or not isinstance(jwks, dict) or not isinstance(jwks.get("keys"), list):
            raise JWTError("Resposta invalida.")
        header = jwt.get_unverified_header(token)
        kid = header.get("kid")
        key = next((item for item in jwks["keys"] if isinstance(item, dict) and item.get("kid") == kid), None)
        if not key:
            raise JWTError("kid nao encontrado no JWK.")
        claims = jwt.decode(
            token,
            key,
            algorithms=["RS256"],
            audience=settings.govbr_client_id,
            options={"verify_at_hash": False, "require_exp": True, "require_aud": True,
                     "require_sub": True, "require_iss": True},
        )
        if expected_nonce is not None and (
            not isinstance(claims.get("nonce"), str)
            or not hmac.compare_digest(claims["nonce"], expected_nonce)
        ):
            raise JWTError("Nonce invalido.")
        provider = urlsplit(settings.govbr_authentication_url)
        if not isinstance(claims["iss"], str) or claims["iss"].rstrip("/") != f"{provider.scheme}://{provider.netloc}":
            raise JWTError("Emissor invalido.")
        return claims
    except JWTError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token CyberArk invalido.") from exc


def usuario_from_claims(db: Session, claims: dict) -> Usuario | Visitante:
    try:
        cpf_raw = claims.get("preferred_username") or claims.get("unique_name") or claims.get("cpf")
        cpf = normalizar_cpf(str(cpf_raw or claims.get("sub") or ""))
        sub = str(claims.get("sub") or cpf)
    except ValueError as exc:
        raise HTTPException(401, "Identidade CyberArk invalida.") from exc
    usuario = db.scalar(select(Usuario).where(Usuario.cpf == cpf).with_for_update())
    if not usuario:
        return Visitante(cpf, "Visitante " + identidade_chave(cpf)[:12])
    if not usuario.ativo or usuario.excluido_em:
        raise HTTPException(403, "Usuario nao cadastrado ou inativo. Solicite acesso ao administrador.")
    if usuario.govbr_sub:
        try:
            if normalizar_cpf(usuario.govbr_sub) != cpf:
                raise ValueError("Vinculo inconsistente.")
        except ValueError as exc:
            raise HTTPException(403, "Vinculo gov.br inconsistente.") from exc
    usuario.govbr_sub = cpf
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(403, "Vinculo gov.br inconsistente.") from exc
    db.refresh(usuario)
    return usuario


def create_session(db: Session, usuario: Usuario | Visitante) -> str:
    if isinstance(usuario, Visitante):
        # Recheck registration/blocking at issuance and on every subsequent request.
        registered = db.scalar(select(Usuario).where(Usuario.cpf == usuario.cpf_consultivo).with_for_update())
        if registered:
            return create_session(db, registered)
        raw_token = random_urlsafe(48)
        sessao = Sessao(id=uuid.uuid4(), cpf_consultivo=usuario.cpf_consultivo,
                        nome_consultivo=usuario.nome, token_hash=token_hash(raw_token),
                        expira_em=datetime.now(UTC) + timedelta(hours=8))
        db.add(sessao)
        from app.services.auditoria_service import registrar
        registrar(db, "LOGIN", "sessao", sessao.id, usuario=usuario)
        db.commit()
        return raw_token
    usuario = db.scalar(select(Usuario).where(Usuario.id == usuario.id).with_for_update()
                        .execution_options(populate_existing=True))
    if not usuario:
        raise HTTPException(403, "Usuario nao cadastrado.")
    if not usuario.ativo or usuario.excluido_em:
        raise HTTPException(403, "Usuario inativo.")
    raw_token = random_urlsafe(48)
    sessao = Sessao(
        id=uuid.uuid4(),
        usuario_id=usuario.id,
        token_hash=token_hash(raw_token),
        expira_em=datetime.now(UTC) + timedelta(hours=8),
    )
    db.add(sessao)
    from app.services.auditoria_service import registrar
    registrar(db, "LOGIN", "sessao", sessao.id, usuario=usuario)
    db.commit()
    return raw_token


def get_identidade_by_session(db: Session, raw_token: str | None) -> Usuario | Visitante | None:
    if not raw_token:
        return None
    sessao = db.scalar(select(Sessao).where(Sessao.token_hash == token_hash(raw_token)))
    if not sessao or sessao.expira_em < datetime.now(UTC):
        return None
    db.info["sessao_id"] = sessao.id
    if sessao.usuario_id:
        usuario = db.get(Usuario, sessao.usuario_id)
    elif sessao.cpf_consultivo:
        usuario = db.scalar(select(Usuario).where(Usuario.cpf == sessao.cpf_consultivo))
        if usuario and (not usuario.ativo or usuario.excluido_em):
            return None
        # An old consultive token never inherits newly granted internal privileges.
        return Visitante(sessao.cpf_consultivo, sessao.nome_consultivo or "Visitante autenticado")
    else:
        return None
    return usuario if usuario and usuario.ativo and not usuario.excluido_em else None


def get_usuario_by_session(db: Session, raw_token: str | None) -> Usuario | None:
    identity = get_identidade_by_session(db, raw_token)
    return identity if isinstance(identity, Usuario) else None


def delete_session(db: Session, raw_token: str | None) -> None:
    if not raw_token:
        return
    sessao = db.scalar(select(Sessao).where(Sessao.token_hash == token_hash(raw_token)))
    if sessao:
        from app.services.auditoria_service import registrar
        identity = get_identidade_by_session(db, raw_token)
        registrar(db, "LOGOUT", "sessao", sessao.id, usuario=identity)
        db.delete(sessao)
        db.commit()


def create_dev_user_session(db: Session) -> str:
    if not settings.govbr_dev_login or settings.app_env not in {"dev", "test"}:
        raise HTTPException(404, "Login de desenvolvimento desabilitado.")
    usuario = db.scalar(select(Usuario).where(Usuario.govbr_sub == "00000000000"))
    if not usuario:
        usuario = Usuario(govbr_sub="00000000000", cpf="00000000000",
                          username="desenvolvimento", nome="Usuario Desenvolvimento", email="dev@example.local")
        db.add(usuario)
        db.commit()
    if not usuario.ativo or usuario.excluido_em:
        raise HTTPException(403, "Usuario inativo.")
    if settings.dev_admin_enabled and settings.app_env in {"dev", "test"}:
        from app.models.editorial import AcessoInstrumento
        if not db.scalar(select(AcessoInstrumento).where(AcessoInstrumento.usuario_id == usuario.id,
                            AcessoInstrumento.papel == "ADMIN", AcessoInstrumento.instrumento_id.is_(None))):
            db.add(AcessoInstrumento(usuario_id=usuario.id, papel="ADMIN"))
            db.commit()
    return create_session(db, usuario)
