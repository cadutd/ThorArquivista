import pytest
from pydantic import ValidationError
from fastapi.testclient import TestClient
from app.core.config import Settings
from app.main import create_app
from app.schemas.portal import CoresPortal


@pytest.mark.parametrize("key,value", [
    ("govbr_dev_login",True),("dev_admin_enabled",True),("auth_disabled_for_tests",True),
    ("session_cookie_secure",False),("app_session_secret","short"),
    ("govbr_client_id","change-me"),("govbr_client_secret","change-me"),
    ("public_app_url","http://portal.example"),("govbr_redirect_uri","http://api.example/callback")])
def test_producao_recusa_configuracoes_inseguras(key,value):
    data=dict(app_env="prod",govbr_dev_login=False,dev_admin_enabled=False,auth_disabled_for_tests=False,
              session_cookie_secure=True,app_session_secret="x"*32,govbr_client_id="configured-id",
              govbr_client_secret="configured-secret",public_app_url="https://portal.example",
              govbr_redirect_uri="https://api.example/callback",
              govbr_authentication_url="https://cyberark.example/run",
              govbr_authorize_url="https://cyberark.example/OAuth2/Authorize/test",
              govbr_token_url="https://cyberark.example/token",
              govbr_userinfo_url="https://cyberark.example/userinfo",
              govbr_appkey="appkey",govbr_customer_id="customer",govbr_username="user")
    Settings(_env_file=None,**data)
    with pytest.raises(ValidationError):
        Settings(_env_file=None,**{**data,key:value})


@pytest.mark.parametrize("host", [
    "hml-prodesp.id.cyberark.cloud",
    "HML-PRODESP.ID.CYBERARK.CLOUD.",
    "tenant.hml-prodesp.id.cyberark.cloud",
])
def test_runtime_producao_recusa_provedor_homologacao(host):
    provider = "https://" + host
    with pytest.raises(ValidationError, match="homologacao nao pode ser usado em producao"):
        Settings(_env_file=None, app_env="prod", govbr_dev_login=False, dev_admin_enabled=False,
                 auth_disabled_for_tests=False, session_cookie_secure=True, app_session_secret="x"*32,
                 govbr_client_id="configured-id", govbr_client_secret="configured-secret",
                 govbr_authentication_url=provider + "/run",
                 govbr_authorize_url=provider + "/OAuth2/Authorize/test",
                 govbr_token_url=provider + "/OAuth2/Token/test",
                 govbr_userinfo_url=provider + "/OAuth2/UserInfo/test",
                 govbr_appkey="appkey", govbr_customer_id="customer", govbr_username="user",
                 public_app_url="https://portal.instituicao.gov.br",
                 govbr_redirect_uri="https://api.instituicao.gov.br/api/v1/auth/govbr/callback")


def test_homolog_aceita_http_com_cookie_nao_secure():
    Settings(_env_file=None, app_env="homolog", govbr_dev_login=False, dev_admin_enabled=False,
             auth_disabled_for_tests=False, session_cookie_secure=False, app_session_secret="x"*32,
             govbr_client_id="configured-id", govbr_client_secret="configured-secret",
             govbr_authentication_url="https://cyberark.example/run",
             govbr_authorize_url="https://cyberark.example/OAuth2/Authorize/test",
             govbr_token_url="https://cyberark.example/token",
             govbr_userinfo_url="https://cyberark.example/userinfo",
             govbr_appkey="appkey",govbr_customer_id="customer",govbr_username="user",
             public_app_url="http://10.6.40.57:3000",
             govbr_redirect_uri="http://10.6.40.57:8000/api/v1/auth/govbr/callback")


@pytest.mark.parametrize("value",["red","#fff","url(javascript:x)","</style>","", "#GG0000"])
def test_cores_so_aceitam_hexadecimal(value):
    with pytest.raises(ValidationError):
        CoresPortal(primaria=value)


def test_limites_de_corpo_e_correlacao_de_bloqueio():
    client=TestClient(create_app())
    for length,status in [("2000000",413),("-1",413),("invalid",400)]:
        assert client.post("/api/v1/auth/dev-login",headers={"Content-Length":length}).status_code==status
    response=client.post("/api/v1/auth/logout",headers={"Origin":"https://outside.example"})
    assert response.status_code==403 and response.headers.get("x-request-id")
    chunks=(b" "*200000 for _ in range(6))
    assert client.post("/api/v1/publico/instrumentos/00000000-0000-0000-0000-000000000001/buscar",
                       content=chunks,headers={"Content-Type":"application/json"}).status_code==413
