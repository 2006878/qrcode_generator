import io
from urllib.parse import urlparse

import qrcode
import qrcode.image.svg
import streamlit as st
from PIL import Image
from qrcode.constants import (
    ERROR_CORRECT_H,
    ERROR_CORRECT_M,
)

# ------------------------------------------------------------------
# Configuração da página
# ------------------------------------------------------------------
st.set_page_config(
    page_title="Gerador de QR Code",
    page_icon="🔳",
    layout="centered",
)

st.markdown(
    """
    <style>
        .block-container { max-width: 760px; padding-top: 2rem; }
        .titulo { text-align: center; margin-bottom: 0; }
        .subtitulo { text-align: center; color: #6b7280; margin-bottom: 1.5rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ------------------------------------------------------------------
# Funções auxiliares
# ------------------------------------------------------------------
TAMANHOS = {"Pequeno": 8, "Médio": 12, "Grande": 20}


def normalizar_link(texto: str) -> str:
    """Remove espaços e adiciona https:// quando o usuário esquece."""
    texto = texto.strip()
    if texto and "://" not in texto:
        texto = "https://" + texto
    return texto


def link_valido(url: str) -> bool:
    try:
        p = urlparse(url)
    except ValueError:
        return False
    if p.scheme not in ("http", "https") or not p.netloc:
        return False
    host = p.hostname or ""
    return "." in host or host == "localhost"


def luminancia(hex_cor: str) -> float:
    hex_cor = hex_cor.lstrip("#")
    r, g, b = (int(hex_cor[i : i + 2], 16) / 255 for i in (0, 2, 4))

    def f(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def contraste(c1: str, c2: str) -> float:
    l1, l2 = sorted((luminancia(c1), luminancia(c2)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


def gerar_png(url, cor_qr, cor_fundo, box_size, borda, logo_bytes=None) -> bytes:
    qr = qrcode.QRCode(
        error_correction=ERROR_CORRECT_H if logo_bytes else ERROR_CORRECT_M,
        box_size=box_size,
        border=borda,
    )
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color=cor_qr, back_color=cor_fundo).convert("RGB")

    if logo_bytes:
        logo = Image.open(io.BytesIO(logo_bytes)).convert("RGBA")
        lado = int(img.size[0] * 0.2)
        logo.thumbnail((lado, lado))
        # Fundo atrás do logo para manter a leitura
        moldura = Image.new("RGBA", (logo.width + 16, logo.height + 16), cor_fundo)
        pos_m = ((img.size[0] - moldura.width) // 2, (img.size[1] - moldura.height) // 2)
        img.paste(moldura, pos_m)
        pos_l = ((img.size[0] - logo.width) // 2, (img.size[1] - logo.height) // 2)
        img.paste(logo, pos_l, logo)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def gerar_svg(url, borda) -> bytes:
    qr = qrcode.QRCode(
        error_correction=ERROR_CORRECT_M,
        border=borda,
        image_factory=qrcode.image.svg.SvgPathImage,
    )
    qr.add_data(url)
    qr.make(fit=True)
    buf = io.BytesIO()
    qr.make_image().save(buf)
    return buf.getvalue()


# ------------------------------------------------------------------
# Interface
# ------------------------------------------------------------------
st.markdown("<h1 class='titulo'>🔳 Gerador de QR Code</h1>", unsafe_allow_html=True)
st.markdown(
    "<p class='subtitulo'>Cole um link, e seu QR Code fica pronto na hora.</p>",
    unsafe_allow_html=True,
)

entrada = st.text_input(
    "🔗 Qual link você quer transformar em QR Code?",
    placeholder="Ex.: www.meusite.com.br",
    help="Pode colar com ou sem https://. Pressione Enter para atualizar.",
)

with st.expander("🎨 Personalizar (opcional)"):
    c1, c2 = st.columns(2)
    cor_qr = c1.color_picker("Cor do QR Code", "#000000")
    cor_fundo = c2.color_picker("Cor do fundo", "#FFFFFF")

    c3, c4 = st.columns(2)
    tamanho = c3.select_slider("Tamanho", options=list(TAMANHOS), value="Médio")
    borda = c4.slider("Margem ao redor", 1, 10, 4)

    logo = st.file_uploader(
        "Logo no centro (opcional)",
        type=["png", "jpg", "jpeg"],
        help="Use uma imagem simples e quadrada para melhor resultado.",
    )

st.divider()

if not entrada.strip():
    st.info("👆 Digite ou cole um link acima para começar.")
    st.stop()

url = normalizar_link(entrada)

if not link_valido(url):
    st.error(
        "Esse link não parece válido. Confira se está escrito corretamente, "
        "por exemplo: **www.exemplo.com.br**."
    )
    st.stop()

if contraste(cor_qr, cor_fundo) < 3:
    st.warning(
        "⚠️ As cores escolhidas têm pouco contraste e o QR Code pode não ser "
        "lido pelo celular. Prefira um código escuro sobre fundo claro."
    )

try:
    png = gerar_png(
        url,
        cor_qr,
        cor_fundo,
        TAMANHOS[tamanho],
        borda,
        logo.getvalue() if logo else None,
    )
except Exception:
    st.error("Não foi possível gerar o QR Code. Tente um link mais curto.")
    st.stop()

st.success("✅ QR Code gerado com sucesso!")

_, centro, _ = st.columns([1, 2, 1])
with centro:
    st.image(png, use_container_width=True)
    st.caption(f"Aponta para: {url}")

b1, b2 = st.columns(2)
b1.download_button(
    "⬇️ Baixar PNG",
    data=png,
    file_name="qrcode.png",
    mime="image/png",
    use_container_width=True,
    type="primary",
)
b2.download_button(
    "⬇️ Baixar SVG (vetorial)",
    data=gerar_svg(url, borda),
    file_name="qrcode.svg",
    mime="image/svg+xml",
    use_container_width=True,
    help="Ideal para impressão em alta qualidade. Não inclui cores nem logo personalizados.",
)

st.caption("💡 Dica: teste o QR Code com a câmera do celular antes de imprimir.")
