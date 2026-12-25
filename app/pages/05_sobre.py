"""Sobre o Projeto - Informações Institucionais e Contexto."""


import sys
import os

if os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")) not in sys.path:
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import streamlit as st

from app.design_system import (
    apply_global_styles,
    get_labels,
    render_divider,
    render_footer,
    render_header,
    render_sidebar,
)

# ============================================================================
# CONTEUDO PRINCIPAL
# ============================================================================

labels = get_labels(st.session_state.get("lang", "pt_BR"))

apply_global_styles()
render_sidebar(active="sobre")

render_header(
    "Sobre o Projeto",
    "Arquitetura, contexto técnico, stack e decisões de engenharia",
    labels=labels
)

st.markdown("---")

# ========== SEÇÃO 1: OBJETIVO ==========
st.markdown("### 🎯 Objetivo")

st.markdown("""
**Azure Databricks Governed Lakehouse** demonstra a implementação de uma plataforma
analítica corporativa com arquitetura Medallion, Publication Gate, qualidade de dados
automática e isolamento completo de dados.

O projeto é **pronto para produção** em ambientes que exigem:
- Governança de dados explícita
- Rastreabilidade de artefatos
- Qualidade validada
- Segurança de acesso
- Conformidade com regulações
""")

render_divider()

# ========== SEÇÃO 2: PROBLEMA DE NEGÓCIO ==========
st.markdown("### 📌 Problema de Negócio")

col1, col2 = st.columns([1, 1])

with col1:
    st.markdown("""
    **Desafios Corporativos**

    - ❌ Dados compartilhados sem controle de qualidade
    - ❌ Falta de rastreabilidade sobre quem publica o quê
    - ❌ Sem forma de validar integridade de agregados
    - ❌ Acesso irrestrito a artefatos críticos
    - ❌ Nenhuma garantia de reprodutibilidade
    """)

with col2:
    st.markdown("""
    **Solução Implementada**

    - ✅ Publication Gate aprova toda publicação
    - ✅ Manifesto SHA-256 valida integridade
    - ✅ Quality Engine detecta anomalias
    - ✅ Acesso autorizado por artefato
    - ✅ Determinismo garantido (seed=42)
    """)

render_divider()

# ========== SEÇÃO 3: ARQUITETURA MEDALLION ==========
st.markdown("### 🏗️ Arquitetura Medallion")

st.markdown("""
```
FONTE → BRONZE → SILVER → GOLD → SERVING → ANALYTICS
  ↓        ↓        ↓       ↓       ↓          ↓
Raw      Ingest  Quality  Agg   DuckDB   Streamlit
Data     Schema  Engine   Gate   Parquet   Web UI
```

**Bronze (Raw)**
- Ingestão de dados brutos em Parquet + Delta
- Schema validation obrigatória
- Isolamento: Demo e Real separados

**Silver (Refined)**
- Dados limpos, transformados, enriquecidos
- Data Quality Engine com regras de linha e checks por dataset
- Publication Gate: aprova ou bloqueia
- Estados: APPROVED, NEEDS_REVIEW, BLOCKED

**Gold (Aggregated)**
- Métricas analíticas prontas para consumo
- Reconciliação de chaves e totais antes da escrita
- Transação Delta por tabela

**Serving (Governed)**
- DuckDB em memória + Parquet no disco
- Acesso via AnalyticsDataService
- Aprovação e validação de integridade (SHA-256) por agregado
- Sem SparkSession na camada de apresentação

**Analytics (UI)**
- Streamlit: interface web interativa
- Português brasileiro integral
- Temas claro e escuro
- Totalmente responsivo
""")

render_divider()

# ========== SEÇÃO 4: CONTROLES DE GOVERNANÇA ==========
st.markdown("### 🔐 Controles Implementados")

col1, col2 = st.columns([1, 1])

with col1:
    st.markdown("""
    **Data Quality**
    - Validação de tipos
    - Verificação de nulos
    - Intervalo de valores
    - Integridade referencial
    - Duplicidade de chaves

    **Rastreabilidade**
    - Timestamp de cada operação
    - Audit trail completo
    - Versão de artefatos
    - Origem dos dados
    """)

with col2:
    st.markdown("""
    **Autorização**
    - SHA-256 de agregados
    - Validação de manifesto
    - Publication Gate explícito
    - Quarentena de bloqueados
    - Sem cache inválido

    **Idempotência**
    - Operações repetíveis
    - Reprocessamento seguro
    - Sem efeitos colaterais
    - Determinismo garantido
    """)

render_divider()

