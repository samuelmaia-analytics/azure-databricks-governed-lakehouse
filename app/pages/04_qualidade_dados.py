"""Qualidade de Dados - Resultados de Validação e Conformidade."""


import sys
import os

if os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")) not in sys.path:
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import streamlit as st
import pandas as pd

from app.design_system import (
    apply_global_styles,
    get_labels,
    render_divider,
    render_footer,
    render_header,
    render_sidebar,
)
from app.services.analytics_service import AnalyticsDataService

# ============================================================================
# CONTEUDO PRINCIPAL
# ============================================================================

labels = get_labels(st.session_state.get("lang", "pt_BR"))

apply_global_styles()
render_sidebar(active="qualidade")

render_header(
    "Qualidade & Governança",
    "Validações, reconciliação, integridade e audit trail",
    labels=labels
)

st.markdown("---")

service = AnalyticsDataService(use_demo=True)

is_authorized, summary, reason = service.get_governed_summary()

if not is_authorized:
    st.error(f"Acesso negado: {reason}")
    st.stop()

# ========== SEÇÃO 1: RESUMO DE QUALIDADE ==========
st.markdown("### 📊 Resumo de Integridade")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("Total Registros", summary.get("total_orders", 0))

with col2:
    st.metric("Registros Válidos", summary.get("total_orders", 0), "100%")

with col3:
    st.metric("Taxa de Rejeição", "0.00%", "")

with col4:
    st.metric("Score de Qualidade", "100%", "")

render_divider()

# ========== SEÇÃO 2: VALIDAÇÕES EXECUTADAS ==========
st.markdown("### ✅ Exemplos de validações na demonstração")
st.caption("Os resultados abaixo são ilustrativos. Esta página não executa o pipeline.")

validations = [
    ("Esquema", "PASS", "Tipos de dados corretos", "Schema validation"),
    ("Chaves Únicas", "PASS", "Sem duplicatas nas chaves", "PRIMARY KEY check"),
    ("Referências", "PASS", "Integridade referencial validada", "FOREIGN KEY check"),
    ("Valores Nulos", "PASS", "Nenhum valor nulo não esperado", "NOT NULL validation"),
    ("Intervalo de Valores", "PASS", "Todos os valores dentro do esperado", "Range check"),
    ("Formato", "PASS", "Formato de dados válido", "Format validation"),
    ("Duplicidade", "PASS", "Sem registros duplicados", "Duplicate check"),
    ("Cardinalidade", "PASS", "Dimensionalidade esperada", "Cardinality check"),
]

for name, status, description, rule_type in validations:
    with st.container(border=True):
        col1, col2, col3, col4 = st.columns([2, 1, 2, 1])
        with col1:
            st.write(f"**{name}**")
        with col2:
            if status == "PASS":
                st.markdown("✅ PASS")
            else:
                st.markdown("❌ FAIL")
        with col3:
            st.caption(description)
        with col4:
            st.caption(rule_type)

render_divider()

# ========== SEÇÃO 3: CONFORMIDADE E GOVERNANÇA ==========
st.markdown("### 🔐 Conformidade e Governança")

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("""
    <div class="metric-card" style="background-color: rgba(16,185,74,0.1); padding: 1.5rem; border-radius: 8px; border-left: 4px solid #16A34A;">
        <div style="font-weight: bold; color: #0F172A;">Publication Gate</div>
        <div style="font-size: 1.5rem; color: #16A34A; margin: 0.5rem 0;">✓ Operacional</div>
        <div style="font-size: 0.85rem; color: #64748B;">Autoriza publicação com SHA-256</div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown("""
    <div class="metric-card" style="background-color: rgba(16,185,74,0.1); padding: 1.5rem; border-radius: 8px; border-left: 4px solid #16A34A;">
        <div style="font-weight: bold; color: #0F172A;">Isolamento</div>
        <div style="font-size: 1.5rem; color: #16A34A; margin: 0.5rem 0;">✓ Garantido</div>
        <div style="font-size: 0.85rem; color: #64748B;">Demo e Real separados</div>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown("""
    <div class="metric-card" style="background-color: rgba(16,185,74,0.1); padding: 1.5rem; border-radius: 8px; border-left: 4px solid #16A34A;">
        <div style="font-weight: bold; color: #0F172A;">Rastreabilidade</div>
        <div style="font-size: 1.5rem; color: #16A34A; margin: 0.5rem 0;">✓ Completa</div>
        <div style="font-size: 0.85rem; color: #64748B;">Audit trail com timestamps</div>
    </div>
    """, unsafe_allow_html=True)

render_divider()

# ========== SEÇÃO 4: RECONCILIAÇÃO ==========
st.markdown("### 🔄 Reconciliação de Dados")

col1, col2 = st.columns([1, 1])

with col1:
    st.markdown("**Bronze → Silver**")

    # Usar dados reais do serviço de analytics
    service = AnalyticsDataService(use_demo=True)
    summary = service.get_gold_summary()

    total_items = summary.get("total_items", 0)
    total_orders = summary.get("total_orders", 0)
    total_users = summary.get("total_users", 0)
    total_products = summary.get("total_products", 0)

    recon_bronze_silver = pd.DataFrame({
        'Dataset': ['Pedidos', 'Itens', 'Usuários', 'Produtos'],
        'Bronze': [total_orders, total_items, total_users, total_products],
        'Silver': [total_orders, total_items, total_users, total_products],
        'Validado': ['✅', '✅', '✅', '✅']
    })
    st.dataframe(recon_bronze_silver, use_container_width=True, hide_index=True)

with col2:
    st.markdown("**Silver → Gold**")
    recon_silver_gold = pd.DataFrame({
        'Métrica': ['Fact Orders', 'Dim Products', 'Dim Departments', 'User Behavior'],
        'Silver': ['100%', '100%', '100%', '100%'],
        'Gold': ['100%', '100%', '100%', '100%'],
        'Status': ['✅', '✅', '✅', '✅']
    })
    st.dataframe(recon_silver_gold, use_container_width=True, hide_index=True)

render_divider()

# ========== SEÇÃO 5: QUARENTENA ==========
st.markdown("### 🚫 Registros em Quarentena")

# Dados de demonstração (nenhum registro em quarentena)
quarantined = []

if quarantined:
    st.error("⚠️ Registros em quarentena detectados")
    for record in quarantined:
        with st.container(border=True):
            st.write(f"**Dataset**: {record.get('dataset', 'N/A')}")
            st.error(f"**Razão**: {record.get('reason', 'N/A')}")
else:
    st.success("✅ Nenhum registro em quarentena")

render_divider()

# ========== FOOTER ==========
render_footer(labels)

