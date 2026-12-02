"""Lógica de geração de QR Code, sem dependência do Streamlit (testável)."""

from __future__ import annotations

import base64
import io
import re
import unicodedata
from urllib.parse import quote, urlparse

import qrcode
import qrcode.image.svg
from PIL import Image, UnidentifiedImageError
from qrcode.constants import ERROR_CORRECT_H, ERROR_CORRECT_M
from qrcode.exceptions import DataOverflowError

# ------------------------------------------------------------------
# Constantes
# ------------------------------------------------------------------
TAMANHOS = {"Pequeno": 8, "Médio": 12, "Grande": 20}
MARGEM_MINIMA = 4  # zona de silêncio mínima exigida pela norma ISO/IEC 18004
DPI_IMPRESSAO = 300

LOGO_MAX_BYTES = 5 * 1024 * 1024  # 5 MB
LOGO_MAX_PIXELS = 25_000_000  # ~5000 x 5000
LOGO_PROPORCAO = 0.2  # lado do logo em relação ao lado do QR Code


class LogoInvalido(ValueError):
    """A imagem enviada como logo não pode ser usada."""


class ConteudoLongoDemais(ValueError):
    """O conteúdo não cabe nem na maior versão de QR Code (40)."""


class DadosInvalidos(ValueError):
    """Os dados informados não formam um conteúdo válido para o QR Code."""


# ------------------------------------------------------------------
# Link
# ------------------------------------------------------------------
def normalizar_link(texto: str) -> str:
    """Remove espaços e adiciona https:// quando o usuário esquece."""
    texto = texto.strip()
    if texto and "://" not in texto:
        texto = "https://" + texto
    return texto


def link_valido(url: str) -> bool:
    try:
        p = urlparse(url)
        host = p.hostname or ""
    except ValueError:
        return False
    if p.scheme not in ("http", "https") or not p.netloc:
        return False
    return "." in host or host == "localhost"


# ------------------------------------------------------------------
# Outros tipos de conteúdo
# ------------------------------------------------------------------
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def digitos(texto: str) -> str:
    return re.sub(r"\D", "", texto)


def texto_whatsapp(numero: str, mensagem: str = "") -> str:
    """Link wa.me. Números com 10 ou 11 dígitos recebem o DDI do Brasil (55)."""
    num = digitos(numero)
    if len(num) in (10, 11):
        num = "55" + num
    if not 12 <= len(num) <= 15:
        raise DadosInvalidos(
            "Número de WhatsApp inválido. Use DDD + número, por exemplo: 11 91234-5678."
        )
    url = f"https://wa.me/{num}"
    if mensagem.strip():
        url += "?text=" + quote(mensagem.strip())
    return url


def _escapar_wifi(valor: str) -> str:
    return re.sub(r'([\\;,:"])', r"\\\1", valor)


def texto_wifi(ssid: str, senha: str = "", seguranca: str = "WPA", oculta: bool = False) -> str:
    """Formato reconhecido pelas câmeras de Android e iOS."""
    if not ssid.strip():
        raise DadosInvalidos("Informe o nome da rede Wi-Fi.")
    if seguranca not in ("WPA", "WEP", "nopass"):
        raise DadosInvalidos("Tipo de segurança inválido.")
    if seguranca != "nopass" and not senha:
        raise DadosInvalidos("Informe a senha da rede (ou escolha “Sem senha”).")
    partes = [f"T:{seguranca}", f"S:{_escapar_wifi(ssid)}"]
    if seguranca != "nopass":
        partes.append(f"P:{_escapar_wifi(senha)}")
    if oculta:
        partes.append("H:true")
    return "WIFI:" + ";".join(partes) + ";;"


def texto_email(para: str, assunto: str = "", corpo: str = "") -> str:
    para = para.strip()
    if not _EMAIL_RE.match(para):
        raise DadosInvalidos("E-mail inválido. Exemplo: contato@exemplo.com.br")
    params = []
    if assunto.strip():
        params.append("subject=" + quote(assunto.strip()))
    if corpo.strip():
        params.append("body=" + quote(corpo.strip()))
    return f"mailto:{para}" + ("?" + "&".join(params) if params else "")


