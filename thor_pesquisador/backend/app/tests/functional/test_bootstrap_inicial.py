from datetime import UTC, datetime, timedelta
import uuid

import pytest
from sqlalchemy import delete, func, or_, select, text
from sqlalchemy.orm import Session
from app.core.config import Settings, settings
from app.db.session import engine
from app.models import AcessoInstrumento, AuditoriaGeral, Papel, Sessao, Usuario
from app.scripts.configurar_sistema import (
    corrigir_admin_hml_nao_vinculado,
    criar_administrador,
    recuperar_admin_hml,
)
from app.tests.functional.test_usuarios import cpf_teste


@pytest.fixture
def bootstrap():
    assert settings.database_url.rsplit("/", 1)[-1].endswith("_test")
    # Every commit/rollback stays inside this fixture's outer transaction.
    with engine.connect() as connection:
        outer = connection.begin()
        with Session(bind=connection, join_transaction_mode="create_savepoint") as db:
            db.execute(select(func.pg_advisory_xact_lock(866734120)))
            db.execute(delete(AcessoInstrumento).where(AcessoInstrumento.instrumento_id.is_(None)))
            profile = db.get(Papel, "ADMIN")
            assert profile
            profile.ativo = True
            profile.permissoes = ["*"]
            db.commit()
            config = Settings(_env_file=None, **{**settings.model_dump(), "app_env": "dev"})
            data = dict(nome="Administrador Teste", username="bootstrap_" + uuid.uuid4().hex,
                        cpf=cpf_teste(), email=uuid.uuid4().hex + "@example.org")
            yield db, config, data
        outer.rollback()


def executar(ctx, **kw):
    db, config, data = ctx
    return criar_administrador(db, config, config.app_env, data, "Operador de teste / CHG-123", confirmar=True, **kw)


def preparar_recuperacao(ctx):
    db, config, data = ctx
    dev_candidates = list(db.scalars(select(Usuario).where(or_(
        Usuario.cpf == "00000000000", Usuario.govbr_sub == "00000000000",
    )).with_for_update()))
    assert len(dev_candidates) <= 1
    dev = dev_candidates[0] if dev_candidates else Usuario()
    dev.nome = "Usuario Desenvolvimento"
    dev.username = "desenvolvimento"
    dev.cpf = "00000000000"
    dev.govbr_sub = "00000000000"
    dev.email = "dev@example.local"
    dev.ativo = True
    dev.excluido_em = None
    db.add(dev)
    db.flush()
    db.add(AcessoInstrumento(usuario_id=dev.id, papel="ADMIN", origem="MANUAL"))
    session = Sessao(usuario_id=dev.id, token_hash=uuid.uuid4().hex * 2,
                     expira_em=datetime.now(UTC) + timedelta(hours=1))
    db.add(session)
    db.commit()

    authority = "https://hml-prodesp.id.cyberark.cloud"
    homolog = Settings(_env_file=None, **{
        **config.model_dump(),
        "app_env": "homolog",
        "govbr_dev_login": False,
        "dev_admin_enabled": False,
        "auth_disabled_for_tests": False,
        "session_cookie_secure": True,
        "app_session_secret": "s" * 48,
        "govbr_client_id": "client-sintetico",
        "govbr_client_secret": "secret-sintetico",
        "govbr_appkey": "appkey-sintetica",
        "govbr_customer_id": "customer-sintetico",
        "govbr_username": "user-sintetico",
        "govbr_authentication_url": authority + "/run",
        "govbr_authorize_url": authority + "/OAuth2/Authorize/apesp_hml",
        "govbr_token_url": authority + "/OAuth2/Token/apesp_hml",
        "govbr_userinfo_url": authority + "/OAuth2/UserInfo/apesp_hml",
    })
    return db, homolog, data, dev, session


def preparar_correcao(ctx):
    db, config, data, _, _ = preparar_recuperacao(ctx)
    first = recuperar_admin_hml(db, config, data, "Operador HML / CHG-REC-1", confirmar=True)
    old_user = db.get(Usuario, uuid.UUID(first["usuario_id"]))
    old_session = Sessao(
        usuario_id=old_user.id,
        token_hash=uuid.uuid4().hex * 2,
        expira_em=datetime.now(UTC) + timedelta(hours=1),
    )
    db.add(old_session)
    db.commit()
    replacement = {
        **data,
        "cpf": cpf_teste(),
        "username": "correcao_" + uuid.uuid4().hex,
        "email": uuid.uuid4().hex + "@example.org",
    }
    return db, config, replacement, old_user, old_session


