import streamlit as st
import requests
from datetime import datetime, timedelta
import pytz
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.utils import ImageReader
import yagmail
import os

# Configuração da página
st.set_page_config(
    page_title="Geocakes - Gestão de Encomendas",
    page_icon="🍰",
    layout="wide"
)

# CSS personalizado com cor Geocakes (#722642)
st.markdown("""
    <style>
    /* Cor principal Geocakes */
    .main .block-container {
        padding-top: 2rem;
    }
    
    /* Estilizar botões com cor Geocakes */
    .stButton>button {
        background-color: #722642;
        color: white;
        border-radius: 10px;
        border: none;
        padding: 0.5rem 1rem;
        font-weight: bold;
    }
    
    .stButton>button:hover {
        background-color: #5a1f35;
        color: white;
    }
    
    /* Cor dos títulos */
    h1 {
        color: #722642;
    }
    
    h2, h3 {
        color: #722642;
    }
    
    /* Sucesso com cor Geocakes */
    .stSuccess {
        background-color: #e8f5e9;
        border-left: 5px solid #722642;
    }
    
    /* Estilo para o logo container */
    .logo-container {
        text-align: center;
        margin-bottom: 2rem;
    }
    </style>
    """, unsafe_allow_html=True)

# Inicializar session state
if 'pdf_gerado' not in st.session_state:
    st.session_state.pdf_gerado = False
if 'ficheiro_pdf' not in st.session_state:
    st.session_state.ficheiro_pdf = None

# Função para ler o token
def ler_token(ficheiro):
    try:
        with open(ficheiro, 'r') as f:
            for linha in f:
                if linha.startswith("Token:"):
                    return linha.split("Token:")[1].strip()
    except Exception:
        return None
    return None

# Função para buscar encomendas da Shopify
def buscar_encomendas(token):
    loja = "geocakes.myshopify.com"
    url = f"https://{loja}/admin/api/2023-01/orders.json?status=open"
    headers = {
        "X-Shopify-Access-Token": token
    }
    
    tz = pytz.timezone('Europe/Lisbon')
    agora = datetime.now(tz)
    dt_fim = agora.replace(hour=12, minute=0, second=0, microsecond=0)
    if agora.hour < 12:
        dt_fim = dt_fim
    else:
        dt_fim = dt_fim + timedelta(days=1)
    dt_inicio = dt_fim - timedelta(days=1)
    
    try:
        resposta = requests.get(url, headers=headers)
        if resposta.status_code == 200:
            encomendas = resposta.json()["orders"]
            lista_filtrada = []
            for e in encomendas:
                data_criacao = datetime.fromisoformat(e["created_at"].replace('Z', '+00:00')).astimezone(tz)
                if dt_inicio <= data_criacao < dt_fim:
                    nome = "(Sem nome)"
                    if e.get("customer"):
                        nome = e["customer"].get("first_name", "") + " " + e["customer"].get("last_name", "")
                    lista_filtrada.append({
                        'id': e['id'],
                        'nome': nome.strip(),
                        'data': data_criacao.strftime('%Y-%m-%d %H:%M'),
                        'total': e.get('total_price', '0.00')
                    })
            return lista_filtrada, None
        else:
            return None, f"Erro ao aceder à Shopify: {resposta.status_code}"
    except Exception as erro:
        return None, f"Erro: {str(erro)}"

