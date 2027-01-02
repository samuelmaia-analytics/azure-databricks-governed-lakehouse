"""Publication Gate: decisão, motivo e consequência para cada conjunto."""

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
from app.presentation import (
    DATASETS,
    format_number,
    gate_reason,
    localized,
    publication_status,
)
from app.services.analytics_service import AnalyticsDataService
from app.services.demo_quality import demo_datasets, evaluate_quality, simulate_failures
from src.quality.publication_gate import DEFAULT_POLICY

lang = st.session_state.get("lang", "pt_BR")
labels = get_labels(lang)


@st.cache_resource
def get_decisions():
    datasets = demo_datasets()
    return evaluate_quality(datasets).decisions, simulate_failures(datasets)


@st.cache_resource
def get_analytics_service():
    return AnalyticsDataService(use_demo=True)


def number(value: float, decimals: int = 0) -> str:
    return format_number(value, lang, decimals)


def consequence(decision) -> str:
    if decision.status.value == "APPROVED":
        return tr("Pode seguir para a Silver", "Can move on to Silver")
    if decision.invalid_rows:
        return tr(
            "Nada é gravado na Silver; as linhas inválidas vão para a quarentena",
            "Nothing is written to Silver; invalid rows go to quarantine",
        )
    return tr("Nada é gravado na Silver", "Nothing is written to Silver")


def access(accepted: bool) -> tuple[str, str]:
    if accepted:
        return "ok", tr("Liberado", "Released")
    return "error", tr("Recusado", "Refused")


decisions, simulated = get_decisions()
approved = sum(decision.status.value == "APPROVED" for decision in decisions.values())

render_page_intro(
    labels["nav_gate"],
    tr(
        "Decide, a partir das verificações de qualidade, se um conjunto pode sair da Bronze para a Silver.",
        "Uses the quality checks to decide whether a dataset can move from Bronze to Silver.",
    ),
    tr(
        f"{approved} de {len(decisions)} conjuntos desta demonstração foram aprovados. "
        "Se um deles não fosse, nenhum seria gravado na Silver.",
        f"{approved} of {len(decisions)} datasets in this demo were approved. "
        "If any of them were not, none would be written to Silver.",
    ),
)

columns = [tr("Decisão", "Decision"), tr("Motivo", "Reason"), tr("Consequência", "Consequence")]
decided, failures, integrity = st.tabs(
    [
        tr("Decisão", "Decision"),
        tr("Falhas simuladas", "Simulated failures"),
        tr("Integridade", "Integrity"),
    ]
)

with decided:
    st.header(tr("O que o Gate decidiu?", "What did the Gate decide?"), anchor=False)
    render_table(
        [tr("Conjunto", "Dataset"), *columns],
        [
            [
                localized(DATASETS[dataset], lang),
                publication_status(decision.status.value, lang),
                gate_reason(decision.reason, lang),
                consequence(decision),
            ]
            for dataset, decision in decisions.items()
        ],
    )

with failures:
    st.header(tr("E se os dados tivessem falhas?", "What if the data had failures?"), anchor=False)
    st.markdown(
        tr(
            "Simulação: cada falha foi colocada em uma cópia dos dados, e a decisão veio da mesma função do pipeline.",
            "Simulation: each failure was added to a copy of the data, and the decision came from the same pipeline function.",
        )
    )
    scenarios = {
        "one_invalid_hour": tr("1 pedido com hora 25", "1 order with hour 25"),
        "ten_invalid_hours": tr("10 pedidos com hora 25", "10 orders with hour 25"),
        "repeated_item": tr("1 produto repetido em um pedido", "1 product repeated in an order"),
    }
    render_table(
        [tr("Falha simulada", "Simulated failure"), *columns],
        [
            [
                text,
                publication_status(simulated[name].status.value, lang),
                gate_reason(simulated[name].reason, lang),
                consequence(simulated[name]),
            ]
            for name, text in scenarios.items()
        ],
    )

    with st.expander(tr("Ver os critérios da decisão", "See the decision criteria")):
        limit = f"{number(DEFAULT_POLICY.max_error_rate * 100, 2)}%"
        render_table(
            [tr("Situação", "Condition"), columns[0]],
            [
                [
                    tr("Nenhuma falha e nenhum aviso", "No failures and no warnings"),
                    publication_status("APPROVED", lang),
                ],
                [
                    tr(
                        f"Linhas com erro até {limit}, avisos ou conjunto vazio",
                        f"Rows with errors up to {limit}, warnings or an empty dataset",
                    ),
                    publication_status("NEEDS_REVIEW", lang),
                ],
                [
                    tr(
                        f"Linhas com erro acima de {limit}, chave repetida ou referência inexistente",
                        f"Rows with errors above {limit}, duplicate key or missing reference",
                    ),
                    publication_status("BLOCKED", lang),
                ],
            ],
        )

service = get_analytics_service()
authorized, summary, _ = service.get_governed_summary()
altered_accepted, _, _ = service.governed_serving.get_artifact(
    "gold_summary_demo", {**summary, "total_items": summary["total_items"] + 1}
)

with integrity:
    st.header(
        tr("O conteúdo publicado foi alterado?", "Was the published content changed?"), anchor=False
    )
    st.markdown(
        tr(
            "No consumo, um segundo controle compara o SHA-256 do conteúdo com o registrado na publicação.",
            "At consumption, a second control compares the SHA-256 of the content with the one recorded at publication.",
        )
    )
    render_table(
        [tr("Conteúdo", "Content"), tr("Acesso", "Access")],
        [
            [tr("Resumo publicado, sem alteração", "Published summary, unchanged"), access(authorized)],
            [
                tr("Simulação: mesmo resumo com 1 item a mais", "Simulation: same summary with 1 extra item"),
                access(altered_accepted),
            ],
        ],
    )

    if authorized:
        with st.expander(tr("Ver os valores liberados", "See the released values")):
            render_metrics(
                [
                    (
                        labels["metric_orders"],
                        number(summary["total_orders"]),
                        tr("Pedidos com itens conhecidos.", "Orders with known items."),
                    ),
                    (
                        labels["metric_items"],
                        number(summary["total_items"]),
                        tr("Itens. Um por produto em cada pedido.", "Items. One per product in each order."),
                    ),
                    (
                        labels["metric_reorder_rate"],
                        f"{number(summary['reorder_rate'] * 100, 2)}%",
                        tr("% dos itens, não dos clientes.", "% of items, not of customers."),
                    ),
                    (
                        labels["metric_items_per_order"],
                        number(summary["avg_items_per_order"], 1),
                        tr("Itens. Média por pedido com itens.", "Items. Average per order with items."),
                    ),
                ]
            )

render_source(
    tr(
        "Origem: gerador da demonstração (seed 42) e regras de decisão em src/quality.",
        "Source: demo generator (seed 42) and decision rules in src/quality.",
    )
)
