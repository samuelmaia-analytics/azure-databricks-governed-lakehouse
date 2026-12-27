"""Catálogo: conjuntos e agregados da demonstração, com busca e filtro."""

import os
import sys

if os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")) not in sys.path:
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import unicodedata

import streamlit as st

from app.design_system import (
    get_labels,
    render_page_intro,
    render_source,
    render_table,
    status_text,
    tr,
)
from app.presentation import DATASETS, format_number, localized, publication_status
from app.services.analytics_service import AnalyticsDataService
from app.services.demo_quality import demo_datasets, evaluate_quality
from src.quality.checks import UNIQUENESS_CHECKS

lang = st.session_state.get("lang", "pt_BR")
labels = get_labels(lang)

DESCRIPTIONS = {
    "orders": ("Uma linha por pedido.", "One row per order."),
    "products": ("Uma linha por produto do catálogo.", "One row per catalog product."),
    "aisles": ("Uma linha por corredor.", "One row per aisle."),
    "departments": ("Uma linha por departamento.", "One row per department."),
    "order_products_prior": (
        "Uma linha por produto em cada pedido do histórico.",
        "One row per product in each prior order.",
    ),
    "order_products_train": (
        "Uma linha por produto em cada pedido de treino.",
        "One row per product in each train order.",
    ),
    "gold_summary_demo": (
        "Totais e taxas exibidos na Visão Executiva.",
        "Totals and rates shown in the Executive Overview.",
    ),
    "orders_by_eval_set_demo": (
        "Pedidos com itens, por conjunto prior ou train.",
        "Orders with items, by prior or train set.",
    ),
}
ARTIFACTS = {
    "gold_summary_demo": ("Resumo de indicadores", "Indicator summary"),
    "orders_by_eval_set_demo": ("Pedidos por conjunto", "Orders by set"),
}
COLUMNS = {
    "order_id": ("Identificador do pedido", "Order identifier"),
    "user_id": ("Identificador do usuário", "User identifier"),
    "eval_set": ("Conjunto: prior, train ou test", "Set: prior, train or test"),
    "order_number": ("Sequência do pedido para o usuário", "Order sequence for the user"),
    "order_dow": ("Dia da semana, de 0 a 6", "Day of week, 0 to 6"),
    "order_hour_of_day": ("Hora do pedido, de 0 a 23", "Order hour, 0 to 23"),
    "days_since_prior_order": ("Dias desde o pedido anterior", "Days since the prior order"),
    "product_id": ("Identificador do produto", "Product identifier"),
    "product_name": ("Nome do produto", "Product name"),
    "aisle_id": ("Identificador do corredor", "Aisle identifier"),
    "aisle": ("Nome do corredor", "Aisle name"),
    "department_id": ("Identificador do departamento", "Department identifier"),
    "department": ("Nome do departamento", "Department name"),
    "add_to_cart_order": ("Posição do produto no carrinho", "Product position in the cart"),
    "reordered": ("1 se o usuário já comprou o produto", "1 if the user bought the product before"),
}


@st.cache_resource
def get_catalog():
    datasets = demo_datasets()
    manifests = AnalyticsDataService(use_demo=True).get_manifests_all()
    return datasets, evaluate_quality(datasets).decisions, manifests


def number(value: float) -> str:
    return format_number(value, lang)


def plain(text: str) -> str:
    """Compara sem maiúsculas nem acentos."""
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def clear_filters() -> None:
    st.session_state["catalog_search"] = ""
    st.session_state["catalog_kind"] = "all"


datasets, decisions, manifests = get_catalog()
keys = {check.dataset: check.columns for check in UNIQUENESS_CHECKS}
products = datasets["products"]
departments = products["department_id"].nunique()