@pytest.mark.parametrize("environment", ["dev", "homolog", "prod"])
def test_primeiro_admin_transacional_auditado_sem_vinculo_ou_sessao(bootstrap, environment):
    db, config, data = bootstrap
    authority = "https://prodesp.cyberark.cloud" if environment == "prod" else "https://hml-prodesp.id.cyberark.cloud"
    config = Settings(_env_file=None, **{**config.model_dump(), "app_env": environment,
        "govbr_dev_login": environment == "dev", "dev_admin_enabled": environment == "dev",
        "session_cookie_secure": True, "app_session_secret": "s" * 48,
        "govbr_client_id": "client-sintetico", "govbr_client_secret": "secret-sintetico",
        "public_app_url": "https://portal.instituicao.gov.br", "govbr_redirect_uri": "https://api.instituicao.gov.br/api/v1/auth/govbr/callback",
        "govbr_authentication_url": authority + "/run",
        "govbr_authorize_url": authority + "/OAuth2/Authorize/apesp_hml",
        "govbr_token_url": authority + "/OAuth2/Token/apesp_hml",
        "govbr_userinfo_url": authority + "/OAuth2/UserInfo/apesp_hml",
        "govbr_appkey": "appkey-sintetica", "govbr_customer_id": "customer-sintetico",
        "govbr_username": "user-sintetico"})
    ctx = db, config, data
    first = executar(ctx)
    row = db.get(Usuario, uuid.UUID(first["usuario_id"]))
    assert row.cpf == data["cpf"] and row.govbr_sub is None
    grant = db.scalar(select(AcessoInstrumento).where(AcessoInstrumento.usuario_id == row.id))
    assert grant.papel == "ADMIN" and grant.instrumento_id is None and grant.origem == "MANUAL"
    audit = db.scalar(select(AuditoriaGeral).where(AuditoriaGeral.acao == "CONFIGURACAO_INICIAL_ADMIN", AuditoriaGeral.entidade_id == str(row.id)))
    assert audit and audit.agente == "Bootstrap: Operador de teste / CHG-123" and audit.usuario_id is None
    assert data["cpf"] not in str(audit.detalhe)
    assert db.scalar(select(func.count()).select_from(Sessao).where(Sessao.usuario_id == row.id)) == 0
    row.nome = "Nome preservado"; db.commit()
    assert executar(ctx)["status"] == "ja_configurado"
    db.refresh(row)
    assert row.nome == "Nome preservado"
    assert db.scalar(select(func.count()).select_from(AcessoInstrumento).where(AcessoInstrumento.usuario_id == row.id)) == 1
    assert db.scalar(select(func.count()).select_from(AuditoriaGeral).where(AuditoriaGeral.entidade_id == str(row.id))) == 1


def test_ja_existe_admin_nao_promove_outro_usuario(bootstrap):
    db, config, data = bootstrap
    executar(bootstrap)
    second = {**data, "cpf": cpf_teste(), "username": "segundo_" + uuid.uuid4().hex, "email": "outro@example.org"}
    with pytest.raises(ValueError, match="Ja existe administrador"):
        executar((db, config, second))
    assert db.scalar(select(Usuario.id).where(Usuario.cpf == second["cpf"])) is None


def test_usuario_existente_e_preservado_e_recebe_apenas_concessao(bootstrap):
    db, _, data = bootstrap
    user = Usuario(**data, observacoes="Preservar"); db.add(user); db.commit()
    assert not executar(bootstrap)["usuario_criado"]
    db.refresh(user)
    assert user.observacoes == "Preservar" and user.govbr_sub is None


@pytest.mark.parametrize("change", ["inativo", "excluido", "outro_username", "vinculo_invalido", "email_duplicado", "cpf_dividido"])
def test_recusa_identidades_bloqueadas_ou_conflitantes(bootstrap, change):
    db, _, data = bootstrap
    user = Usuario(**data)
    if change == "inativo": user.ativo = False
    if change == "excluido": user.excluido_em = datetime.now(UTC)
    if change == "outro_username": user.username = "outro_" + uuid.uuid4().hex
    if change == "vinculo_invalido": user.govbr_sub = cpf_teste()
    if change == "email_duplicado": user.cpf, user.username = cpf_teste(), "outro_" + uuid.uuid4().hex
    if change == "cpf_dividido":
        user.username = "outro_" + uuid.uuid4().hex
        db.add(Usuario(**{**data, "cpf": cpf_teste(), "email": "segundo@example.org"}))
    db.add(user); db.commit()
    with pytest.raises(ValueError): executar(bootstrap)
    assert db.scalar(select(AcessoInstrumento.id).where(AcessoInstrumento.usuario_id == user.id)) is None


