"""Azure Databricks Governed Lakehouse — Plataforma Corporativa de Analytics.

Painel executivo com Publication Gate, Data Quality e isolamento de dados.
Design corporativo, navegação por domínios, multilíngue (PT-BR/EN).

Este arquivo configura APENAS a página inicial. Streamlit Multi-Page App
carrega automaticamente as páginas do diretório app/pages/.
"""

import os
import sys

if os.path.abspath(os.path.join(os.path.dirname(__file__), "..")) not in sys.path:
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import streamlit as st

from app.design_system import apply_global_styles, get_labels, render_header, render_sidebar

# Configure page FIRST - antes de qualquer outro comando Streamlit
st.set_page_config(
    page_title="Lakehouse Governado",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ============================================================================
# INICIALIZAÇÃO
# ============================================================================

# Inicializar session state
if "lang" not in st.session_state:
    st.session_state.lang = "pt_BR"
if "theme" not in st.session_state:
    st.session_state.theme = "dark"

# ============================================================================
# ROTEAMENTO (deep-link)
# ============================================================================

# Observação: Streamlit multipage não usa query params personalizados por padrão.
# Para suportar links internos do menu corporativo (/p=...), fazemos o handoff
# explícito para a página correta via st.switch_page.

_PAGE_TO_FILE = {
    "01_visao_executiva": "pages/01_visao_executiva.py",
    "02_arquitetura_lakehouse": "pages/02_arquitetura_lakehouse.py",
    "03_catalogo_dados": "pages/03_catalogo_dados.py",
    "04_qualidade_dados": "pages/04_qualidade_dados.py",
    "05_sobre": "pages/05_sobre.py",
    "06_publication_gate": "pages/06_publication_gate.py",
}

def _get_query_page() -> str | None:
    try:
        page = st.query_params.get("p") or st.query_params.get("page")
        if isinstance(page, list):
            return page[0] if page else None
        return page
    except Exception:
        try:
            qp = st.experimental_get_query_params()
            return (qp.get("p", [None])[0]) or (qp.get("page", [None])[0])
        except Exception:
            return None

_requested_page = _get_query_page()
if _requested_page in _PAGE_TO_FILE:
    # Importante: chamar switch_page antes de renderizar UI da Home
    st.switch_page(_PAGE_TO_FILE[_requested_page])

# ============================================================================
# SIDEBAR GLOBAL
# ============================================================================

# Aplicar tema (CSS) e sidebar institucional compartilhada
apply_global_styles()
render_sidebar(active="home")

# Obter labels baseado no idioma atual
labels = get_labels(st.session_state.lang)

# ============================================================================
# PÁGINA INICIAL
# ============================================================================

render_header(
    "Lakehouse Governado" if st.session_state.lang == "pt_BR" else "Governed Lakehouse",
    ("Demonstração de plataforma analítica com arquitetura Medallion, " +
     "Publication Gate, qualidade de dados e isolamento completo." if st.session_state.lang == "pt_BR"
     else "Demonstration of analytical platform with Medallion architecture, " +
          "Publication Gate, data quality and complete isolation."),
    labels=labels
)

col1, col2 = st.columns([2, 1], gap="large")

with col1:
    st.markdown("""
### Bem-vindo ao Lakehouse Governado

Plataforma de demonstração com arquitetura Medallion (Bronze → Silver → Gold → Serving)
com governança por Publication Gate, qualidade de dados e isolamento completo de dados sintéticos.

#### Recursos Principais

- **Publication Gate**: Bloqueia artefatos não autorizados, corrompidos ou revogados
- **Qualidade**: regras de linha, integridade referencial e unicidade no pipeline
- **Rastreabilidade**: manifesto com SHA-256 e data de publicação na Serving
- **Isolamento**: 100% sintético, seed determinístico, sem dependência de dados reais

#### Stack Tecnológico

PySpark | Delta Lake | Python | DuckDB | Streamlit | Plotly
""")

with col2:
    st.markdown("""
#### Navegação Rápida

Acesse as seções através do menu lateral (esquerda):

- **Visão Executiva** — Indicadores e métricas
- **Arquitetura** — Diagrama Medallion
- **Catálogo** — Datasets e contratos
- **Qualidade** — Validações
- **Publication Gate** — Autorização
- **Sobre** — Projeto e autor
""")

