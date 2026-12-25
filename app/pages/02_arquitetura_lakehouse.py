"""Arquitetura Lakehouse - Visão da Medalha."""

import os
import sys

if os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")) not in sys.path:
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import streamlit as st

from app.design_system import (
    apply_global_styles,
    get_labels,
    render_dark_table,
    render_divider,
    render_footer,
    render_header,
    render_kpi_card,
    render_medallion_diagram,
    render_sidebar,
)


# ============================================================================
# CONTEÚDO PRINCIPAL
# ============================================================================

labels = get_labels(st.session_state.get("lang", "pt_BR"))

apply_global_styles()
render_sidebar(active="architecture")

render_header(
    "Arquitetura Lakehouse",
    "Medalha de Dados com Publication Gate e Governança Integral",
    labels=labels
)

st.markdown("---")

render_divider()

st.markdown(f"### {labels.get('medallion_diagram', 'Diagrama Medallion')}")
render_medallion_diagram()

render_divider()

st.markdown(f"### {labels.get('key_components', 'Componentes principais')}")
col1, col2 = st.columns(2)
with col1:
    render_kpi_card(title="Bronze", value="PySpark + Delta", icon="layers",
                    delta_text="Ingestão e contratos")
    render_kpi_card(title="Silver", value="Data Quality", icon="quality",
                    delta_text="Qualidade e Publication Gate")
with col2:
    render_kpi_card(title="Gold", value="PySpark SQL", icon="layers",
                    delta_text="Agregados analíticos")
    render_kpi_card(title="Serving", value="DuckDB + Parquet", icon="gate",
                    delta_text="Serving governado")

render_divider()

st.markdown(f"### {labels.get('governance_controls', 'Controles de governança')}")
render_dark_table(
    ["Controle", "Função", "Status"],
    [
        ["Quarantine", "Dados inválidos", "Implementado"],
        ["Publication Gate", "Autorização de consumo", "Implementado"],
        ["Revisão", "Bloqueio até aprovação", "Implementado"],
        ["Quality Engine", "Regras de validação", "Implementado"],
        ["Lineage", "Rastreabilidade", "Implementado"],
        ["Audit Trail", "Auditoria", "Implementado"],
    ],
)

st.markdown("""
### Componentes Principais

**1. Ingestao (Bronze)**
- Dados brutos ingeridos sem transformacao
- Formato: Parquet + Delta Transaction Log
- Validacao: Schemas, tipos, contratos
- Isolamento: Demo e Real separados

**2. Transformacao (Silver)**
- Dados limpos, transformados e enriquecidos
- Data Quality Engine com regras de linha e checks por dataset
- Publication Gate: Autorizacao de consumo
- Estados: APPROVED, NEEDS_REVIEW, BLOCKED

**3. Agregacao (Gold)**
- Agregados analiticos prontos para consumo
- Governança: Manifesto com SHA-256
- Versioning semantico (1.0.0, 1.0.1, etc)
- Transação Delta por tabela

**4. Serving (Governado)**
- Storage: DuckDB em memoria + Parquet
- Acesso: Via AnalyticsDataService
- Seguranca: Validacao de integridade
- UI: Streamlit sem SparkSession
""")

render_divider()

# Controles
st.markdown("""
### Controles de Governança

| Controle | Funcao | Status |
|----------|--------|--------|
| **Quarantine** | Dados Invalidos | Implementado |
| **Publication Gate** | Autorizacao de Consumo | Implementado |
| **Revisão** | Bloqueio até aprovação | Implementado |
| **Quality Engine** | Regras de linha e checks por dataset | Implementado |
| **Lineage** | Rastreabilidade | Implementado |
| **Audit Trail** | Auditoria com Timestamps | Implementado |
""")

render_divider()

# Stack
st.markdown("""
### Stack Tecnologico

| Camada | Tecnologia | Proposito |
|--------|-----------|----------|
| **Ingestao** | PySpark + Delta | Raw data, schema validation |
| **Transformacao** | PySpark + Data Quality | Data cleaning, quality checks |
| **Agregacao** | PySpark SQL | Business metrics, KPIs |
| **Serving** | DuckDB + Parquet | Analytics-ready, Spark-free |
| **Apresentacao** | Streamlit | Web UI, interativa |
| **Governança** | Custom (Manifest + Gate) | Authorization, integrity |
""")

render_divider()

# Decisões técnicas
st.markdown("""
### Decisoes Tecnicas Importantes

**Por que DuckDB no Serving Layer?**
- Sem dependencia de SparkSession
- Desempenho otimizado para analytics
- In-memory com persistencia em Parquet
- Ideal para dashboards web leves

**Por que Publication Gate?**
- Autorizar ou bloquear consumo de dados
- Garantir qualidade antes da publicacao
- Rastreabilidade de autorizacoes
- Compliance com governanca corporativa

**Por que exigir revisão?**
- Impedir a publicação após uma decisão NEEDS_REVIEW
- Preservar evidências para investigar antes de reprocessar

**Por que Determinismo (seed=42)?**
- Reproducibilidade garantida
- Dados de demo consistentes
- Facilita testes automatizados
- Validacao de pipelines confiavel
""")

render_divider()
render_footer(labels)
