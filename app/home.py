"""Início: problema, fluxo, situação do projeto e caminho para as outras páginas."""

import streamlit as st

from app.design_system import (
    panel_status,
    render_flow,
    render_metrics,
    render_page_intro,
    render_source,
    tr,
)
from app.services.azure_cost import network_month, total_month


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

    # Os quatro números vêm da execução local registrada no README e do código.
    render_metrics(
        [
            (
                tr("Pedidos processados", "Orders processed"),
                tr("3.421.083", "3,421,083"),
                tr("Instacart, na execução local.", "Instacart, in the local run."),
            ),
            (
                tr("Conjuntos aprovados", "Datasets approved"),
                tr("6 de 6", "6 of 6"),
                tr("Decisão do Gate, na mesma execução.", "Gate decision, in the same run."),
            ),
            (
                tr("Verificações", "Checks"),
                "49",
                tr("35 regras de linha e 14 checks de conjunto.", "35 row rules and 14 dataset checks."),
            ),
            (
                tr("Tabelas Gold", "Gold tables"),
                "4",
                tr("Publicadas, com chaves únicas.", "Published, with unique keys."),
            ),
        ]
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

    proven, missing = st.columns([2, 3])
    with proven:
        st.header(tr("O que está comprovado", "What is proven"), anchor=False)
        st.markdown(
            panel_status("ok", tr("Execução local com o Instacart", "Local run on Instacart data"))
            + tr(
                """

- Nenhum registro perdido entre Bronze e Silver
- Mesmo pipeline no Azure Databricks, com dados sintéticos
- Origem da Gold rastreada até os arquivos
- Histórico de cada execução, testado com dados sintéticos
""",
                """

- No records lost between Bronze and Silver
- Same pipeline on Azure Databricks, with synthetic data
- Gold origin traced back to the files
- History of every run, tested with synthetic data
""",
            ),
            unsafe_allow_html=True,
        )
    with missing:
        st.header(tr("O que ainda falta", "What is still missing"), anchor=False)
        st.markdown(
            panel_status("warn", tr("Pendente", "Pending"))
            + tr(
                f"""

- **Operar no Azure Databricks com agendamento e volume real.** Manter o ambiente ligado custaria
  cerca de US\\$ {total_month():.0f} por mês com uma execução curta por dia. Desse valor,
  US\\$ {network_month():.0f} são de rede, cobrados mesmo sem uso. Por isso o ambiente de teste
  foi removido. A conta está em Arquitetura.
- **Mostrar aqui os resultados da execução real.** Os termos da base não dizem se é
  permitido publicar gráficos e outros resultados. Falta a autorização do Instacart. As regras
  estão no README.
""",
                f"""

- **Operate on Azure Databricks with scheduling and real volume.** Keeping the environment on would
  cost about US\\$ {total_month():.0f} per month with one short run a day. Of that,
  US\\$ {network_month():.0f} is networking, charged even when idle. That is why the test
  environment was removed. The breakdown is in Architecture.
- **Show the results of the real run here.** The dataset terms do not say whether
  charts and other results may be published. Permission from Instacart is still needed. The rules
  are in the README.
""",
            ),
            unsafe_allow_html=True,
        )

    st.header(tr("Por onde continuar", "Where to go next"), anchor=False)
    links = (
        ("04_qualidade_dados", tr("Os dados são confiáveis?", "Can the data be trusted?")),
        (
            "06_publication_gate",
            tr("O que decide o que é publicado?", "What decides what is published?"),
        ),
        ("07_execucoes", tr("O que aconteceu em cada execução?", "What happened in each run?")),
        ("02_arquitetura_lakehouse", tr("Como a solução foi construída?", "How was it built?")),
        ("01_visao_executiva", tr("O que os dados mostram?", "What does the data show?")),
    )
    for column, (name, question) in zip(st.columns(len(links)), links, strict=True):
        column.page_link(pages[name], label=f"**{pages[name].title}** {question}")

    render_source(
        tr(
            "Os resultados desta página vêm da execução local registrada no README; o custo é uma "
            "estimativa com preços públicos. As demais páginas usam dados sintéticos.",
            "Results on this page come from the local run recorded in the README; the cost is an "
            "estimate based on public prices. The other pages use synthetic data.",
        )
    )
