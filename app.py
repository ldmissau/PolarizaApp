import streamlit as st
import pandas as pd
import requests

from periodicos_catalogo import (
    BLOCO_COM_PLATAFORMAS,
    BLOCO_CIENCIA_POLITICA_INT,
    BLOCO_AMERICA_LATINA,
)

HEADERS_API = {
    "User-Agent": "MonitorPolarizacaoDesinformacao/2.1 (mailto:lucas.missau@ufsm.br)"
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
    }
    .bh-red { background: var(--bauhaus-red); border-right: 2px solid var(--ink); }
    .bh-blue { background: var(--bauhaus-blue); border-right: 2px solid var(--ink); }
    .bh-yellow { background: var(--bauhaus-yellow); border-right: 3px solid var(--ink); }
    .bh-title-box {
        padding: 1.25rem 1.5rem;
    }
    .bh-kicker {
        font-family: 'IBM Plex Mono', monospace;
        font-size: 0.75rem;
        letter-spacing: 0.14em;
        text-transform: uppercase;
        color: var(--muted);
        margin-bottom: 0.25rem;
    }
    .bh-title {
        font-size: 1.95rem;
        font-weight: 700;
        line-height: 1.08;
        letter-spacing: -0.02em;
        text-transform: uppercase;
        margin: 0;
        color: var(--ink);
    }
    .bh-sub {
        font-size: 0.92rem;
        color: var(--muted);
        margin-top: 0.45rem;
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
            <div class="bh-sub">Consulta multi-base (OpenAlex, Semantic Scholar, Crossref), recorte de 300 periódicos, busca por autor e universidade, e exportação APA 7 / BibTeX.</div>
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
]

if "sobrenomes_conhecidos" not in st.session_state:
    st.session_state.sobrenomes_conhecidos = set()


def _extrair_sobrenomes(nomes_lista):
    sobrenomes = set()
    particulas = {"da", "de", "do", "das", "dos", "del", "la", "las", "los", "van", "von", "y", "e"}
    for nome_completo in nomes_lista:
        for parte in str(nome_completo).split(","):
            tokens = [t.strip(".,()[]\"'") for t in parte.strip().split() if t.strip()]
            if not tokens:
                continue
            ultimo = tokens[-1]
            if len(ultimo) > 2 and ultimo.lower() not in particulas:
                sobrenomes.add(ultimo)
            # Se houver hífen ou sobrenome composto no final
            if len(tokens) >= 2 and tokens[-2].lower() not in particulas and len(tokens[-2]) > 2:
                sobrenomes.add(f"{tokens[-2]} {ultimo}")
    return sobrenomes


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


def _consultar_openalex(query, year, sort_by, oa_only, limit, issns_tuple, autor_filtro, universidade_filtro):
    campo, direcao = sort_by.split(":")
    filtros = [f"publication_year:>{year - 1}"]
    if oa_only:
        filtros.append("is_oa:true")
    if issns_tuple:
        issns_recorte = list(issns_tuple)[:50]
        filtros.append("primary_location.source.issn:" + "|".join(issns_recorte))
    if autor_filtro.strip():
        filtros.append(f"authorships.author.display_name.search:{autor_filtro.strip()}")
    if universidade_filtro.strip():
        filtros.append(f"authorships.institutions.display_name.search:{universidade_filtro.strip()}")

    params = {
        "per-page": min(int(limit), 100),
        "mailto": "lucas.missau@ufsm.br",
    }
    if query.strip():
        params["search"] = query.strip()
    if filtros:
        params["filter"] = ",".join(filtros)
    if OPENALEX_API_KEY:
        params["api_key"] = OPENALEX_API_KEY
    if campo != "relevance_score":
        params["sort"] = f"{campo}:{direcao}"

    resp = requests.get("https://api.openalex.org/works", params=params, headers=HEADERS_API, timeout=12)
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
        instituicoes_str = " | ".join(instituicoes_todos[:4])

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
            "Instituições": instituicoes_str,
            "Ano": w.get("publication_year"),
            "Periódico": nome_revista,
            "Citações": w.get("cited_by_count", 0),
            "DOI": w.get("doi", ""),
            "Acesso Aberto": "Sim" if w.get("open_access", {}).get("is_oa") else "Não",
            "Link PDF": w.get("open_access", {}).get("oa_url", ""),
            "Abstract": abstract if abstract else "Resumo não disponível na base.",
            "Fonte": "OpenAlex",
        })
    return pd.DataFrame(lista_papers)


