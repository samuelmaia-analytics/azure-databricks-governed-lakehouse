"""Início: problema, fluxo, situação do projeto e caminho para as outras páginas."""

import streamlit as st

from app.design_system import render_flow, render_page_intro, render_source, status_text, tr


def render_home(pages: dict) -> None:
    render_page_intro(
        tr("Lakehouse Governado", "Governed Lakehouse"),
        tr(
            "Dados podem chegar ao consumo sem validação, sem origem conhecida e sem registro do "
            "motivo da liberação. Este projeto coloca um ponto de decisão antes da publicação.",
            "Data can reach consumers without validation, known origin or a record of why it was "
            "released. This project adds a decision point before publication.",
        ),
        tr(
            "O pipeline completo já rodou localmente com 3.421.083 pedidos do Instacart. "
            "No Azure Databricks, rodou com dados sintéticos e as conferências passaram.",
            "The full pipeline has run locally on 3,421,083 Instacart orders. "
            "On Azure Databricks, it ran on synthetic data and every check passed.",
        ),
    )

    st.header(tr("Como o dado chega ao consumo", "How data reaches consumers"), anchor=False)
    render_flow(
        [
            (
                "Bronze",
                tr(
                    "Guarda o dado bruto, com arquivo de origem e lote.",
                    "Keeps raw data with its source file and batch.",
                ),
                False,
            ),
            (
                "Publication Gate",
                tr(
                    "Avalia regras e checks de qualidade. Só o que for aprovado segue.",
                    "Evaluates quality rules and checks. Only approved data moves on.",
                ),
                True,
            ),
            (
                "Silver",
                tr("Recebe somente conjuntos aprovados.", "Receives approved datasets only."),
                False,
            ),
            (
                "Gold",
                tr(
                    "Organiza fatos e dimensões, com totais reconciliados.",
                    "Organizes facts and dimensions with reconciled totals.",
                ),
                False,
            ),
        ]
    )
    st.markdown(
        tr(
            "Se um conjunto for bloqueado ou precisar de revisão, nada é gravado na Silver.",
            "If a dataset is blocked or needs review, nothing is written to Silver.",
        )
    )

    proven, missing = st.columns(2, gap="large")
    with proven:
        st.header(tr("O que está comprovado", "What is proven"), anchor=False)
        st.markdown(
            status_text("ok", tr("Execução local com o Instacart", "Local run on Instacart data"))
            + tr(
                """

- 6 de 6 conjuntos de dados aprovados pelo Gate
- Nenhum registro perdido entre Bronze e Silver
- 4 tabelas Gold publicadas, com chaves únicas
- 35 regras de linha e 14 checks de conjunto implementados
- Mesmo pipeline no Azure Databricks, com dados sintéticos
- Origem da Gold rastreada até os arquivos, com dados sintéticos
""",
                """

- 6 of 6 datasets approved by the Gate
- No records lost between Bronze and Silver
- 4 Gold tables published with unique keys
- 35 row rules and 14 dataset checks implemented
- Same pipeline on Azure Databricks, with synthetic data
- Gold origin traced back to the files, with synthetic data
""",
            ),
            unsafe_allow_html=True,
        )
    with missing:
        st.header(tr("O que ainda falta", "What is still missing"), anchor=False)
        st.markdown(
            status_text("warn", tr("Pendente", "Pending"))
            + tr(
                """

- Operar no Azure Databricks com agendamento e volume real
- Mostrar aqui os resultados da execução real
- Registrar a origem também na execução com o Instacart
""",
                """

- Operate on Azure Databricks with scheduling and real volume
- Show the results of the real run here
- Record the origin in the Instacart run as well
""",
            ),
            unsafe_allow_html=True,
        )

    st.header(tr("Por onde continuar", "Where to go next"), anchor=False)
    for name, question in (
        ("04_qualidade_dados", tr("Os dados são confiáveis?", "Can the data be trusted?")),
        (
            "06_publication_gate",
            tr("O que decide o que é publicado?", "What decides what is published?"),
        ),
        ("02_arquitetura_lakehouse", tr("Como a solução foi construída?", "How was it built?")),
        ("01_visao_executiva", tr("O que os dados mostram?", "What does the data show?")),
    ):
        st.page_link(pages[name], label=f"{question} → {pages[name].title}")

    render_source(
        tr(
            "Os números desta página vêm da execução local registrada no README. "
            "As demais páginas usam dados sintéticos.",
            "Figures on this page come from the local run recorded in the README. "
            "The other pages use synthetic data.",
        )
    )
