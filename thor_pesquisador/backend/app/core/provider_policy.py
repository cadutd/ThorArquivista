"""Environment checks shared by runtime settings and offline configuration."""
from urllib.parse import urlsplit


HOMOLOG_PROVIDER_HOST = "hml-prodesp.id.cyberark.cloud"


def validar_provedor_ambiente(ambiente: str, endpoint: str) -> None:
    host = (urlsplit(endpoint).hostname or "").rstrip(".").lower()
    if ambiente == "prod" and (
        host == HOMOLOG_PROVIDER_HOST or host.endswith("." + HOMOLOG_PROVIDER_HOST)
    ):
        raise ValueError("Provedor CyberArk de homologacao nao pode ser usado em producao.")
