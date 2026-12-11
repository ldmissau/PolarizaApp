import html
import unicodedata
import streamlit as st
import pandas as pd
import requests

from periodicos_catalogo import (
    BLOCO_COM_PLATAFORMAS,
    BLOCO_CIENCIA_POLITICA_INT,
    BLOCO_AMERICA_LATINA,
)

HEADERS_API = {
    "User-Agent": "MonitorPolarizacaoDesinformacao/3.0 (mailto:lucas.missau@ufsm.br)"
}

OPENALEX_API_KEY = st.secrets.get("OPENALEX_API_KEY", "") if hasattr(st, "secrets") else ""

st.set_page_config(
    page_title="Monitor Bibliográfico: Polarização Política e Desinformação",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- ESTILO BAUHAUS MINIMALISTA & FUNCIONAL ---
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;600;700&family=IBM+Plex+Mono:wght@400;600&display=swap');

    :root {
        --bg-paper: #F4F1EA;
        --bg-card: #FFFFFF;
        --bg-side: #EAE5D9;
        --ink: #121212;
        --muted: #4A4A4A;
        --bauhaus-red: #D9381E;
        --bauhaus-blue: #1D4E89;
        --bauhaus-yellow: #E6B800;
    }

    html, body, [class*="css"] {
        font-family: 'Space Grotesk', sans-serif;
        color: var(--ink);
        background-color: var(--bg-paper);
    }

    .stApp {
        background-color: var(--bg-paper);
    }

    section[data-testid="stSidebar"] {
        background-color: var(--bg-side);
        border-right: 3px solid var(--ink);
    }
    section[data-testid="stSidebar"] * {
        border-radius: 0px !important;
    }

    div[data-testid="stExpander"],
    div[data-testid="stMetric"],
    .stButton > button,
    .stDownloadButton > button,
    input, select, textarea {
        border-radius: 0px !important;
    }

    .bauhaus-header {
        display: grid;
        grid-template-columns: 18px 18px 18px 1fr;
        border: 3px solid var(--ink);
        background: var(--bg-card);
        margin-bottom: 1.5rem;
        overflow-wrap: normal;
        word-break: normal;
        hyphens: none;
        -webkit-hyphens: none;
    }
    .bh-red { background: var(--bauhaus-red); border-right: 2px solid var(--ink); }
    .bh-blue { background: var(--bauhaus-blue); border-right: 2px solid var(--ink); }
    .bh-yellow { background: var(--bauhaus-yellow); border-right: 3px solid var(--ink); }
    .bh-title-box {
        padding: 1.25rem 1.5rem;
        min-width: 0;
    }
    .bh-kicker {
        font-family: 'IBM Plex Mono', monospace;
        font-size: clamp(0.62rem, 2.2vw, 0.75rem);
        letter-spacing: 0.1em;
        text-transform: uppercase;
        color: var(--muted);
        margin-bottom: 0.25rem;
        hyphens: none;
        -webkit-hyphens: none;
    }
    .bh-title {
        font-size: clamp(1.15rem, 4.4vw, 1.95rem);
        font-weight: 700;
        line-height: 1.14;
        letter-spacing: -0.015em;
        text-transform: uppercase;
        margin: 0;
        color: var(--ink);
        overflow-wrap: normal;
        word-break: normal;
        hyphens: none;
        -webkit-hyphens: none;
    }
    .bh-sub {
        font-size: clamp(0.82rem, 3vw, 0.92rem);
        color: var(--muted);
        margin-top: 0.45rem;
        line-height: 1.35;
        hyphens: none;
        -webkit-hyphens: none;
    }

    @media (max-width: 640px) {
        .bauhaus-header {
            grid-template-columns: 10px 10px 10px 1fr;
            border-width: 2px;
            margin-bottom: 1rem;
        }
        .bh-yellow {
            border-right-width: 2px;
        }
        .bh-title-box {
            padding: 0.85rem 0.95rem;
        }
        .bh-kicker {
            letter-spacing: 0.05em;
        }
    }

    div[data-testid="stMetric"] {
        background-color: var(--bg-card);
        border: 2px solid var(--ink);
        padding: 0.9rem 1.1rem;
        box-shadow: 4px 4px 0px var(--ink);
    }
    div[data-testid="stMetricLabel"] {
        font-family: 'IBM Plex Mono', monospace;
        text-transform: uppercase;
        font-size: 0.75rem;
        letter-spacing: 0.08em;
        color: var(--muted);
    }
    div[data-testid="stMetricValue"] {
        font-weight: 700;
        font-size: 1.85rem;
        color: var(--ink);
    }

    div[data-testid="stExpander"] {
        background-color: var(--bg-card);
        border: 2px solid var(--ink);
        margin-bottom: 0.65rem;
        box-shadow: 3px 3px 0px var(--ink);
    }
    div[data-testid="stExpander"] summary {
        font-weight: 600;
        font-size: 0.98rem;
        padding: 0.75rem 1rem;
    }
    div[data-testid="stExpander"] summary:hover {
        background-color: #FAF8F3;
    }

    .stButton > button, .stDownloadButton > button {
        background-color: var(--bg-card);
        color: var(--ink);
        border: 2px solid var(--ink);
        font-family: 'IBM Plex Mono', monospace;
        font-size: 0.8rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        padding: 0.45rem 0.9rem;
        box-shadow: 3px 3px 0px var(--ink);
        transition: transform 0.08s ease, box-shadow 0.08s ease;
    }
    .stButton > button:hover, .stDownloadButton > button:hover {
        background-color: var(--bauhaus-yellow);
        color: var(--ink);
        border-color: var(--ink);
        transform: translate(1px, 1px);
        box-shadow: 2px 2px 0px var(--ink);
    }

    .bh-meta-bar {
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
        margin-bottom: 0.75rem;
        font-family: 'IBM Plex Mono', monospace;
        font-size: 0.76rem;
    }
    .bh-tag {
        border: 1.5px solid var(--ink);
        padding: 0.15rem 0.5rem;
        background: var(--bg-paper);
        font-weight: 600;
    }
    .bh-tag-oa {
        background: var(--bauhaus-blue);
        color: #FFFFFF;
        border: 1.5px solid var(--ink);
        padding: 0.15rem 0.5rem;
        font-weight: 600;
    }
    .bh-status-strip {
        border-left: 5px solid var(--bauhaus-red);
        background: var(--bg-card);
        border-top: 1.5px solid var(--ink);
        border-right: 1.5px solid var(--ink);
        border-bottom: 1.5px solid var(--ink);
        padding: 0.5rem 0.9rem;
        font-family: 'IBM Plex Mono', monospace;
        font-size: 0.78rem;
        margin-bottom: 1rem;
    }
    .bh-card-title {
        font-size: 1.08rem;
        font-weight: 700;
        line-height: 1.3;
        margin: 0.25rem 0 0.65rem 0;
        color: var(--ink);
    }
    .bh-abstract-box {
        background: #FAF8F3;
        border-left: 4px solid var(--bauhaus-blue);
        padding: 0.65rem 0.85rem;
        margin: 0.5rem 0 0.8rem 0;
        line-height: 1.55;
        font-size: 0.95rem;
    }
    mark.bh-hl {
        background-color: var(--bauhaus-yellow);
        color: var(--ink);
        font-weight: 700;
        padding: 0.04rem 0.24rem;
        border-bottom: 2px solid var(--ink);
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- CABEÇALHO ---
st.markdown(
    """
    <div class="bauhaus-header">
        <div class="bh-red"></div>
        <div class="bh-blue"></div>
        <div class="bh-yellow"></div>
        <div class="bh-title-box">
            <div class="bh-kicker">COMUNICAÇÃO POLÍTICA // CIÊNCIA POLÍTICA // ESTUDOS DIGITAIS</div>
            <h1 class="bh-title">Monitor Bibliográfico sobre Polarização e Desinformação</h1>
            <div class="bh-sub">Consulta multi-base (OpenAlex e Crossref), recorte de 300 periódicos, refino pós-busca com destaque visual e exportação APA 7 / BibTeX.</div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

TODOS_PERIODICOS = {
    nome: issn
    for bloco in (BLOCO_COM_PLATAFORMAS, BLOCO_CIENCIA_POLITICA_INT, BLOCO_AMERICA_LATINA)
    for nome, issn in bloco
}

TERMOS_POLARIZACAO = [
    r"polariz\w*",
    r"polaris\w*",
    r"affective\s+polar\w+",
    r"polarizaci\w*\s+afectiv\w+",
    r"polarizaç\w*\s+afetiv\w+",
    r"partid\w*",
    r"disinformation",
    r"misinformation",
    r"echo\s+chamber",
    r"ideologic\w*",
]

TERMOS_RUIDO_TECNICO = [
    "dielectric",
    "electrode",
    "ferroelectric",
    "spin polarization",
    "spin polarisation",
    "optical",
    "photon",
    "quantum",
    "magnet",
    "wavelength",
    "plasma",
    "temperature", 
    "conductor", 
    "polsrization-independent"
]


def _normalizar(texto):
    if not texto:
        return ""
    nfkd = unicodedata.normalize("NFKD", str(texto))
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch)).lower()


def _dividir_termos(texto_filtro):
    if not texto_filtro or not texto_filtro.strip():
        return []
    partes = texto_filtro.replace(";", ",").split(",")
    return [_normalizar(p.strip()) for p in partes if p.strip()]


def destacar_termos_html(texto, termos_normalizados):
    """Destaca ocorrências de termos no texto original preservando acentos/maiúsculas e escapando HTML."""
    if not texto:
        return ""
    texto_str = str(texto)
    if not termos_normalizados:
        return html.escape(texto_str)

    # Mapeia cada caractere do texto normalizado para o índice correspondente no texto original
    norm_chars = []
    idx_map = []
    for orig_idx, ch in enumerate(texto_str):
        decomposed = unicodedata.normalize("NFKD", ch)
        for sub_ch in decomposed:
            if not unicodedata.combining(sub_ch):
                norm_chars.append(sub_ch.lower())
                idx_map.append(orig_idx)

    texto_norm = "".join(norm_chars)
    intervalos = []

    for termo_item in sorted(set(termos_normalizados), key=len, reverse=True):
        if not termo_item:
            continue
        start = 0
        t_len = len(termo_item)
        while True:
            pos = texto_norm.find(termo_item, start)
            if pos == -1:
                break
            orig_ini = idx_map[pos]
            orig_fim = idx_map[pos + t_len - 1] + 1
            intervalos.append((orig_ini, orig_fim))
            start = pos + t_len

    if not intervalos:
        return html.escape(texto_str)

    # Mescla intervalos sobrepostos
    intervalos.sort()
    mesclados = [intervalos[0]]
    for ini, fim in intervalos[1:]:
        ult_ini, ult_fim = mesclados[-1]
        if ini <= ult_fim:
            mesclados[-1] = (ult_ini, max(ult_fim, fim))
        else:
            mesclados.append((ini, fim))

    partes_html = []
    cursor = 0
    for ini, fim in mesclados:
        if cursor < ini:
            partes_html.append(html.escape(texto_str[cursor:ini]))
        partes_html.append(f'<mark class="bh-hl">{html.escape(texto_str[ini:fim])}</mark>')
        cursor = fim
    if cursor < len(texto_str):
        partes_html.append(html.escape(texto_str[cursor:]))

    return "".join(partes_html)


@st.cache_data(ttl=86400)
def obter_citacao(doi_url, estilo="bibtex"):
    if not doi_url:
        return "DOI indisponível."
    doi_limpo = doi_url.replace("https://doi.org/", "").strip()
    url = f"https://api.crossref.org/works/{doi_limpo}/transform"
    headers = {
        "User-Agent": HEADERS_API["User-Agent"],
        "Accept": "application/x-bibtex" if estilo == "bibtex" else "text/x-bibliography; style=apa",
    }
    try:
        r = requests.get(url, headers=headers, timeout=10)
        if r.status_code == 200:
            return r.text.strip()
        return "Formato não retornado pelo Crossref."
    except Exception:
        return "Erro de conexão com o Crossref."


def _consultar_openalex(query, year, sort_by, oa_only, limit, issns_tuple):
    campo, direcao = sort_by.split(":")
    filtros = [f"publication_year:>{year - 1}"]
    if oa_only:
        filtros.append("is_oa:true")
    if issns_tuple:
        issns_recorte = [i.strip() for i in issns_tuple if i and i.strip()][:50]
        if issns_recorte:
            filtros.append("primary_location.source.issn:" + "|".join(issns_recorte))

    params = {
        "search": query,
        "filter": ",".join(filtros),
        "per-page": min(max(int(limit), 10), 200),
        "mailto": "lucas.missau@ufsm.br",
    }
    if OPENALEX_API_KEY:
        params["api_key"] = OPENALEX_API_KEY
    if campo != "relevance_score":
        params["sort"] = f"{campo}:{direcao}"

    resp = requests.get("https://api.openalex.org/works", params=params, headers=HEADERS_API, timeout=15)
    resp.raise_for_status()
    resultados = resp.json().get("results", [])

    lista_papers = []
    for w in resultados:
        authorships = w.get("authorships", []) or []
        autores_todos = [a["author"]["display_name"] for a in authorships if a.get("author", {}).get("display_name")]
        autores_str = ", ".join(autores_todos[:4]) + (" et al." if len(autores_todos) > 4 else "")

        instituicoes_todos = []
        for a in authorships:
            for inst in a.get("institutions") or []:
                nome_inst = inst.get("display_name")
                if nome_inst and nome_inst not in instituicoes_todos:
                    instituicoes_todos.append(nome_inst)

        revista = w.get("primary_location", {}) or {}
        source = revista.get("source", {}) or {}
        nome_revista = source.get("display_name", "Preprint / Repositório")

        abstract_inv = w.get("abstract_inverted_index")
        abstract = ""
        if abstract_inv:
            palavras = {}
            for palavra, posicoes in abstract_inv.items():
                for pos in posicoes:
                    palavras[pos] = palavra
            abstract = " ".join(palavras[i] for i in sorted(palavras.keys()))

        lista_papers.append({
            "Título": w.get("title", "Sem título"),
            "Autores": autores_str,
            "Autores_Completos": ", ".join(autores_todos),
            "Instituições": " | ".join(instituicoes_todos[:4]),
            "Ano": w.get("publication_year") or 0,
            "Periódico": nome_revista,
            "Citações": int(w.get("cited_by_count") or 0),
            "DOI": w.get("doi", ""),
            "Acesso Aberto": "Sim" if w.get("open_access", {}).get("is_oa") else "Não",
            "Link PDF": w.get("open_access", {}).get("oa_url", ""),
            "Abstract": abstract if abstract else "Resumo não disponível na base.",
            "Fonte": "OpenAlex",
        })
    return pd.DataFrame(lista_papers)


def _consultar_crossref(query, year, sort_by, limit, issns_tuple):
    url = "https://api.crossref.org/works"
    filtros = [f"from-pub-date:{year}-01-01", "type:journal-article"]
    for issn in list(issns_tuple)[:30]:
        filtros.append(f"issn:{issn}")

    sort_map = {
        "cited_by_count:desc": "is-referenced-by-count",
        "publication_date:desc": "published",
        "relevance_score:desc": "relevance",
    }
    params = {
        "query": query,
        "filter": ",".join(filtros),
        "rows": min(max(int(limit), 10), 200),
        "sort": sort_map.get(sort_by, "relevance"),
        "order": "desc",
    }

    resp = requests.get(url, params=params, headers=HEADERS_API, timeout=15)
    resp.raise_for_status()
    items = resp.json().get("message", {}).get("items", [])

    lista_papers = []
    for item in items:
        autores_raw = item.get("author") or []
        autores_todos = [f"{a.get('given', '')} {a.get('family', '')}".strip() for a in autores_raw]
        autores_todos = [a for a in autores_todos if a]
        autores_str = ", ".join(autores_todos[:4]) + (" et al." if len(autores_todos) > 4 else "")

        inst_todos = []
        for a in autores_raw:
            for aff in a.get("affiliation") or []:
                nome_aff = aff.get("name")
                if nome_aff and nome_aff not in inst_todos:
                    inst_todos.append(nome_aff)

        titulo_list = item.get("title") or ["Sem título"]
        revista_list = item.get("container-title") or ["Periódico"]
        issued = (item.get("issued") or {}).get("date-parts", [[year]])
        ano_pub = issued[0][0] if issued and issued[0] else year
        doi_raw = item.get("DOI", "")
        abstract_raw = item.get("abstract", "")
        abstract_limpo = (
            abstract_raw.replace("<jats:p>", "")
            .replace("</jats:p>", " ")
            .replace("<jats:sec>", "")
            .replace("</jats:sec>", "")
            .strip()
        )

        lista_papers.append({
            "Título": titulo_list[0],
            "Autores": autores_str or "Autor não informado",
            "Autores_Completos": ", ".join(autores_todos),
            "Instituições": " | ".join(inst_todos[:4]),
            "Ano": int(ano_pub) if str(ano_pub).isdigit() else 0,
            "Periódico": revista_list[0],
            "Citações": int(item.get("is-referenced-by-count") or 0),
            "DOI": f"https://doi.org/{doi_raw}" if doi_raw else "",
            "Acesso Aberto": "Não",
            "Link PDF": "",
            "Abstract": abstract_limpo if abstract_limpo else "Resumo não disponível na base.",
            "Fonte": "Crossref",
        })
    return pd.DataFrame(lista_papers)


@st.cache_data(ttl=3600, show_spinner="Consultando bases bibliográficas...")
def buscar_papers(query, year, sort_by, oa_only, limit, issns_tuple, fonte_preferida):
    query_limpa = query.replace('"', "").strip()
    erros = []

    ordem_tentativas = (
        ["OpenAlex", "Crossref"]
        if fonte_preferida == "Automática (OpenAlex -> Crossref)"
        else [fonte_preferida]
    )

    for base in ordem_tentativas:
        try:
            if base == "OpenAlex":
                df = _consultar_openalex(query_limpa, year, sort_by, oa_only, limit, issns_tuple)
            else:
                df = _consultar_crossref(query_limpa, year, sort_by, limit, issns_tuple)

            if not df.empty:
                return df, base, erros
        except Exception as e:
            erros.append(f"{base}: {type(e).__name__}")

    return pd.DataFrame(), "Nenhuma", erros


def filtrar_relevancia_tematica(df, filtrar_foco=True, excluir_ruido_tecnico=True):
    if df.empty:
        return df

    texto_base = (df["Título"].fillna("") + " " + df["Abstract"].fillna("")).str.lower()
    mask = pd.Series(True, index=df.index)

    if filtrar_foco:
        padrao_foco = "|".join(TERMOS_POLARIZACAO)
        mask = mask & texto_base.str.contains(padrao_foco, regex=True, na=False)

    if excluir_ruido_tecnico:
        padrao_ruido = "|".join(TERMOS_RUIDO_TECNICO)
        mask = mask & (~texto_base.str.contains(padrao_ruido, regex=False, na=False))

    return df[mask].reset_index(drop=True)


def ordenar_ranking_papers(df, sort_by):
    if df.empty:
        return df.reset_index(drop=True)

    df_ord = df.copy()
    if sort_by == "cited_by_count:desc":
        df_ord = df_ord.sort_values(by=["Citações", "Ano"], ascending=[False, False], kind="mergesort")
    elif sort_by == "publication_date:desc":
        df_ord = df_ord.sort_values(by=["Ano", "Citações"], ascending=[False, False], kind="mergesort")
    return df_ord.reset_index(drop=True)


def filtrar_nos_resultados(
    df,
    filtro_palavras="",
    modo_palavras="Qualquer termo (OU)",
    filtro_autor="",
    filtro_instituicao="",
):
    if df.empty:
        return df

    mask = pd.Series(True, index=df.index)

    termos_titulo_resumo = _dividir_termos(filtro_palavras)
    if termos_titulo_resumo:
        col_texto = (
            df["Título"].fillna("") + " " + df["Abstract"].fillna("")
        ).apply(_normalizar)
        if modo_palavras == "Todos os termos (E)":
            for termo_item in termos_titulo_resumo:
                mask = mask & col_texto.str.contains(termo_item, regex=False, na=False)
        else:
            mask_ou = pd.Series(False, index=df.index)
            for termo_item in termos_titulo_resumo:
                mask_ou = mask_ou | col_texto.str.contains(termo_item, regex=False, na=False)
            mask = mask & mask_ou

    if filtro_autor.strip():
        alvo_autor = _normalizar(filtro_autor.strip())
        col_autor = (
            df["Autores_Completos"].fillna("") + " " + df["Autores"].fillna("")
        ).apply(_normalizar)
        mask = mask & col_autor.str.contains(alvo_autor, regex=False, na=False)

    if filtro_instituicao.strip():
        alvo_inst = _normalizar(filtro_instituicao.strip())
        col_inst = (
            df["Instituições"].fillna("") + " " + df["Abstract"].fillna("")
        ).apply(_normalizar)
        mask = mask & col_inst.str.contains(alvo_inst, regex=False, na=False)

    return df[mask].reset_index(drop=True)


# --- BARRA LATERAL ---
with st.sidebar:
    st.markdown("### 01 // CONSULTA E BASE")
    termo = st.text_input(
        "Palavras-chave (polarização / desinformação)",
        value='("political polarization" OR "political polarisation" OR "polarización política" OR "polarização política" OR disinformation)',
    )
    ano_inicio = st.slider("Publicados a partir de:", 2000, 2026, 2026)

    fonte_preferida = st.selectbox(
        "Base de dados:",
        options=[
            "Automática (OpenAlex -> Crossref)",
            "OpenAlex",
            "Crossref",
        ],
    )

    ordenacao = st.selectbox(
        "Ordenação / Ranking dos artigos:",
        options=["relevance_score:desc", "cited_by_count:desc", "publication_date:desc"],
        format_func=lambda x: {
            "relevance_score:desc": "Relevância do Termo",
            "cited_by_count:desc": "Mais Citados (Impacto)",
            "publication_date:desc": "Mais Recentes (Lançamentos)",
        }[x],
    )

    limite = st.number_input("Quantidade de papers:", min_value=10, max_value=200, value=50, step=10)

    st.markdown("---")
    st.markdown("### 02 // PERIÓDICOS")
    escopo_revistas = st.radio(
        "Bloco editorial:",
        options=[
            "Base geral (todos os periódicos)",
            "Comunicação Política & Plataformas",
            "Ciência Política & Comparada",
            "América Latina (Brasil & Argentina)",
            "Seleção personalizada",
        ],
    )

    top_n_bloco = st.select_slider(
        "Ranking de impacto no bloco:",
        options=[5, 10, 15, 25, 100],
        value=10,
        format_func=lambda x: "Todos os 100 do bloco" if x == 100 else f"Top {x}",
    )

    issns_ativos = []
    nomes_ativos = []
    if escopo_revistas == "Comunicação Política & Plataformas":
        recorte = BLOCO_COM_PLATAFORMAS[:top_n_bloco]
        nomes_ativos = [n for n, _ in recorte]
        issns_ativos = [i for _, i in recorte]
    elif escopo_revistas == "Ciência Política & Comparada":
        recorte = BLOCO_CIENCIA_POLITICA_INT[:top_n_bloco]
        nomes_ativos = [n for n, _ in recorte]
        issns_ativos = [i for _, i in recorte]
    elif escopo_revistas == "América Latina (Brasil & Argentina)":
        recorte = BLOCO_AMERICA_LATINA[:top_n_bloco]
        nomes_ativos = [n for n, _ in recorte]
        issns_ativos = [i for _, i in recorte]
    elif escopo_revistas == "Seleção personalizada":
        revistas_escolhidas = st.multiselect(
            "Escolha entre os 300 periódicos:",
            options=list(TODOS_PERIODICOS.keys()),
            default=[
                "Political Communication",
                "New Media & Society",
                "Bulletin of Latin American Research",
                "Revista SAAP",
                "Opinião Pública",
            ],
        )
        nomes_ativos = revistas_escolhidas
        issns_ativos = [TODOS_PERIODICOS[r] for r in revistas_escolhidas]

    st.markdown("---")
    st.markdown("### 03 // FILTROS TEMÁTICOS")
    exigir_foco_polarizacao = st.checkbox("Exigir foco em polarização / desinformação (z/s)", value=True)
    bloquear_ruido_tecnico = st.checkbox("Excluir ruído de física/engenharia", value=True)
    apenas_oa = st.checkbox("Apenas Acesso Aberto (PDF)", value=False)

df_bruto, base_usada, erros_ocorridos = buscar_papers(
    termo,
    ano_inicio,
    ordenacao,
    apenas_oa,
    limite,
    tuple(issns_ativos),
    fonte_preferida,
)

df_tematico = filtrar_relevancia_tematica(
    df_bruto,
    filtrar_foco=exigir_foco_polarizacao,
    excluir_ruido_tecnico=bloquear_ruido_tecnico,
)

df_rankeado = ordenar_ranking_papers(df_tematico, ordenacao)

# --- PAINEL PRINCIPAL ---
if not df_rankeado.empty:
    with st.expander("REFINAR RESULTADOS (TÍTULO / RESUMO, AUTOR OU INSTITUIÇÃO)", expanded=True):
        p_col1, p_col2 = st.columns([3, 1])
        with p_col1:
            filtro_palavras_pos = st.text_input(
                "Palavras-chave no título e no resumo (separe por vírgula):",
                placeholder="Ex.: affective polarization, whatsapp, youtube, fact-checking...",
                key="filtro_palavras_pos",
            )
        with p_col2:
            modo_palavras_pos = st.selectbox(
                "Critério entre palavras:",
                options=["Qualquer termo (OU)", "Todos os termos (E)"],
                key="modo_palavras_pos",
            )

        f_col1, f_col2 = st.columns(2)
        with f_col1:
            filtro_autor_pos = st.text_input(
                "Filtrar por autor ou sobrenome:",
                placeholder="Ex.: Waisbord, Bennett, Iyengar...",
                key="filtro_autor_pos",
            )
        with f_col2:
            filtro_inst_pos = st.text_input(
                "Filtrar por universidade / instituição:",
                placeholder="Ex.: Universidad de Buenos Aires, UNSAM, Columbia...",
                key="filtro_inst_pos",
            )

    palavras_ativas = st.session_state.get("filtro_palavras_pos", "").strip()
    modo_ativo = st.session_state.get("modo_palavras_pos", "Qualquer termo (OU)")
    autor_ativo = st.session_state.get("filtro_autor_pos", "").strip()
    inst_ativa = st.session_state.get("filtro_inst_pos", "").strip()

    df = filtrar_nos_resultados(
        df_rankeado,
        filtro_palavras=palavras_ativas,
        modo_palavras=modo_ativo,
        filtro_autor=autor_ativo,
        filtro_instituicao=inst_ativa,
    )

    termos_destaque = _dividir_termos(palavras_ativas)

    escopo_txt = f"{len(nomes_ativos)} periódicos" if nomes_ativos else "Base aberta"
    ordem_txt = {
        "relevance_score:desc": "Relevância",
        "cited_by_count:desc": "Mais citados",
        "publication_date:desc": "Mais recentes",
    }[ordenacao]

    refino_partes = []
    if palavras_ativas:
        refino_partes.append(f"Título/Resumo: {palavras_ativas}")
    if autor_ativo:
        refino_partes.append(f"Autor: {autor_ativo}")
    if inst_ativa:
        refino_partes.append(f"Instituição: {inst_ativa}")
    refino_str = (" | " + " | ".join(refino_partes)) if refino_partes else ""

    st.markdown(
        f'<div class="bh-status-strip">FONTE: <strong>{base_usada.upper()}</strong> &nbsp;|&nbsp; '
        f'ORDEM: <strong>{ordem_txt.upper()}</strong> &nbsp;|&nbsp; '
        f'ESCOPO: <strong>{escopo_txt.upper()}</strong>{refino_str.upper()} &nbsp;|&nbsp; '
        f'EXIBIDOS: <strong>{len(df)} DE {len(df_bruto)}</strong></div>',
        unsafe_allow_html=True,
    )

    col1, col2, col3 = st.columns(3)
    col1.metric("Artigos Exibidos", len(df))
    col2.metric("Média de Citações", round(df["Citações"].mean(), 1) if not df.empty else 0.0)
    col3.metric("Com PDF Aberto", len(df[df["Acesso Aberto"] == "Sim"]) if not df.empty else 0)

    st.markdown("<br>", unsafe_allow_html=True)

    if not df.empty:
        for rank_idx, row in df.iterrows():
            posicao = rank_idx + 1
            titulo_destacado = destacar_termos_html(row["Título"], termos_destaque)
            resumo_destacado = destacar_termos_html(row["Abstract"], termos_destaque)

            with st.expander(
                f"#{posicao}  [{row['Ano']}] {row['Título']}  —  {row['Citações']} citações",
                expanded=bool(termos_destaque),
            ):
                oa_badge = (
                    '<span class="bh-tag-oa">PDF ABERTO</span>'
                    if row["Acesso Aberto"] == "Sim"
                    else '<span class="bh-tag">ACESSO RESTRITO</span>'
                )
                st.markdown(
                    f"""
                    <div class="bh-meta-bar">
                        <span class="bh-tag">RANKING: #{posicao}</span>
                        <span class="bh-tag">ANO: {row['Ano']}</span>
                        <span class="bh-tag">CITAÇÕES: {row['Citações']}</span>
                        <span class="bh-tag">{html.escape(str(row['Periódico']))}</span>
                        {oa_badge}
                    </div>
                    <div class="bh-card-title">{titulo_destacado}</div>
                    """,
                    unsafe_allow_html=True,
                )
                st.markdown(f"**Autores:** {row.get('Autores_Completos') or row['Autores']}")
                if row.get("Instituições"):
                    st.markdown(f"**Instituições:** {row['Instituições']}")
                if row["DOI"]:
                    st.markdown(f"**DOI:** [{row['DOI']}]({row['DOI']})")
                if row["Link PDF"]:
                    st.markdown(f"**Texto Completo:** [Abrir PDF]({row['Link PDF']})")

                st.markdown(
                    f'<div class="bh-abstract-box"><strong>Resumo:</strong> {resumo_destacado}</div>',
                    unsafe_allow_html=True,
                )

                if row["DOI"]:
                    c1, c2 = st.columns(2)
                    with c1:
                        if st.button("Gerar APA 7", key=f"apa_{rank_idx}"):
                            st.code(obter_citacao(row["DOI"], "apa"), language="text")
                    with c2:
                        if st.button("Gerar BibTeX", key=f"bib_{rank_idx}"):
                            st.code(obter_citacao(row["DOI"], "bibtex"), language="bibtex")

        st.markdown("---")
        st.markdown("### EXPORTAÇÃO EM LOTE")

        col_exp1, col_exp2 = st.columns(2)
        with col_exp1:
            colunas_export = [c for c in df.columns if c != "Autores_Completos"]
            csv = df[colunas_export].to_csv(index=False).encode("utf-8")
            st.download_button(
                label="Baixar Tabela (CSV)",
                data=csv,
                file_name="monitor_polarizacao_desinformacao.csv",
                mime="text/csv",
            )
        with col_exp2:
            if st.button("Compilar .bib (Top 10 com DOI)"):
                dois_validos = [d for d in df["DOI"].tolist() if d][:10]
                bib_completo = "\n\n".join(obter_citacao(d, "bibtex") for d in dois_validos)
                st.download_button(
                    label="Confirmar Download (.bib)",
                    data=bib_completo.encode("utf-8"),
                    file_name="referencias_polarizacao_desinformacao.bib",
                    mime="text/plain",
                )
    else:
        st.info(
            "Nenhum artigo da busca atual corresponde aos filtros aplicados. "
            "Limpe algum campo ou aumente a quantidade de papers na barra lateral."
        )
else:
    if erros_ocorridos:
        st.warning(
            f"Falha de conexão nas bases tentadas ({', '.join(erros_ocorridos)}). "
            "Tente trocar a base na barra lateral ou ajustar os filtros de periódicos."
        )
    else:
        st.warning("Nenhum artigo encontrado com esses critérios.")

st.markdown("---")
st.markdown(
    """
    <div style="background:#FFFFFF; border:2px solid #121212; padding:1rem 1.25rem; margin-top:1rem; box-shadow:3px 3px 0px #121212;">
        <div style="font-family:'IBM Plex Mono', monospace; font-size:0.75rem; font-weight:600; letter-spacing:0.08em; text-transform:uppercase; color:#1D4E89; margin-bottom:0.4rem;">
            NOTA METODOLÓGICA
        </div>
        <p style="font-size:0.9rem; line-height:1.5; margin:0 0 0.85rem 0; color:#121212;">
            O <strong>Monitor Bibliográfico sobre Polarização e Desinformação</strong> consulta as bases abertas
            <strong>OpenAlex</strong> e <strong>Crossref</strong> a partir de termos definidos na busca, com opção de recorte em um
            catálogo curado de <strong>300 periódicos</strong> organizados em três blocos: Comunicação Política &amp; Plataformas,
            Ciência Política &amp; Comparada e América Latina (Brasil &amp; Argentina). Quando ativados, os filtros temáticos exigem
            radicais relacionados à polarização política/afetiva ou desinformação no título ou resumo e bloqueiam ruído técnico de
            física, óptica e engenharia. Os indicadores exibidos dependem da cobertura de metadados, resumos e citações indexados em
            cada base no momento da consulta.
        </p>
        <div style="font-family:'IBM Plex Mono', monospace; font-size:0.75rem; font-weight:600; letter-spacing:0.08em; text-transform:uppercase; color:#D9381E; margin-bottom:0.35rem;">
            COMO CITAR ESTA FERRAMENTA (APA 7)
        </div>
        <div style="font-family:'IBM Plex Mono', monospace; font-size:0.82rem; background:#F4F1EA; border:1.5px solid #121212; padding:0.55rem 0.75rem; color:#121212; overflow-wrap:break-word;">
            Missau, L. R. D. (2026). <em>Monitor Bibliográfico sobre Polarização e Desinformação</em> [Aplicação web]. https://polarizaapp-4vouzahotgbjikaxzkm5wx.streamlit.app
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)
