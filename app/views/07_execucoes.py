"""Execuções: resultado, duração e motivo da parada de cada execução registrada."""

import os
import sys

if os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")) not in sys.path:
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import streamlit as st

from app.design_system import (
    get_labels,
    render_bar_chart,
    render_metrics,
    render_page_intro,
    render_source,
    render_table,
    tr,
)
from app.presentation import (
    ALERTS,
    DATASETS,
    VERIFICATIONS,
    failure_reason,
    format_number,
    gate_reason,
    localized,
    publication_status,
    run_result,
)
from app.services.runs import (
    STAGES,
    failed_verifications,
    load_runs,
    stage_situation,
    written_rows,
)

lang = st.session_state.get("lang", "pt_BR")
labels = get_labels(lang)
history = load_runs()
runs = history["runs"]
latest = runs[-1]
completed = sum(run["status"] == "SUCCESS" for run in runs)
stopped = len(runs) - completed


def number(value: float, decimals: int = 0) -> str:
    return format_number(value, lang, decimals)


def seconds(value: float) -> str:
    return f"{number(value, 1)} s"


def requested(run: dict) -> str:
    """O que foi pedido ao pipeline."""
    if run["requested_stage"] == "full":
        return tr("Bronze à Gold", "Bronze to Gold")
    return run["requested_stage"].capitalize()


def alert_names(run: dict) -> str:
    return ", ".join(localized(ALERTS[alert["kind"]][0], lang) for alert in run["alerts"])


def result(run: dict) -> tuple[str, str]:
    return run_result(run["status"], run["error_category"], lang)


def rows_text(run: dict, stage: str) -> str:
    rows = written_rows(run, stage)
    if rows is not None:
        return number(rows)
    return "–"


render_page_intro(
    labels["nav_runs"],
    tr(
        "Mostra o que aconteceu em cada execução do pipeline e quais alertas ela deixou.",
        "Shows what happened in each pipeline run and which alerts it left.",
    ),
    tr(
        f"{completed} de {len(runs)} execuções foram concluídas. As outras {stopped} foram recusas "
        "provocadas de propósito, e a execução seguinte corrigiu cada uma.",
        f"{completed} of {len(runs)} runs were completed. The other {stopped} were refusals caused "
        "on purpose, and the next run corrected each one.",
    ),
)

render_metrics(
    [
        (
            tr("Execuções", "Runs"),
            number(len(runs)),
            tr("Todas as registradas nesta demonstração.", "All those recorded in this demo."),
        ),
        (
            tr("Concluídas", "Completed"),
            number(completed),
            tr("Fizeram tudo o que foi pedido.", "Did everything requested."),
        ),
        (
            tr("Recusadas", "Refused"),
            number(stopped),
            tr("Pararam sem gravar na Silver.", "Stopped without writing to Silver."),
        ),
        (
            tr("Alertas ativos", "Active alerts"),
            number(len(latest["alerts"])),
            tr("Depois da última execução.", "After the latest run."),
        ),
    ]
)

every, single = st.tabs(
    [tr("Todas as execuções", "All runs"), tr("Detalhe de uma execução", "One run in detail")]
)

with every:
    st.header(tr("O que aconteceu em cada execução?", "What happened in each run?"), anchor=False)
    render_table(
        [
            tr("Execução", "Run"),
            tr("Início (UTC)", "Start (UTC)"),
            tr("O que rodou", "What ran"),
            tr("Resultado", "Result"),
            tr("Motivo da recusa", "Refusal reason"),
            tr("Alertas depois dela", "Alerts after it"),
            tr("Duração", "Duration"),
        ],
        [
            [
                number(position),
                run["started_at"].strftime("%d/%m %H:%M" if lang == "pt_BR" else "%m/%d %H:%M"),
                requested(run),
                result(run),
                failure_reason(run["error_category"], lang) if run["error_category"] else "–",
                ("warn", alert_names(run)) if run["alerts"] else tr("Nenhum", "None"),
                seconds(run["duration_seconds"]),
            ]
            for position, run in reversed(list(enumerate(runs, start=1)))
        ],
    )

