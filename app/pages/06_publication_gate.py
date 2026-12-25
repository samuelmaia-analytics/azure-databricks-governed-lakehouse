"""Publication Gate - Governança de artefatos publicados."""

from __future__ import annotations

import os
import sys
from datetime import datetime

if os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")) not in sys.path:
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import streamlit as st

from app.design_system import (
    apply_global_styles,
    get_labels,
    render_dark_table,
    render_divider,
    render_footer,
    render_header,
    render_kpi_card,
    render_section_title,
    render_sidebar,
    status_badge,
)
from app.services.analytics_service import AnalyticsDataService


def _parse_dt(value) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        # formatos tolerados: ISO, ou strings já legíveis
        try:
            return datetime.fromisoformat(value.replace('Z', '+00:00'))
        except Exception:
            return None
    return None


labels = get_labels(st.session_state.get("lang", "pt_BR"))

apply_global_styles()
render_sidebar(active="gate")

service = AnalyticsDataService(use_demo=True)

manifests = service.get_manifests_all()
blocked = service.get_blocked_artifacts()

updated_at = None
for m in manifests or []:
    dt = _parse_dt(m.get("created_at"))
    if dt and (updated_at is None or dt > updated_at):
        updated_at = dt

render_header(
    labels.get("publication_gate", "Publication Gate"),
    labels.get("publication_gate_subtitle", "Autorização e integridade de artefatos governados"),
    labels=labels,
    data_updated_at=updated_at,
)

render_section_title(
    labels.get("artifacts", "Artefatos"),
    labels.get("artifacts_subtitle", "Manifests, bloqueios e autorização de consumo"),
)

col1, col2, col3, col4 = st.columns(4)
with col1:
    render_kpi_card(title=labels.get("total_artifacts", "Total"),
                    value=str(len(manifests or [])), icon="catalog", delta_text="")
with col2:
    render_kpi_card(title=labels.get("blocked", "Bloqueados"),
                    value=str(len(blocked or [])), icon="gate", delta_text="")
with col3:
    is_authorized, summary, reason = service.get_governed_summary()
    render_kpi_card(title=labels.get("access", "Acesso"),
                    value="Autorizado" if is_authorized else "Bloqueado",
                    icon="gate", delta_text="")
with col4:
    render_kpi_card(title=labels.get("integrity", "Integridade"),
                    value="SHA-256", icon="quality", delta_text="")

render_divider()

st.markdown(f"### {labels.get('manifests', 'Manifests de artefatos')}")

if not manifests:
    st.info(labels.get("no_manifests", "Nenhum manifesto registrado."))
else:
    rows = []
    for m in manifests:
        pub = str(m.get("publication_status", ""))
        if pub == "APPROVED":
            badge = "APPROVED"
        elif pub == "BLOCKED":
            badge = "BLOCKED"
        else:
            badge = "NEEDS_REVIEW"

        sha = str(m.get("sha256", ""))
        sha_short = (sha[:16] + "…") if sha else ""
        rows.append(
            [
                str(m.get("artifact_id", "")),
                str(m.get("artifact_type", "")),
                f"v{m.get('version', '')}",
                str(m.get("source", "")),
                badge,
                sha_short,
            ]
        )

    render_dark_table(["Artefato", "Tipo", "Versão", "Origem", "Status", "SHA-256"], rows)

    with st.expander(labels.get("details", "Detalhes"), expanded=False):
        for m in manifests:
            status = str(m.get("publication_status", "NEEDS_REVIEW"))
            if status == "APPROVED":
                pill = status_badge("success", status)
            elif status == "BLOCKED":
                pill = status_badge("danger", status)
            else:
                pill = status_badge("warning", status)

            st.markdown(
                f"<div class='ds-panel' style='display:flex;justify-content:space-between;align-items:center'>"
                f"<div><strong>{m.get('artifact_id','')}</strong><div style='color:#B8C8DC;font-size:12px'>"
                f"{m.get('artifact_type','')} • v{m.get('version','')} • {m.get('source','')}"
                f"</div></div><div>{pill}</div></div>",
                unsafe_allow_html=True,
            )
            if m.get("publication_reason"):
                st.warning(f"{labels.get('reason','Razão')}: {m.get('publication_reason')}")
            st.code(str(m.get("sha256", "")), language="text")

render_divider()

st.markdown(f"### {labels.get('blocked_artifacts', 'Artefatos bloqueados')}")
if not blocked:
    st.success(labels.get("no_blocked", "Nenhum artefato bloqueado."))
else:
    rows = []
    for b in blocked:
        rows.append([
            str(b.get("artifact_id", "")),
            str(b.get("publication_reason", "")),
            str(b.get("created_at", "")),
        ])
    render_dark_table(["Artefato", "Razão", "Bloqueado em"], rows)

render_divider()

st.markdown(f"### {labels.get('access_control', 'Controle de acesso')}")

col_a, col_b = st.columns([1, 2])
with col_a:
    st.markdown(status_badge("success", "Autorizado") if is_authorized else status_badge("danger", "Bloqueado"), unsafe_allow_html=True)
with col_b:
    st.markdown(f"**{labels.get('reason','Razão')}**: {reason}")

if is_authorized and isinstance(summary, dict):
    st.markdown(f"#### {labels.get('authorized_metrics', 'Métricas autorizadas')}")
    # A origem entrega a taxa como fração (0 a 1).
    reorder_rate = f"{summary.get('reorder_rate', 0):.2%}"
    if st.session_state.lang == "pt_BR":
        reorder_rate = reorder_rate.replace(".", ",")
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card(title=labels.get("orders", "Pedidos"),
                        value=str(summary.get("total_orders", 0)), icon="catalog", delta_text="")
    with c2:
        render_kpi_card(title=labels.get("items", "Itens"),
                        value=str(summary.get("total_items", 0)), icon="catalog", delta_text="")
    with c3:
        render_kpi_card(title=labels.get("reorder_rate", "Taxa de recompra"),
                        value=reorder_rate, icon="quality", delta_text="")
    with c4:
        render_kpi_card(title=labels.get("users", "Usuários"),
                        value=str(summary.get("total_users", 0)), icon="info", delta_text="")

render_divider()

with st.expander(labels.get("policy", "Política de publicação"), expanded=False):
    render_dark_table(
        ["Critério", "Descrição"],
        [
            ["Integridade", "SHA-256 validado"],
            ["Qualidade", "Regras e limiares do motor de qualidade"],
            ["Completude", "Sem registros vazios críticos"],
            ["Autorização", "APPROVED para consumo"],
        ],
    )

render_footer(labels)
