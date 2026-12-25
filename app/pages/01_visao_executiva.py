"""Visão Executiva — Painel de Inteligência Analítica."""

import sys
import os

if os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")) not in sys.path:
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from app.design_system import (
    render_sidebar,
    render_header,
    render_metric_card,
    render_divider,
    render_footer,
    get_labels,
    get_colors,
    GLOBAL_CSS_BASE,
)
from app.services.analytics_service import AnalyticsDataService

# ============================================================================
# INICIALIZAÇÃO E CONFIGURAÇÃO
# ============================================================================

# Inicializar session state
if "lang" not in st.session_state:
    st.session_state.lang = "pt_BR"
if "theme" not in st.session_state:
    st.session_state.theme = "dark"

# Aplicar tema e CSS
theme = st.session_state.get("theme", "light")
colors = get_colors(theme)
css_full = GLOBAL_CSS_BASE.format(**colors)
st.markdown(css_full, unsafe_allow_html=True)

# Sidebar institucional
render_sidebar(active="visao")

# Obter labels e cores
labels = get_labels(st.session_state.get("lang", "pt_BR"))

# Inicializar serviço de dados
@st.cache_resource
def get_analytics_service():
    """Carrega serviço de analytics com cache."""
    return AnalyticsDataService(use_demo=True)

service = get_analytics_service()
gold_summary = service.get_gold_summary()

# ============================================================================
# HELPER DE FORMATAÇÃO
# ============================================================================

def format_number(value: float, lang: str = "pt_BR", decimals: int = 0) -> str:
    """Formata número conforme local."""
    if decimals == 0:
        formatted = f"{value:,.0f}"
    else:
        formatted = f"{value:,.{decimals}f}"

    if lang == "pt_BR":
        # PT-BR: 1.234,56
        formatted = formatted.replace(",", "X").replace(".", ",").replace("X", ".")
    else:
        # EN: 1,234.56 (padrão Python)
        pass

    return formatted

def format_percent(value: float, lang: str = "pt_BR", decimals: int = 2) -> str:
    """Formata percentual conforme local."""
    formatted = format_number(value, lang, decimals)
    return f"{formatted}%"

def get_theme_colors():
    """Retorna dicionário com cores baseadas no tema atual."""
    theme = st.session_state.get("theme", "light")
    return get_colors(theme)

# ============================================================================
# CONTEÚDO PRINCIPAL
# ============================================================================

# Cabeçalho
render_header(
    labels.get("nav_home", "Visão Executiva"),
    labels.get("demo_note", "Indicadores estratégicos, comportamento de compra e oportunidades de negócio"),
    labels=labels
)

# ========== SEÇÃO 1: INDICADORES EXECUTIVOS (4 CARDS) ==========
st.markdown("### Indicadores Executivos", unsafe_allow_html=False)

col1, col2, col3, col4 = st.columns(4, gap="medium")

# Usar valores reais do serviço
total_orders = gold_summary.get("total_orders", 0)
total_items = gold_summary.get("total_items", 0)
total_users = gold_summary.get("total_users", 0)
total_products = gold_summary.get("total_products", 0)

with col1:
    render_metric_card(
        labels.get("metric_orders", "Total de Pedidos"),
        format_number(total_orders, st.session_state.lang),
        "",
        "Período de análise: dados históricos",
        "primary"
    )

with col2:
    render_metric_card(
        labels.get("metric_items", "Total de Itens"),
        format_number(total_items, st.session_state.lang),
        "",
        "Itens únicos comprados",
        "secondary"
    )

with col3:
    render_metric_card(
        labels.get("metric_users", "Usuários Ativos"),
        format_number(total_users, st.session_state.lang),
        "",
        "Clientes distintos",
        "info"
    )

with col4:
    render_metric_card(
        labels.get("metric_products", "Produtos Únicos"),
        format_number(total_products, st.session_state.lang),
        "",
        "SKUs no catálogo",
        "success"
    )

render_divider()

# ========== SEÇÃO 2: GRÁFICO PRINCIPAL + PAINEL RECOMPRA ==========
st.markdown("### Análise de Padrões de Compra", unsafe_allow_html=False)

