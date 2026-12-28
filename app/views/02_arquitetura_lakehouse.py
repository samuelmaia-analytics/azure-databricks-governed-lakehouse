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
from app.presentation import format_number
from app.services import azure_cost

lang = st.session_state.get("lang", "pt_BR")
labels = get_labels(lang)

render_page_intro(
    labels["nav_architecture"],
    tr(
        "Mostra como o dado passa pelas camadas e o que já existe no repositório.",
        "Shows how data moves through the layers and what already exists in the repository.",
    ),
    tr(
        "As camadas já rodaram localmente e, com dados sintéticos, no Azure Databricks. "
        "A operação contínua no Azure ainda é um plano.",
        "The layers have run locally and, with synthetic data, on Azure Databricks. "
        "Continuous operation on Azure is still planned.",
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
        "Este dashboard não lê essas camadas. Ele gera dados sintéticos ao abrir e, em Execuções, "
        "lê um registro gravado.",
        "This dashboard does not read these layers. It generates synthetic data on load and, in Runs, "
        "reads a saved record.",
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
            tr("Execução no Azure Databricks, com dados sintéticos", "Execution on Azure Databricks, with synthetic data"),
            done,
            "notebooks/validacao_databricks.py",
        ],
        [
            tr("Lineage por tabela, da Serving aos arquivos", "Table lineage, from Serving to the files"),
            done,
            "src/pipelines/trace.py",
        ],
        [
            tr("Histórico das execuções, com duração e falhas", "Run history, with duration and failures"),
            done,
            "src/pipelines/history.py",
        ],
        [
            tr("Verificação de falha, atraso e lentidão", "Failure, delay and slowness checks"),
            done,
            "src/pipelines/alerts.py",
        ],
        [
            tr("Operação contínua no Azure Databricks", "Continuous operation on Azure Databricks"),
            planned,
            tr("Hoje: execução manual, sem agendamento nem volume real", "Today: manual run, no schedule or real volume"),
        ],
        [
            tr("Envio automático dos alertas", "Automatic alert delivery"),
            planned,
            tr("Hoje: um comando mostra os alertas quando executado", "Today: a command shows the alerts when run"),
        ],
    ],
)

st.header(
    tr("Quanto custaria manter agendado no Azure?", "What would scheduling on Azure cost?"),
    anchor=False,
)


def dollars(value: float) -> str:
    return f"US$ {format_number(value, lang, 2)}"


render_table(
    [tr("Parte", "Part"), tr("Por mês", "Per month"), tr("Quando é cobrado", "When it is charged")],
    [
        [
            tr("Máquina e Databricks", "Machine and Databricks"),
            dollars(azure_cost.compute_month()),
            tr("Só enquanto o Job roda", "Only while the Job runs"),
        ],
        [
            tr("Rede do workspace", "Workspace networking"),
            dollars(azure_cost.network_month()),
            tr("O tempo todo, mesmo sem execução", "All the time, even with no runs"),
        ],
        [
            tr("Total estimado", "Estimated total"),
            dollars(azure_cost.total_month()),
            tr("Com uma execução de 13 minutos por dia", "With one 13-minute run a day"),
        ],
    ],
)
st.caption(
    tr(
        "Estimativa com preços públicos de East US em 27/12/2026, sem impostos, armazenamento, disco "
        "e tráfego. Usa o tempo do teste com dados sintéticos; um volume maior aumenta a parte da máquina.",
        "Estimate with public East US prices on 12/27/2026, excluding taxes, storage, disk and traffic. "
        "It uses the time of the synthetic data test; more volume increases the machine part.",
    )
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