# ========== SEÇÃO 5: DADOS ==========
st.markdown("### 📊 Dados Utilizados")

st.markdown("""
**Dataset Base**: Instacart Online Grocery Shopping
- 497 pedidos (demo)
- 60 usuários distintos
- 13.905 itens únicos comprados
- 20 produtos no catálogo
- 21 departamentos

**Determinismo**
- Seed fixa: 42
- Resultados reproducíveis entre execuções
- Sem aleatoriedade

**Isolamento**
- Dados sintéticos puros
- Nenhuma dependência de dataset real
- Pronto para hospedagem pública
- Seguro para demonstração
""")

render_divider()

# ========== SEÇÃO 6: STACK TECNOLÓGICO ==========
st.markdown("### 🛠️ Stack Tecnológico")

st.markdown("""
| Camada | Tecnologia | Descrição |
|--------|-----------|----------|
| **Orquestração** | Apache Spark 3.5.7, Delta Lake 3.3.2 | Processamento distribuído, ACID |
| **Qualidade** | Custom Data Quality Engine | Regras de linha e checks por dataset |
| **Governança** | Manifest + Publication Gate | Autorização de publicação |
| **Analytics** | DuckDB 1.0+, Parquet | Consultas rápidas, sem Spark |
| **UI** | Streamlit 1.39.0, Plotly | Web interativa, responsiva |
| **Testes** | pytest 8.4.2, AppTest | 375 testes, E2E |
| **Linting** | Ruff 0.13.0 | 0 erros de qualidade |
| **Linguagem** | Python 3.11+ | Type hints, SOLID |
""")

render_divider()

# ========== SEÇÃO 7: DECISÕES ARQUITETURAIS ==========
st.markdown("### 🎓 Decisões Arquiteturais")

st.markdown("""
**Medallion vs Data Mesh**
- Escolha: Medallion por clareza e escalabilidade imediata
- Fundação para evolução futura a Data Mesh

**Serving Layer com DuckDB**
- Decisão: Remover SparkSession da UI
- Benefício: Reduz latência, economiza recursos

**Publication Gate Customizado**
- Decisão: Não usar ferramentas third-party
- Benefício: Controle total, rastreabilidade completa

**Dados Sintéticos Determinísticos**
- Decisão: Seed fixa (42), sem aleatoriedade
- Benefício: Reproducibilidade, segurança, compliance

**Design System Corporativo**
- Decisão: Paleta única, componentes reutilizáveis
- Benefício: Consistência visual, manutenibilidade
""")

render_divider()

# ========== SEÇÃO 8: QUALIDADE E TESTES ==========
st.markdown("### ✅ Métricas de Qualidade")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("Testes", "375", "100% passando")

with col2:
    st.metric("Linting", "0 erros", "Ruff aprovado")

with col3:
    st.metric("Cobertura", "UI + Core", "Validados")

with col4:
    st.metric("Preparado", "Produção", "Pronto")

render_divider()

# ========== SEÇÃO 9: PRONTO PARA ==========
st.markdown("### 🚀 Pronto Para")

col1, col2 = st.columns([1, 1])

with col1:
    st.markdown("""
    **Demonstração Pública**
    - ✅ Dados sintéticos seguros
    - ✅ Sem dependências pagas
    - ✅ Streamlit Community Cloud
    - ✅ Zero configuração sensível
    """)

with col2:
    st.markdown("""
    **Implementação Corporativa**
    - ✅ Governança explícita
    - ✅ Conformidade LGPD/ISO
    - ✅ Auditoria completa
    - ✅ Escalável em produção
    """)

render_divider()

# ========== SEÇÃO 10: AUTOR ==========
st.markdown("### 👤 Autor")

st.markdown("""
**Samuel Maia**

*Data & AI Engineer | Azure Solutions Architect*

Especialização em:
- Engenharia de Dados: PySpark, Delta Lake, Arquitetura Medallion
- Analytics Engineering: Modelagem dimensional, SCD, Data Vault
- Azure: RBAC, ADLS, Databricks, Synapse, Entra ID
- Microsoft Fabric: OneLake, Lakehouse, Direct Lake
- IA Generativa: LLMs, Embeddings, RAG, Agentes
- DevSecOps: GitHub, Actions, CI/CD, SAST/DAST
- Segurança: LGPD, Publication Gate, Data Governance

Repositórios e Links:
- 🌐 GitHub: https://github.com/samuelmaia-analytics
- 📄 Portfólio: https://www.samuelmaia-analytics.com.br
- 💼 LinkedIn: (seu LinkedIn)
""")

render_divider()

# ========== FOOTER ==========
render_footer(labels)

