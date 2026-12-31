from fastapi.testclient import TestClient
from app.main import create_app
from app.tests.functional.test_editorial import ctx
from app.tests.test_portal_images import image_data
import base64
import os
from io import BytesIO
from PIL import Image
from app.schemas.portal import IMAGE_SIZES


def standard_image(key):
    output = BytesIO()
    Image.new("RGB", IMAGE_SIZES[key], "red").save(output, format="PNG")
    return "data:image/png;base64," + base64.b64encode(output.getvalue()).decode()


def test_exportacao_importacao_imagens_versao_e_permissoes(ctx):
    admin, _, _ = ctx
    path = "/api/v1/publico/configuracao"
    original = admin.get(path + "/administracao").json()
    try:
        exported = admin.get(path + "/exportar")
        assert exported.status_code == 200
        assert "attachment" in exported.headers["content-disposition"]
        document = exported.json()
        assert document["configuracao"] == original
        document["configuracao"]["imagens"] = {key: standard_image(key) for key in ("login", "portal", "instrumento")}
        validated = admin.post(path + "/validar", json=document)
        assert validated.status_code == 200, validated.text
        assert admin.get(path).json() == original  # Preview has no side effects.
        saved = admin.put(path + "/administracao", json=validated.json())
        assert saved.status_code == 200, saved.text
        assert all(saved.json()["imagens"][key] for key in ("login", "portal", "instrumento"))
        assert admin.get(path).json()["imagens"] == saved.json()["imagens"]
        assert admin.put(path + "/administracao", json=validated.json()).status_code == 409
        document = admin.get(path + "/exportar").json()
        assert admin.post(path + "/validar", json=document).json() == saved.json()
        guest = TestClient(create_app())
        assert guest.get(path + "/exportar").status_code == 401
        assert guest.post(path + "/validar", json=document).status_code == 401
        document["configuracao"]["imagens"]["login"] = "data:image/svg+xml;base64,PHN2Zz4="
        assert admin.post(path + "/validar", json=document).status_code == 422
    finally:
        latest = admin.get(path + "/administracao").json()
        assert admin.put(path + "/administracao", json={**original, "versao": latest["versao"]}).status_code == 200


def test_validacao_com_tres_imagens_maior_que_limite_json_padrao(ctx):
    admin, _, _ = ctx
    path = "/api/v1/publico/configuracao"
    config = admin.get(path + "/administracao").json()
    config["imagens"] = {}
    for key in ("login", "portal", "instrumento"):
        output = BytesIO()
        image = Image.new("RGB", IMAGE_SIZES[key])
        image.paste(Image.frombytes("RGB", (512, 512), os.urandom(512 * 512 * 3)), (0, 0))
        image.save(output, format="PNG")
        config["imagens"][key] = "data:image/png;base64," + base64.b64encode(output.getvalue()).decode()
        assert len(config["imagens"][key]) > 1024**2
    result = admin.post(path + "/validar", json={"formato": "thor-portal", "versao_arquivo": 1, "configuracao": config})
    assert result.status_code == 200, result.text[:500]
    assert admin.post(path + "/validar", content=b"x", headers={"Content-Length": str(17 * 1024**2)}).status_code == 413