# Função para gerar PDF
def gerar_pdf(lista_encomendas):
    cor_titulo = colors.HexColor("#722642")
    cor_cabecalho = colors.HexColor("#ffffff")
    cor_linha = colors.white
    cor_linha_alt = colors.HexColor("#ffffff")
    cor_texto = colors.HexColor("#56392c")
    cor_visto = cor_titulo
    ficheiro_logo = "logo_geocakes.png"
    
    file_pdf = "encomendas_geocakes.pdf"
    c = canvas.Canvas(file_pdf, pagesize=landscape(A4))
    w, h = landscape(A4)
    
    c.setFillColor(cor_cabecalho)
    c.rect(0, 0, w, h, fill=1)
    
    try:
        logo = ImageReader(ficheiro_logo)
        c.drawImage(logo, 40, h-100, width=110, height=70, mask='auto')
    except Exception:
        pass
    
    c.setFillColor(cor_titulo)
    c.setFont("Helvetica-Bold", 24)
    c.drawString(170, h-60, "Encomendas por processar - Geocakes")
    c.setStrokeColor(cor_titulo)
    c.setLineWidth(2)
    c.line(35, h-105, w-35, h-105)
    
    c.setFont("Helvetica-Bold", 15)
    y_inicio = h-140
    y = y_inicio
    c.setFillColor(cor_titulo)
    c.drawString(60, y, "Nº Encomenda")
    c.drawString(200, y, "Cliente")
    c.drawString(430, y, "Data/Hora")
    c.drawString(570, y, "Pronto?")
    
    c.setFont("Helvetica", 13)
    y -= 30
    space = 33
    linha_final = 55
    
    for i, encomenda in enumerate(lista_encomendas):
        if y < linha_final + space:
            c.setFont("Helvetica-Bold", 14)
            c.setFillColor(cor_titulo)
            c.drawString(60, linha_final, "Data do serviço:")
            c.setStrokeColor(cor_titulo)
            c.setLineWidth(1.8)
            c.line(180, linha_final+2, 430, linha_final+2)
            c.drawString(460, linha_final, "Rubrica:")
            c.line(535, linha_final+2, w-60, linha_final+2)
            c.showPage()
            
            c.setFillColor(cor_cabecalho)
            c.rect(0, 0, w, h, fill=1)
            try:
                logo = ImageReader(ficheiro_logo)
                c.drawImage(logo, 40, h-100, width=110, height=70, mask='auto')
            except Exception:
                pass
            c.setFillColor(cor_titulo)
            c.setFont("Helvetica-Bold", 24)
            c.drawString(170, h-60, "Encomendas por processar - Geocakes")
            c.setStrokeColor(cor_titulo)
            c.setLineWidth(2)
            c.line(35, h-105, w-35, h-105)
            c.setFont("Helvetica-Bold", 15)
            y = y_inicio
            c.setFillColor(cor_titulo)
            c.drawString(60, y, "Nº Encomenda")
            c.drawString(200, y, "Cliente")
            c.drawString(430, y, "Data/Hora")
            c.drawString(570, y, "Pronto?")
            c.setFont("Helvetica", 13)
            y -= 30
        
        linha_cor = cor_linha_alt if i % 2 else cor_linha
        c.setFillColor(linha_cor)
        c.rect(35, y-8, w-70, space, fill=1, stroke=0)
        c.setFillColor(cor_texto)
        c.drawString(60, y, str(encomenda['id']))
        c.drawString(200, y, encomenda['nome'])
        c.drawString(430, y, encomenda['data'])
        c.setStrokeColor(cor_visto)
        c.setLineWidth(2)
        c.rect(570, y, 20, 20, fill=0, stroke=1)
        y -= space
    
    c.setFont("Helvetica-Bold", 14)
    c.setFillColor(cor_titulo)
    c.drawString(60, linha_final, "Data do serviço:")
    c.setStrokeColor(cor_titulo)
    c.setLineWidth(1.8)
    c.line(180, linha_final+2, 430, linha_final+2)
    c.drawString(460, linha_final, "Rubrica:")
    c.line(535, linha_final+2, w-60, linha_final+2)
    c.save()
    return file_pdf

# Função para enviar email
def enviar_email(ficheiro_pdf):
    remetente = "chefmarioramos@gmail.com"
    app_pass = "hlkd kcyj csai qcuf"
    destino = "ruixinho@icloud.com"
    
    try:
        yag = yagmail.SMTP(remetente, app_pass)
        yag.send(
            to=destino,
            subject="Encomendas Geocakes (PDF)",
            contents="Em anexo segue o PDF das encomendas por processar. Cumprimentos Geocakes.",
            attachments=ficheiro_pdf
        )
        return True, None
    except Exception as erro:
        return False, str(erro)

# Interface principal
# Logo Geocakes no topo
col_logo, col_titulo = st.columns([1, 3])

