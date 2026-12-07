import asyncio
import json
import logging
from http.cookies import SimpleCookie
from urllib.parse import parse_qs, urlsplit
import httpx
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError
from app.core.config import Settings, settings
from app.main import create_app
from app.services import auth_service
from app.tests.test_govbr_token import signed


CALLBACK = "https://localhost:8443/api/v1/auth/govbr/callback"


@pytest.fixture
def configured(monkeypatch):
    monkeypatch.setattr(settings, "govbr_client_id", "cliente-teste")
    monkeypatch.setattr(settings, "govbr_client_secret", SecretStr("segredo-sintetico"))
    monkeypatch.setattr(settings, "govbr_redirect_uri", CALLBACK)
    monkeypatch.setattr(settings, "govbr_authentication_url", "https://cyberark.example/run")
    monkeypatch.setattr(settings, "govbr_authorize_url", "https://cyberark.example/OAuth2/Authorize/apesp_hml")
    monkeypatch.setattr(settings, "govbr_appkey", "appkey-sintetica")
    monkeypatch.setattr(settings, "govbr_customer_id", "cliente-hml")
    monkeypatch.setattr(settings, "govbr_username", "user@idpsp")
    monkeypatch.setattr(settings, "govbr_jwks_url", "")
    monkeypatch.setattr(settings, "govbr_userinfo_url", "https://cyberark.example/UserInfo/apesp_hml")
    monkeypatch.setattr(settings, "govbr_token_url", "https://cyberark.example/OAuth2/Token/apesp_hml")
    monkeypatch.setattr(settings, "public_app_url", "https://localhost:8443")
    monkeypatch.setattr(settings, "session_cookie_secure", True)


def transport(monkeypatch, handler):
    original = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: original(
        transport=httpx.MockTransport(handler), **kw))


def test_docker_secret_mascarado_e_prioridade_sobre_env(tmp_path):
    path = tmp_path / "secret"
    path.write_text("segredo-do-arquivo\n", encoding="utf-8")
    config = Settings(_env_file=None, govbr_client_secret="ignorado",
                      govbr_client_secret_file=str(path))
    assert config.govbr_client_secret.get_secret_value() == "segredo-do-arquivo"
    assert "segredo-do-arquivo" not in repr(config)
    assert "segredo-do-arquivo" not in config.model_dump_json()


@pytest.mark.parametrize("content", ["", "  ", "change-me", "x" * 8193])
def test_recusa_arquivo_de_segredo_invalido(tmp_path, content):
    path = tmp_path / "secret"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ValidationError):
        Settings(_env_file=None, govbr_client_secret_file=str(path))


def test_recusa_arquivo_de_segredo_ausente(tmp_path):
    with pytest.raises(ValidationError, match="indisponivel"):
        Settings(_env_file=None, govbr_client_secret_file=str(tmp_path / "ausente"))


def test_start_usa_cyberark_run_com_query_codificada_state_e_cookies(configured):
    client = TestClient(create_app(), base_url="https://localhost:8443")
    response = client.get("/api/v1/auth/govbr/start", params={"next": "/consulta/registro-teste"})
    assert response.status_code == 200
    authorization_url = urlsplit(response.json()["authorization_url"])
    query = parse_qs(authorization_url.query)
    assert f"{authorization_url.scheme}://{authorization_url.netloc}{authorization_url.path}" == settings.govbr_authentication_url
    assert client.cookies["thor_auth_state"]
    assert query == {
        "appkey": [settings.govbr_appkey],
        "customerId": [settings.govbr_customer_id],
        "username": [settings.govbr_username],
        "iwa": ["false"],
        "submitUsername": ["true"],
        "state": [client.cookies["thor_auth_state"]],
    }
    assert "username=user%40idpsp" in authorization_url.query
    assert "client_id" not in query
    cookie = SimpleCookie()
    cookie.load("thor_auth_return_to=" + client.cookies["thor_auth_return_to"])
    assert cookie["thor_auth_return_to"].value == "/consulta/registro-teste"
    assert "segredo-sintetico" not in response.text
    for value in response.headers.get_list("set-cookie"):
        if "Max-Age=0" not in value:
            assert "HttpOnly" in value and "Secure" in value and "SameSite=lax" in value


