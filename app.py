import streamlit as st
import pandas as pd
import requests
import pyalex
from pyalex import Works

pyalex.config.email = "lucas.missau@ufsm.br"

st.set_page_config(page_title="Radar Bibliográfico: Polarização Política", layout="wide")
st.title("Radar Bibliográfico: Polarização Política")
st.markdown("Monitoramento via **OpenAlex** com exportação de referências via **Crossref**.")

# --- FUNÇÃO DE EXPORTAÇÃO VIA CROSSREF ---
@st.cache_data(ttl=86400)
def obter_citacao(doi_url, estilo="bibtex"):
    if not doi_url:
        return "DOI indisponível."
    doi_limpo = doi_url.replace("https://doi.org/", "").strip()
    url = f"https://api.crossref.org/works/{doi_limpo}/transform"
    
    headers = {
        "Accept": "application/x-bibtex" if estilo == "bibtex" else "text/x-bibliography; style=apa"
    }
    try:
        r = requests.get(url, headers=headers, timeout=8)
        if r.status_code == 200:
            return r.text.strip()
        return "Formato não retornado pelo Crossref."
    except Exception:
        return "Erro de conexão com o Crossref."

# --- BARRA LATERAL (FILTROS) ---
with st.sidebar:
    st.header("Parâmetros de Busca")
    termo = st.text_input(
        "Termos de busca",
        value='"political polarization" OR "polarización política" OR "polarização política"'
    )
    ano_inicio = st.slider("Publicados a partir de:", 2015, 2026, 2023)
    
    ordenacao = st.selectbox(
        "Ordenar por:",
        options=["cited_by_count:desc", "publication_date:desc", "relevance_score:desc"],
        format_func=lambda x: {
            "cited_by_count:desc": "Mais Citados (Impacto)",
            "publication_date:desc": "Mais Recentes (Lançamentos)",
            "relevance_score:desc": "Relevância do Termo"
        }[x]
    )
    
    apenas_oa = st.checkbox("Apenas Acesso Aberto (PDF)", value=False)
    limite = st.number_input("Quantidade de artigos", min_value=10, max_value=100, value=25)

# --- BUSCA NO OPENALEX ---
@st.cache_data(ttl=3600)
def buscar_papers(query, year, sort_by, oa_only, limit):
    filtro = Works().search(query).filter(publication_year=f">{year-1}")
    if oa_only:
        filtro = filtro.filter(is_oa=True)
    
    campo, direcao = sort_by.split(":")
    resultados = filtro.sort(**{campo: direcao}).get(per_page=limit)
    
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
            "Abstract": abstract if abstract else "Resumo não disponível na base."
        })
    return pd.DataFrame(lista_papers)

df = buscar_papers(termo, ano_inicio, ordenacao, apenas_oa, limite)

# --- EXIBIÇÃO E EXPORTAÇÃO ---
if not df.empty:
    col1, col2, col3 = st.columns(3)
    col1.metric("Artigos Recuperados", len(df))
    col2.metric("Média de Citações", round(df["Citações"].mean(), 1))
    col3.metric("Com PDF Aberto", len(df[df["Acesso Aberto"] == "Sim"]))

    st.divider()

    # Lista de artigos com botão individual de citação
    for idx, row in df.iterrows():
        with st.expander(f"[{row['Ano']}] {row['Título']} — ({row['Citações']} citações)"):
            st.markdown(f"**Autores:** {row['Autores']}")
            st.markdown(f"**Periódico:** *{row['Periódico']}* | **DOI:** {row['DOI']}")
            if row["Link PDF"]:
                st.markdown(f"[Acessar PDF / Texto Completo]({row['Link PDF']})")
            st.write("**Resumo:**", row["Abstract"])
            
            # Exportação de referência individual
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
            mime="text/csv"
        )
    with col_exp2:
        if st.button("Compilar Arquivo .bib (Top 10 com DOI)"):
            dois_validos = [d for d in df["DOI"].tolist() if d][:10]
            bib_completo = "\n\n".join(obter_citacao(d, "bibtex") for d in dois_validos)
            st.download_button(
                label="Confirmar Download (.bib)",
                data=bib_completo.encode("utf-8"),
                file_name="referencias_polarizacao.bib",
                mime="text/plain"
            )
else:
    st.warning("Nenhum artigo encontrado com esses critérios.")