def _consultar_semantic_scholar(query, year, sort_by, oa_only, limit, nomes_revistas):
    url = "https://api.semanticscholar.org/graph/v1/paper/search"
    query_ss = query.strip() if query.strip() else "political polarization"
    params = {
        "query": query_ss,
        "year": f"{year}-2026",
        "limit": min(int(limit), 100),
        "fields": "title,authors,year,venue,citationCount,externalIds,isOpenAccess,openAccessPdf,abstract",
    }
    if oa_only:
        params["openAccessPdf"] = ""
    if nomes_revistas:
        params["venue"] = ",".join(list(nomes_revistas)[:25])

    resp = requests.get(url, params=params, headers=HEADERS_API, timeout=15)
    resp.raise_for_status()
    dados = resp.json().get("data", [])

    lista_papers = []
    for p in dados:
        autores_raw = p.get("authors") or []
        autores_todos = [a.get("name", "") for a in autores_raw if a.get("name")]
        autores_str = ", ".join(autores_todos[:4]) + (" et al." if len(autores_todos) > 4 else "")

        doi_raw = (p.get("externalIds") or {}).get("DOI", "")
        doi_url = f"https://doi.org/{doi_raw}" if doi_raw else ""
        pdf_info = p.get("openAccessPdf") or {}

        lista_papers.append({
            "Título": p.get("title") or "Sem título",
            "Autores": autores_str or "Autor não informado",
            "Autores_Completos": ", ".join(autores_todos),
            "Instituições": "",
            "Ano": p.get("year") or year,
            "Periódico": p.get("venue") or "Periódico / Repositório",
            "Citações": p.get("citationCount") or 0,
            "DOI": doi_url,
            "Acesso Aberto": "Sim" if p.get("isOpenAccess") else "Não",
            "Link PDF": pdf_info.get("url", ""),
            "Abstract": p.get("abstract") or "Resumo não disponível na base.",
            "Fonte": "Semantic Scholar",
        })

    df = pd.DataFrame(lista_papers)
    if not df.empty:
        if sort_by == "cited_by_count:desc":
            df = df.sort_values(by="Citações", ascending=False)
        elif sort_by == "publication_date:desc":
            df = df.sort_values(by=["Ano", "Citações"], ascending=[False, False])
    return df


def _consultar_crossref(query, year, sort_by, limit, issns_tuple, autor_filtro, universidade_filtro):
    url = "https://api.crossref.org/works"
    filtros = [f"from-pub-date:{year}-01-01", "type:journal-article"]
    for issn in list(issns_tuple)[:30]:
        filtros.append(f"issn:{issn}")

    sort_map = {
        "cited_by_count:desc": "is-referenced-by-count",
        "publication_date:desc": "published",
        "relevance_score:desc": "relevance",
    }
    partes_query = [p for p in [query.strip(), autor_filtro.strip(), universidade_filtro.strip()] if p]
    params = {
        "query": " ".join(partes_query) if partes_query else "political polarization",
        "filter": ",".join(filtros),
        "rows": min(int(limit), 100),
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
            "Ano": ano_pub,
            "Periódico": revista_list[0],
            "Citações": item.get("is-referenced-by-count", 0),
            "DOI": f"https://doi.org/{doi_raw}" if doi_raw else "",
            "Acesso Aberto": "Não",
            "Link PDF": "",
            "Abstract": abstract_limpo if abstract_limpo else "Resumo não disponível na base.",
            "Fonte": "Crossref",
        })
    return pd.DataFrame(lista_papers)


