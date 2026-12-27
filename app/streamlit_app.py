"""Ponto de entrada do dashboard: navegação, tema, idioma e aviso de dados sintéticos."""

import os
import sys

if os.path.abspath(os.path.join(os.path.dirname(__file__), "..")) not in sys.path:
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import streamlit as st

from app.design_system import (
    apply_base_styles,
    ensure_session_defaults,
    get_labels,
    remember_preferences,
    render_preferences,
    render_synthetic_notice,
)
from app.home import render_home

st.set_page_config(page_icon="📊", layout="wide", initial_sidebar_state="auto")
ensure_session_defaults()
labels = get_labels(st.session_state.lang)


def page(name: str, label: str) -> st.Page:
    """O endereço segue o nome do arquivo, sem o número: /visao_executiva.

    Até o primeiro ``st.navigation``, o Streamlit executa direto o arquivo de ``pages/`` com o
    nome do endereço. Por isso lá só existem atalhos, que chamam este ponto de entrada.
    """
    return st.Page(f"views/{name}.py", title=labels[label], url_path=name[3:])


pages = {
    "01_visao_executiva": page("01_visao_executiva", "nav_overview"),
    "02_arquitetura_lakehouse": page("02_arquitetura_lakehouse", "nav_architecture"),
    "03_catalogo_dados": page("03_catalogo_dados", "nav_catalog"),
    "04_qualidade_dados": page("04_qualidade_dados", "nav_quality"),
    "05_sobre": page("05_sobre", "nav_about"),
    "06_publication_gate": page("06_publication_gate", "nav_gate"),
    "07_execucoes": page("07_execucoes", "nav_runs"),
}
home = st.Page(lambda: render_home(pages), title=labels["nav_home"], url_path="inicio", default=True)

current = st.navigation(
    {
        "": [home],
        labels["nav_analysis"]: [pages["01_visao_executiva"]],
        labels["nav_trust"]: [
            pages["04_qualidade_dados"],
            pages["06_publication_gate"],
            pages["07_execucoes"],
        ],
        labels["nav_platform"]: [pages["02_arquitetura_lakehouse"], pages["03_catalogo_dados"]],
        labels["nav_project"]: [pages["05_sobre"]],
    }
)

# Endereços antigos, como /?p=04_qualidade_dados, continuam válidos.
legacy = st.query_params.get("p") or st.query_params.get("page")
if legacy in pages:
    st.switch_page(pages[legacy])

apply_base_styles()
render_preferences()
render_synthetic_notice()
current.run()
with st.sidebar:
    remember_preferences(current.url_path)
