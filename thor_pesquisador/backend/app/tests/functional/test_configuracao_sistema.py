from copy import deepcopy
import pytest
from fastapi.testclient import TestClient
from app.main import create_app
from app.db.session import SessionLocal
from app.models.portal import ConfiguracaoPortal
from app.schemas.portal import IMAGE_SIZES
from app.tests.functional.test_editorial import ctx
from app.tests.functional.test_portal_import_export import standard_image
from app.tests.test_portal_images import image_data
import base64
from io import BytesIO
from PIL import Image

PATH = "/api/v1/configuracao"


@pytest.mark.parametrize("scope", ["portal", "area_interna"])
@pytest.mark.parametrize("key", list(IMAGE_SIZES))
def test_dimensoes_exatas_em_ambas_as_areas(ctx, scope, key):
    admin, _, _ = ctx
    original = admin.get(PATH).json()
    config = deepcopy(original)
    visual = config if scope == "portal" else config["area_interna"]
    visual["imagens"][key] = image_data()
    response = admin.post(PATH + "/validar", json={"formato": "thor-sistema", "versao_arquivo": 2, "configuracao": config})
    assert response.status_code == 422 and str(IMAGE_SIZES[key][0]) in response.text
    assert admin.put(PATH, json=config).status_code == 422
    assert admin.get(PATH).json() == original
    visual["imagens"][key] = standard_image(key)
    response = admin.post(PATH + "/validar", json={"formato": "thor-sistema", "versao_arquivo": 2, "configuracao": config})
    assert response.status_code == 200, response.text
    assert admin.get(PATH).json() == original


def test_duas_identidades_exportacao_legado_concorrencia_e_contraste(ctx):
    admin, _, _ = ctx
    original = admin.get(PATH).json()
    config = deepcopy(original)
    try:
        config["nome_instituicao"] = "Instituicao de teste geral"
        config["cabecalho"] = {"fundo": "#17232d", "texto": "#ffffff", "ocultar_nome": True}
        config["area_interna"]["cores"]["primaria"] = "#9c441b"
        config["imagens"]["logo"] = standard_image("logo")
        saved = admin.put(PATH, json=config)
        assert saved.status_code == 200, saved.text
        saved = saved.json()
        assert saved["cores"] == original["cores"]
        assert saved["area_interna"]["cores"]["primaria"] == "#9c441b"
        assert admin.put(PATH, json=config).status_code == 409
        exported = admin.get(PATH + "/exportar")
        assert exported.status_code == 200 and "attachment" in exported.headers["content-disposition"]
        assert exported.json()["formato"] == "thor-sistema" and exported.json()["versao_arquivo"] == 2
        assert admin.post(PATH + "/validar", json=exported.json()).json() == saved
        legacy = {"formato": "thor-portal", "versao_arquivo": 1, "configuracao": {
            "nome_instituicao": saved["nome_instituicao"], "versao": 1, "cores": original["cores"],
            "imagens": {"login": None, "portal": None, "instrumento": None}}}
        imported = admin.post(PATH + "/validar", json=legacy).json()
        assert imported["area_interna"] == saved["area_interna"]
        assert imported["cabecalho"] == saved["cabecalho"]
        assert imported["imagens"]["logo"] == saved["imagens"]["logo"]
        invalid = deepcopy(saved)
        invalid["area_interna"]["cabecalho"] = {"fundo": "#ffffff", "texto": "#eeeeee", "ocultar_nome": False}
        assert admin.put(PATH, json=invalid).status_code == 422
        invalid["cabecalho"]["texto"] = "url(javascript:x)"
        assert admin.put(PATH, json=invalid).status_code == 422
        assert TestClient(create_app()).get(PATH + "/publica").json() == saved
    finally:
        latest = admin.get(PATH).json()
        assert admin.put(PATH, json={**original, "versao": latest["versao"]}).status_code == 200


def test_imagem_antiga_preservada_sem_bloquear_edicao(ctx):
    admin, _, _ = ctx
    original = admin.get(PATH).json()
    try:
        with SessionLocal() as db:
            row = db.get(ConfiguracaoPortal, 1)
            row.imagens = {"portal": image_data()}
            db.commit()
        current = admin.get(PATH).json()
        current["nome_instituicao"] = "Nome novo com imagem legada"
        result = admin.put(PATH, json=current)
        assert result.status_code == 200, result.text
        assert result.json()["imagens"]["portal"] == image_data()
    finally:
        latest = admin.get(PATH).json()
        original["imagens"]["portal"] = original["imagens"].get("portal")
        assert admin.put(PATH, json={**original, "versao": latest["versao"]}).status_code == 200


def test_configuracao_geral_protegida(ctx):
    admin, _, _ = ctx
    guest = TestClient(create_app())
    assert guest.get(PATH).status_code == 401
    assert guest.get(PATH + "/exportar").status_code == 401
    assert guest.put(PATH, json=admin.get(PATH).json()).status_code == 401
    assert guest.post(PATH + "/validar", json={}).status_code == 401


@pytest.mark.parametrize("size,expected", [((1428, 286), 200), ((2048, 512), 200),
                                         ((2049, 512), 422), ((320, 513), 422),
                                         ((64, 160), 422), ((63, 32), 422)])
def test_logo_horizontal_nativo_e_limites(ctx, size, expected):
    admin, _, _ = ctx
    output = BytesIO()
    Image.new("RGB", size, "white").save(output, format="PNG")
    config = admin.get(PATH).json()
    config["imagens"]["logo"] = "data:image/png;base64," + base64.b64encode(output.getvalue()).decode()
    result = admin.post(PATH + "/validar", json={"formato": "thor-sistema", "versao_arquivo": 2, "configuracao": config})
    assert result.status_code == expected, result.text[:500]
