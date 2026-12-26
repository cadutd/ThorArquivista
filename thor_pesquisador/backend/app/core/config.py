from __future__ import annotations

from pathlib import Path
from urllib.parse import urlsplit
from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.provider_policy import validar_provedor_ambiente


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)

    app_name: str = "Thor Pesquisador"
    app_env: str = "dev"
    database_url: str = "postgresql+psycopg://thor:thor@postgres:5432/thor_pesquisador"
    mongodb_url: str = "mongodb://mongo:27017/thor_pesquisador"
    mongodb_database: str = "thor_pesquisador"
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])
    public_app_url: str = "http://localhost:3000"
    session_cookie_name: str = "thor_pesquisador_session"
    session_cookie_domain: str | None = None
    session_cookie_secure: bool = False
    app_session_secret: str = "dev-change-me"
    govbr_authentication_url: str = "https://hml-prodesp.id.cyberark.cloud/run"
    govbr_authorize_url: str = "https://hml-prodesp.id.cyberark.cloud/OAuth2/Authorize/apesp_hml"
    govbr_token_url: str = "https://hml-prodesp.id.cyberark.cloud/OAuth2/Token/apesp_hml"
    govbr_userinfo_url: str = "https://hml-prodesp.id.cyberark.cloud/OAuth2/UserInfo/apesp_hml"
    govbr_appkey: str = ""
    govbr_customer_id: str = ""
    govbr_username: str = ""
    govbr_client_id: str = ""
    govbr_client_secret: SecretStr = SecretStr("change-me")
    govbr_client_secret_file: str | None = None
    govbr_redirect_uri: str = "http://localhost:8000/api/v1/auth/govbr/callback"
    govbr_dev_login: bool = True
    dev_admin_enabled: bool = False
    auth_disabled_for_tests: bool = False
    redis_url: str = "redis://redis:6379/0"
    indexacao_queue_name: str = "thor_pesquisador:indexacao"
    meilisearch_url: str = "http://meilisearch:7700"
    meilisearch_api_key: str = "dev-master-key"
    indexacao_batch_size: int = 500
    importacao_max_bytes: int = Field(default=2 * 1024**3, ge=1, le=100 * 1024**3)
    importacao_max_registros: int = Field(default=1000000, ge=1, le=10000000)
    importacao_chunk_bytes: int = Field(default=8 * 1024**2, ge=1024, le=16 * 1024**2)
    importacao_batch_size: int = Field(default=1000, ge=1, le=1000)
    importacao_batch_bytes: int = Field(default=8 * 1024**2, ge=1024, le=16 * 1024**2)
    importacao_retencao_dias: int = Field(default=7, ge=1, le=90)
    exportacao_batch_size: int = Field(default=100, ge=1, le=1000)
    exportacao_max_referencias_lote: int = Field(default=5000, ge=1, le=50000)
    exportacao_validade_horas: int = Field(default=24, ge=1, le=168)
    jobs_lease_segundos: int = Field(default=180, ge=30, le=3600)
    jobs_poll_segundos: int = Field(default=3, ge=1, le=60)
    log_tecnico_persistir: bool = True
    log_acesso_consultivo: bool = False
    retencao_batch_size: int = Field(default=100, ge=1, le=500)
    s3_endpoint_url: str = ""
    s3_bucket: str = ""
    s3_region: str = "us-east-1"
    s3_access_key_id: str = ""
    s3_secret_access_key: str = ""
    s3_force_path_style: bool = True
    s3_url_expiration: int = Field(default=300, ge=1, le=3600)
    upload_max_bytes: int = Field(default=20 * 1024 * 1024, ge=1)
    upload_allowed_mime_types: list[str] = Field(default_factory=lambda: ["image/jpeg", "image/png", "image/tiff", "image/webp"])

    @model_validator(mode="after")
    def ambiente_seguro(self):
        if self.govbr_client_secret_file:
            try:
                path = Path(self.govbr_client_secret_file)
                if path.stat().st_size > 8192:
                    raise ValueError("Arquivo de segredo gov.br invalido.")
                value = path.read_text(encoding="utf-8").strip()
            except (OSError, UnicodeError):
                raise ValueError("Arquivo de segredo CyberArk indisponivel.") from None
            if not value or value == "change-me":
                raise ValueError("Arquivo de segredo gov.br nao configurado.")
            self.govbr_client_secret = SecretStr(value)
        if self.app_env in {"prod", "homolog"}:
            if self.govbr_dev_login or self.auth_disabled_for_tests or self.dev_admin_enabled:
                raise ValueError("Atalhos de autenticacao sao proibidos em homolog/prod.")
            if len(self.app_session_secret) < 32:
                raise ValueError("Segredo de sessao com 32 caracteres e obrigatorio.")
            if self.app_env == "prod" and not self.session_cookie_secure:
                raise ValueError("Cookie seguro e obrigatorio em producao.")
            if not self.govbr_client_id.strip() or self.govbr_client_id == "change-me" or self.govbr_client_secret.get_secret_value() in {"", "change-me"}:
                raise ValueError("Configure as credenciais CyberArk antes do rollout.")
            endpoints = (
                self.govbr_authentication_url,
                self.govbr_authorize_url,
                self.govbr_token_url,
                self.govbr_userinfo_url,
            )
            if any(urlsplit(url).scheme != "https" or not urlsplit(url).hostname for url in endpoints):
                raise ValueError("Configure endpoints HTTPS validos do CyberArk.")
            if urlsplit(self.govbr_authentication_url).path.rstrip("/") != "/run":
                raise ValueError("O endpoint de inicio CyberArk deve terminar em /run.")
            if not urlsplit(self.govbr_authorize_url).path.rstrip("/").startswith("/OAuth2/Authorize/"):
                raise ValueError("O endpoint de autorizacao CyberArk deve usar /OAuth2/Authorize/.")
            provider_host = urlsplit(self.govbr_authentication_url).netloc
            if any(urlsplit(endpoint).netloc != provider_host for endpoint in endpoints[1:]):
                raise ValueError("Os endpoints CyberArk devem pertencer ao mesmo provedor.")
            for endpoint in endpoints:
                validar_provedor_ambiente(self.app_env, endpoint)
            if not all(value.strip() for value in (
                self.govbr_appkey, self.govbr_customer_id, self.govbr_username
            )):
                raise ValueError("Configure appkey, customerId e username para o login CyberArk.")
            if self.app_env == "prod" and (
                not self.public_app_url.startswith("https://")
                or not self.govbr_redirect_uri.startswith("https://")
            ):
                raise ValueError("Portal e callback devem usar HTTPS em producao.")
        return self


settings = Settings()
