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
        ["Lineage", "Origem e lote na Bronze; decisão na Silver", "Parcial"],
        ["Audit Trail", "Auditoria local das publicações", "Implementado"],
    ],
)

st.markdown("""
### Componentes Principais

**1. Ingestão (Bronze)**
- Dados brutos ingeridos sem transformação
- Formato: Parquet + Delta Transaction Log
- Validação: Schemas, tipos, contratos
- Isolamento: Demo e Real separados

**2. Transformação (Silver)**
- Dados limpos, transformados e enriquecidos
- Data Quality Engine com regras de linha e checks por dataset
- Publication Gate: Autorização de consumo
- Estados: APPROVED, NEEDS_REVIEW, BLOCKED

**3. Agregação (Gold)**
- Agregados analíticos prontos para consumo
- Governança: Manifesto com SHA-256
- Versionamento semântico (1.0.0, 1.0.1 etc.)
- Transação Delta por tabela

**4. Serving (Governado)**
- Storage: DuckDB em memória + Parquet
- Acesso: Via AnalyticsDataService
- Segurança: Validação de integridade
- UI: Streamlit sem SparkSession
""")

render_divider()

# Controles
st.markdown("""
### Controles de Governança

| Controle | Função | Status |
|----------|--------|--------|
| **Quarantine** | Dados Inválidos | Implementado |
| **Publication Gate** | Autorização de Consumo | Implementado |
| **Revisão** | Bloqueio até aprovação | Implementado |
| **Quality Engine** | Regras de linha e checks por dataset | Implementado |
| **Lineage** | Origem e lote na Bronze; decisão na Silver | Parcial |
| **Audit Trail** | Auditoria local das publicações | Implementado |

**Lineage parcial:** a Bronze grava arquivo de origem, lote e data de ingestão. A Silver grava
data, status e motivo da publicação. O lineage integrado entre as camadas está planejado.

**Dados:** a arquitetura descreve o pipeline do repositório, executado localmente com o Instacart.
Este dashboard exibe apenas dados sintéticos.
""")

render_divider()

# Stack
st.markdown("""
### Stack Tecnológico

| Camada | Tecnologia | Propósito |
|--------|-----------|----------|
| **Ingestão** | PySpark + Delta | Raw data, schema validation |
| **Transformação** | PySpark + Data Quality | Data cleaning, quality checks |
| **Agregação** | PySpark SQL | Business metrics, KPIs |
| **Serving** | DuckDB + Parquet | Analytics-ready, Spark-free |
| **Apresentação** | Streamlit | Web UI, interativa |
| **Governança** | Custom (Manifest + Gate) | Authorization, integrity |
""")

render_divider()

# Decisões técnicas
st.markdown("""
### Decisões Técnicas Importantes

**Por que DuckDB no Serving Layer?**
- Sem dependência de SparkSession
- Desempenho otimizado para analytics
- In-memory com persistência em Parquet
- Ideal para dashboards web leves

**Por que Publication Gate?**
- Autorizar ou bloquear consumo de dados
- Verificar a qualidade antes da publicação
- Rastreabilidade de autorizações
- Registro do motivo de cada decisão

**Por que exigir revisão?**
- Impedir a publicação após uma decisão NEEDS_REVIEW
- Preservar evidências para investigar antes de reprocessar

**Por que Determinismo (seed=42)?**
- Mesmos dados a cada geração
- Dados de demo consistentes
- Facilita testes automatizados
- Validação de pipelines confiável
""")

render_divider()
render_footer(labels)
