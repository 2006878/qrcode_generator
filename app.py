import streamlit as st

import qr_utils as qu

# Contribuição opcional, revertida para o projeto Pontos de Vó.
# Deixe LINK_APOIO vazio para esconder o botão.
LINK_APOIO = "https://checkout.infinitepay.io/pontosdevo/NoHsjFB5PX"
SITE_PROJETO = "https://pontosdevo.com.br"

# ------------------------------------------------------------------
# Configuração da página
# ------------------------------------------------------------------
st.set_page_config(
    page_title="Gerador de QR Code",
    # Endereço fixo (pasta static/), mais confiável no Safari do que o arquivo local
    page_icon="/app/static/favicon.png",
    layout="wide",
)

st.markdown(
    """
    <style>
        /* Esconde o cabeçalho, o menu de desenvolvedor e o rodapé padrão do Streamlit */
        header[data-testid="stHeader"],
        [data-testid="stToolbar"],
        [data-testid="stDecoration"],
        [data-testid="stStatusWidget"],
        #MainMenu,
        footer { display: none !important; visibility: hidden !important; }

        .block-container { max-width: 1120px; padding-top: 2.5rem; padding-bottom: 3rem; }

        /* Cabeçalho */
        .hero { display: flex; align-items: center; gap: 1rem; margin-bottom: 1.75rem; }
        .hero-icone {
            width: 56px; height: 56px; border-radius: 16px; flex-shrink: 0;
            display: grid; place-items: center; font-size: 1.8rem;
            background: linear-gradient(135deg, #4F46E5, #7C3AED);
            box-shadow: 0 8px 20px rgba(79, 70, 229, .25);
        }
        .hero h1 { font-size: 1.9rem; margin: 0; padding: 0; line-height: 1.2; }
        .hero p { margin: .15rem 0 0; color: #6B7280; }

        /* Títulos das seções */
        .secao { display: flex; align-items: center; gap: .6rem; margin: 0 0 .75rem; }
        .secao .num {
            width: 26px; height: 26px; border-radius: 50%; flex-shrink: 0;
            display: grid; place-items: center; font-size: .8rem; font-weight: 700;
            background: #EEF2FF; color: #4F46E5;
        }
        .secao h3 { font-size: 1.05rem; margin: 0; padding: 0; }

        /* Cards */
        .st-key-card_conteudo, .st-key-card_estilo, .st-key-card_preview {
            background: #FFFFFF;
            box-shadow: 0 1px 2px rgba(17, 24, 39, .04), 0 4px 16px rgba(17, 24, 39, .04);
        }

        /* Pré-visualização acompanha a rolagem no desktop */
        @media (min-width: 992px) {
            .st-key-card_preview { position: sticky; top: 1.5rem; }
        }

        .preview-vazio {
            border: 2px dashed #D1D5DB; border-radius: 16px;
            aspect-ratio: 1 / 1; max-width: 300px; margin: .5rem auto 1rem;
            display: flex; flex-direction: column; align-items: center; justify-content: center;
            gap: .5rem; color: #9CA3AF; text-align: center; padding: 1.5rem;
        }
        .preview-vazio .grande { font-size: 3rem; line-height: 1; opacity: .6; }

        .preview-img img {
            border-radius: 12px; border: 1px solid #E5E7EB;
            box-shadow: 0 6px 24px rgba(17, 24, 39, .08);
        }

        .meta { display: flex; flex-wrap: wrap; gap: .4rem; justify-content: center; margin: .25rem 0 1rem; }
        .chip {
            font-size: .8rem; padding: .2rem .6rem; border-radius: 999px;
            background: #F3F4F6; color: #374151; white-space: nowrap;
        }
        .apoio {
            margin-top: 1rem; padding: .9rem 1rem; border-radius: 12px;
            background: #F5F3FF; border: 1px solid #E9E5FF;
            font-size: .9rem; color: #4B5563; text-align: center;
        }
        .apoio strong { color: #4F46E5; }
        /* Rodapé próprio */
        .rodape {
            margin-top: 3rem; padding-top: 1.25rem; border-top: 1px solid #E5E7EB;
            text-align: center; font-size: .85rem; color: #6B7280;
        }
        .rodape a { color: #4F46E5; font-weight: 600; text-decoration: none; }
        .rodape a:hover { text-decoration: underline; }
        .destino {
            font-size: .85rem; color: #4B5563; text-align: center;
            word-break: break-all; margin: .5rem 0 .25rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


def titulo_secao(numero: str, texto: str) -> None:
    st.markdown(
        f"<div class='secao'><span class='num'>{numero}</span><h3>{texto}</h3></div>",
        unsafe_allow_html=True,
    )


def escapar_html(texto: str) -> str:
    return (
        texto.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
    )


# ------------------------------------------------------------------
# Geração com cache (evita refazer a imagem a cada interação)
# ------------------------------------------------------------------
@st.cache_data(max_entries=50, show_spinner=False)
def gerar_png(dados, cor_qr, cor_fundo, box_size, borda, logo_bytes):
    return qu.gerar_png(dados, cor_qr, cor_fundo, box_size, borda, logo_bytes)


@st.cache_data(max_entries=50, show_spinner=False)
def gerar_svg(dados, cor_qr, cor_fundo, borda, logo_bytes):
    return qu.gerar_svg(dados, cor_qr, cor_fundo, borda, logo_bytes)


# ------------------------------------------------------------------
# Campos de cada tipo de conteúdo
# ------------------------------------------------------------------
TIPOS = ["🔗 Link", "💬 WhatsApp", "📶 Wi-Fi", "✉️ E-mail", "📞 Telefone", "👤 Contato", "📝 Texto"]


def montar_conteudo(tipo: str):
    """Mostra os campos do tipo escolhido e devolve (dados, nome_base, descrição).

    Devolve None enquanto o campo principal estiver vazio.
    """
    if tipo == "🔗 Link":
        entrada = st.text_input(
            "Endereço do site",
            placeholder="Ex.: www.meusite.com.br",
            help="Pode colar com ou sem https://. Pressione Enter para atualizar.",
        )
        if not entrada.strip():
            return None
        url = qu.normalizar_link(entrada)
        if not qu.link_valido(url):
            raise qu.DadosInvalidos(
                "Esse link não parece válido. Confira se está escrito corretamente, "
                "por exemplo: **www.exemplo.com.br**."
            )
        return url, qu.nome_base_link(url), f"Abre o site {url}"

    if tipo == "💬 WhatsApp":
        numero = st.text_input("Número com DDD", placeholder="Ex.: 11 91234-5678")
        mensagem = st.text_area(
            "Mensagem inicial (opcional)",
            height=90,
            placeholder="Olá! Vim pelo QR Code.",
        )
        if not numero.strip():
            return None
        dados = qu.texto_whatsapp(numero, mensagem)
        return dados, f"whatsapp-{qu.digitos(numero)}", f"Abre conversa no WhatsApp: {dados}"

    if tipo == "📶 Wi-Fi":
        ssid = st.text_input("Nome da rede (SSID)", placeholder="Ex.: MinhaCasa_5G")
        c1, c2 = st.columns(2)
        seguranca = c1.selectbox(
            "Segurança",
            ["WPA", "WEP", "nopass"],
            format_func=lambda s: {"WPA": "WPA/WPA2/WPA3", "WEP": "WEP", "nopass": "Sem senha"}[s],
        )
        senha = c2.text_input("Senha", type="password", disabled=seguranca == "nopass")
        oculta = st.checkbox("Rede oculta")
        if not ssid.strip():
            return None
        dados = qu.texto_wifi(ssid, senha, seguranca, oculta)
        return dados, f"wifi-{ssid}", f"Conecta à rede Wi-Fi “{ssid}”"

    if tipo == "✉️ E-mail":
        para = st.text_input("Para", placeholder="contato@exemplo.com.br")
        assunto = st.text_input("Assunto (opcional)")
        corpo = st.text_area("Mensagem (opcional)", height=90)
        if not para.strip():
            return None
        dados = qu.texto_email(para, assunto, corpo)
        return dados, f"email-{para.split('@')[0]}", f"Abre um e-mail para {para.strip()}"

    if tipo == "📞 Telefone":
        numero = st.text_input("Número com DDD", placeholder="Ex.: 11 3123-4567")
        if not numero.strip():
            return None
        dados = qu.texto_telefone(numero)
        return dados, f"tel-{qu.digitos(numero)}", f"Liga para {dados[len('tel:'):]}"

    if tipo == "👤 Contato":
        nome = st.text_input("Nome completo")
        c1, c2 = st.columns(2)
        telefone = c1.text_input("Telefone (opcional)")
        email = c2.text_input("E-mail (opcional)")
        c3, c4 = st.columns(2)
        empresa = c3.text_input("Empresa (opcional)")
        site = c4.text_input("Site (opcional)")
        if not nome.strip():
            return None
        dados = qu.texto_vcard(nome, telefone, email, empresa, site)
        return dados, f"contato-{nome}", f"Salva o contato {nome.strip()} na agenda"

    # Texto livre
    texto = st.text_area("Texto", height=140, placeholder="Digite qualquer texto…")
    if not texto.strip():
        return None
    return texto, "texto", "Mostra o texto digitado"


# ------------------------------------------------------------------
# Cabeçalho
# ------------------------------------------------------------------
st.markdown(
    """
    <div class="hero">
        <div class="hero-icone">🔳</div>
        <div>
            <h1>Gerador de QR Code</h1>
            <p>Escolha o tipo, preencha os dados e baixe seu QR Code em PNG ou SVG.</p>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

col_form, col_preview = st.columns([1.2, 1], gap="large")

# ------------------------------------------------------------------
# Coluna esquerda: conteúdo e personalização
# ------------------------------------------------------------------
with col_form:
    with st.container(border=True, key="card_conteudo"):
        titulo_secao("1", "Conteúdo")
        tipo = st.segmented_control(
            "Tipo de QR Code",
            TIPOS,
            default=TIPOS[0],
            required=True,
            label_visibility="collapsed",
        )
        try:
            conteudo = montar_conteudo(tipo)
        except qu.DadosInvalidos as e:
            conteudo = e

    with st.container(border=True, key="card_estilo"):
        titulo_secao("2", "Aparência")
        c1, c2 = st.columns(2)
        cor_qr = c1.color_picker("Cor do código", "#111827")
        cor_fundo = c2.color_picker("Cor do fundo", "#FFFFFF")

        c3, c4 = st.columns(2)
        tamanho = c3.select_slider("Tamanho do PNG", options=list(qu.TAMANHOS), value="Médio")
        borda = c4.slider(
            "Margem ao redor",
            qu.MARGEM_MINIMA,
            10,
            qu.MARGEM_MINIMA,
            help="A norma do QR Code pede no mínimo 4 módulos de margem para leitura confiável.",
        )

        logo = st.file_uploader(
            "Logo no centro (opcional)",
            type=["png", "jpg", "jpeg"],
            help="Use uma imagem simples e quadrada, de até 5 MB. "
            "Com logo, o código usa correção de erro máxima para continuar legível.",
        )

# ------------------------------------------------------------------
# Coluna direita: pré-visualização e download
# ------------------------------------------------------------------


def preview_vazio(icone: str, texto: str) -> None:
    st.markdown(
        f"<div class='preview-vazio'><span class='grande'>{icone}</span>"
        f"<span>{texto}</span></div>",
        unsafe_allow_html=True,
    )


def renderizar_preview() -> None:
    titulo_secao("3", "Seu QR Code")

    if conteudo is None:
        preview_vazio("🔳", "Preencha os dados ao lado e a pré-visualização aparece aqui.")
        return

    if isinstance(conteudo, qu.DadosInvalidos):
        preview_vazio("✏️", "Ajuste os dados para gerar o QR Code.")
        st.error(str(conteudo))
        return

    dados, nome_base, descricao = conteudo
    logo_bytes = logo.getvalue() if logo else None

    try:
        png = gerar_png(dados, cor_qr, cor_fundo, qu.TAMANHOS[tamanho], borda, logo_bytes)
        svg = gerar_svg(dados, cor_qr, cor_fundo, borda, logo_bytes)
    except qu.ConteudoLongoDemais:
        preview_vazio("📏", "Conteúdo longo demais.")
        st.error("O conteúdo é longo demais para caber num QR Code. Tente encurtá-lo.")
        return
    except qu.LogoInvalido as e:
        preview_vazio("🖼️", "Não foi possível usar o logo.")
        st.error(str(e))
        return

    with st.container(key="preview_img"):
        _, meio, _ = st.columns([1, 6, 1])
        meio.image(png, width="stretch")

    largura, altura = qu.dimensao_png(png)
    cm = f"{qu.tamanho_impressao_cm(largura):.1f}".replace(".", ",")
    st.markdown(
        f"<p class='destino'>{escapar_html(descricao)}</p>"
        "<div class='meta'>"
        f"<span class='chip'>📐 {largura} × {altura} px</span>"
        f"<span class='chip'>🖨️ até {cm} cm a {qu.DPI_IMPRESSAO} DPI</span>"
        "</div>",
        unsafe_allow_html=True,
    )

    if qu.contraste(cor_qr, cor_fundo) < 3:
        st.warning(
            "As cores têm pouco contraste e o QR Code pode não ser lido pelo celular. "
            "Prefira um código escuro sobre fundo claro.",
            icon="⚠️",
        )
    elif qu.cores_invertidas(cor_qr, cor_fundo):
        st.warning(
            "O código está mais claro que o fundo. Muitos leitores não reconhecem "
            "QR Codes invertidos. Prefira um código escuro sobre fundo claro.",
            icon="⚠️",
        )

    b1, b2 = st.columns(2)
    b1.download_button(
        "Baixar PNG",
        data=png,
        file_name=qu.nome_arquivo(nome_base, "png"),
        mime="image/png",
        icon=":material/download:",
        width="stretch",
        type="primary",
    )
    b2.download_button(
        "Baixar SVG",
        data=svg,
        file_name=qu.nome_arquivo(nome_base, "svg"),
        mime="image/svg+xml",
        icon=":material/download:",
        width="stretch",
        help="Vetorial: ideal para impressão, pode ser ampliado sem perder qualidade.",
    )
    st.caption("💡 Teste o QR Code com a câmera do celular antes de imprimir.")

    if LINK_APOIO:
        st.markdown(
            "<div class='apoio'><strong>Gostou? Apoie o Pontos de Vó 💜</strong><br>"
            "O gerador é gratuito. Toda contribuição é revertida para o "
            f"<a href='{SITE_PROJETO}' target='_blank' rel='noopener'>Pontos de Vó</a>, "
            "uma loja virtual que apoia pessoas idosas a comercializar suas peças "
            "de artesanato e a empreender. Contribua com qualquer valor, se quiser.</div>",
            unsafe_allow_html=True,
        )
        st.link_button(
            "Apoiar o Pontos de Vó (opcional)",
            LINK_APOIO,
            icon=":material/favorite:",
            width="stretch",
        )


with col_preview:
    with st.container(border=True, key="card_preview"):
        renderizar_preview()


# ------------------------------------------------------------------
# Rodapé
# ------------------------------------------------------------------
st.markdown(
    "<div class='rodape'>Feito com carinho 💜 por "
    "<a href='https://www.mundodosdados.com.br' target='_blank' rel='noopener'>"
    "Mundo dos Dados</a></div>",
    unsafe_allow_html=True,
)