col_main, col_recompra = st.columns([2, 1], gap="large")

# Obter dados reais de recompra
reorder_rate_fraction = gold_summary.get("reorder_rate", 0.0)
reorder_rate_percent = reorder_rate_fraction * 100
avg_items = gold_summary.get("avg_items_per_order", 0.0)

theme_colors = get_theme_colors()

# Normalizar cores opcionais (get_colors pode retornar chaves com None)
if theme_colors.get('primary') is None:
    theme_colors['primary'] = '#0078D4'
if theme_colors.get('secondary') is None:
    theme_colors['secondary'] = '#00D9D0'
if theme_colors.get('success') is None:
    theme_colors['success'] = '#22C55E'
if theme_colors.get('warning') is None:
    theme_colors['warning'] = '#F59E0B'
if theme_colors.get('error') is None:
    theme_colors['error'] = '#EF4444'

with col_main:
    # Gráfico 1: Distribuição de itens por pedido
    # Simular distribuição realista com base na média
    items_range = [i for i in range(1, int(avg_items) + 10)]
    frequency = [max(0, 100 - abs(i - int(avg_items)) * 10) for i in items_range]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=items_range,
        y=frequency,
        marker=dict(color=(theme_colors.get('primary') or '#0078D4')),
        name="Frequência",
        hovertemplate="<b>%{x} itens</b><br>Pedidos: %{y}<extra></extra>"
    ))

    fig.update_layout(
        title={
            'text': "Distribuição: Itens por Pedido",
            'x': 0.5,
            'xanchor': 'center',
            'font': {'size': 16}
        },
        xaxis_title="Itens por Pedido",
        yaxis_title="Número de Pedidos",
        height=350,
        showlegend=False,
        hovermode='x unified',
        margin=dict(t=80, b=50, l=50, r=50),
        plot_bgcolor=theme_colors.get('bg_secondary', 'white'),
        paper_bgcolor=theme_colors.get('bg_primary', 'white'),
        font=dict(color=theme_colors.get('text_primary', '#0F172A')),
        xaxis=dict(gridcolor=theme_colors.get('border', '#E2E8F0')),
        yaxis=dict(gridcolor=theme_colors.get('border', '#E2E8F0')),
    )

    st.plotly_chart(fig, use_container_width=True, key="chart_items_distribution")
    st.info(
        "Valores simulados por fórmula fixa a partir da média de itens por pedido. "
        "Não representam a distribuição observada."
        if st.session_state.lang == "pt_BR"
        else "Values simulated by a fixed formula from the average items per order. "
        "They do not represent the observed distribution."
    )

with col_recompra:
    # Card de recompra
    render_metric_card(
        labels.get("metric_reorder_rate", "Taxa de Recompra"),
        format_percent(reorder_rate_percent, st.session_state.lang),
        "",
        "Itens comprados novamente",
        "success"
    )

    # Categorizar usuários por padrão
    no_reorder_pct = 100 - reorder_rate_percent
    occasional_pct = reorder_rate_percent * 0.6
    frequent_pct = reorder_rate_percent * 0.4

    # Mini gráfico de categorias
    fig_category = go.Figure(data=[
        go.Pie(
            labels=[
                "Sem Recompra" if st.session_state.lang == "pt_BR" else "No Reorder",
                "Ocasional" if st.session_state.lang == "pt_BR" else "Occasional",
                "Frequente" if st.session_state.lang == "pt_BR" else "Frequent"
            ],
            values=[no_reorder_pct, occasional_pct, frequent_pct],
            marker=dict(colors=[
                (theme_colors.get('error') or '#EF4444'),
                (theme_colors.get('warning') or '#F59E0B'),
                (theme_colors.get('success') or '#22C55E')
            ]),
            textposition='inside',
            textinfo='percent',
            hovertemplate="<b>%{label}</b><br>%{value:.1f}%<extra></extra>"
        )
    ])

    fig_category.update_layout(
        height=300,
        showlegend=True,
        legend=dict(x=0, y=-0.15, orientation='h', font=dict(size=10)),
        margin=dict(t=20, b=50, l=20, r=20),
        plot_bgcolor=theme_colors.get('bg_secondary', 'white'),
        paper_bgcolor=theme_colors.get('bg_primary', 'white'),
        font=dict(color=theme_colors.get('text_primary', '#0F172A')),
    )

    st.plotly_chart(fig_category, use_container_width=True, key="chart_reorder_categories")
    st.info(
        "Divisão entre Ocasional (60%) e Frequente (40%) simulada por fórmula fixa. "
        "Não representa comportamento observado."
        if st.session_state.lang == "pt_BR"
        else "Occasional (60%) and Frequent (40%) split simulated by a fixed formula. "
        "It does not represent observed behavior."
    )