@st.cache_data(ttl=3600, show_spinner="Consultando bases bibliográficas...")
def buscar_papers(
    query,
    year,
    sort_by,
    oa_only,
    limit,
    issns_tuple,
    nomes_revistas_tuple,
    fonte_preferida,
    autor_filtro,
    universidade_filtro,
):
    query_limpa = query.replace('"', "").strip()
    erros = []

    ordem_tentativas = (
        ["OpenAlex", "Semantic Scholar", "Crossref"]
        if fonte_preferida == "Automática (OpenAlex -> Semantic Scholar -> Crossref)"
        else [fonte_preferida]
    )

    for base in ordem_tentativas:
        try:
            if base == "OpenAlex":
                df = _consultar_openalex(
                    query_limpa, year, sort_by, oa_only, limit, issns_tuple, autor_filtro, universidade_filtro
                )
            elif base == "Semantic Scholar":
                df = _consultar_semantic_scholar(
                    query_limpa, year, sort_by, oa_only, limit, nomes_revistas_tuple
                )
            else:
                df = _consultar_crossref(
                    query_limpa, year, sort_by, limit, issns_tuple, autor_filtro, universidade_filtro
                )

            if not df.empty:
                return df, base, erros
        except Exception as e:
            erros.append(f"{base}: {type(e).__name__}")

    return pd.DataFrame(), "Nenhuma", erros


def aplicar_filtros_locais(
    df,
    filtrar_foco=True,
    excluir_ruido_tecnico=True,
    autor_filtro="",
    universidade_filtro="",
):
    if df.empty:
        return df

    mask = pd.Series(True, index=df.index)

    if autor_filtro.strip():
        termo_autor = autor_filtro.strip().lower()
        campo_autor = (
            df["Autores_Completos"].fillna("") + " " + df["Autores"].fillna("")
        ).str.lower()
        mask = mask & campo_autor.str.contains(termo_autor, regex=False, na=False)

    if universidade_filtro.strip():
        termo_inst = universidade_filtro.strip().lower()
        campo_inst = (
            df["Instituições"].fillna("") + " " + df["Abstract"].fillna("") + " " + df["Título"].fillna("")
        ).str.lower()
        mask = mask & campo_inst.str.contains(termo_inst, regex=False, na=False)

    texto_base = (df["Título"].fillna("") + " " + df["Abstract"].fillna("")).str.lower()

    if filtrar_foco and not autor_filtro.strip():
        padrao_foco = "|".join(TERMOS_POLARIZACAO)
        mask = mask & texto_base.str.contains(padrao_foco, regex=True, na=False)

    if excluir_ruido_tecnico:
        padrao_ruido = "|".join(TERMOS_RUIDO_TECNICO)
        mask = mask & (~texto_base.str.contains(padrao_ruido, regex=False, na=False))

    return df[mask].reset_index(drop=True)


# --- BARRA LATERAL ---
with st.sidebar:
    st.markdown("### 01 // CONSULTA E AUTORIA")
    termo = st.text_input(
        "Palavras-chave (polarização / desinformação)",
        value='("political polarization" OR "political polarisation" OR "polarización política" OR "polarização política" OR disinformation)',
    )

    autor_digitado = st.text_input(
        "Autor ou sobrenome",
        placeholder="Ex.: Schuliaquer, Bennett, Iyengar...",
    )

    sugestoes_ordenadas = sorted(st.session_state.sobrenomes_conhecidos)
    if autor_digitado.strip():
        prefixo = autor_digitado.strip().lower()
        sugestoes_filtradas = [s for s in sugestoes_ordenadas if s.lower().startswith(prefixo) or prefixo in s.lower()]
    else:
        sugestoes_filtradas = sugestoes_ordenadas[:40]

    sobrenome_sugerido = st.selectbox(
        "Autocompletar sobrenome (dos resultados carregados)",
        options=[""] + sugestoes_filtradas,
        index=0,
        help="Selecione um sobrenome sugerido para preencher o filtro de autor.",
    )
    autor_ativo = sobrenome_sugerido if sobrenome_sugerido else autor_digitado

    universidade_filtro = st.text_input(
        "Universidade / Instituição",
        placeholder="Ex.: University of Buenos Aires, UNSAM, UFSM...",
    )

    ano_inicio = st.slider("Publicados a partir de:", 2015, 2026, 2023)

    fonte_preferida = st.selectbox(
        "Base de dados:",
        options=[
            "Automática (OpenAlex -> Semantic Scholar -> Crossref)",
            "OpenAlex",
            "Semantic Scholar",
            "Crossref",
        ],
    )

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
    st.markdown("### 03 // CONTROLE")
    ordenacao = st.selectbox(
        "Ordenar por:",
        options=["cited_by_count:desc", "publication_date:desc", "relevance_score:desc"],
        format_func=lambda x: {
            "cited_by_count:desc": "Mais Citados (Impacto)",
            "publication_date:desc": "Mais Recentes (Lançamentos)",
            "relevance_score:desc": "Relevância do Termo",
        }[x],
    )

    exigir_foco_polarizacao = st.checkbox("Exigir foco em polarização / desinformação (z/s)", value=True)
    bloquear_ruido_tecnico = st.checkbox("Excluir ruído de física/engenharia", value=True)
    apenas_oa = st.checkbox("Apenas Acesso Aberto (PDF)", value=False)
    limite = st.number_input("Limite de artigos", min_value=10, max_value=100, value=25)