with single:
    st.header(tr("Como foi uma execução?", "How did a run go?"), anchor=False)
    position = st.selectbox(
        tr("Execução", "Run"),
        range(len(runs), 0, -1),
        format_func=lambda item: f"{item} · {requested(runs[item - 1])} · {result(runs[item - 1])[1]}",
        key="run_position",
    )
    run = runs[position - 1]
    details = run["details"]

    SITUATIONS = {
        "DONE": ("ok", tr("Concluída", "Completed")),
        "STOPPED": result(run),
        "NOT_STARTED": tr("Não iniciada", "Not started"),
        "NOT_REQUESTED": tr("Não solicitada", "Not requested"),
    }

    stages, duration = st.columns(2, gap="large")
    with stages:
        render_table(
            [tr("Etapa", "Stage"), tr("Situação", "Status"), tr("Linhas gravadas", "Rows written")],
            [
                [stage.capitalize(), SITUATIONS[stage_situation(run, stage)], rows_text(run, stage)]
                for stage in STAGES
            ],
        )
        origin = details["stages"].get("serving", {}).get("gold_run_id")
        if origin:
            source = next(i for i, item in enumerate(runs, start=1) if item["run_id"] == origin)
            st.caption(
                tr(
                    f"Linhas somadas entre os três agregados, calculados com a Gold da execução {source}.",
                    f"Rows added up across the three aggregates, computed from the Gold of run {source}.",
                )
            )
        else:
            st.caption(
                tr(
                    "Linhas somadas entre as tabelas da etapa. A Gold tem outras tabelas, por isso o total muda.",
                    "Rows added up across the tables of the stage. Gold has different tables, so the total changes.",
                )
            )
    with duration:
        timed = [stage for stage in STAGES if stage in details["timings"]]
        values = [details["timings"][stage]["seconds"] for stage in timed]
        render_bar_chart(
            [stage.capitalize() for stage in timed],
            values,
            x_title=tr("Duração em segundos", "Duration in seconds"),
            y_title="",
            texts=[seconds(value) for value in values],
            key="chart_stage_seconds",
            horizontal=True,
            height=95 + 65 * len(timed),
        )

    if run["error_category"] == "GATE_REJECTED":
        st.subheader(tr("Por que o Gate recusou?", "Why did the Gate refuse it?"), anchor=False)
        render_table(
            [tr("Conjunto", "Dataset"), tr("Decisão", "Decision"), tr("Motivo", "Reason")],
            [
                [
                    localized(DATASETS[dataset], lang),
                    publication_status(decision["status"], lang),
                    gate_reason(decision["reason"], lang),
                ]
                for dataset, decision in details["gates"].items()
                if decision["status"] != "APPROVED"
            ],
        )
        render_table(
            [tr("Verificação", "Check"), tr("Conjunto", "Dataset"), tr("Linhas com falha", "Failed rows")],
            [
                [localized(VERIFICATIONS[name], lang), localized(DATASETS[dataset], lang), number(rows)]
                for dataset, name, rows in failed_verifications(run)
            ],
        )
        quarantined = sum(item["rows"] for item in details.get("quarantine", {}).values())
        st.markdown(
            tr(
                f"As {number(quarantined)} linhas inválidas foram para a quarentena.",
                f"The {number(quarantined)} invalid rows went to quarantine.",
            )
        )
    elif run["error_category"] == "MIXED_BATCHES":
        st.subheader(tr("Quais lotes foram misturados?", "Which batches were mixed?"), anchor=False)
        render_table(
            [tr("Lote", "Batch"), tr("Conjuntos", "Datasets")],
            [
                [
                    batch[:13],
                    ", ".join(
                        localized(DATASETS[dataset], lang)
                        for dataset, found in details["batches"].items()
                        if batch in found
                    ),
                ]
                for batch in sorted({batch for found in details["batches"].values() for batch in found})
            ],
        )

    st.subheader(
        tr("Quais alertas ficaram ativos depois dela?", "Which alerts were active after it?"), anchor=False
    )
    if run["alerts"]:
        render_table(
            [
                tr("Alerta", "Alert"),
                tr("Etapa", "Stage"),
                tr("O que significa", "What it means"),
                tr("O que fazer", "What to do"),
            ],
            [
                [
                    ("warn", localized(ALERTS[alert["kind"]][0], lang)),
                    (alert["stage"] or "serving").capitalize(),
                    *(localized(text, lang) for text in ALERTS[alert["kind"]][1:]),
                ]
                for alert in run["alerts"]
            ],
        )
    else:
        st.markdown(tr("Nenhum. As etapas executadas estavam em dia.", "None. The stages that ran were up to date."))

with st.expander(tr("O que esta página não mostra", "What this page does not show")):
    st.markdown(
        tr(
            """
- **Execuções ao vivo:** o dashboard lê um registro gravado e não inicia o pipeline.
- **Envio de alertas:** eles aparecem quando o comando é executado; nada é enviado por e-mail.
- **Lentidão:** a comparação exige 5 execuções anteriores iguais, e aqui há menos.
- **Desempenho em produção:** foram poucos dados em um computador pessoal, e a primeira execução inclui a preparação do Spark.
- **Instacart e Azure:** os resultados dessas execuções estão no README e na documentação.
""",
            """
- **Live runs:** the dashboard reads a saved record and does not start the pipeline.
- **Alert delivery:** alerts appear when the command runs; nothing is sent by email.
- **Slowness:** the comparison needs 5 previous equal runs, and there are fewer here.
- **Production performance:** it was little data on a personal computer, and the first run includes Spark warm-up.
- **Instacart and Azure:** the results of those runs are in the README and the documentation.
""",
        )
    )

recorded = latest["started_at"].strftime("%d/%m/%Y" if lang == "pt_BR" else "%m/%d/%Y")
render_source(
    tr(
        f"Origem: histórico do pipeline, gravado em {recorded} com dados sintéticos (seed 42) "
        f"e PySpark {history['spark']}. Todos os valores foram medidos.",
        f"Source: pipeline history, recorded on {recorded} with synthetic data (seed 42) "
        f"and PySpark {history['spark']}. Every value was measured.",
    )
)
