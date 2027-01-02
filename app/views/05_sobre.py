"""Sobre: contexto, decisões, limitações e contato."""

import os
import sys

if os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")) not in sys.path:
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import streamlit as st

from app.design_system import get_labels, render_page_intro, render_source, tr
from app.presentation import format_number
from src.demo_data import generate_demo_aggregates

lang = st.session_state.get("lang", "pt_BR")
labels = get_labels(lang)


@st.cache_resource
def get_totals():
    demo = generate_demo_aggregates()
    departments = {product["department_id"] for product in demo["products_snapshot"]}
    return demo["gold_summary"], len(departments)


def number(value: float) -> str:
    return format_number(value, lang)


summary, departments = get_totals()

render_page_intro(
    labels["nav_about"],
    tr(
        "Explica por que o projeto existe, o que foi decidido e quais são os limites.",
        "Explains why the project exists, what was decided and what its limits are.",
    ),
    tr(
        "É um projeto de portfólio, validado localmente e, com dados sintéticos, no Azure "
        "Databricks. A operação contínua no Azure e a hospedagem pública ainda não foram validadas.",
        "This is a portfolio project, validated locally and, with synthetic data, on Azure "
        "Databricks. Continuous operation on Azure and public hosting have not been validated yet.",
    ),
)

st.header(tr("Contexto", "Context"), anchor=False)
st.markdown(
    tr(
        """
Agregados chegam a relatórios sem que se saiba se foram verificados, de onde vieram e por que foram
liberados. O projeto trata esse problema com um pipeline em camadas e um ponto de decisão antes da
publicação, usando a base pública do Instacart como caso.
""",
        """
Aggregates reach reports without anyone knowing whether they were checked, where they came from and
why they were released. The project addresses this with a layered pipeline and a decision point
before publication, using the public Instacart dataset as the case.
""",
    )
)

shown, executed = st.columns(2, gap="large")
with shown:
    st.header(tr("Dados neste dashboard", "Data in this dashboard"), anchor=False)
    st.markdown(
        tr(
            f"""
Sintéticos, sempre iguais e sem dados pessoais:
- {number(summary["total_orders"])} pedidos com itens
- {number(summary["total_users"])} usuários distintos
- {number(summary["total_items"])} itens em pedidos
- {number(summary["total_products"])} produtos no catálogo
- {number(departments)} departamentos
""",
            f"""
Synthetic, always the same and with no personal data:
- {number(summary["total_orders"])} orders with items
- {number(summary["total_users"])} distinct users
- {number(summary["total_items"])} items in orders
- {number(summary["total_products"])} products in the catalog
- {number(departments)} departments
""",
        )
    )
with executed:
    st.header(tr("Dados das execuções", "Data in the runs"), anchor=False)
    st.markdown(
        tr(
            """
**Local:** a base do Instacart, com 3.421.083 pedidos e 33.819.106 itens. São pedidos reais,
publicados sem identificar os clientes. Os resultados estão no README.

**Azure Databricks:** só dados sintéticos, com 500 pedidos e 6.459 itens.
""",
            """
**Local:** the Instacart dataset, with 3,421,083 orders and 33,819,106 items. These are real orders,
published without identifying customers. The results are in the README.

**Azure Databricks:** synthetic data only, with 500 orders and 6,459 items.
""",
        )
    )

decisions, limits = st.columns(2, gap="large")
with decisions:
    st.header(tr("Decisões", "Decisions"), anchor=False)
    st.markdown(
        tr(
            """
- **Gate antes da Silver:** uma falha impede a publicação de todos os conjuntos.
- **Motivo registrado:** cada decisão guarda por que foi tomada.
- **Integridade por SHA-256:** um agregado alterado depois da publicação é recusado.
- **Dados sintéticos na tela:** qualquer pessoa pode abrir o projeto sem a base original.
""",
            """
- **Gate before Silver:** one failure stops the publication of every dataset.
- **Recorded reason:** each decision keeps why it was made.
- **SHA-256 integrity:** an aggregate changed after publication is refused.
- **Synthetic data on screen:** anyone can open the project without the original dataset.
""",
        )
    )
with limits:
    st.header(tr("Limitações", "Limitations"), anchor=False)
    st.markdown(
        tr(
            """
- No Azure Databricks, o pipeline ainda não rodou com a base real nem com agendamento.
- O dashboard não mostra os resultados da base real.
- O lineage é por tabela, não por linha, e dura enquanto houver histórico no Delta.
- Não há transação única para as quatro tabelas da Gold.
""",
            """
- On Azure Databricks, the pipeline has not run on the real dataset or on a schedule yet.
- The dashboard does not show results from the real dataset.
- Lineage is per table, not per row, and lasts as long as the Delta history.
- There is no single transaction for the four Gold tables.
""",
        )
    )

st.header(tr("Contato", "Contact"), anchor=False)
st.markdown(
    "Samuel Maia: [GitHub](https://github.com/samuelmaia-analytics) · "
    f"[{tr('Portfólio', 'Portfolio')}](https://www.samuelmaia-analytics.com.br) · "
    "[LinkedIn](https://www.linkedin.com/in/samuelmaia-analytics/)"
)

render_source(
    tr(
        "Origem: gerador da demonstração (seed 42) e README do repositório.",
        "Source: demo generator (seed 42) and repository README.",
    )
)
