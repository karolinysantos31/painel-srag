"""Painel de SRAG (Síndrome Respiratória Aguda Grave), dados abertos do Ministério da Saúde.

Para abrir:   streamlit run painel.py
"""
import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

PASTA = Path(__file__).parent

# ------------------------------------------------------------------ paleta
# Uma família azul-petróleo, com o âmbar como único destaque quente.
MARINHO = "#0F3556"
AZUL = "#1F6FA8"
PETROLEO = "#1C8C8C"
MENTA = "#8FD8BC"
AMBAR = "#F2A541"
TEXTO = "#1E2B37"
MUDO = "#6B7C8C"
GRADE = "#E9EEF3"
CORES_ANOS = [MARINHO, PETROLEO, "#7FB3D5", AMBAR, "#C5D3DF", MENTA, "#5B7A93", "#B7C4CF"]
FONTE = "Inter, system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif"

FAIXAS = ["Menos de 1 ano", "1 a 4", "5 a 9", "10 a 19", "20 a 39", "40 a 59", "60 a 79", "80 ou mais", "Sem informação"]
ORDEM_CLASSIFICACAO = [
    "SRAG por COVID-19",
    "SRAG por influenza",
    "SRAG por outro vírus respiratório",
    "SRAG por outro agente etiológico",
    "SRAG não especificada",
    "Em investigação ou sem classificação",
]
COM_DESFECHO = ["Cura", "Óbito por SRAG", "Óbito por outras causas"]

FONTE_URL = "https://dadosabertos.saude.gov.br/dataset/srag-2019-a-2026"
FONTE_TXT = FONTE_URL.replace("https://", "")

# Altura mínima de cada cartão. Cartões da mesma linha usam o mesmo valor, para ficarem alinhados.
ALTURAS = {
    "faixa": 530, "semana": 530,
    "mapa": 560, "ranking": 560,
    "classificacao": 490, "virus": 490,
    "uti": 480, "suporte": 480, "letalidade": 480,
    "raca": 480, "risco": 480, "notas": 480,
}

st.set_page_config(page_title="SRAG no Brasil", page_icon="🫁", layout="wide", initial_sidebar_state="expanded")

css_alturas = "\n".join(f".st-key-card_{k} {{min-height: {v}px;}}" for k, v in ALTURAS.items())