@pytest.mark.parametrize("change", ["inativo", "permissoes", "ausente"])
def test_nao_repara_perfil_admin_alterado(bootstrap, change):
    db, _, data = bootstrap
    profile = db.get(Papel, "ADMIN")
    if change == "inativo": profile.ativo = False
    if change == "permissoes": profile.permissoes = ["usuarios_consultar"]
    if change == "ausente":
        db.execute(delete(AcessoInstrumento).where(AcessoInstrumento.papel == "ADMIN")); db.delete(profile)
    db.commit()
    with pytest.raises(ValueError, match="Perfil ADMIN"): executar(bootstrap)
    assert db.scalar(select(Usuario.id).where(Usuario.cpf == data["cpf"])) is None


def test_migration_pendente_nao_grava(bootstrap):
    db, _, data = bootstrap
    db.execute(text("UPDATE alembic_version SET version_num='head_invalido'")); db.commit()
    with pytest.raises(ValueError, match="migrations"): executar(bootstrap)
    assert db.scalar(select(Usuario.id).where(Usuario.cpf == data["cpf"])) is None


def test_falha_na_auditoria_reverte_usuario_e_concessao(bootstrap, monkeypatch):
    from app.services import auditoria_service
    db, _, data = bootstrap
    def fail(*args, **kwargs): raise RuntimeError("Falha sintetica")
    monkeypatch.setattr(auditoria_service, "registrar", fail)
    with pytest.raises(RuntimeError): executar(bootstrap)
    assert db.scalar(select(Usuario.id).where(Usuario.cpf == data["cpf"])) is None


def test_local_prepara_mesma_conta_do_dev_login_sem_sessao(bootstrap):
    db, config, _ = bootstrap
    db.execute(delete(Sessao).where(Sessao.usuario_id.in_(select(Usuario.id).where(Usuario.govbr_sub == "00000000000"))))
    # Existing local account is preserved; only missing first-admin grant is created.
    result = criar_administrador(db, config, "dev", None, "Operador local", confirmar=True, local=True)
    row = db.get(Usuario, uuid.UUID(result["usuario_id"]))
    assert row.govbr_sub == "00000000000" and row.username == "desenvolvimento"
    assert criar_administrador(db, config, "dev", None, "Operador local", confirmar=True, local=True)["status"] == "ja_configurado"


def test_recuperacao_hml_substitui_conta_dev_em_transacao_auditada(bootstrap):
    db, config, data, dev, session = preparar_recuperacao(bootstrap)
    session_id = session.id

    result = recuperar_admin_hml(db, config, data, "Operador HML / CHG-REC-1", confirmar=True)

    user = db.get(Usuario, uuid.UUID(result["usuario_id"]))
    db.refresh(dev)
    assert result["status"] == "recuperado" and result["usuario_criado"] is True
    assert user.cpf == data["cpf"] and user.govbr_sub is None and user.ativo
    grant = db.scalar(select(AcessoInstrumento).where(
        AcessoInstrumento.usuario_id == user.id,
        AcessoInstrumento.papel == "ADMIN",
        AcessoInstrumento.instrumento_id.is_(None),
    ))
    assert grant and db.scalar(select(func.count()).select_from(Sessao).where(
        Sessao.usuario_id == user.id)) == 0
    assert not dev.ativo
    assert db.scalar(select(Sessao.id).where(Sessao.id == session_id)) is None
    audits = list(db.scalars(select(AuditoriaGeral).where(
        AuditoriaGeral.acao == "RECUPERACAO_ADMIN_HML")))
    assert len(audits) == 2
    assert {row.detalhe["resultado"] for row in audits} == {"CONCEDIDO", "CONTA_DEV_DESATIVADA"}
    assert all(row.agente == "Recuperacao HML: Operador HML / CHG-REC-1" and row.usuario_id is None
               for row in audits)
    assert all(data["cpf"] not in str(row.detalhe) for row in audits)


