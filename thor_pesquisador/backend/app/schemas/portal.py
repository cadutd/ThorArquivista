from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

DEFAULT_COLORS = {"primaria": "#0e6496", "secundaria": "#235347", "destaque": "#8f2453",
                  "fundo": "#ffffff", "texto": "#17232d"}
IMAGE_SIZES = {"login": (1920, 1080), "portal": (1920, 600), "instrumento": (960, 540),
               "cabecalho": (1920, 160), "logo": (320, 160)}
LOGO_BOUNDS = (64, 32, 2048, 512)


def luminancia(hex_color):
    values = [int(hex_color[i:i+2], 16) / 255 for i in (1, 3, 5)]
    rgb = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in values]
    return sum(v * weight for v, weight in zip(rgb, (.2126, .7152, .0722)))


def contraste(a, b):
    low, high = sorted((luminancia(a), luminancia(b)))
    return (high + .05) / (low + .05)


class CoresPortal(BaseModel):
    model_config = ConfigDict(extra="forbid")
    primaria: str = DEFAULT_COLORS["primaria"]
    secundaria: str = DEFAULT_COLORS["secundaria"]
    destaque: str = DEFAULT_COLORS["destaque"]
    fundo: str = DEFAULT_COLORS["fundo"]
    texto: str = DEFAULT_COLORS["texto"]

    @field_validator("*")
    @classmethod
    def cor_hex(cls, value):
        import re
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
            raise ValueError("Use uma cor hexadecimal no formato #RRGGBB.")
        return value.lower()

    @model_validator(mode="after")
    def contraste_acessivel(self):
        if contraste(self.texto, self.fundo) < 4.5:
            raise ValueError("Texto e fundo precisam de contraste minimo 4,5:1.")
        for key in ("primaria", "secundaria", "destaque"):
            if contraste(getattr(self, key), self.fundo) < 4.5:
                raise ValueError(f"A cor {key} precisa de contraste minimo 4,5:1 com o fundo.")
        return self


class ImagensPortal(BaseModel):
    model_config = ConfigDict(extra="forbid")
    login: str | None = Field(default=None, max_length=1400000)
    portal: str | None = Field(default=None, max_length=1400000)
    instrumento: str | None = Field(default=None, max_length=1400000)
    cabecalho: str | None = Field(default=None, max_length=1400000)
    logo: str | None = Field(default=None, max_length=1400000)

    @field_validator("*")
    @classmethod
    def imagem_valida(cls, value):
        if value is None:
            return None
        import base64
        import binascii
        import warnings
        from io import BytesIO
        from PIL import Image, UnidentifiedImageError
        try:
            header, encoded = value.split(",", 1)
            formats = {"data:image/png;base64": "PNG", "data:image/jpeg;base64": "JPEG",
                       "data:image/webp;base64": "WEBP"}
            if header not in formats:
                raise ValueError()
            raw = base64.b64decode(encoded, validate=True)
            if not raw or len(raw) > 1024 * 1024:
                raise ValueError()
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                with Image.open(BytesIO(raw)) as image:
                    if image.format != formats[header] or image.width * image.height > 16000000:
                        raise ValueError()
                    image.verify()
                # Re-encode to discard metadata and any appended content.
                with Image.open(BytesIO(raw)) as image:
                    output = BytesIO()
                    clean_image = image.convert("RGBA" if image.mode in ("RGBA", "LA", "P") else "RGB")
                    clean_image.info.clear()
                    clean_image.save(output, format="PNG")
            clean = output.getvalue()
            if len(clean) > 1024 * 1024:
                raise ValueError()
            return "data:image/png;base64," + base64.b64encode(clean).decode("ascii")
        except (ValueError, binascii.Error, OSError, SyntaxError, EOFError, UnidentifiedImageError,
                Image.DecompressionBombError, Image.DecompressionBombWarning):
            raise ValueError("Envie PNG, JPEG ou WebP valido, ate 1 MiB e 16 megapixels; a imagem normalizada tambem deve caber em 1 MiB.") from None


class CabecalhoVisual(BaseModel):
    model_config = ConfigDict(extra="forbid")
    fundo: str = "#ffffff"
    texto: str = "#17232d"
    ocultar_nome: bool = False

    @field_validator("fundo", "texto")
    @classmethod
    def hexadecimal(cls, value):
        return CoresPortal.cor_hex(value)

    @model_validator(mode="after")
    def acessivel(self):
        if contraste(self.texto, self.fundo) < 4.5:
            raise ValueError("Texto e fundo do cabecalho precisam de contraste minimo 4,5:1.")
        return self


class IdentidadeVisual(BaseModel):
    model_config = ConfigDict(extra="forbid")
    cores: CoresPortal = Field(default_factory=CoresPortal)
    imagens: ImagensPortal = Field(default_factory=ImagensPortal)
    cabecalho: CabecalhoVisual = Field(default_factory=CabecalhoVisual)


class ConfiguracaoPortalIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome_instituicao: str = Field(min_length=3, max_length=150)
    cores: CoresPortal
    versao: int = Field(ge=1)
    imagens: ImagensPortal = Field(default_factory=ImagensPortal)
    cabecalho: CabecalhoVisual | None = None
    area_interna: IdentidadeVisual | None = None

    @field_validator("nome_instituicao")
    @classmethod
    def nome_valido(cls, value):
        value = value.strip()
        if len(value) < 3:
            raise ValueError("Informe o nome da instituicao.")
        return value


class ArquivoPortal(BaseModel):
    model_config = ConfigDict(extra="forbid")
    formato: str = Field(pattern="^thor-portal$")
    versao_arquivo: int = Field(ge=1, le=1)
    configuracao: ConfiguracaoPortalIn


class ArquivoSistema(BaseModel):
    model_config = ConfigDict(extra="forbid")
    formato: str = Field(pattern="^thor-sistema$")
    versao_arquivo: int = Field(ge=2, le=2)
    configuracao: ConfiguracaoPortalIn