st.markdown(
    "<style>@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');</style>",
    unsafe_allow_html=True,
)
st.markdown(
    "<style>:root{--marinho:%s;--azul:%s;--petroleo:%s;--menta:%s;--ambar:%s;--texto:%s;--mudo:%s;}</style>"
    % (MARINHO, AZUL, PETROLEO, MENTA, AMBAR, TEXTO, MUDO),
    unsafe_allow_html=True,
)
st.markdown(
    """
    <style>
    /* ---------- tipografia: uma família só, escala de tamanhos única ---------- */
    html, body, .stApp,
    .stApp *:not([data-testid="stIconMaterial"]):not(.material-icons):not([class*="material-symbols"]) {
        font-family: 'Inter', system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif !important;
    }
    .stApp {color: var(--texto);}
    html {font-size: 16px;}
    .stApp p {font-size: 1rem; line-height: 1.55;}

    /* ---------- página ---------- */
    [data-testid="stHeader"] {background: transparent;}
    .block-container {padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1240px;}
    [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {font-size: 0.86rem; color: var(--mudo); line-height: 1.5;}

    /* ---------- barra lateral ---------- */
    section[data-testid="stSidebar"] {background: linear-gradient(180deg, #0F3556 0%, #0B2A45 100%);}
    [data-testid="stSidebarContent"] {padding-top: 1.2rem;}
    [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {color: #FFFFFF !important; font-weight: 600; font-size: 0.92rem;}
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"],
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {color: #A9C0D3 !important;}
    [data-testid="stSidebar"] [data-baseweb="select"] > div {background: #1B4F7C !important; border: 1px solid #2F6A9C !important; border-radius: 10px;}
    [data-testid="stSidebar"] [data-baseweb="select"] input {color: #FFFFFF !important;}
    [data-testid="stSidebar"] [data-baseweb="select"] input::placeholder {color: #C9D8E5 !important; opacity: 1;}
    [data-testid="stSidebar"] [data-baseweb="select"] svg {fill: #FFFFFF !important;}
    [data-testid="stSidebar"] [data-baseweb="tag"] {background-color: #1C8C8C !important; border-radius: 6px;}
    [data-testid="stSidebar"] [data-baseweb="tag"] span {color: #FFFFFF !important;}
    [data-testid="stSidebar"] label[data-testid="stRadioOption"] p {color: #FFFFFF !important; font-size: 0.95rem;}
    [data-testid="stSidebar"] label[data-testid="stRadioOption"]:has(input:checked) > div:first-child {background-color: #8FD8BC !important; border-color: #8FD8BC !important;}
    [data-testid="stSidebarCollapseButton"] * {color: #FFFFFF !important;}
    .marca {font-size: 1.5rem; font-weight: 800; color: #FFFFFF; letter-spacing: 0.01em; line-height: 1.15; margin: 0.2rem 0 0.35rem 0;}
    .marca b {color: #8FD8BC; font-weight: 800;}
    .marca-sub {font-size: 0.88rem; color: #A9C0D3; line-height: 1.45; margin-bottom: 1.6rem;}
    .sep {border-top: 1px solid #25577F; margin: 1.2rem 0;}

    /* ---------- faixa de abertura ---------- */
    .hero {background: linear-gradient(120deg, #0F3556 0%, #17507E 58%, #1C8C8C 125%); border-radius: 20px;
           padding: 2.1rem 2.5rem 2rem 2.5rem; color: #FFFFFF; position: relative; overflow: hidden; margin-bottom: 0.9rem;}
    .hero:after {content: ""; position: absolute; right: -70px; top: -90px; width: 300px; height: 300px;
                 border-radius: 50%; background: rgba(255,255,255,0.07);}
    .hero-eyebrow {font-size: 0.78rem; letter-spacing: 0.14em; text-transform: uppercase; font-weight: 600; color: #BDEBDB; margin-bottom: 0.7rem;}
    .hero-t {font-size: 2.3rem; line-height: 1.15; font-weight: 800; color: #FFFFFF; margin: 0 0 0.7rem 0; letter-spacing: -0.01em;}
    .hero-s {font-size: 1.05rem; color: #D6E4EF; max-width: 760px; line-height: 1.55;}
    .pill {display: inline-block; background: rgba(255,255,255,0.13); border: 1px solid rgba(255,255,255,0.25);
           border-radius: 999px; padding: 0.3rem 0.9rem; font-size: 0.86rem; font-weight: 600; color: #FFFFFF; margin: 1.1rem 0.5rem 0 0;}
    .aviso {display: flex; align-items: center; gap: 1.1rem; background: #FFF8E6; border: 1px solid #F3E3B5; border-radius: 16px;
            padding: 1rem 1.3rem; margin-bottom: 1.6rem;}
    .aviso-icone {flex: 0 0 42px; height: 42px; border-radius: 50%; background: #F2A541; color: #0F3556; font-weight: 800;
                  font-size: 1.3rem; display: flex; align-items: center; justify-content: center;}
    .aviso-texto {flex: 1 1 auto; min-width: 0;}
    .aviso-titulo {font-weight: 700; font-size: 1.02rem; color: #0F3556; margin: 0 0 0.15rem 0;}
    .aviso-corpo {font-size: 0.9rem; line-height: 1.5; color: #5C4A1E; margin: 0;}
    .aviso-fonte {display: block; font-size: 0.8rem; color: #8A7440; margin-top: 0.35rem; word-break: break-all;}
    a.botao-fonte {flex: 0 0 auto; background: #F2A541; color: #0F3556 !important; font-weight: 700; font-size: 0.9rem;
                   padding: 0.65rem 1.1rem; border-radius: 10px; text-decoration: none !important; white-space: nowrap;}
    a.botao-fonte:hover {background: #F7B65C;}
    @media (max-width: 760px) {.aviso {flex-direction: column; align-items: flex-start;}}
    .lat-fonte {font-size: 0.86rem; color: #A9C0D3; line-height: 1.5; margin-bottom: 0.6rem;}
    .lat-fonte b {color: #FFFFFF;}
    a.lat-link {color: #8FD8BC !important; font-weight: 600; font-size: 0.9rem; text-decoration: none !important;}
    a.lat-link:hover {text-decoration: underline !important;}
    .rodape a {color: var(--marinho); font-weight: 700;}

    /* ---------- títulos de seção ---------- */
    .secao {margin: 2.4rem 0 1rem 0;}
    .secao-t {font-size: 1.4rem; font-weight: 700; color: var(--marinho); letter-spacing: -0.01em;}
    .secao-s {font-size: 0.96rem; color: var(--mudo); margin-top: 0.15rem;}

    /* ---------- cartões ---------- */
    [class*="st-key-card"] {background: #FFFFFF; border: 1px solid #E2E9F0; border-radius: 16px;
                            padding: 1.35rem 1.5rem 1.3rem 1.5rem; box-shadow: 0 2px 10px rgba(15,53,86,0.05);}
    CSS_ALTURAS
    [class*="st-key-card_m_"] {min-height: 178px;}
    .c-titulo {font-size: 1.08rem; font-weight: 700; color: var(--marinho); line-height: 1.3; margin: 0;}
    .c-sub {font-size: 0.86rem; color: var(--mudo); line-height: 1.4; margin: 0.2rem 0 0.7rem 0;}

    .kpi-faixa {width: 38px; height: 5px; border-radius: 3px; margin-bottom: 0.95rem;}
    .kpi-rot {font-size: 0.78rem; letter-spacing: 0.09em; text-transform: uppercase; font-weight: 600; color: var(--mudo);}
    .kpi-val {font-size: 2.6rem; font-weight: 800; color: var(--marinho); line-height: 1.1; margin: 0.4rem 0 0.25rem 0; letter-spacing: -0.02em;}
    .kpi-sub {font-size: 0.88rem; color: var(--mudo);}

    .barra-rot {font-size: 0.95rem; color: var(--texto); margin: 0.95rem 0 0.35rem 0; font-weight: 500;}
    .barra-val {font-size: 0.95rem; color: var(--marinho); font-weight: 700; float: right;}
    .barra-trilho {background: #E8EEF3; height: 12px; border-radius: 6px;}
    .barra-cheia {height: 12px; border-radius: 6px;}

    .nota {display: flex; gap: 0.7rem; margin-top: 1rem;}
    .nota-ponto {flex: 0 0 9px; height: 9px; border-radius: 50%; margin-top: 0.5rem;}
    .nota-t {font-size: 0.98rem; font-weight: 700; color: var(--marinho);}
    .nota-x {font-size: 0.9rem; color: #52626F; line-height: 1.5;}
    .rodape {font-size: 0.86rem; color: var(--mudo); margin-top: 1.5rem;}
    </style>
    """.replace("CSS_ALTURAS", css_alturas),
    unsafe_allow_html=True,
)