def test_recuperacao_hml_recusa_admin_real_ou_admins_adicionais(bootstrap):
    db, config, data, dev, _ = preparar_recuperacao(bootstrap)
    other_data = {**data, "cpf": cpf_teste(), "username": "outro_" + uuid.uuid4().hex,
                  "email": uuid.uuid4().hex + "@example.org"}
    other = Usuario(**other_data)
    db.add(other)
    db.flush()
    db.add(AcessoInstrumento(usuario_id=other.id, papel="ADMIN", origem="MANUAL"))
    db.commit()

    with pytest.raises(ValueError, match="exatamente um unico administrador"):
        recuperar_admin_hml(db, config, data, "Operador HML / CHG-REC-2", confirmar=True)
    db.refresh(dev)
    assert dev.ativo
    assert db.scalar(select(Usuario.id).where(Usuario.cpf == data["cpf"])) is None


def test_recuperacao_hml_nao_substitui_admin_de_identidade_real(bootstrap):
    db, config, data, dev, _ = preparar_recuperacao(bootstrap)
    dev.nome = "Administrador Real"
    dev.username = "administrador_real"
    dev.cpf = cpf_teste()
    dev.govbr_sub = dev.cpf
    dev.email = "admin-real@example.org"
    db.commit()

    with pytest.raises(ValueError, match="nao e a conta reservada"):
        recuperar_admin_hml(db, config, data, "Operador HML / CHG-REC-4", confirmar=True)
    db.refresh(dev)
    assert dev.ativo
    assert db.scalar(select(Usuario.id).where(Usuario.cpf == data["cpf"])) is None


def test_recuperacao_hml_reverte_tudo_se_auditoria_falhar(bootstrap, monkeypatch):
    from app.services import auditoria_service

    db, config, data, dev, session = preparar_recuperacao(bootstrap)
    def fail(*args, **kwargs):
        raise RuntimeError("Falha sintetica")
    monkeypatch.setattr(auditoria_service, "registrar", fail)

    with pytest.raises(RuntimeError, match="Falha sintetica"):
        recuperar_admin_hml(db, config, data, "Operador HML / CHG-REC-3", confirmar=True)

    db.refresh(dev)
    assert dev.ativo
    assert db.scalar(select(Sessao.id).where(Sessao.id == session.id)) == session.id
    assert db.scalar(select(Usuario.id).where(Usuario.cpf == data["cpf"])) is None


def test_correcao_hml_substitui_apenas_admin_de_recuperacao_ainda_nao_vinculado(bootstrap):
    db, config, replacement, old_user, old_session = preparar_correcao(bootstrap)
    old_session_id = old_session.id

    result = corrigir_admin_hml_nao_vinculado(
        db, config, replacement, "Operador HML / CHG-COR-1", confirmar=True,
        identidade_hml_confirmada=True,
    )

    new_user = db.get(Usuario, uuid.UUID(result["usuario_id"]))
    db.refresh(old_user)
    grant = db.scalar(select(AcessoInstrumento).where(
        AcessoInstrumento.usuario_id == new_user.id,
        AcessoInstrumento.papel == "ADMIN",
        AcessoInstrumento.instrumento_id.is_(None),
    ))
    audits = list(db.scalars(select(AuditoriaGeral).where(
        AuditoriaGeral.acao == "CORRECAO_ADMIN_HML")))
    assert result["status"] == "corrigido" and result["usuario_criado"]
    assert new_user.cpf == replacement["cpf"] and new_user.govbr_sub is None and grant
    assert not old_user.ativo
    assert db.scalar(select(Sessao.id).where(Sessao.id == old_session_id)) is None
    assert {row.detalhe["resultado"] for row in audits} == {
        "CONCEDIDO", "CONTA_ANTERIOR_DESATIVADA",
    }
    assert all(row.agente == "Correcao ADMIN HML: Operador HML / CHG-COR-1"
               and row.usuario_id is None for row in audits)


def test_correcao_hml_recusa_admin_vinculado(bootstrap):
    db, config, replacement, old_user, _ = preparar_correcao(bootstrap)
    old_user.govbr_sub = old_user.cpf
    db.commit()
    with pytest.raises(ValueError, match="ja esta vinculada"):
        corrigir_admin_hml_nao_vinculado(
            db, config, replacement, "Operador HML / CHG-COR-2", confirmar=True,
            identidade_hml_confirmada=True,
        )
    db.refresh(old_user)
    assert old_user.ativo


