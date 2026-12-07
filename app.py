import streamlit as st
import pandas as pd
import requests
import pyalex
from pyalex import Works

pyalex.config.email = "lucas.missau@ufsm.br"
pyalex.config.user_agent = "RadarPolarizacao/1.0 (mailto:lucas.missau@ufsm.br)"

HEADERS_API = {
    "User-Agent": "RadarPolarizacao/1.0 (mailto:lucas.missau@ufsm.br)"
}

st.set_page_config(page_title="Radar Bibliográfico: Polarização Política", layout="wide")
st.title("Radar Bibliográfico: Polarização Política")
st.markdown("Monitoramento via **OpenAlex** por blocos de periódicos e exportação via **Crossref**.")

# --- BLOCOS DE PERIÓDICOS (NOME -> ISSN) ---
BLOCO_COM_PLATAFORMAS = {
    "Political Communication": "1058-4609",
    "Journal of Communication": "0021-9916",
    "New Media & Society": "1461-4448",
    "Information, Communication & Society": "1369-118X",
    "The International Journal of Press/Politics": "1940-1612",
    "Digital Journalism": "2167-0811",
    "Journalism Practice": "1751-2786",
    "Social Media + Society": "2056-3051",
    "Media, Culture & Society": "0163-4437",
    "Journal of Information Technology & Politics": "1933-1681",
}

BLOCO_CIENCIA_POLITICA_INT = {
    "American Political Science Review": "0003-0554",
    "American Journal of Political Science": "0092-5853",
    "The Journal of Politics": "0022-3816",
    "Comparative Political Studies": "0010-4140",
    "Electoral Studies": "0261-3794",
    "Latin American Politics and Society": "1531-426X",
    "Journal of Latin American Studies": "0022-216X",
    "Bulletin of Latin American Research": "0261-3050",
}

BLOCO_AMERICA_LATINA = {
    "Opinião Pública": "1807-0191",
    "Revista Brasileira de Ciência Política": "0103-3352",
    "Dados": "0011-5258",
    "Revista SAAP": "1853-1970",
    "Postdata": "1515-209X",
    "Cuadernos.info": "0719-367X",
    "Inmediaciones de la Comunicación": "1688-8626",
    "Eptic": "1518-2487",
    "Comunicação & Sociedade": "2175-7755",
}

TODOS_PERIODICOS = {
    **BLOCO_COM_PLATAFORMAS,
    **BLOCO_CIENCIA_POLITICA_INT,
    **BLOCO_AMERICA_LATINA,
}


# --- FUNÇÃO DE EXPORTAÇÃO VIA CROSSREF ---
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
        r = requests.get(url, headers=headers, timeout=8)
        if r.status_code == 200:
            return r.text.strip()
        return "Formato não retornado pelo Crossref."
    except Exception:
        return "Erro de conexão com o Crossref."


def _montar_dataframe_openalex(resultados):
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
        })
    return pd.DataFrame(lista_papers)


@st.cache_data(ttl=3600, show_spinner="Consultando OpenAlex...")
def buscar_papers(query, year, sort_by, oa_only, limit, issns_tuple=()):
    campo, direcao = sort_by.split(":")
    query_limpa = query.replace('"', "").strip()

    # 1. Tentativa via pyalex
    try:
        filtro = Works().search(query_limpa).filter(publication_year=f">{year - 1}")
        if oa_only:
            filtro = filtro.filter(is_oa=True)
        if issns_tuple:
            filtro = filtro.filter(**{"primary_location.source.issn": "|".join(issns_tuple)})

        if campo == "relevance_score":
            resultados = filtro.get(per_page=limit)
        else:
            resultados = filtro.sort(**{campo: direcao}).get(per_page=limit)

        return _montar_dataframe_openalex(resultados)

    except Exception:
        pass

    # 2. Fallback direto via REST API do OpenAlex
    try:
        filtros = [f"publication_year:>{year - 1}"]
        if oa_only:
            filtros.append("is_oa:true")
        if issns_tuple:
            filtros.append("primary_location.source.issn:" + "|".join(issns_tuple))

        params = {
            "search": query_limpa,
            "filter": ",".join(filtros),
            "per-page": min(int(limit), 100),
            "mailto": "lucas.missau@ufsm.br",
        }
        if campo != "relevance_score":
            params["sort"] = f"{campo}:{direcao}"

        resp = requests.get(
            "https://api.openalex.org/works",
            params=params,
            headers=HEADERS_API,
            timeout=12,
        )
        resp.raise_for_status()
        dados = resp.json().get("results", [])
        return _montar_dataframe_openalex(dados)

    except Exception as e:
        st.error(
            "O OpenAlex bloqueou ou recusou temporariamente a conexão a partir do servidor do app "
            f"(detalhe: {type(e).__name__}). Tente novamente em alguns minutos ou reduza os filtros."
        )
        return pd.DataFrame()


# --- BARRA LATERAL (FILTROS) ---
with st.sidebar:
    st.header("Parâmetros de Busca")
    termo = st.text_input(
        "Termos de busca",
        value='"political polarization" OR "polarización política" OR "polarização política"',
    )
    ano_inicio = st.slider("Publicados a partir de:", 2015, 2026, 2023)

    st.subheader("Filtro de Periódicos")
    escopo_revistas = st.radio(
        "Selecione o recorte:",
        options=[
            "Base geral (todos os periódicos no OpenAlex)",
            "Comunicação Política & Plataformas (Int.)",
            "Ciência Política & Comparada (Int.)",
            "América Latina (Brasil & Argentina)",
            "Seleção personalizada",
        ],
    )

    issns_ativos = []
    if escopo_revistas == "Comunicação Política & Plataformas (Int.)":
        issns_ativos = list(BLOCO_COM_PLATAFORMAS.values())
    elif escopo_revistas == "Ciência Política & Comparada (Int.)":
        issns_ativos = list(BLOCO_CIENCIA_POLITICA_INT.values())
    elif escopo_revistas == "América Latina (Brasil & Argentina)":
        issns_ativos = list(BLOCO_AMERICA_LATINA.values())
    elif escopo_revistas == "Seleção personalizada":
        revistas_escolhidas = st.multiselect(
            "Escolha os periódicos:",
            options=list(TODOS_PERIODICOS.keys()),
            default=[
                "Political Communication",
                "New Media & Society",
                "Bulletin of Latin American Research",
                "Revista SAAP",
                "Opinião Pública",
            ],
        )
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

    apenas_oa = st.checkbox("Apenas Acesso Aberto (PDF)", value=False)
    limite = st.number_input("Quantidade de artigos", min_value=10, max_value=100, value=25)

df = buscar_papers(termo, ano_inicio, ordenacao, apenas_oa, limite, tuple(issns_ativos))

# --- EXIBIÇÃO E EXPORTAÇÃO ---
if not df.empty:
    col1, col2, col3 = st.columns(3)
    col1.metric("Artigos Recuperados", len(df))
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
    st.warning("Nenhum artigo encontrado com esses critérios.")