def inteiro(n: float) -> str:
    """Número no padrão brasileiro: 1.234.567"""
    return f"{int(n):,}".replace(",", ".")


def percentual(parte: float, total: float, casas: int = 1) -> str:
    if total == 0:
        return "sem dados"
    return f"{100 * parte / total:.{casas}f}%".replace(".", ",")


def grafico(fig, **kw):
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False}, **kw)


def cartao(chave: str):
    """Cartão branco de cantos arredondados."""
    return st.container(key=f"card_{chave}")


def titulo_cartao(texto: str, sub: str = "") -> None:
    html = f'<div class="c-titulo">{texto}</div>'
    html += f'<div class="c-sub">{sub}</div>' if sub else '<div class="c-sub"></div>'
    st.markdown(html, unsafe_allow_html=True)


def secao(titulo: str, sub: str = "") -> None:
    st.markdown(f'<div class="secao"><div class="secao-t">{titulo}</div><div class="secao-s">{sub}</div></div>', unsafe_allow_html=True)


def ajustar(fig, altura: int, **extra):
    fig.update_layout(
        height=altura, margin=dict(l=0, r=0, t=10, b=0), plot_bgcolor="white", paper_bgcolor="rgba(0,0,0,0)",
        separators=",.", font=dict(family=FONTE, color=TEXTO, size=14),
        hoverlabel=dict(font=dict(family=FONTE, size=14), bgcolor="white", bordercolor=GRADE),
        **extra,
    )
    return fig


