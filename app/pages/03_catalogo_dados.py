"""Catálogo de Dados - Metadados e governança de artefatos."""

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
        try:
            return datetime.fromisoformat(value.replace('Z', '+00:00'))
        except Exception:
            return None
    return None


labels = get_labels(st.session_state.get("lang", "pt_BR"))

apply_global_styles()
render_sidebar(active="catalogo")

service = AnalyticsDataService(use_demo=True)
manifests = service.get_manifests_all() or []

updated_at = None
for m in manifests:
    dt = _parse_dt(m.get("created_at"))
    if dt and (updated_at is None or dt > updated_at):
        updated_at = dt

render_header(
    labels.get("catalog", "Catálogo de Dados"),
    labels.get("catalog_subtitle", "Metadados, linhagem, contratos e governança"),
    labels=labels,
    data_updated_at=updated_at,
)

render_section_title(
    labels.get("catalog_overview", "Visão geral"),
    labels.get("catalog_overview_subtitle", "Resumo do catálogo e filtros"),
)

if not manifests:
    st.info(labels.get("no_artifacts", "Nenhum artefato registrado no catálogo."))
    render_footer(labels)
    raise SystemExit(0)

total = len(manifests)
approved = len([m for m in manifests if m.get("publication_status") == "APPROVED"])
blocked = len([m for m in manifests if m.get("publication_status") == "BLOCKED"])
needs_review = len([m for m in manifests if m.get("publication_status") == "NEEDS_REVIEW"])

col1, col2, col3, col4 = st.columns(4)
with col1:
    render_kpi_card(title=labels.get("total_artifacts", "Total de artefatos"),
                    value=str(total), icon="catalog", delta_text="")
with col2:
    pct = f"{int((approved / total) * 100)}%" if total else "0%"
    render_kpi_card(title=labels.get("approved", "Aprovados"),
                    value=f"{approved} ({pct})", icon="gate", delta_text="")
with col3:
    render_kpi_card(title=labels.get("blocked", "Bloqueados"),
                    value=str(blocked), icon="gate", delta_text="")
with col4:
    render_kpi_card(title=labels.get("needs_review", "Em revisão"),
                    value=str(needs_review), icon="quality", delta_text="")

render_divider()

st.markdown(f"### {labels.get('filters', 'Filtros')}")

colf1, colf2 = st.columns([2, 1])
with colf1:
    status_filter = st.multiselect(
        labels.get("filter_status", "Filtrar por status"),
        ["APPROVED", "BLOCKED", "NEEDS_REVIEW"],
        default=["APPROVED"],
        key="catalog_status_filter",
    )
with colf2:
    types = sorted({m.get("artifact_type", "") for m in manifests if m.get("artifact_type")})
    artifact_type_filter = st.selectbox(
        labels.get("filter_type", "Filtrar por tipo"),
        [labels.get("all", "Todos")] + types,
        key="catalog_type_filter",
    )

filtered = manifests
if status_filter:
    filtered = [m for m in filtered if m.get("publication_status") in status_filter]
if artifact_type_filter != labels.get("all", "Todos"):
    filtered = [m for m in filtered if m.get("artifact_type") == artifact_type_filter]

render_divider()

st.markdown(f"### {labels.get('artifacts_list', 'Artefatos registrados')}")

if not filtered:
    st.info(labels.get("no_match", "Nenhum artefato corresponde aos filtros selecionados."))
else:
    rows = []
    for m in filtered:
        sha = str(m.get("sha256", ""))
        sha_short = (sha[:12] + "…") if sha else ""
        rows.append(
            [
                str(m.get("artifact_id", "")),
                str(m.get("artifact_type", "")),
                f"v{m.get('version', '')}",
                str(m.get("publication_status", "")),
                str(m.get("source", "")),
                sha_short,
                str(m.get("created_at", "")) or "",
            ]
        )

    render_dark_table(
        ["ID", "Tipo", "Versão", "Status", "Origem", "SHA-256", "Criado em"],
        rows,
    )

render_divider()

st.markdown(f"### {labels.get('artifact_details', 'Detalhes')}")

for m in manifests:
    status = str(m.get("publication_status", "NEEDS_REVIEW"))
    if status == "APPROVED":
        pill = status_badge("success", status)
    elif status == "BLOCKED":
        pill = status_badge("danger", status)
    else:
        pill = status_badge("warning", status)

    title = f"{m.get('artifact_id','')} (v{m.get('version','')})"
    with st.expander(title, expanded=False):
        st.markdown(
            f"<div class='ds-panel' style='display:flex;justify-content:space-between;align-items:center'>"
            f"<div><strong>{m.get('artifact_id','')}</strong><div style='color:#B8C8DC;font-size:12px'>"
            f"{m.get('artifact_type','')} • v{m.get('version','')} • {m.get('source','')}"
            f"</div></div><div>{pill}</div></div>",
            unsafe_allow_html=True,
        )

        if m.get("publication_reason"):
            st.markdown(status_badge("danger", f"{labels.get('blocked_reason','Razão')}: {m.get('publication_reason')}"), unsafe_allow_html=True)

        st.markdown(f"**{labels.get('sha256','SHA-256')}**")
        st.code(str(m.get("sha256", "")), language="text")

        st.markdown(f"**{labels.get('metadata','Metadados')}**")
        st.json(m)

render_footer(labels)