def texto_telefone(numero: str) -> str:
    num = digitos(numero)
    if len(num) in (10, 11):
        num = "55" + num
    if not 8 <= len(num) <= 15:
        raise DadosInvalidos("Telefone inválido. Use DDD + número, por exemplo: 11 3123-4567.")
    return f"tel:+{num}"


def _escapar_vcard(valor: str) -> str:
    valor = valor.replace("\\", "\\\\").replace("\n", "\\n")
    return re.sub(r"([;,])", r"\\\1", valor)


def texto_vcard(
    nome: str, telefone: str = "", email: str = "", empresa: str = "", site: str = ""
) -> str:
    nome = nome.strip()
    if not nome:
        raise DadosInvalidos("Informe o nome do contato.")
    if email.strip() and not _EMAIL_RE.match(email.strip()):
        raise DadosInvalidos("E-mail do contato inválido.")
    linhas = [
        "BEGIN:VCARD",
        "VERSION:3.0",
        f"N:;{_escapar_vcard(nome)};;;",
        f"FN:{_escapar_vcard(nome)}",
    ]
    if empresa.strip():
        linhas.append(f"ORG:{_escapar_vcard(empresa.strip())}")
    if telefone.strip():
        linhas.append(f"TEL;TYPE=CELL:{texto_telefone(telefone)[len('tel:'):]}")
    if email.strip():
        linhas.append(f"EMAIL:{email.strip()}")
    if site.strip():
        url = normalizar_link(site)
        if not link_valido(url):
            raise DadosInvalidos("Site do contato inválido.")
        linhas.append(f"URL:{url}")
    linhas.append("END:VCARD")
    return "\r\n".join(linhas)


