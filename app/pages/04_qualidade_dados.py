"""Qualidade: verificações do pipeline executadas sobre os dados da demonstração."""

import os
import sys

if os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")) not in sys.path:
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import streamlit as st

from app.design_system import (
    get_labels,
    render_metrics,
    render_page_intro,
    render_source,
    render_table,
    tr,
)
from app.presentation import DATASETS, VERIFICATIONS, format_number, localized
from app.services.demo_quality import demo_datasets, evaluate_quality

lang = st.session_state.get("lang", "pt_BR")
labels = get_labels(lang)


@st.cache_resource
def get_report():
    return evaluate_quality(demo_datasets())


def number(value: float) -> str:
    return format_number(value, lang)


def result(failures: int) -> tuple[str, str]:
    if failures:
        return "error", tr("Reprovado", "Failed")
    return "ok", tr("Aprovado", "Passed")


report = get_report()
executed = report.verifications
failures = report.failures
rows = sum(decision.total_rows for decision in report.decisions.values())
invalid = sum(decision.invalid_rows for decision in report.decisions.values())
rules = sum(item.kind == "ROW_RULE" for item in executed)

render_page_intro(
    labels["nav_quality"],
    tr(
        "Mostra se os dados desta demonstração passam nas verificações do pipeline.",
        "Shows whether the data in this demo passes the pipeline checks.",
    ),
    tr(
        f"{len(executed) - len(failures)} de {len(executed)} verificações passaram. Elas "
        "rodam sobre os dados sintéticos, com as mesmas condições do pipeline.",
        f"{len(executed) - len(failures)} of {len(executed)} checks passed. They run on the "
        "synthetic data, with the same conditions as the pipeline.",
    ),
)

render_metrics(
    [
        (
            tr("Linhas verificadas", "Rows checked"),
            number(rows),
            tr(
                f"Linhas, em {len(report.decisions)} conjuntos.",
                f"Rows, across {len(report.decisions)} datasets.",
            ),
        ),
        (
            tr("Linhas com erro", "Rows with errors"),
            number(invalid),
            tr("Linhas que falham em alguma regra.", "Rows that fail at least one rule."),
        ),
        (
            tr("Regras de linha", "Row rules"),
            number(rules),
            tr("Regras. Avaliam uma linha por vez.", "Rules. Evaluate one row at a time."),
        ),
        (
            tr("Checks de conjunto", "Dataset checks"),
            number(len(executed) - rules),
            tr("Checks. Avaliam chaves e referências.", "Checks. Evaluate keys and references."),
        ),
    ]
)

st.header(tr("Quais verificações falharam?", "Which checks failed?"), anchor=False)
if failures:
    render_table(
        [tr("Verificação", "Check"), tr("Conjunto", "Dataset"), tr("Linhas com falha", "Failed rows")],
        [
            [
                localized(VERIFICATIONS[item.name], lang),
                localized(DATASETS[item.dataset], lang),
                number(item.failed_rows),
            ]
            for item in failures
        ],
    )
else:
    st.markdown(tr("Nenhuma, nos dados desta demonstração.", "None, in the data of this demo."))

st.header(tr("Resultado por conjunto", "Result by dataset"), anchor=False)
render_table(
    [
        tr("Conjunto", "Dataset"),
        tr("Linhas", "Rows"),
        tr("Verificações", "Checks"),
        tr("Com falha", "Failed"),
        tr("Resultado", "Result"),
    ],
    [
        [
            localized(DATASETS[dataset], lang),
            number(decision.total_rows),
            number(sum(item.dataset == dataset for item in executed)),
            number(sum(item.dataset == dataset for item in failures)),
            result(sum(item.dataset == dataset for item in failures)),
        ]
        for dataset, decision in report.decisions.items()
    ],
)

with st.expander(
    tr(f"Ver as {len(executed)} verificações", f"See all {len(executed)} checks")
):
    render_table(
        [
            tr("Verificação", "Check"),
            tr("Conjunto", "Dataset"),
            tr("Linhas com falha", "Failed rows"),
            tr("Resultado", "Result"),
        ],
        [
            [
                localized(VERIFICATIONS[item.name], lang)
                + (f" ({', '.join(item.columns)})" if item.columns else ""),
                localized(DATASETS[item.dataset], lang),
                number(item.failed_rows),
                result(item.failed_rows),
            ]
            for item in executed
        ],
    )

st.header(tr("O que esta página não mede", "What this page does not measure"), anchor=False)
st.markdown(
    tr(
        """
- **Dados reais:** o resultado da execução local com o Instacart está no README.
- **Motor PySpark:** aqui as mesmas condições rodam no DuckDB, sem sessão Spark.
- **Databricks:** o pipeline rodou no Azure com dados sintéticos; o resultado está na documentação.
""",
        """
- **Real data:** the results of the local run on Instacart data are in the README.
- **PySpark engine:** here the same conditions run on DuckDB, without a Spark session.
- **Databricks:** the pipeline ran on Azure with synthetic data; the result is in the documentation.
""",
    )
)

render_source(
    tr(
        "Origem: gerador da demonstração (seed 42) e catálogo de regras em src/quality. "
        "Todos os valores desta página são medidos.",
        "Source: demo generator (seed 42) and rule catalog in src/quality. "
        "Every value on this page is measured.",
    )
)