def test_start_recusa_configuracao_cyberark_incompleta(configured, monkeypatch):
    monkeypatch.setattr(settings, "govbr_appkey", "")
    client = TestClient(create_app(), base_url="https://localhost:8443")
    response = client.get("/api/v1/auth/govbr/start")
    assert response.status_code == 503
    assert "CyberArk incompleta" in response.json()["detail"]


def test_callback_inicial_encaminha_para_authorize_com_state_e_redirect_uri(configured):
    client = TestClient(create_app(), base_url="https://localhost:8443")
    client.get("/api/v1/auth/govbr/start")
    state = client.cookies["thor_auth_state"]

    response = client.get("/api/v1/auth/govbr/callback", follow_redirects=False)

    assert response.status_code == 307
    authorization_url = urlsplit(response.headers["location"])
    assert f"{authorization_url.scheme}://{authorization_url.netloc}{authorization_url.path}" == settings.govbr_authorize_url
    assert parse_qs(authorization_url.query) == {
        "response_type": ["code"],
        "client_id": [settings.govbr_client_id],
        "redirect_uri": [CALLBACK],
        "scope": ["openid"],
        "state": [state],
    }
    assert client.cookies["thor_auth_oauth_started"] == "1"


def test_callback_sem_code_nao_reinicia_authorize_em_loop(configured):
    client = TestClient(create_app(), base_url="https://localhost:8443")
    client.get("/api/v1/auth/govbr/start")
    client.get("/api/v1/auth/govbr/callback", follow_redirects=False)

    response = client.get("/api/v1/auth/govbr/callback", follow_redirects=False)

    assert response.status_code == 400
    assert "nao retornou o codigo" in response.json()["detail"]


@pytest.mark.parametrize("code", ["", "codigo-sintetico"])
def test_callback_rejeita_state_divergente(configured, code):
    client = TestClient(create_app(), base_url="https://localhost:8443")
    client.get("/api/v1/auth/govbr/start")

    response = client.get(
        "/api/v1/auth/govbr/callback",
        params={"state": "state-divergente", "code": code},
        follow_redirects=False,
    )

    assert response.status_code == 400
    assert "state" in response.json()["detail"]