# ------------------------------------------------------------------
# Cores
# ------------------------------------------------------------------
def luminancia(hex_cor: str) -> float:
    hex_cor = hex_cor.lstrip("#")
    r, g, b = (int(hex_cor[i : i + 2], 16) / 255 for i in (0, 2, 4))

    def f(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def contraste(c1: str, c2: str) -> float:
    l1, l2 = sorted((luminancia(c1), luminancia(c2)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


def cores_invertidas(cor_qr: str, cor_fundo: str) -> bool:
    """True quando o código é mais claro que o fundo (muitos leitores falham)."""
    return luminancia(cor_qr) > luminancia(cor_fundo)


# ------------------------------------------------------------------
# Logo
# ------------------------------------------------------------------
def carregar_logo(logo_bytes: bytes) -> Image.Image:
    """Abre e valida o logo; levanta LogoInvalido com mensagem amigável."""
    if len(logo_bytes) > LOGO_MAX_BYTES:
        raise LogoInvalido("O logo é grande demais. Use uma imagem de até 5 MB.")
    try:
        img = Image.open(io.BytesIO(logo_bytes))  # lê só o cabeçalho
        if img.width * img.height > LOGO_MAX_PIXELS:
            raise LogoInvalido("O logo tem resolução alta demais. Use uma imagem menor.")
        img.load()
    except LogoInvalido:
        raise
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, SyntaxError):
        raise LogoInvalido(
            "Não foi possível abrir o logo. Envie um arquivo PNG ou JPG válido."
        ) from None
    return img.convert("RGBA")


# ------------------------------------------------------------------
# Geração
# ------------------------------------------------------------------
def _novo_qr(dados: str, borda: int, com_logo: bool, **kwargs) -> qrcode.QRCode:
    qr = qrcode.QRCode(
        error_correction=ERROR_CORRECT_H if com_logo else ERROR_CORRECT_M,
        border=borda,
        **kwargs,
    )
    qr.add_data(dados)
    try:
        qr.make(fit=True)
    except (DataOverflowError, ValueError):
        # qrcode 8.x lança ValueError("Invalid version") em vez de DataOverflowError
        raise ConteudoLongoDemais from None
    return qr


def gerar_png(
    dados: str,
    cor_qr: str,
    cor_fundo: str,
    box_size: int,
    borda: int,
    logo_bytes: bytes | None = None,
) -> bytes:
    qr = _novo_qr(dados, borda, bool(logo_bytes), box_size=box_size)
    img = qr.make_image(fill_color=cor_qr, back_color=cor_fundo).convert("RGB")

    if logo_bytes:
        logo = carregar_logo(logo_bytes)
        lado = int(img.size[0] * LOGO_PROPORCAO)
        logo.thumbnail((lado, lado))
        # Fundo atrás do logo, com 1 módulo de folga de cada lado
        folga = box_size
        moldura = Image.new("RGB", (logo.width + 2 * folga, logo.height + 2 * folga), cor_fundo)
        img.paste(moldura, ((img.width - moldura.width) // 2, (img.height - moldura.height) // 2))
        img.paste(logo, ((img.width - logo.width) // 2, (img.height - logo.height) // 2), logo)

    buf = io.BytesIO()
    img.save(buf, format="PNG", dpi=(DPI_IMPRESSAO, DPI_IMPRESSAO))
    return buf.getvalue()


def gerar_svg(
    dados: str,
    cor_qr: str,
    cor_fundo: str,
    borda: int,
    logo_bytes: bytes | None = None,
) -> bytes:
    fabrica = type(
        "SvgColorido",
        (qrcode.image.svg.SvgPathImage,),
        {
            "QR_PATH_STYLE": {**qrcode.image.svg.SvgPathImage.QR_PATH_STYLE, "fill": cor_qr},
            "background": cor_fundo,
        },
    )
    qr = _novo_qr(dados, borda, bool(logo_bytes), image_factory=fabrica)
    svg = qr.make_image().to_string(encoding="unicode")

    if logo_bytes:
        logo = carregar_logo(logo_bytes)
        logo.thumbnail((1024, 1024))
        buf = io.BytesIO()
        logo.save(buf, format="PNG")
        b64 = base64.b64encode(buf.getvalue()).decode("ascii")

        # O viewBox do SvgPathImage usa 1 unidade por módulo
        total = qr.modules_count + 2 * borda
        lado_max = total * LOGO_PROPORCAO
        escala = lado_max / max(logo.width, logo.height)
        w, h = logo.width * escala, logo.height * escala
        x, y = (total - w) / 2, (total - h) / 2
        extra = (
            f'<rect x="{x - 1:.3f}" y="{y - 1:.3f}" width="{w + 2:.3f}" '
            f'height="{h + 2:.3f}" fill="{cor_fundo}"/>'
            f'<image x="{x:.3f}" y="{y:.3f}" width="{w:.3f}" height="{h:.3f}" '
            f'href="data:image/png;base64,{b64}"/>'
        )
        svg = svg.replace("</svg>", extra + "</svg>")

    return svg.encode("utf-8")


def dimensao_png(png: bytes) -> tuple[int, int]:
    with Image.open(io.BytesIO(png)) as img:
        return img.size


def tamanho_impressao_cm(pixels: int, dpi: int = DPI_IMPRESSAO) -> float:
    return pixels / dpi * 2.54


# ------------------------------------------------------------------
# Nome do arquivo
# ------------------------------------------------------------------
def slug(texto: str, limite: int = 40) -> str:
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    texto = re.sub(r"[^a-zA-Z0-9]+", "-", texto).strip("-").lower()
    return texto[:limite].rstrip("-")


def nome_arquivo(base: str, extensao: str) -> str:
    s = slug(base)
    return f"qrcode-{s}.{extensao}" if s else f"qrcode.{extensao}"


def nome_base_link(url: str) -> str:
    host = urlparse(url).hostname or ""
    return host.removeprefix("www.")