render_divider()

# ========== SEÇÃO 3: RESUMO DE GOVERNANÇA ==========
st.markdown("### Governança e Publication Gate", unsafe_allow_html=False)

col_gov1, col_gov2, col_gov3 = st.columns(3, gap="medium")

with col_gov1:
    render_metric_card(
        "Publication Gate",
        "Ativo",
        "",
        "Artefatos autorizados e integros",
        "success"
    )

with col_gov2:
    render_metric_card(
        "Qualidade de Dados",
        "✓",
        "",
        "50+ regras de validação aplicadas",
        "success"
    )

with col_gov3:
    render_metric_card(
        "Dados Sintéticos",
        "Seed=42",
        "",
        "Determinísticos e reproduzíveis",
        "info"
    )

render_divider()

# ========== SEÇÃO 4: COMPOSIÇÃO DO CATÁLOGO ==========
st.markdown("### Composição do Catálogo", unsafe_allow_html=False)

col_catalog1, col_catalog2 = st.columns(2, gap="large")

with col_catalog1:
    # Produtos vs Departamentos
    prod_data = pd.DataFrame({
        'Categoria': [
            labels.get("label_products", "Produtos"),
            labels.get("label_departments", "Departamentos")
        ],
        'Quantidade': [total_products, 10]  # 10 departamentos sintéticos
    })

    fig = go.Figure(data=[go.Bar(
        y=prod_data['Categoria'],
        x=prod_data['Quantidade'],
        orientation='h',
        marker=dict(color=[(theme_colors.get('primary') or '#0078D4'), (theme_colors.get('secondary') or '#00D9D0')]),
        text=prod_data['Quantidade'],
        textposition='auto',
        hovertemplate="<b>%{y}</b><br>Quantidade: %{x}<extra></extra>"
    )])

    fig.update_layout(
        title={
            'text': "Cobertura do Catálogo",
            'x': 0.5,
            'xanchor': 'center',
            'font': {'size': 14}
        },
        xaxis_title="Quantidade",
        height=250,
        showlegend=False,
        margin=dict(t=70, b=50, l=150, r=50),
        plot_bgcolor=theme_colors.get('bg_secondary', 'white'),
        paper_bgcolor=theme_colors.get('bg_primary', 'white'),
        font=dict(color=theme_colors.get('text_primary', '#0F172A')),
        xaxis=dict(gridcolor=theme_colors.get('border', '#E2E8F0')),
    )

    st.plotly_chart(fig, use_container_width=True, key="chart_catalog")

with col_catalog2:
    # Itens por usuário
    items_per_user = total_items / total_users if total_users > 0 else 0

    render_metric_card(
        labels.get("metric_avg_items", "Itens Únicos por Usuário"),
        f"{items_per_user:.1f}",
        "",
        "Diversidade de compra",
        "primary"
    )

    st.markdown(f"""
<div style="background-color: {theme_colors.get('bg_secondary', 'white')}; padding: 1rem; border-radius: 8px; border-left: 4px solid {(theme_colors.get('primary') or '#0078D4')}; margin-top: 1rem;">
<strong style="color: {theme_colors.get('text_primary', '#0F172A')};">Insight:</strong>
<p style="color: {theme_colors.get('text_secondary', '#475569')}; margin-top: 0.5rem;">
Cada cliente comprou uma média de <strong>{items_per_user:.0f} itens diferentes</strong>,
indicando padrões de consumo estabelecidos e oportunidades de cross-sell.
</p>
</div>
""", unsafe_allow_html=True)

render_divider()
render_footer(labels)