def test_preflight_govbr_permite_origem_publica_configurada(monkeypatch):
    origin = "http://10.6.40.57:3000"
    monkeypatch.setattr(settings, "cors_origins", [origin])
    monkeypatch.setattr(settings, "public_app_url", origin)
    client = TestClient(create_app())

    response = client.options(
        "/api/v1/auth/govbr/start",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "content-type",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origin


def test_troca_codigo_cyberark_sem_pkce_e_retorno_userinfo(configured, signed, monkeypatch):
    token, jwks = signed
    requests = []
    def provider(request):
        requests.append(request)
        if str(request.url) == settings.govbr_token_url:
            assert parse_qs(request.content.decode()) == {
                "grant_type": ["authorization_code"], "code": ["codigo-sintetico"],
                "redirect_uri": [CALLBACK], "client_id": ["cliente-teste"],
                "client_secret": ["segredo-sintetico"]}
            return httpx.Response(200, json={"access_token": "token-sintetico"})
        assert str(request.url) == settings.govbr_userinfo_url
        assert request.headers["authorization"] == "Bearer token-sintetico"
        return httpx.Response(200, json={"sub": "52998224725", "preferred_username": "52998224725"})
    transport(monkeypatch, provider)
    claims = asyncio.run(auth_service.exchange_code_for_claims("codigo-sintetico"))
    assert claims["sub"] == "52998224725"
    assert len(requests) == 2


def test_fluxo_https_callback_sessao_consultiva(configured, signed, monkeypatch):
    assert settings.database_url.rsplit("/", 1)[-1].endswith("_test")
    assert settings.mongodb_database.endswith("_test")
    from app.tests.functional.test_usuarios import cpf_teste
    token, jwks = signed
    client = TestClient(create_app(), base_url="https://localhost:8443")
    response = client.get("/api/v1/auth/govbr/start", params={"next": "/consulta/registro-teste"})
    authorize_response = client.get("/api/v1/auth/govbr/callback", follow_redirects=False)
    assert authorize_response.status_code == 307
    cpf = cpf_teste()
    def provider(request):
        if str(request.url) == settings.govbr_token_url:
            return httpx.Response(200, json={"access_token": "token-sintetico"})
        assert str(request.url) == settings.govbr_userinfo_url
        return httpx.Response(200, json={"sub": "uuid-cyberark-sintetico", "preferred_username": cpf})
    transport(monkeypatch, provider)
    response = client.get("/api/v1/auth/govbr/callback", params={
        "state": client.cookies["thor_auth_state"], "code": "codigo-sintetico"}, follow_redirects=False)
    assert response.status_code == 307
    assert response.headers["location"] == "https://localhost:8443/consulta/registro-teste"
    assert any(settings.session_cookie_name in value and "Secure" in value and "HttpOnly" in value
               for value in response.headers.get_list("set-cookie"))
    assert client.get("/api/v1/auth/me").json()["visitante"]
    assert client.get("/api/v1/auth/permissoes").json() == {"permissoes": [], "escopos": {}}
    assert "thor_auth_verifier" not in client.cookies


@pytest.mark.parametrize("upstream,expected", [(400,401),(401,401),(403,401),(429,502),(500,502)])
def test_erro_do_provedor_nao_expoe_corpo_url_ou_segredos(configured, monkeypatch, upstream, expected):
    transport(monkeypatch, lambda request: httpx.Response(upstream, text="codigo-privado segredo-sintetico"))
    with pytest.raises(HTTPException) as error:
        asyncio.run(auth_service.exchange_code_for_claims("codigo-privado"))
    assert error.value.status_code == expected
    assert "codigo-privado" not in error.value.detail and "segredo-sintetico" not in error.value.detail


def test_log_de_falha_cyberark_identifica_etapa_sem_dados_sensiveis(configured, monkeypatch, caplog):
    transport(
        monkeypatch,
        lambda request: httpx.Response(503, text="resposta-privada codigo-privado"),
    )
    with caplog.at_level(logging.WARNING, logger=auth_service.__name__):
        with pytest.raises(HTTPException) as error:
            asyncio.run(auth_service.exchange_code_for_claims("codigo-privado"))

    events = [
        json.loads(record.getMessage())
        for record in caplog.records
        if record.name == auth_service.__name__
    ]
    assert error.value.status_code == 502
    assert events == [{
        "evento": "cyberark_requisicao_falhou",
        "request_id": None,
        "etapa": "token",
        "status_provedor": 503,
    }]
    assert "resposta-privada" not in caplog.text
    assert "codigo-privado" not in caplog.text


def test_timeout_sem_detalhes_da_requisicao(configured, monkeypatch):
    def provider(request):
        raise httpx.ConnectTimeout("codigo-privado", request=request)
    transport(monkeypatch, provider)
    with pytest.raises(HTTPException) as error:
        asyncio.run(auth_service.exchange_code_for_claims("codigo"))
    assert error.value.status_code == 502 and "codigo-privado" not in error.value.detail


def test_resposta_invalida_sem_dados_sensiveis(configured, monkeypatch):
    transport(monkeypatch, lambda request: httpx.Response(200, text="nao-e-json codigo-privado"))
    with pytest.raises(HTTPException) as error:
        asyncio.run(auth_service.exchange_code_for_claims("codigo"))
    assert error.value.status_code == 502 and "codigo-privado" not in error.value.detail


def test_sem_codigo_nao_chama_provedor(configured, monkeypatch):
    def fail(request):
        pytest.fail("Nao deve chamar provedor sem codigo.")
    transport(monkeypatch, fail)
    with pytest.raises(HTTPException) as error:
        asyncio.run(auth_service.exchange_code_for_claims(""))
    assert error.value.status_code == 400


def test_cancelamento_no_callback_nao_chama_provedor(configured, monkeypatch):
    def fail(request):
        pytest.fail("Nao deve trocar codigo depois de cancelamento.")
    transport(monkeypatch, fail)
    client = TestClient(create_app(), base_url="https://localhost:8443")
    client.get("/api/v1/auth/govbr/start")
    response = client.get("/api/v1/auth/govbr/callback", params={
        "state": client.cookies["thor_auth_state"], "error": "access_denied",
        "error_description": "texto-externo-nao-confiavel"})
    assert response.status_code == 400
    assert "texto-externo" not in response.text
    assert client.get("/api/v1/auth/me").status_code == 401


@pytest.mark.parametrize("jwks", [None, [], {}, {"keys": None}, {"keys": "invalid"}])
def test_jwks_invalido_nao_produz_erro_interno(jwks):
    with pytest.raises(HTTPException) as error:
        auth_service.validate_jwt("token-invalido", jwks)
    assert error.value.status_code == 401