def barras(tabela: pd.DataFrame, rotulo: str, valor: str = "Notificações", cor: str = AZUL, altura: int = 300,
           sufixo: str = "", decimais: int = 0):
    """Barras horizontais, com a maior categoria no topo."""
    tabela = tabela.iloc[::-1]
    fig = px.bar(tabela, x=valor, y=rotulo, orientation="h", text=valor, color_discrete_sequence=[cor])
    fig.update_traces(
        texttemplate="%{x:,." + str(decimais) + "f}" + sufixo, textposition="outside", cliponaxis=False,
        textfont=dict(size=14, color=TEXTO), marker_cornerradius=5,
        hovertemplate="%{y}<br>%{x:,." + str(decimais) + "f}" + sufixo + "<extra></extra>",
    )
    ajustar(fig, altura, xaxis_title=None, yaxis_title=None, xaxis_showgrid=False, xaxis_showticklabels=False,
            yaxis=dict(tickfont=dict(color="#3B4852", size=14)), bargap=0.35)
    fig.update_layout(margin=dict(l=0, r=70, t=10, b=0))
    return fig


@st.cache_data(show_spinner="Carregando os dados...")
def carregar():
    tabelas = {n: pd.read_parquet(PASTA / f"srag_{n}.parquet") for n in ["serie", "perfil", "raca", "cuidado", "agentes"]}
    for t in tabelas.values():
        for c in t.columns:
            if str(t[c].dtype) == "category":
                t[c] = t[c].astype("object")
    meta = json.loads((PASTA / "srag_meta.json").read_text(encoding="utf-8"))
    geo = json.loads((PASTA / "br_estados.geojson").read_text(encoding="utf-8"))
    return tabelas, meta, geo


tabelas, meta, geo = carregar()
serie, perfil, raca, cuidado, agentes = (tabelas[n] for n in ["serie", "perfil", "raca", "cuidado", "agentes"])

anos_todos = sorted(int(a) for a in serie["ano"].unique())
ufs_todas = sorted(u for u in serie["uf"].unique() if u != "Não informado")
classes_todas = [c for c in ORDEM_CLASSIFICACAO if c in set(serie["classificacao"])]

# ---------------------------------------------------------------- barra lateral
with st.sidebar:
    st.markdown(
        '<div class="marca">SRAG <b>no Brasil</b></div>'
        '<div class="marca-sub">Dados abertos do Ministério da Saúde. Use os filtros para recortar o painel.</div>',
        unsafe_allow_html=True,
    )
    sel_anos = st.multiselect("Ano", anos_todos, default=anos_todos)
    sel_ufs = st.multiselect("UF de residência", ufs_todas, placeholder="Todas")
    sel_classes = st.multiselect("Classificação final", classes_todas, placeholder="Todas")
    st.caption("Sem seleção, o filtro inclui todas as opções.")
    st.markdown('<div class="sep"></div>', unsafe_allow_html=True)
    medida = st.radio("Gráficos de faixa etária e de semana", ["Notificações", "Óbitos por SRAG"])
    st.markdown('<div class="sep"></div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="lat-fonte"><b>Painel sem caráter oficial.</b><br>Dados abertos do Ministério da Saúde, SIVEP-Gripe.</div>'
        f'<a class="lat-link" href="{FONTE_URL}" target="_blank" rel="noopener noreferrer">Acessar a fonte dos dados &#8599;</a>',
        unsafe_allow_html=True,
    )


def filtrar(df: pd.DataFrame) -> pd.DataFrame:
    m = df["ano"].isin(sel_anos or anos_todos)
    if sel_ufs:
        m &= df["uf"].isin(sel_ufs)
    if sel_classes:
        m &= df["classificacao"].isin(sel_classes)
    return df[m]


s, p, r, cu, ag = (filtrar(t) for t in (serie, perfil, raca, cuidado, agentes))

