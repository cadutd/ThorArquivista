import base64
from io import BytesIO

import pytest
from PIL import Image
from pydantic import ValidationError
from app.schemas.portal import ImagensPortal, ArquivoPortal, DEFAULT_COLORS, CoresPortal


def image_data():
    output = BytesIO()
    Image.new("RGB", (24, 16), "red").save(output, format="PNG")
    return "data:image/png;base64," + base64.b64encode(output.getvalue()).decode()


@pytest.mark.parametrize("value", ["https://outside.example/image.png", "data:image/svg+xml;base64,PHN2Zz4=",
                                   "data:image/png;base64,YmFk", "data:image/png;base64,!!!!",
                                   "data:image/jpeg;base64," + image_data().split(",")[1]])
def test_rejeita_imagem_invalida_ou_ativa(value):
    with pytest.raises(ValidationError):
        ImagensPortal(login=value)


def test_imagem_portavel_normalizada_e_sem_conteudo_anexado():
    value = image_data()
    raw = base64.b64decode(value.split(",")[1]) + b"<script>bad</script>"
    result = ImagensPortal(login="data:image/png;base64," + base64.b64encode(raw).decode())
    assert b"<script>" not in base64.b64decode(result.login.split(",")[1])
    assert ImagensPortal(login=result.login).login == result.login
    assert ImagensPortal().portal is None


def test_limites_tamanho_e_dimensoes():
    with pytest.raises(ValidationError):
        ImagensPortal(login="data:image/png;base64," + base64.b64encode(b"x" * (1024**2 + 1)).decode())
    output = BytesIO()
    Image.new("RGB", (4001, 4000)).save(output, format="PNG")
    with pytest.raises(ValidationError):
        ImagensPortal(portal="data:image/png;base64," + base64.b64encode(output.getvalue()).decode())


def test_formato_importacao_e_paleta_apesp():
    colors = CoresPortal(primaria="#9c441b", secundaria="#393f57", destaque="#333333", fundo="#ffffff", texto="#262626")
    payload = {"formato": "thor-portal", "versao_arquivo": 1,
               "configuracao": {"nome_instituicao": "Arquivo", "versao": 1, "cores": DEFAULT_COLORS}}
    assert ArquivoPortal(**payload).configuracao.imagens.login is None
    assert colors.primaria == "#9c441b"
    with pytest.raises(ValidationError):
        ArquivoPortal(**{**payload, "versao_arquivo": 2})


@pytest.mark.parametrize("format,mime", [("PNG", "png"), ("JPEG", "jpeg"), ("WEBP", "webp")])
def test_formatos_suportados_e_remocao_de_metadados(format, mime):
    output = BytesIO()
    image = Image.new("RGB", (24, 16), "blue")
    exif = Image.Exif()
    exif[0x010e] = "metadata privada"
    image.save(output, format=format, exif=exif)
    result = ImagensPortal(portal=f"data:image/{mime};base64," + base64.b64encode(output.getvalue()).decode())
    with Image.open(BytesIO(base64.b64decode(result.portal.split(",")[1]))) as normalized:
        assert normalized.format == "PNG"
        assert not normalized.getexif()


def test_png_corrompido_retorna_erro_de_validacao():
    raw = bytearray(base64.b64decode(image_data().split(",")[1]))
    raw[-5] ^= 0xff
    with pytest.raises(ValidationError):
        ImagensPortal(login="data:image/png;base64," + base64.b64encode(raw).decode())