def test_correcao_hml_recusa_admin_sem_auditoria_de_origem(bootstrap):
    db, config, data, dev, _ = preparar_recuperacao(bootstrap)
    # Build the unsupported origin directly; audit history must remain immutable.
    dev.ativo = False
    old_user = Usuario(**data)
    db.add(old_user)
    db.flush()
    db.add(AcessoInstrumento(usuario_id=old_user.id, papel="ADMIN", origem="MANUAL"))
    db.commit()
    replacement = {**data, "cpf": cpf_teste(), "username": "outro_" + uuid.uuid4().hex,
                   "email": uuid.uuid4().hex + "@example.org"}
    with pytest.raises(ValueError, match="origem da conta ADMIN"):
        corrigir_admin_hml_nao_vinculado(
            db, config, replacement, "Operador HML / CHG-COR-3", confirmar=True,
            identidade_hml_confirmada=True,
        )
    db.refresh(old_user)
    assert old_user.ativo
    assert db.scalar(select(Usuario.id).where(Usuario.cpf == replacement["cpf"])) is None


def test_correcao_hml_exige_confirmacao_de_identidade_autorizada(bootstrap):
    db, config, replacement, old_user, _ = preparar_correcao(bootstrap)

    with pytest.raises(ValueError, match="identidade de destino"):
        corrigir_admin_hml_nao_vinculado(
            db, config, replacement, "Operador HML / CHG-COR-7", confirmar=True,
        )

    db.refresh(old_user)
    assert old_user.ativo


def test_correcao_hml_pode_repetir_antes_do_vinculo_govbr(bootstrap):
    db, config, replacement, _, _ = preparar_correcao(bootstrap)
    first_result = corrigir_admin_hml_nao_vinculado(
        db, config, replacement, "Operador HML / CHG-COR-5", confirmar=True,
        identidade_hml_confirmada=True,
    )
    second_data = {
        **replacement,
        "cpf": cpf_teste(),
        "username": "correcao_final_" + uuid.uuid4().hex,
        "email": uuid.uuid4().hex + "@example.org",
    }

    second_result = corrigir_admin_hml_nao_vinculado(
        db, config, second_data, "Operador HML / CHG-COR-6", confirmar=True,
        identidade_hml_confirmada=True,
    )

    first_admin = db.get(Usuario, uuid.UUID(first_result["usuario_id"]))
    second_admin = db.get(Usuario, uuid.UUID(second_result["usuario_id"]))
    db.refresh(first_admin)
    assert not first_admin.ativo
    assert second_admin.ativo and second_admin.cpf == second_data["cpf"]
    assert second_result["status"] == "corrigido"


def test_correcao_hml_reverte_tudo_quando_auditoria_falha(bootstrap, monkeypatch):
    from app.services import auditoria_service

    db, config, replacement, old_user, old_session = preparar_correcao(bootstrap)
    def fail(*args, **kwargs):
        raise RuntimeError("Falha sintetica")
    monkeypatch.setattr(auditoria_service, "registrar", fail)

    with pytest.raises(RuntimeError, match="Falha sintetica"):
        corrigir_admin_hml_nao_vinculado(
            db, config, replacement, "Operador HML / CHG-COR-4", confirmar=True,
            identidade_hml_confirmada=True,
        )

    db.refresh(old_user)
    assert old_user.ativo
    assert db.scalar(select(Sessao.id).where(Sessao.id == old_session.id)) == old_session.id
    assert db.scalar(select(Usuario.id).where(Usuario.cpf == replacement["cpf"])) is None


@pytest.mark.parametrize("case", ["ambiente", "confirmacao", "operador", "local_desligado", "cpf_invalido", "local_homolog"])
def test_guardas_antes_de_acessar_banco(bootstrap, case):
    _, config, data = bootstrap
    environment, confirm, operator, local = "dev", True, "Operador teste", False
    if case == "ambiente": environment = "homolog"
    if case == "confirmacao": confirm = False
    if case == "operador": operator = "\n"
    if case == "local_desligado": config.dev_admin_enabled, local, data = False, True, None
    if case == "cpf_invalido": data = {**data, "cpf": "00000000000"}
    if case == "local_homolog": environment, local, data = "homolog", True, None
    with pytest.raises(ValueError):
        criar_administrador(None, config, environment, data, operator, confirmar=confirm, local=local)