# ---------------------------------------------------------------- abertura
ult = max(anos_todos)
sem_ult = int(serie.loc[serie["ano"] == ult, "semana"].max())
st.markdown(
    f"""
    <div class="hero">
      <div class="hero-eyebrow">Vigilância epidemiológica · SIVEP-Gripe</div>
      <div class="hero-t">Síndrome Respiratória Aguda Grave</div>
      <div class="hero-s">Notificações de SRAG no Brasil entre {min(anos_todos)} e {ult}: quando os casos aparecem,
      quem eles atingem, onde ocorrem e como terminam.</div>
      <span class="pill">{min(anos_todos)} a {ult}</span><span class="pill">{ult} até a semana epidemiológica {sem_ult}</span>
    </div>
    <div class="aviso"><div class="aviso-icone">i</div><div class="aviso-texto">
      <div class="aviso-titulo">Painel sem caráter oficial</div>
      <div class="aviso-corpo">Elaborado com dados abertos do Ministério da Saúde (SIVEP-Gripe), publicados no Portal de Dados Abertos do SUS.
      Não é uma publicação oficial do órgão e não representa o seu posicionamento.</div>
      <span class="aviso-fonte">Fonte: {FONTE_TXT}</span></div>
      <a class="botao-fonte" href="{FONTE_URL}" target="_blank" rel="noopener noreferrer">Acessar a fonte dos dados &#8599;</a></div>
    """,
    unsafe_allow_html=True,
)

if s.empty:
    st.warning("Nenhuma notificação com esses filtros.")
    st.stop()

# ---------------------------------------------------------------- indicadores
total = int(s["casos"].sum())
obitos = int(s.loc[s["desfecho"] == "Óbito por SRAG", "casos"].sum())
com_desfecho = int(s.loc[s["desfecho"].isin(COM_DESFECHO), "casos"].sum())
uti_sim = int(cu.loc[cu["uti"] == "Sim", "casos"].sum())
uti_nao = int(cu.loc[cu["uti"] == "Não", "casos"].sum())
idosos = int(p.loc[p["faixa"].isin(["60 a 79", "80 ou mais"]), "casos"].sum())
com_idade = int(p.loc[p["faixa"] != "Sem informação", "casos"].sum())

metricas = [
    ("Notificações", "casos no período", inteiro(total), MARINHO),
    ("Óbitos por SRAG", "evolução registrada", inteiro(obitos), PETROLEO),
    ("Letalidade", "óbitos ÷ casos com desfecho", percentual(obitos, com_desfecho), AMBAR),
    ("60 anos ou mais", "entre os casos com idade", percentual(idosos, com_idade), AZUL),
]
for coluna, (t, sub, v, cor) in zip(st.columns(4, gap="medium"), metricas):
    with coluna:
        with cartao(f"m_{t}"):
            st.markdown(
                f'<div class="kpi-faixa" style="background:{cor}"></div><div class="kpi-rot">{t}</div>'
                f'<div class="kpi-val">{v}</div><div class="kpi-sub">{sub}</div>',
                unsafe_allow_html=True,
            )

# ---------------------------------------------------------------- faixa etária e semana
secao("Quando e em quem", "Evolução ao longo das semanas e perfil por idade e sexo.")
col_a, col_b = st.columns([2, 3], gap="medium")
with col_a:
    with cartao("faixa"):
        titulo_cartao(f"{medida} por faixa etária e sexo", "Casos com sexo masculino ou feminino informado")
        base_p = p if medida == "Notificações" else p[p["desfecho"] == "Óbito por SRAG"]
        pf = base_p[base_p["sexo"].isin(["Masculino", "Feminino"])].groupby(["faixa", "sexo"], as_index=False)["casos"].sum()
        fig = px.bar(pf, x="faixa", y="casos", color="sexo", barmode="group", category_orders={"faixa": FAIXAS},
                     color_discrete_map={"Feminino": AMBAR, "Masculino": AZUL},
                     labels={"faixa": "", "casos": medida, "sexo": ""})
        fig.update_traces(hovertemplate="%{x}<br>%{y:,.0f}<extra></extra>", marker_cornerradius=4)
        ajustar(fig, 370, yaxis=dict(gridcolor=GRADE, title=None, tickformat=",.0f", tickfont=dict(size=13)),
                xaxis=dict(title=None, tickangle=-40, tickfont=dict(size=13)), bargap=0.25,
                legend=dict(orientation="h", y=1.08, x=0, title=None, font=dict(size=14)))
        grafico(fig)
