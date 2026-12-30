"""Visão Executiva: volume, recompra e concentração nos dados sintéticos."""

import os
import statistics
import sys

if os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")) not in sys.path:
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import streamlit as st

from app.design_system import (
    get_labels,
    render_answer,
    render_bar_chart,
    render_metrics,
    render_page_intro,
    render_source,
    render_table,
    tr,
)
from app.presentation import format_number
from app.services.analytics_service import AnalyticsDataService

TOP_PRODUCTS = 5
BAND = 5  # itens por faixa do gráfico


@st.cache_resource
def get_analytics_service():
    return AnalyticsDataService(use_demo=True)


lang = st.session_state.get("lang", "pt_BR")
labels = get_labels(lang)
service = get_analytics_service()
summary = service.get_gold_summary()
orders = service.get_orders_snapshot()
products = service.get_products_snapshot()


def number(value: float, decimals: int = 0) -> str:
    return format_number(value, lang, decimals)


total_orders = summary["total_orders"]
total_items = summary["total_items"]
reorder_rate = f"{number(summary['reorder_rate'] * 100, 2)}%"
basket_sizes = [order["item_count"] for order in orders if order["items_available"]]

render_page_intro(
    labels["nav_overview"],
    tr(
        "Resume o volume de pedidos, a recompra e a concentração de produtos.",
        "Summarizes order volume, reorders and product concentration.",
    ),
    tr(
        f"{reorder_rate} dos itens são recompras: {number(summary['reordered_items'])} de "
        f"{number(total_items)}. A marcação segue o histórico de cada usuário nos dados sintéticos "
        "e não descreve clientes reais.",
        f"{reorder_rate} of items are reorders: {number(summary['reordered_items'])} of "
        f"{number(total_items)}. The flag follows each user's history in the synthetic data and "
        "does not describe real customers.",
    ),
)

without_items = len(orders) - len(basket_sizes)
render_metrics(
    [
        (
            labels["metric_orders"],
            number(total_orders),
            tr(
                f"Pedidos. Exclui {without_items} de teste, sem itens.",
                f"Orders. Excludes {without_items} test orders without items.",
            ),
        ),
        (
            labels["metric_items"],
            number(total_items),
            tr("Itens. Um por produto em cada pedido.", "Items. One per product in each order."),
        ),
        (
            labels["metric_reorder_rate"],
            reorder_rate,
            tr("% dos itens, não dos clientes.", "% of items, not of customers."),
        ),
        (
            labels["metric_items_per_order"],
            number(summary["avg_items_per_order"], 1),
            tr("Itens. Média por pedido com itens.", "Items. Average per order with items."),
        ),
    ]
)

sizes, concentration = st.columns(2)

with sizes:
    st.header(tr("Quantos itens cada pedido tem?", "How many items does each order have?"), anchor=False)
    ranges = [(start, start + BAND - 1) for start in range(1, max(basket_sizes) + 1, BAND)]
    counts = [sum(low <= size <= high for size in basket_sizes) for low, high in ranges]
    render_answer(
        tr(
            f"Metade dos pedidos tem até {number(statistics.median(basket_sizes))} itens. "
            f"O menor tem {min(basket_sizes)} e o maior, {max(basket_sizes)}.",
            f"Half of the orders have up to {number(statistics.median(basket_sizes))} items. "
            f"The smallest has {min(basket_sizes)} and the largest, {max(basket_sizes)}.",
        )
    )
    render_bar_chart(
        [f"{low}–{high}" for low, high in ranges],
        counts,
        x_title=tr("Itens por pedido", "Items per order"),
        y_title=tr("Pedidos", "Orders"),
        texts=[number(count) for count in counts],
        key="chart_basket_sizes",
    )

with concentration:
    st.header(
        tr("As compras se concentram em poucos produtos?", "Are purchases concentrated in few products?"),
        anchor=False,
    )
    ranked = sorted(products, key=lambda item: item["total_orders"], reverse=True)
    top = ranked[:TOP_PRODUCTS]
    share = sum(item["total_orders"] for item in top) / total_items * 100
    average = total_items / len(products)
    render_answer(
        tr(
            f"Pouco. Os {TOP_PRODUCTS} mais comprados somam {number(share, 1)}% dos itens; com "
            f"{len(products)} produtos em proporções iguais, somariam "
            f"{number(TOP_PRODUCTS / len(products) * 100, 1)}%.",
            f"Slightly. The top {TOP_PRODUCTS} account for {number(share, 1)}% of items; with "
            f"{len(products)} products in equal shares, they would account for "
            f"{number(TOP_PRODUCTS / len(products) * 100, 1)}%.",
        )
    )
    render_bar_chart(
        [item["product_name"] for item in top],
        [item["total_orders"] for item in top],
        x_title=tr("Itens em pedidos", "Items in orders"),
        y_title="",
        texts=[number(item["total_orders"]) for item in top],
        key="chart_top_products",
        horizontal=True,
        reference=(
            average,
            tr(f"Média por produto: {number(average, 1)}", f"Average per product: {number(average, 1)}"),
        ),
    )

with st.expander(tr("Ver outros totais", "See other totals")):
    departments = {item["department_id"] for item in products}
    render_table(
        [tr("Indicador", "Indicator"), tr("Valor", "Value")],
        [
            [tr("Usuários com pedidos", "Users with orders"), number(summary["total_users"])],
            [tr("Produtos comprados", "Purchased products"), number(summary["total_products"])],
            [tr("Departamentos no catálogo", "Departments in the catalog"), number(len(departments))],
            [
                tr("Itens por usuário, em média", "Items per user, on average"),
                number(total_items / summary["total_users"], 1),
            ],
        ],
    )

render_source(
    tr(
        "Origem: gerador da demonstração (seed 42), todos os pedidos gerados. "
        "Taxas e médias calculadas a partir dos itens.",
        "Source: demo generator (seed 42), all generated orders. "
        "Rates and averages are computed from the items.",
    )
)
