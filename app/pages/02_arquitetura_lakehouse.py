"""Arquitetura: fluxo dos dados e o que está implementado ou planejado."""

import os
import sys

if os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")) not in sys.path:
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import streamlit as st

from app.design_system import (
    get_labels,
    render_flow,
    render_page_intro,
    render_source,
    render_table,
    tr,
)

labels = get_labels(st.session_state.get("lang", "pt_BR"))

render_page_intro(
    labels["nav_architecture"],
    tr(
        "Mostra como o dado passa pelas camadas e o que já existe no repositório.",
        "Shows how data moves through the layers and what already exists in the repository.",
    ),
    tr(
        "As camadas já rodaram localmente e, com dados sintéticos, no Databricks Free Edition. "
        "A execução no Azure Databricks e o lineage integrado ainda são planos.",
        "The layers have run locally and, with synthetic data, on Databricks Free Edition. "
        "Execution on Azure Databricks and integrated lineage are still planned.",
    ),
)

st.header(tr("Qual é o caminho do dado?", "What path does the data take?"), anchor=False)
render_flow(
    [
        ("Bronze", tr("PySpark e Delta. Dado bruto, com origem e lote.", "PySpark and Delta. Raw data with source and batch."), False),
        ("Publication Gate", tr("Regras e checks. Aprova, pede revisão ou bloqueia.", "Rules and checks. Approves, asks for review or blocks."), True),
        ("Silver", tr("Delta. Só conjuntos aprovados.", "Delta. Approved datasets only."), False),
        ("Gold", tr("Delta. Fatos e dimensões com chave única.", "Delta. Facts and dimensions with unique keys."), False),
        ("Serving", tr("Parquet e DuckDB. Agregados conferidos por SHA-256.", "Parquet and DuckDB. Aggregates verified by SHA-256."), False),
    ]
)
st.markdown(
    tr(
        "Este dashboard não lê essas camadas: ele usa dados sintéticos gerados ao abrir.",
        "This dashboard does not read these layers: it uses synthetic data generated on load.",
    )
)

done = ("ok", tr("Implementado", "Implemented"))
planned = ("warn", tr("Planejado", "Planned"))
st.header(tr("O que existe e o que é plano?", "What exists and what is planned?"), anchor=False)
render_table(
    [tr("Parte", "Part"), tr("Situação", "Status"), tr("Onde ver", "Where to look")],
    [
        [tr("Ingestão Bronze com origem e lote", "Bronze ingestion with source and batch"), done, "src/bronze"],
        [tr("35 regras de linha e 14 checks de conjunto", "35 row rules and 14 dataset checks"), done, "src/quality"],
        [tr("Publication Gate e quarentena", "Publication Gate and quarantine"), done, "src/pipelines/stages.py"],
        [tr("Gold com totais reconciliados", "Gold with reconciled totals"), done, "src/gold"],
        [tr("Leitura de agregados com SHA-256", "Aggregate reads with SHA-256"), done, "src/serving_layer.py"],
        [
            tr("Execução no Databricks Free Edition, com dados sintéticos", "Execution on Databricks Free Edition, with synthetic data"),
            done,
            "notebooks/validacao_databricks.py",
        ],
        [
            tr("Execução no Azure Databricks", "Execution on Azure Databricks"),
            planned,
            tr("Caminhos e configuração prontos, sem execução validada", "Paths and settings are ready, no validated run"),
        ],
        [
            tr("Lineage integrado entre camadas", "Integrated lineage across layers"),
            planned,
            tr("Hoje: origem e lote na Bronze, decisão na Silver", "Today: source and batch in Bronze, decision in Silver"),
        ],
        [
            tr("Observabilidade integrada", "Integrated observability"),
            planned,
            tr("Hoje: metadados e auditoria local", "Today: metadata and local audit"),
        ],
    ],
)

with st.expander(tr("Ver as escolhas técnicas", "See the technical choices")):
    st.markdown(
        tr(
            """
**Por que o Gate fica antes da Silver?** Assim, um conjunto com falha não chega às camadas de
consumo. O custo é que uma falha interrompe a publicação de todos os conjuntos.

**Por que DuckDB no consumo?** O dashboard lê agregados prontos sem abrir uma sessão Spark.
Consultas livres sobre a Gold continuam no Spark.

**Qual é o limite das transações?** Cada tabela Delta tem sua própria transação. Não há uma
transação única para as quatro tabelas da Gold.
""",
            """
**Why does the Gate come before Silver?** A dataset with failures does not reach the consumption
layers. The cost is that one failure stops the publication of every dataset.

**Why DuckDB for consumption?** The dashboard reads ready-made aggregates without opening a Spark
session. Free queries over Gold stay in Spark.

**What is the transaction limit?** Each Delta table has its own transaction. There is no single
transaction across the four Gold tables.
""",
        )
    )

render_source(
    tr(
        "Origem: código do repositório e README. A execução local usou o Instacart, fora deste dashboard.",
        "Source: repository code and README. The local run used Instacart data, outside this dashboard.",
    )
)
