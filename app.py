import streamlit as st
import pandas as pd
import requests

from periodicos_catalogo import (
    BLOCO_COM_PLATAFORMAS,
    BLOCO_CIENCIA_POLITICA_INT,
    BLOCO_AMERICA_LATINA,
)

HEADERS_API = {
    "User-Agent": "RadarPolarizacao/1.3 (mailto:lucas.missau@ufsm.br)"
}

OPENALEX_API_KEY = st.secrets.get("OPENALEX_API_KEY", "") if hasattr(st, "secrets") else ""

st.set_page_config(page_title="Radar Bibliográfico: Polarização Política", layout="wide")
st.title("Radar Bibliográfico: Polarização Política")
st.markdown(
    "Catálogo curado de **300 periódicos** (100 por bloco, ordenados por impacto) com busca multi-base e exportação de referências."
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
        # Limita a 50 ISSNs por chamada na URL para evitar erro de comprimento de query
        issns_recorte = list(issns_tuple)[:50]
        filtros.append("primary_location.source.issn:" + "|".join(issns_recorte))

    params = {
        "search": query,
        "filter": ",".join(filtros),
        "per-page": min(int(limit), 100),
        "mailto": "lucas.missau@ufsm.br",
    }
    if OPENALEX_API_KEY:
        params["api_key"] = OPENALEX_API_KEY
    if campo != "relevance_score":
        params["sort"] = f"{campo}:{direcao}"

    resp = requests.get("https://api.openalex.org/works", params=params, headers=HEADERS_API, timeout=12)
    resp.raise_for_status()
    resultados = resp.json().get("results", [])

    lista_papers = []
    for w in resultados:
        autores = [a["author"]["display_name"] for a in w.get("authorships", [])[:4]]
        autores_str = ", ".join(autores) + (" et al." if len(w.get("authorships", [])) > 4 else "")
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
    params = {
        "query": query,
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
        autores = [a.get("name", "") for a in autores_raw[:4]]
        autores_str = ", ".join(autores) + (" et al." if len(autores_raw) > 4 else "")
        doi_raw = (p.get("externalIds") or {}).get("DOI", "")
        doi_url = f"https://doi.org/{doi_raw}" if doi_raw else ""
        pdf_info = p.get("openAccessPdf") or {}

        lista_papers.append({
            "Título": p.get("title") or "Sem título",
            "Autores": autores_str or "Autor não informado",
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
        autores = [f"{a.get('given', '')} {a.get('family', '')}".strip() for a in autores_raw[:4]]
        autores_str = ", ".join(autores) + (" et al." if len(autores_raw) > 4 else "")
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


@st.cache_data(ttl=3600, show_spinner="Buscando artigos nas bases acadêmicas...")
def buscar_papers(query, year, sort_by, oa_only, limit, issns_tuple, nomes_revistas_tuple, fonte_preferida):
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
                df = _consultar_openalex(query_limpa, year, sort_by, oa_only, limit, issns_tuple)
            elif base == "Semantic Scholar":
                df = _consultar_semantic_scholar(query_limpa, year, sort_by, oa_only, limit, nomes_revistas_tuple)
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


with st.sidebar:
    st.header("Parâmetros de Busca")
    termo = st.text_input(
        "Termos de busca",
        value='("political polarization" OR "political polarisation" OR "polarización política" OR "polarização política")',
    )
    ano_inicio = st.slider("Publicados a partir de:", 2015, 2026, 2023)

    fonte_preferida = st.selectbox(
        "Base de dados:",
        options=[
            "Automática (OpenAlex -> Semantic Scholar -> Crossref)",
            "Semantic Scholar",
            "Crossref",
            "OpenAlex",
        ],
    )

    st.subheader("Filtro de Periódicos (100 por bloco)")
    escopo_revistas = st.radio(
        "Selecione o recorte:",
        options=[
            "Base geral (todos os periódicos)",
            "Comunicação Política & Plataformas (100)",
            "Ciência Política & Comparada (100)",
            "América Latina — Brasil & Argentina (100)",
            "Seleção personalizada",
        ],
    )

    top_n_bloco = st.select_slider(
        "Faixa de impacto no bloco escolhido:",
        options=[15, 30, 50, 100],
        value=50,
    )

    issns_ativos = []
    nomes_ativos = []
    if escopo_revistas == "Comunicação Política & Plataformas (100)":
        recorte = BLOCO_COM_PLATAFORMAS[:top_n_bloco]
        nomes_ativos = [n for n, _ in recorte]
        issns_ativos = [i for _, i in recorte]
    elif escopo_revistas == "Ciência Política & Comparada (100)":
        recorte = BLOCO_CIENCIA_POLITICA_INT[:top_n_bloco]
        nomes_ativos = [n for n, _ in recorte]
        issns_ativos = [i for _, i in recorte]
    elif escopo_revistas == "América Latina — Brasil & Argentina (100)":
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

    ordenacao = st.selectbox(
        "Ordenar por:",
        options=["cited_by_count:desc", "publication_date:desc", "relevance_score:desc"],
        format_func=lambda x: {
            "cited_by_count:desc": "Mais Citados (Impacto)",
            "publication_date:desc": "Mais Recentes (Lançamentos)",
            "relevance_score:desc": "Relevância do Termo",
        }[x],
    )

    st.subheader("Refinamento Temático")
    exigir_foco_polarizacao = st.checkbox("Exigir termo de polarização / política (z e s)", value=True)
    bloquear_ruido_tecnico = st.checkbox("Excluir termos de física / engenharia", value=True)
    apenas_oa = st.checkbox("Apenas Acesso Aberto (PDF)", value=False)
    limite = st.number_input("Quantidade de artigos", min_value=10, max_value=100, value=25)

df_bruto, base_usada, erros_ocorridos = buscar_papers(
    termo,
    ano_inicio,
    ordenacao,
    apenas_oa,
    limite,
    tuple(issns_ativos),
    tuple(nomes_ativos),
    fonte_preferida,
)

df = filtrar_relevancia_tematica(
    df_bruto,
    filtrar_foco=exigir_foco_polarizacao,
    excluir_ruido_tecnico=bloquear_ruido_tecnico,
)

if not df.empty:
    st.caption(
        f"Base: **{base_usada}** | Periódicos ativos no filtro: **{len(nomes_ativos) if nomes_ativos else 'Todos'}** | "
        f"Exibindo **{len(df)}** de **{len(df_bruto)}** artigos."
    )
    col1, col2, col3 = st.columns(3)
    col1.metric("Artigos Filtrados", len(df))
    col2.metric("Média de Citações", round(df["Citações"].mean(), 1))
    col3.metric("Com PDF Aberto", len(df[df["Acesso Aberto"] == "Sim"]))

    st.divider()

    for idx, row in df.iterrows():
        with st.expander(f"[{row['Ano']}] {row['Título']} — ({row['Citações']} citações)"):
            st.markdown(f"**Autores:** {row['Autores']}")
            st.markdown(f"**Periódico:** *{row['Periódico']}* | **DOI:** {row['DOI']}")
            if row["Link PDF"]:
                st.markdown(f"[Acessar PDF / Texto Completo]({row['Link PDF']})")
            st.write("**Resumo:**", row["Abstract"])

            if row["DOI"]:
                c1, c2 = st.columns(2)
                with c1:
                    if st.button("Gerar APA 7", key=f"apa_{idx}"):
                        st.code(obter_citacao(row["DOI"], "apa"), language="text")
                with c2:
                    if st.button("Gerar BibTeX", key=f"bib_{idx}"):
                        st.code(obter_citacao(row["DOI"], "bibtex"), language="bibtex")

    st.divider()
    st.subheader("Exportação em Lote")

    col_exp1, col_exp2 = st.columns(2)
    with col_exp1:
        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="Baixar Tabela Completa (CSV)",
            data=csv,
            file_name="radar_polarizacao.csv",
            mime="text/csv",
        )
    with col_exp2:
        if st.button("Compilar Arquivo .bib (Top 10 com DOI)"):
            dois_validos = [d for d in df["DOI"].tolist() if d][:10]
            bib_completo = "\n\n".join(obter_citacao(d, "bibtex") for d in dois_validos)
            st.download_button(
                label="Confirmar Download (.bib)",
                data=bib_completo.encode("utf-8"),
                file_name="referencias_polarizacao.bib",
                mime="text/plain",
            )
else:
    if erros_ocorridos:
        st.warning(
            f"Falha de conexão nas bases tentadas ({', '.join(erros_ocorridos)}). "
            "Tente trocar a base na barra lateral ou simplificar o termo de busca."
        )
    else:
        st.warning("Nenhum artigo encontrado com esses critérios.")
