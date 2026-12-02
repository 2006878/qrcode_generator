import io

import pytest
from PIL import Image

import qr_utils as qu


def _png_bytes(tamanho=(100, 100), cor=(255, 0, 0, 255)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGBA", tamanho, cor).save(buf, format="PNG")
    return buf.getvalue()


# ------------------------------------------------------------------
# Link
# ------------------------------------------------------------------
@pytest.mark.parametrize(
    "entrada, esperado",
    [
        ("  www.site.com.br ", "https://www.site.com.br"),
        ("http://site.com", "http://site.com"),
        ("", ""),
    ],
)
def test_normalizar_link(entrada, esperado):
    assert qu.normalizar_link(entrada) == esperado


@pytest.mark.parametrize(
    "url, valido",
    [
        ("https://site.com", True),
        ("http://localhost:8501", True),
        ("https://192.168.0.1", True),
        ("https://semponto", False),
        ("ftp://site.com", False),
        ("https://", False),
        ("https://[::1", False),
    ],
)
def test_link_valido(url, valido):
    assert qu.link_valido(url) is valido


# ------------------------------------------------------------------
# Outros tipos
# ------------------------------------------------------------------
def test_whatsapp_adiciona_ddi_e_mensagem():
    assert qu.texto_whatsapp("(11) 91234-5678", "Olá, tudo bem?") == (
        "https://wa.me/5511912345678?text=Ol%C3%A1%2C%20tudo%20bem%3F"
    )


def test_whatsapp_numero_invalido():
    with pytest.raises(qu.DadosInvalidos):
        qu.texto_whatsapp("123")


def test_wifi_escapa_caracteres_especiais():
    assert qu.texto_wifi('Casa;1', 'a:b"c', "WPA") == 'WIFI:T:WPA;S:Casa\\;1;P:a\\:b\\"c;;'


def test_wifi_sem_senha_e_oculta():
    assert qu.texto_wifi("Rede", seguranca="nopass", oculta=True) == "WIFI:T:nopass;S:Rede;H:true;;"


def test_wifi_exige_senha():
    with pytest.raises(qu.DadosInvalidos):
        qu.texto_wifi("Rede", "", "WPA")


def test_email():
    assert qu.texto_email("a@b.com", "Oi", "Tudo bem") == "mailto:a@b.com?subject=Oi&body=Tudo%20bem"
    with pytest.raises(qu.DadosInvalidos):
        qu.texto_email("invalido")


def test_telefone():
    assert qu.texto_telefone("11 3123-4567") == "tel:+551131234567"


def test_vcard():
    v = qu.texto_vcard("Ana, Silva", "11 91234-5678", "ana@x.com", "ACME", "acme.com")
    linhas = v.split("\r\n")
    assert linhas[0] == "BEGIN:VCARD" and linhas[-1] == "END:VCARD"
    assert "FN:Ana\\, Silva" in linhas
    assert "TEL;TYPE=CELL:+5511912345678" in linhas
    assert "URL:https://acme.com" in linhas


# ------------------------------------------------------------------
# Cores
# ------------------------------------------------------------------
def test_contraste_preto_branco():
    assert qu.contraste("#000000", "#FFFFFF") == pytest.approx(21)


def test_cores_invertidas():
    assert qu.cores_invertidas("#FFFFFF", "#000000")
    assert not qu.cores_invertidas("#000000", "#FFFFFF")


# ------------------------------------------------------------------
# Geração
# ------------------------------------------------------------------
def test_gerar_png_tamanho_e_dpi():
    png = qu.gerar_png("https://a.com", "#000000", "#FFFFFF", 10, 4)
    img = Image.open(io.BytesIO(png))
    # versão 1 do QR = 21 módulos + 2 x 4 de margem
    assert img.size == ((21 + 8) * 10,) * 2
    assert round(img.info["dpi"][0]) == qu.DPI_IMPRESSAO


def test_gerar_png_com_logo_desenha_no_centro():
    png = qu.gerar_png("https://a.com", "#000000", "#FFFFFF", 10, 4, _png_bytes())
    img = Image.open(io.BytesIO(png)).convert("RGB")
    assert img.getpixel((img.width // 2, img.height // 2)) == (255, 0, 0)


def test_conteudo_longo_demais():
    with pytest.raises(qu.ConteudoLongoDemais):
        qu.gerar_png("x" * 5000, "#000000", "#FFFFFF", 1, 4)


def test_logo_invalido():
    with pytest.raises(qu.LogoInvalido):
        qu.gerar_png("https://a.com", "#000000", "#FFFFFF", 10, 4, b"nao e imagem")


def test_logo_grande_demais(monkeypatch):
    monkeypatch.setattr(qu, "LOGO_MAX_PIXELS", 100)
    with pytest.raises(qu.LogoInvalido):
        qu.carregar_logo(_png_bytes((20, 20)))


def test_svg_usa_cores_e_logo():
    svg = qu.gerar_svg("https://a.com", "#123456", "#ABCDEF", 4, _png_bytes()).decode()
    assert 'fill="#123456"' in svg
    assert "#ABCDEF" in svg
    assert "data:image/png;base64," in svg


def test_svg_sem_logo():
    svg = qu.gerar_svg("https://a.com", "#000000", "#FFFFFF", 4).decode()
    assert "<image" not in svg


# ------------------------------------------------------------------
# Utilidades
# ------------------------------------------------------------------
def test_nome_arquivo():
    assert qu.nome_arquivo("wifi-Café da Manhã!", "png") == "qrcode-wifi-cafe-da-manha.png"
    assert qu.nome_arquivo("", "svg") == "qrcode.svg"
    assert qu.nome_base_link("https://www.meusite.com.br/x") == "meusite.com.br"


def test_tamanho_impressao_cm():
    assert qu.tamanho_impressao_cm(300) == pytest.approx(2.54)