df_bruto, base_usada, erros_ocorridos = buscar_papers(
    termo,
    ano_inicio,
    ordenacao,
    apenas_oa,
    limite,
    tuple(issns_ativos),
    tuple(nomes_ativos),
    fonte_preferida,
    autor_ativo,
    universidade_filtro,
)

if not df_bruto.empty and "Autores_Completos" in df_bruto.columns:
    novos_sobrenomes = _extrair_sobrenomes(df_bruto["Autores_Completos"].tolist())
    st.session_state.sobrenomes_conhecidos.update(novos_sobrenomes)

df = aplicar_filtros_locais(
    df_bruto,
    filtrar_foco=exigir_foco_polarizacao,
    excluir_ruido_tecnico=bloquear_ruido_tecnico,
    autor_filtro=autor_ativo,
    universidade_filtro=universidade_filtro,
)

# --- PAINEL PRINCIPAL ---
if not df.empty:
    escopo_txt = f"{len(nomes_ativos)} periódicos" if nomes_ativos else "Base aberta"
    extra_txt = []
    if autor_ativo.strip():
        extra_txt.append(f"Autor: {autor_ativo.strip()}")
    if universidade_filtro.strip():
        extra_txt.append(f"Instituição: {universidade_filtro.strip()}")
    extra_str = (" | " + " | ".join(extra_txt)) if extra_txt else ""

    st.markdown(
        f'<div class="bh-status-strip">FONTE: <strong>{base_usada.upper()}</strong> &nbsp;|&nbsp; '
        f'ESCOPO: <strong>{escopo_txt.upper()}</strong>{extra_str.upper()} &nbsp;|&nbsp; '
        f'EXIBIDOS: <strong>{len(df)} DE {len(df_bruto)}</strong></div>',
        unsafe_allow_html=True,
    )

    col1, col2, col3 = st.columns(3)
    col1.metric("Artigos Selecionados", len(df))
    col2.metric("Média de Citações", round(df["Citações"].mean(), 1))
    col3.metric("Com PDF Aberto", len(df[df["Acesso Aberto"] == "Sim"]))

    st.markdown("<br>", unsafe_allow_html=True)

    for idx, row in df.iterrows():
        with st.expander(f"[{row['Ano']}] {row['Título']}  —  {row['Citações']} citações"):
            oa_badge = (
                '<span class="bh-tag-oa">PDF ABERTO</span>'
                if row["Acesso Aberto"] == "Sim"
                else '<span class="bh-tag">ACESSO RESTRITO</span>'
            )
            st.markdown(
                f"""
                <div class="bh-meta-bar">
                    <span class="bh-tag">ANO: {row['Ano']}</span>
                    <span class="bh-tag">CITAÇÕES: {row['Citações']}</span>
                    <span class="bh-tag">{row['Periódico']}</span>
                    {oa_badge}
                </div>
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
            st.write("**Resumo:**", row["Abstract"])

            if row["DOI"]:
                c1, c2 = st.columns(2)
                with c1:
                    if st.button("Gerar APA 7", key=f"apa_{idx}"):
                        st.code(obter_citacao(row["DOI"], "apa"), language="text")
                with c2:
                    if st.button("Gerar BibTeX", key=f"bib_{idx}"):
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
    if erros_ocorridos:
        st.warning(
            f"Falha de conexão nas bases tentadas ({', '.join(erros_ocorridos)}). "
            "Tente trocar a base na barra lateral ou ajustar os filtros de autor/instituição."
        )
    else:
        st.warning("Nenhum artigo encontrado com esses critérios.")