with col_b:
    with cartao("semana"):
        titulo_cartao(f"{medida} por semana epidemiológica", "Cada linha é um ano, para comparar um ano com o outro")
        base_serie = s if medida == "Notificações" else s[s["desfecho"] == "Óbito por SRAG"]
        semanal = base_serie.groupby(["ano", "semana"], as_index=False)["casos"].sum()
        # A última semana do ano mais recente costuma estar incompleta e cai a quase zero: fica de fora.
        semanal = semanal[~((semanal["ano"] == ult) & (semanal["semana"] >= sem_ult))]
        semanal["Ano"] = semanal["ano"].astype(int).astype(str)
        anos_sel = sorted(semanal["ano"].unique(), reverse=True)
        cores = {str(int(a)): CORES_ANOS[i % len(CORES_ANOS)] for i, a in enumerate(anos_sel)}
        fig = px.line(semanal.sort_values(["ano", "semana"]), x="semana", y="casos", color="Ano", color_discrete_map=cores,
                      labels={"semana": "Semana epidemiológica", "casos": medida})
        fig.update_traces(line=dict(width=2.4), hovertemplate="Semana %{x}<br>%{y:,.0f}<extra></extra>")
        fig.update_traces(line=dict(width=3.6), selector=dict(name=str(int(anos_sel[0]))))
        ajustar(fig, 370, yaxis=dict(gridcolor=GRADE, title=None, tickformat=",.0f", tickfont=dict(size=13)),
                xaxis=dict(title=dict(text="Semana epidemiológica", font=dict(size=13, color=MUDO)), dtick=4, tickfont=dict(size=13)),
                legend=dict(orientation="h", y=1.08, x=0, title=None, font=dict(size=14)))
        grafico(fig)
        st.caption(f"A semana {sem_ult} de {ult} ficou de fora por estar incompleta. As semanas mais recentes costumam subir depois.")

# ---------------------------------------------------------------- mapa
secao("Onde", "Distribuição por UF de residência.")
por_uf = s[s["uf"] != "Não informado"].groupby("uf", as_index=False)["casos"].sum().rename(columns={"casos": "Notificações"})
col_m, col_r = st.columns([3, 2], gap="medium")
with col_m:
    with cartao("mapa"):
        titulo_cartao("Notificações por UF de residência", "Quanto mais escuro, maior o volume de casos")
        mapa = px.choropleth_map(por_uf, geojson=geo, locations="uf", featureidkey="properties.sigla", color="Notificações",
                                 color_continuous_scale=["#E6F4EE", PETROLEO, MARINHO], map_style="white-bg",
                                 center={"lat": -14.0, "lon": -53.0}, zoom=2.7, opacity=0.95)
        mapa.update_layout(height=410, margin=dict(l=0, r=0, t=0, b=0), coloraxis_colorbar=dict(title=None, thickness=14, tickfont=dict(size=13), tickformat=",.0f"),
                           separators=",.", paper_bgcolor="rgba(0,0,0,0)", font=dict(family=FONTE, size=14),
                           hoverlabel=dict(font=dict(family=FONTE, size=14)))
        mapa.update_traces(marker_line_width=0.6, marker_line_color="#FFFFFF",
                           hovertemplate="%{location}<br>%{z:,.0f} notificações<extra></extra>")
        grafico(mapa)
        st.caption("Volume absoluto por UF, sem ajuste pela população.")
with col_r:
    with cartao("ranking"):
        titulo_cartao("Dez UFs com mais notificações", "Volume absoluto, sem ajuste pela população")
        top = por_uf.sort_values("Notificações", ascending=False).head(10).rename(columns={"uf": "UF"})
        grafico(barras(top, "UF", cor=AZUL, altura=430))