items = [
    {
        "id": name,
        "kind": "dataset",
        "title": localized(DATASETS[name], lang),
        "status": decisions[name].status.value,
        "search": [name, *DATASETS[name], *DESCRIPTIONS[name], *frame.columns],
    }
    for name, frame in datasets.items()
] + [
    {
        "id": manifest["artifact_id"],
        "kind": "artifact",
        "title": localized(ARTIFACTS[manifest["artifact_id"]], lang),
        "status": manifest["publication_status"],
        "manifest": manifest,
        "search": [
            manifest["artifact_id"],
            *ARTIFACTS[manifest["artifact_id"]],
            *DESCRIPTIONS[manifest["artifact_id"]],
        ],
    }
    for manifest in manifests
]

render_page_intro(
    labels["nav_catalog"],
    tr(
        "Descreve cada conjunto de dados da demonstração: conteúdo, chave, colunas e situação no Gate.",
        "Describes each dataset in the demo: content, key, columns and Gate status.",
    ),
    tr(
        f"São {len(datasets)} conjuntos e {len(manifests)} agregados publicados. O cadastro tem "
        f"{number(len(products))} produtos em {departments} departamentos.",
        f"There are {len(datasets)} datasets and {len(manifests)} published aggregates. The catalog "
        f"has {number(len(products))} products in {departments} departments.",
    ),
)

search_column, kind_column = st.columns([2, 1])
with search_column:
    search = st.text_input(
        tr("Buscar por nome, descrição ou coluna", "Search by name, description or column"),
        key="catalog_search",
        placeholder=tr("Exemplo: produto", "Example: product"),
    )
with kind_column:
    kinds = {
        "all": tr("Todos", "All"),
        "dataset": tr("Conjuntos de dados", "Datasets"),
        "artifact": tr("Agregados publicados", "Published aggregates"),
    }
    kind = st.selectbox(tr("Tipo", "Type"), list(kinds), format_func=kinds.get, key="catalog_kind")

found = [
    item
    for item in items
    if kind in ("all", item["kind"])
    and any(plain(search.strip()) in plain(text) for text in item["search"])
]

if found:
    st.caption(tr(f"Mostrando {len(found)} de {len(items)}", f"Showing {len(found)} of {len(items)}"))
else:
    st.markdown(
        tr(
            "**Nenhum item encontrado.** Tente um nome mais curto, como “pedido”, ou uma coluna, "
            "como “order_id”. Também é possível limpar a busca e o tipo.",
            "**No items found.** Try a shorter name, such as “order”, or a column, such as "
            "“order_id”. You can also clear the search and the type.",
        )
    )
    st.button(tr("Limpar filtros", "Clear filters"), on_click=clear_filters)

for item in found:
    with st.expander(f"{item['title']} · {item['id']}"):
        status = status_text(*publication_status(item["status"], lang))
        st.markdown(
            f"{localized(DESCRIPTIONS[item['id']], lang)} {tr('Situação', 'Status')}: {status}",
            unsafe_allow_html=True,
        )
        if item["kind"] == "dataset":
            frame = datasets[item["id"]]
            st.markdown(
                tr(
                    f"{number(len(frame))} linhas. Chave: {', '.join(keys[item['id']])}.",
                    f"{number(len(frame))} rows. Key: {', '.join(keys[item['id']])}.",
                )
            )
            render_table(
                [tr("Coluna", "Column"), tr("Descrição", "Description")],
                [[column, localized(COLUMNS[column], lang)] for column in frame.columns],
            )
        else:
            manifest = item["manifest"]
            render_table(
                [tr("Campo", "Field"), tr("Valor", "Value")],
                [
                    [tr("Versão", "Version"), manifest["version"]],
                    [tr("Origem", "Source"), manifest["source"]],
                    ["SHA-256", manifest["sha256"]],
                ],
            )

render_source(
    tr(
        "Origem: gerador da demonstração (seed 42). As contagens são calculadas a partir desses dados.",
        "Source: demo generator (seed 42). Counts are computed from this data.",
    )
)