with col_logo:
    try:
        st.image("logo_geocakes.png", width=150)
    except Exception:
        st.markdown("🍰")

with col_titulo:
    st.title("Gestão de Encomendas")
    st.markdown("<p style='color: #722642; font-size: 18px;'>Geocakes</p>", unsafe_allow_html=True)

st.markdown("---")

# Buscar token
token = ler_token('acesso shopify.txt')
if not token:
    st.error("❌ Token não encontrado. Verifica o ficheiro 'acesso shopify.txt'.")
    st.stop()

# Buscar encomendas
with st.spinner("A buscar encomendas..."):
    encomendas, erro = buscar_encomendas(token)

if erro:
    st.error(f"❌ {erro}")
    st.stop()

if not encomendas:
    st.info("ℹ️ Não há encomendas pendentes no período selecionado (12:00 do dia anterior até 12:00 de hoje).")
else:
    st.success(f"✅ Encontradas {len(encomendas)} encomendas pendentes")
    st.markdown("---")
    
    # Mostrar tabela de encomendas
    st.subheader("📋 Lista de Encomendas")
    
    # Preparar dados para tabela
    dados_tabela = []
    for e in encomendas:
        dados_tabela.append({
            "ID": e['id'],
            "Cliente": e['nome'],
            "Data/Hora": e['data'],
            "Total": f"{e['total']} €"
        })
    
    st.dataframe(dados_tabela, use_container_width=True, hide_index=True)
    st.markdown("---")
    
    # Botões de ação
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("🔄 Atualizar Encomendas", use_container_width=True):
            st.rerun()
    
    with col2:
        if st.button("📄 Gerar PDF", use_container_width=True):
            with st.spinner("A gerar PDF..."):
                try:
                    ficheiro_pdf = gerar_pdf(encomendas)
                    st.session_state.pdf_gerado = True
                    st.session_state.ficheiro_pdf = ficheiro_pdf
                    st.success("✅ PDF gerado com sucesso!")
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ Erro ao gerar PDF: {str(e)}")
    
    with col3:
        if st.button("📧 Enviar por Email", use_container_width=True):
            # Primeiro gerar PDF se não existir
            if not os.path.exists("encomendas_geocakes.pdf") or not st.session_state.pdf_gerado:
                with st.spinner("A gerar PDF..."):
                    try:
                        ficheiro_pdf = gerar_pdf(encomendas)
                        st.session_state.pdf_gerado = True
                        st.session_state.ficheiro_pdf = ficheiro_pdf
                    except Exception as e:
                        st.error(f"❌ Erro ao gerar PDF: {str(e)}")
                        st.stop()
            else:
                ficheiro_pdf = "encomendas_geocakes.pdf"
            
            with st.spinner("A enviar email..."):
                sucesso, erro_email = enviar_email(ficheiro_pdf)
                if sucesso:
                    st.success("✅ Email enviado com sucesso para ruixinho@icloud.com!")
                else:
                    st.error(f"❌ Erro ao enviar email: {erro_email}")
    
    # Mostrar botão de download se PDF foi gerado
    if st.session_state.pdf_gerado and st.session_state.ficheiro_pdf:
        st.markdown("---")
        st.subheader("📥 Descarregar PDF")
        if os.path.exists(st.session_state.ficheiro_pdf):
            with open(st.session_state.ficheiro_pdf, "rb") as pdf_file:
                st.download_button(
                    label="⬇️ Descarregar encomendas_geocakes.pdf",
                    data=pdf_file,
                    file_name="encomendas_geocakes.pdf",
                    mime="application/pdf",
                    use_container_width=True
                )
        else:
            st.warning("⚠️ Ficheiro PDF não encontrado. Por favor, gera o PDF novamente.")

# Informações adicionais
st.markdown("---")
st.caption(f"📅 Período: 12:00 do dia anterior até 12:00 de hoje (Hora de Portugal)")
st.caption(f"🕐 Última atualização: {datetime.now(pytz.timezone('Europe/Lisbon')).strftime('%Y-%m-%d %H:%M:%S')}")