# ---------------------------------------------------------------- classificação e vírus
secao("Causa e agente", "Como os casos foram classificados e quais vírus apareceram nos exames.")
col_f, col_g = st.columns(2, gap="medium")
with col_f:
    with cartao("classificacao"):
        titulo_cartao("Classificação final", "Resultado da investigação de cada caso")
        tab = s.groupby("classificacao", as_index=False)["casos"].sum().rename(columns={"casos": "Notificações", "classificacao": "Classificação"})
        tab = tab.sort_values("Notificações", ascending=False)
        grafico(barras(tab, "Classificação", altura=330))
        st.caption("Casos em branco estão em investigação ou nunca foram encerrados no sistema.")
with col_g:
    with cartao("virus"):
        titulo_cartao("Vírus detectados em exame", "Resultado positivo em PCR ou teste de antígeno")
        v = {c[2:]: int(ag[c].sum()) for c in ag.columns if c.startswith("v_")}
        tab = pd.DataFrame({"Vírus": list(v), "Notificações": list(v.values())}).sort_values("Notificações", ascending=False)
        grafico(barras(tab, "Vírus", cor=PETROLEO, altura=330))
        st.caption("Um caso pode ter mais de um vírus, e muitos não têm exame registrado.")

# ---------------------------------------------------------------- gravidade
secao("Gravidade e desfecho", "Internação em UTI, suporte ventilatório e letalidade por idade.")
col_c, col_s, col_l = st.columns(3, gap="medium")
with col_c:
    with cartao("uti"):
        titulo_cartao("Passaram por UTI", "Entre os casos com a informação preenchida")
        pct = 100 * uti_sim / (uti_sim + uti_nao) if (uti_sim + uti_nao) else 0
        rosca = go.Figure(go.Pie(values=[pct, 100 - pct], hole=0.78, sort=False, direction="clockwise",
                                 marker=dict(colors=[PETROLEO, "#EAF0F4"]), textinfo="none", hoverinfo="skip"))
        rosca.add_annotation(text=f"<b>{pct:.0f}%</b>", showarrow=False, font=dict(size=42, color=MARINHO, family=FONTE))
        ajustar(rosca, 290, showlegend=False)
        grafico(rosca)
        st.markdown(
            f'<div class="nota-x" style="text-align:center">{inteiro(uti_sim)} de {inteiro(uti_sim + uti_nao)} casos com a informação de UTI preenchida como sim ou não</div>',
            unsafe_allow_html=True,
        )
with col_s:
    with cartao("suporte"):
        titulo_cartao("Suporte ventilatório", "Tipo de suporte registrado")
        tab = cu.groupby("suporte", as_index=False)["casos"].sum().rename(columns={"casos": "Notificações", "suporte": "Suporte"})
        tab = tab.sort_values("Notificações", ascending=False)
        grafico(barras(tab, "Suporte", cor=PETROLEO, altura=340))
with col_l:
    with cartao("letalidade"):
        titulo_cartao("Letalidade por faixa etária", "Óbitos por SRAG ÷ casos com desfecho")
        ob = p[p["desfecho"] == "Óbito por SRAG"].groupby("faixa")["casos"].sum()
        base_f = p[p["desfecho"].isin(COM_DESFECHO)].groupby("faixa")["casos"].sum()
        g = pd.DataFrame({"obitos": ob, "base": base_f}).fillna(0).reset_index()
        g = g[(g["faixa"] != "Sem informação") & (g["base"] > 0)]
        g["Letalidade (%)"] = 100 * g["obitos"] / g["base"]
        g["Faixa etária"] = pd.Categorical(g["faixa"], categories=FAIXAS, ordered=True)
        g = g.sort_values("Faixa etária")
        fig = px.bar(g, x="Faixa etária", y="Letalidade (%)", color_discrete_sequence=[AMBAR])
        fig.update_traces(texttemplate="%{y:.1f}%", textposition="outside", cliponaxis=False, textfont=dict(size=13),
                          marker_cornerradius=4, hovertemplate="%{x}<br>%{y:.1f}%<extra></extra>")
        ajustar(fig, 340, yaxis=dict(gridcolor=GRADE, title=None, tickfont=dict(size=13)),
                xaxis=dict(title=None, tickangle=-40, tickfont=dict(size=13)), bargap=0.3)
        grafico(fig)

# ---------------------------------------------------------------- perfil e leitura
secao("Perfil e como ler", "Raça ou cor, condições de risco e notas de leitura.")
col_h, col_i, col_j = st.columns(3, gap="medium")
with col_h:
    with cartao("raca"):
        titulo_cartao("Raça ou cor", "Conforme registrado na notificação")
        tab = r.groupby("raca", as_index=False)["casos"].sum().rename(columns={"casos": "Notificações", "raca": "Raça ou cor"})
        tab = tab.sort_values("Notificações", ascending=False)
        grafico(barras(tab, "Raça ou cor", cor=AZUL, altura=340))
with col_i:
    with cartao("risco"):
        titulo_cartao("Condições de risco registradas", "Percentual das notificações com a condição marcada")
        cond = {c[2:]: 100 * ag[c].sum() / total for c in ag.columns if c.startswith("c_")}
        topo = sorted(cond.items(), key=lambda x: -x[1])[:5]
        maximo = max(v for _, v in topo) or 1
        cor_barra = [MARINHO, AZUL, PETROLEO, MENTA, AMBAR]
        html = ""
        for (nome, v), cor in zip(topo, cor_barra):
            valor = f"{v:.1f}".replace(".", ",")
            html += f'<div class="barra-rot">{nome}<span class="barra-val">{valor}%</span></div>'
            html += f'<div class="barra-trilho"><div class="barra-cheia" style="width:{100 * v / maximo:.0f}%;background:{cor}"></div></div>'
        st.markdown(html, unsafe_allow_html=True)
with col_j:
    with cartao("notas"):
        titulo_cartao("Como ler", "Quatro pontos para interpretar os números")
        notas = [
            (MARINHO, "Letalidade", "Óbitos por SRAG divididos pelos casos com desfecho registrado."),
            (PETROLEO, "Semanas recentes", "Sobem depois, porque notificações e desfechos são digitados com atraso."),
            (AZUL, "Dados agregados", "Só contagens por categoria. Sem município, data completa ou identificação de pessoas."),
            (AMBAR, "Sem caráter oficial", "Painel independente, feito com dados abertos."),
        ]
        st.markdown(
            "".join(
                f'<div class="nota"><div class="nota-ponto" style="background:{c}"></div><div><div class="nota-t">{t}</div><div class="nota-x">{x}</div></div></div>'
                for c, t, x in notas
            ),
            unsafe_allow_html=True,
        )

# ---------------------------------------------------------------- limitações
st.write("")
with st.expander("Limitações e tratamento dos dados"):
    ex = meta["extracoes"]
    st.markdown(
        f"""
- **Fonte.** Arquivos anuais da SRAG no [Portal de Dados Abertos do SUS](https://dadosabertos.saude.gov.br/dataset/srag-2019-a-2026). Os de 2023 e 2024 foram extraídos em {ex.get('2023', '')}
  e os de 2025 e 2026 em {ex.get('2025', '')}. Total de {inteiro(meta['total'])} notificações.
- **Ano.** É o ano do arquivo publicado, que segue a semana epidemiológica. As primeiras notificações de um ano
  podem ter data do fim do ano anterior.
- **Letalidade.** Casos sem desfecho ficam de fora da conta, o que pesa nos anos mais recentes.
- **Classificação final.** Casos em branco estão em investigação ou nunca foram encerrados no sistema.
- **Vírus detectados.** Contam resultado positivo em PCR ou teste de antígeno. Muitos casos não têm exame registrado.
- **Mapa.** Volume absoluto por UF de residência, sem ajuste pela população.
- **Subnotificação e atraso.** A SRAG depende da notificação feita pelos hospitais. Mudanças de cobertura e de qualidade
  do registro ao longo dos anos afetam a comparação entre períodos.
"""
    )
st.markdown(
    '<div class="rodape"><b>Painel sem caráter oficial.</b> Produzido com dados abertos do Ministério da Saúde, SIVEP-Gripe: '
    f'<a href="{FONTE_URL}" target="_blank" rel="noopener noreferrer">{FONTE_TXT}</a></div>',
    unsafe_allow_html=True,
)
