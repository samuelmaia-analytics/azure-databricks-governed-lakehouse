"""Design system corporativo (Streamlit) — Lakehouse Governado.

Objetivo: alta fidelidade visual (tema escuro) e componentes reutilizáveis.

Regras:
- Sem inventar dados: componentes são visuais; valores vêm dos serviços existentes.
- Sem dependência de imagens estáticas do dashboard: SVGs são apenas ícones/diagrama.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional, Literal

import streamlit as st
import streamlit.components.v1 as components
import html


# ============================================================================
# PALETA (obrigatória)
# ============================================================================

COLORS_LIGHT: Dict[str, str] = {
    # Base (tema claro - mantém opção, mas dark é prioridade)
    "bg": "#F1F5F9",
    "sidebar": "#FFFFFF",
    "card": "#FFFFFF",
    "surface": "#F8FAFC",
    "border": "#CBD5E1",
    "blue": "#0078D4",
    "teal": "#00D9D0",
    "text": "#0F172A",
    "text_muted": "#475569",
    "success": "#22C55E",
    "success_text": "#166534",
    "warning": "#F59E0B",
    "danger": "#EF4444",
}

COLORS_DARK: Dict[str, str] = {
    "bg": "#081322",
    "sidebar": "#0B1729",
    "card": "#102031",
    "surface": "#16283D",
    "border": "#35465C",
    "blue": "#0078D4",
    "teal": "#00D9D0",
    "text": "#F1F5F9",
    "text_muted": "#B8C8DC",
    "success": "#22C55E",
    "success_text": "#22C55E",
    "warning": "#F59E0B",
    "danger": "#EF4444",
}


# ============================================================================
# Labels (PT-BR / EN)
# ============================================================================

LABELS_PT_BR: Dict[str, str] = {
    "demo": "Demonstração",
    "synthetic": "Dados Sintéticos (seed=42)",
    "updated_at": "Atualizado em",
    "demo_mode": "Modo Demonstração",
    "executive_kpis": "Indicadores Executivos",
    "executive_kpis_sub": "Principais métricas de negócio do ambiente de demonstração.",
    "last_30_days": "Últimos 30 dias",
}

LABELS_EN: Dict[str, str] = {
    "demo": "Demo",
    "synthetic": "Synthetic Data (seed=42)",
    "updated_at": "Updated at",
    "demo_mode": "Demo Mode",
    "executive_kpis": "Executive KPIs",
    "executive_kpis_sub": "Key business metrics for the demo environment.",
    "last_30_days": "Last 30 days",
}


def get_labels(lang: str) -> Dict[str, str]:
    return LABELS_PT_BR if (lang or "pt_BR") == "pt_BR" else LABELS_EN


def get_colors(theme: str) -> Dict[str, str]:
    colors = COLORS_LIGHT if (theme or "dark") == "light" else COLORS_DARK
    # Nomes usados pelos gráficos e textos das páginas.
    return {
        **colors,
        "bg_primary": colors["card"],
        "bg_secondary": colors["card"],
        "text_primary": colors["text"],
        "text_secondary": colors["text_muted"],
    }


def _h(value) -> str:
    # Escape seguro para conteudo dinamico em HTML.
    return html.escape(str(value), quote=True)


# ============================================================================
# Assets (SVG local)
# ============================================================================

_ASSETS_DIR = Path(__file__).parent / "assets"
_ICONS_DIR = _ASSETS_DIR / "icons"
_DIAGRAMS_DIR = _ASSETS_DIR / "diagrams"


def load_svg_icon(name: str) -> str:
    """Carrega SVG local como string (sem rede)."""
    path = _ICONS_DIR / f"{name}.svg"
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return ""


def load_svg_diagram(name: str) -> str:
    path = _DIAGRAMS_DIR / f"{name}.svg"
    return path.read_text(encoding="utf-8")


# ============================================================================
# CSS / Theme
# ============================================================================

_GLOBAL_CSS = """
<style>
:root {{
  --bg: {bg};
  --sidebar: {sidebar};
  --card: {card};
  --surface: {surface};
  --border: {border};
  --blue: {blue};
  --teal: {teal};
  --text: {text};
  --text-muted: {text_muted};
  --success: {success};
  --success-text: {success_text};
  --warning: {warning};
  --danger: {danger};

  --radius-lg: 16px;
  --radius-md: 12px;
  --radius-sm: 10px;
}}

* {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, Roboto, Arial, sans-serif; }}
html, body {{ background: var(--bg) !important; }}

/* Main padding / width */
section.main > div {{ padding-top: 0.6rem; }}
.block-container {{ max-width: 100% !important; padding-left: 1.25rem; padding-right: 1.25rem; }}

/* Sidebar width ~260px */
section[data-testid="stSidebar"] {{
  width: 260px !important;
  min-width: 260px !important;
  background: var(--sidebar) !important;
  border-right: 1px solid rgba(255,255,255,0.06);
}}

/* Sidebar content spacing */
section[data-testid="stSidebar"] .block-container {{ padding-top: 1rem; }}

/* Remove default multipage nav (quando aparecer) */
[data-testid="stSidebarNav"] {{ display: none; }}

/* Links */
a, a:visited {{ color: var(--text-muted); text-decoration: none; }}
a:hover {{ color: var(--text); }}

/* Header */
.ds-header {{
  position: relative;
  overflow: hidden;
  border-radius: var(--radius-lg);
  border: 1px solid rgba(255,255,255,0.08);
  background: linear-gradient(135deg, rgba(11,23,41,0.70) 0%, rgba(0,120,212,0.55) 55%, rgba(0,217,208,0.15) 100%), #081322;
  box-shadow: 0 14px 34px rgba(0,0,0,0.35);
  padding: 22px 22px 18px 22px;
  margin-bottom: 14px;
}}

.ds-header h1 {{
  margin: 0;
  color: var(--text);
  font-size: 40px;
  font-weight: 800;
  letter-spacing: -0.5px;
}}

.ds-header p {{
  margin: 6px 0 0 0;
  color: rgba(241,245,249,0.86);
  font-size: 13.5px;
  line-height: 1.55;
  max-width: 980px;
}}

.ds-header-waves {{
  position: absolute;
  right: -140px;
  top: -40px;
  width: 520px;
  height: 240px;
  opacity: 0.92;
  pointer-events: none;
}}

.ds-chips {{
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 12px;
}}

.ds-chip {{
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 6px 10px;
  border-radius: 10px;
  background: rgba(8,19,34,0.35);
  border: 1px solid rgba(255,255,255,0.08);
  color: rgba(241,245,249,0.90);
  font-size: 12px;
  font-weight: 600;
}}

.ds-chip svg {{ color: var(--teal); }}

/* Header CTA (Streamlit button) */
button[kind="secondary"] {{
  background: rgba(8,19,34,0.10) !important;
  border: 1px solid rgba(0,217,208,0.42) !important;
  color: var(--text) !important;
}}

button[kind="secondary"]:hover {{
  border-color: rgba(0,217,208,0.75) !important;
  background: rgba(0,120,212,0.18) !important;
}}

/* Section title */
.ds-section {{ display:flex; align-items:flex-end; justify-content: space-between; margin: 10px 0 12px; }}
.ds-section h2 {{ margin:0; font-size: 22px; color: var(--text); font-weight: 800; letter-spacing: -0.2px; }}
.ds-section .sub {{ margin:0; color: var(--text-muted); font-size: 12.5px; }}

/* KPI cards */
.ds-kpi-grid {{ display:grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px; }}
@media (max-width: 1200px) {{ .ds-kpi-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
@media (max-width: 720px)  {{ .ds-kpi-grid {{ grid-template-columns: 1fr; }} }}

.ds-kpi {{
  background: linear-gradient(180deg, rgba(16,32,49,0.92) 0%, rgba(11,23,41,0.82) 100%), #081322;
  border: 1px solid rgba(255,255,255,0.08);
  border-radius: var(--radius-md);
  padding: 16px 16px 14px;
  box-shadow: 0 10px 22px rgba(0,0,0,0.25);
}}

.ds-kpi-top {{ display:flex; align-items:flex-start; justify-content: space-between; gap: 12px; }}
.ds-kpi-left {{ display:flex; gap: 12px; align-items:flex-start; }}
.ds-kpi-icon {{ width: 34px; height: 34px; display:flex; align-items:center; justify-content:center; border-radius: 12px; background: rgba(22,40,61,0.90); border: 1px solid rgba(255,255,255,0.08); }}
.ds-kpi-icon svg {{ color: var(--teal); }}

.ds-kpi-label {{ color: rgba(241,245,249,0.86); font-size: 12px; font-weight: 800; }}
.ds-kpi-value {{ color: var(--text); font-size: 34px; font-weight: 900; letter-spacing: -0.3px; margin-top: 2px; }}

.ds-kpi-delta {{ margin-top: 8px; font-size: 12px; display:flex; align-items:center; gap:8px; }}
.ds-pill {{ padding: 2px 8px; border-radius: 999px; font-weight: 900; }}
.ds-pill.pos {{ background: rgba(34,197,94,0.12); color: var(--success); }}
.ds-pill.neg {{ background: rgba(239,68,68,0.12); color: var(--danger); }}
.ds-pill.neu {{ background: rgba(255,255,255,0.10); color: rgba(241,245,249,0.75); }}

.ds-spark {{ width: 70px; height: 32px; opacity: 0.95; }}

/* Elevated panels */
.ds-panel {{ background: #102031; color: var(--text); border: 1px solid rgba(255,255,255,0.08); border-radius: var(--radius-md); padding: 16px; box-shadow: 0 10px 22px rgba(0,0,0,0.22); }}

/* Dark tables */
.ds-table {{ background: #102031; width:100%; border-collapse: separate; border-spacing: 0; overflow:hidden; border-radius: 12px; border: 1px solid rgba(255,255,255,0.08); }}
.ds-table thead th {{ background: rgba(22,40,61,0.95); color: var(--text); font-size: 12.5px; letter-spacing: 0.3px; text-transform: none; padding: 10px 12px; border-bottom: 1px solid rgba(255,255,255,0.08); }}
.ds-table tbody td {{ padding: 10px 12px; color: rgba(241,245,249,0.90); font-size: 13px; border-bottom: 1px solid rgba(255,255,255,0.06); }}
.ds-table tbody tr:hover td {{ background: rgba(0,120,212,0.08); }}

/* Inputs */
div[data-baseweb="select"] > div {{ background: var(--surface) !important; border: 1px solid var(--border) !important; color: var(--text) !important; }}
div[data-baseweb="select"] svg {{ fill: var(--text) !important; }}
[data-baseweb="tag"] {{ background: var(--blue) !important; color: #FFFFFF !important; }}
[data-baseweb="tag"] svg {{ fill: #FFFFFF !important; }}

/* Plotly container fix */
.js-plotly-plot .plotly .modebar {{ background: rgba(8,19,34,0.45) !important; }}

/* Superfícies escuras nos dois temas: o texto delas permanece claro */
.ds-header, .ds-kpi, .ds-panel, .ds-table {{ --text: #F1F5F9; --text-muted: #B8C8DC; }}

/* O Streamlit segue o tema do sistema; estas regras seguem o tema do app */
.stApp {{ background: var(--bg) !important; color: var(--text); }}
[data-testid="stHeader"] {{ background: transparent !important; }}
.stApp h1, .stApp h2, .stApp h3, .stApp h4,
.stApp [data-testid="stMarkdownContainer"],
.stApp [data-testid="stWidgetLabel"],
.stApp [data-testid="stMetricLabel"],
.stApp [data-testid="stMetricValue"],
.stApp [data-testid="stExpander"] summary,
.stApp [data-testid="stMarkdownContainer"] th {{ color: var(--text) !important; }}
.stApp [data-testid="stCaptionContainer"],
.stApp [data-testid="stCaptionContainer"] * {{ color: var(--text-muted) !important; opacity: 1; }}
.stApp [data-testid="stMetricDelta"], .stApp [data-testid="stMetricDelta"] * {{ color: var(--success-text) !important; }}
.stApp [data-testid="stMarkdownContainer"] a {{ color: var(--text) !important; }}
.stApp a.ds-nav-item {{ text-decoration: none !important; }}
.stApp pre, .stApp code {{ background: var(--surface) !important; color: var(--text) !important; }}
.stApp [data-testid="stExpander"] details, .stApp [data-testid="stExpander"] summary {{ background: transparent !important; }}

/* O JSON usa cores do tema do sistema; o fundo precisa acompanhar */
[data-testid="stJson"] {{ background: #FFFFFF; padding: 8px; border-radius: var(--radius-sm); }}
@media (prefers-color-scheme: light) {{ [data-testid="stJson"] [style*="rgb(38, 139, 210)"] {{ color: #0B5CAD !important; }} }}
@media (prefers-color-scheme: dark) {{ [data-testid="stJson"] {{ background: #0E1117; }} }}

/* Eixos e legendas dos gráficos */
.js-plotly-plot .xtick text, .js-plotly-plot .ytick text,
.js-plotly-plot .xtitle, .js-plotly-plot .ytitle, .js-plotly-plot .gtitle,
.js-plotly-plot .legendtext {{ fill: var(--text) !important; }}

</style>
"""

# Backward-compatible alias used by older pages.
GLOBAL_CSS_BASE = _GLOBAL_CSS


def ensure_session_defaults() -> None:
    st.session_state.setdefault("theme", "dark")
    st.session_state.setdefault("lang", "pt_BR")
    st.session_state.setdefault("demo_ui", True)


def apply_global_styles() -> None:
    ensure_session_defaults()
    colors = get_colors(st.session_state.theme)
    st.markdown(_GLOBAL_CSS.format(**colors), unsafe_allow_html=True)


def configure_page(title: str, layout: str = "wide") -> None:
    """Configuração base da página."""
    ensure_session_defaults()
    st.set_page_config(
        page_title=f"Lakehouse Governado — {title}",
        page_icon="📊",
        layout=layout,
        initial_sidebar_state="expanded",
    )
    apply_global_styles()


# ============================================================================
# Sidebar
# ============================================================================


@dataclass(frozen=True)
class NavItem:
    label: str
    href: str
    icon: str  # icon name
    active_key: str


def _nav_link(item: NavItem, active: str) -> str:
    icon_svg = load_svg_icon(item.icon).replace('currentColor', 'currentColor')
    is_active = (item.active_key == active)
    cls = "ds-nav-item active" if is_active else "ds-nav-item"
    return (
        f"<a class='{cls}' href='{item.href}'>"
        f"<span class='ds-nav-ic'>{icon_svg}</span>"
        f"<span class='ds-nav-txt'>{item.label}</span>"
        f"</a>"
    )


def render_sidebar(active: str) -> None:
    """Sidebar institucional ~260px, com grupos, ícones SVG e preferências."""
    ensure_session_defaults()

    lang = st.session_state.get("lang", "pt_BR")

    # Preferências (Idioma / Tema) — precisa existir em todas as páginas
    st.sidebar.markdown(
        "### Preferências" if lang == "pt_BR" else "### Preferences",
        unsafe_allow_html=True,
    )

    col1, col2 = st.sidebar.columns(2)

    with col1:
        lang_options = {"Português": "pt_BR", "English": "en"}
        selected_lang = st.selectbox(
            "Idioma",
            list(lang_options.keys()),
            index=0 if st.session_state.lang == "pt_BR" else 1,
            key="lang_select",
            label_visibility="collapsed",
        )
        if st.session_state.lang != lang_options[selected_lang]:
            st.session_state.lang = lang_options[selected_lang]
            st.rerun()

    with col2:
        theme_options = {"Claro": "light", "Escuro": "dark"}
        selected_theme = st.selectbox(
            "Tema",
            list(theme_options.keys()),
            index=0 if st.session_state.theme == "light" else 1,
            key="theme_select",
            label_visibility="collapsed",
        )
        if st.session_state.theme != theme_options[selected_theme]:
            st.session_state.theme = theme_options[selected_theme]
            st.rerun()

    # Cabeçalho do produto
    logo = load_svg_icon("logo")
    st.sidebar.markdown(
        f"""
<div class="ds-sidebrand">
  <div class="ds-sidebrand-row">
    <div class="ds-sidebrand-logo">{logo}</div>
    <div>
      <div class="ds-sidebrand-title">{_h("Lakehouse Governado" if lang == "pt_BR" else "Governed Lakehouse")}</div>
      <div class="ds-sidebrand-sub">{_h("Dados • Governança • Publicação" if lang == "pt_BR" else "Data • Governance • Publishing")}</div>
    </div>
  </div>
</div>
""",
        unsafe_allow_html=True,
    )

    # CSS do menu (inline para evitar dependências externas)
    st.sidebar.markdown(
        """
<style>
.ds-sidebrand { padding: 8px 6px 16px 6px; }
.ds-sidebrand-row { display:flex; gap: 10px; align-items:center; }
.ds-sidebrand-title { color: var(--text); font-weight: 900; font-size: 16px; }
.ds-sidebrand-sub { color: var(--text-muted); font-size: 11px; margin-top: 2px; }

.ds-nav { display:flex; flex-direction: column; gap: 6px; margin-top: 10px; }
.ds-nav-item { display:flex; align-items:center; gap: 10px; padding: 10px 10px; border-radius: 10px; border: 1px solid transparent; color: var(--text); background: rgba(16,32,49,0.10); }
.ds-nav-item:hover { border-color: rgba(0,217,208,0.20); background: rgba(0,120,212,0.10); }
.ds-nav-item.active { border-color: rgba(0,217,208,0.45); background: rgba(0,120,212,0.20); }
.ds-nav-ic { width:18px; height:18px; display:flex; align-items:center; justify-content:center; color: var(--teal); }
.ds-nav-txt { font-size: 13px; font-weight: 800; }

.ds-nav-group { margin-top: 14px; padding-top: 12px; border-top: 1px solid rgba(255,255,255,0.08); }
.ds-nav-group-title { color: var(--text-muted); font-size: 11px; font-weight: 900; letter-spacing: 0.25px; margin: 0 0 10px 4px; text-transform: uppercase; }

.ds-nav-item.disabled { opacity: 0.7; cursor: not-allowed; }
.ds-nav-item.disabled:hover { border-color: transparent; background: rgba(16,32,49,0.10); }

.ds-side-footer { margin-top: 16px; padding-top: 14px; border-top: 1px solid rgba(255,255,255,0.08); color: var(--text-muted); font-size: 11px; }
.ds-side-footer a { color: var(--text-muted); }
</style>
""",
        unsafe_allow_html=True,
    )

    # Itens existentes (não inventar páginas)
    if lang == "pt_BR":
        core_items = [
            NavItem("Visão Executiva", "/?p=01_visao_executiva", "home", "visao"),
            NavItem("Arquitetura Lakehouse", "/?p=02_arquitetura_lakehouse", "architecture", "arquitetura"),
            NavItem("Catálogo de Dados", "/?p=03_catalogo_dados", "catalog", "catalogo"),
            NavItem("Qualidade de Dados", "/?p=04_qualidade_dados", "quality", "qualidade"),
            NavItem("Publication Gate", "/?p=06_publication_gate", "gate", "gate"),
            NavItem("Sobre o Projeto", "/?p=05_sobre", "info", "sobre"),
        ]
    else:
        core_items = [
            NavItem("Executive Overview", "/?p=01_visao_executiva", "home", "visao"),
            NavItem("Lakehouse Architecture", "/?p=02_arquitetura_lakehouse", "architecture", "arquitetura"),
            NavItem("Data Catalog", "/?p=03_catalogo_dados", "catalog", "catalogo"),
            NavItem("Data Quality", "/?p=04_qualidade_dados", "quality", "qualidade"),
            NavItem("Publication Gate", "/?p=06_publication_gate", "gate", "gate"),
            NavItem("About", "/?p=05_sobre", "info", "sobre"),
        ]

    html_nav = "<div class='ds-nav'>" + "".join(_nav_link(i, active) for i in core_items) + "</div>"
    st.sidebar.markdown(html_nav, unsafe_allow_html=True)

    # Grupos adicionais (apenas visuais, sem links)
    group_title_governance = "GOVERNANÇA" if lang == "pt_BR" else "GOVERNANCE"
    group_title_platform = "PLATAFORMA" if lang == "pt_BR" else "PLATFORM"

    st.sidebar.markdown(
        f"""
<div class="ds-nav-group">
  <div class="ds-nav-group-title">{group_title_governance}</div>
  <div class="ds-nav">
    <div class="ds-nav-item disabled"><span class="ds-nav-ic">{load_svg_icon('quality')}</span><span class="ds-nav-txt">{_h('Controles e Políticas' if lang == 'pt_BR' else 'Controls & Policies')}</span></div>
    <div class="ds-nav-item disabled"><span class="ds-nav-ic">{load_svg_icon('layers')}</span><span class="ds-nav-txt">{_h('Lineage e Impactos' if lang == 'pt_BR' else 'Lineage & Impacts')}</span></div>
    <div class="ds-nav-item disabled"><span class="ds-nav-ic">{load_svg_icon('catalog')}</span><span class="ds-nav-txt">{_h('Contratos de Dados' if lang == 'pt_BR' else 'Data Contracts')}</span></div>
  </div>
</div>
""",
        unsafe_allow_html=True,
    )

    st.sidebar.markdown(
        f"""
<div class="ds-nav-group">
  <div class="ds-nav-group-title">{group_title_platform}</div>
  <div class="ds-nav">
    <a class="ds-nav-item" href="/?p=05_sobre"><span class="ds-nav-ic">{load_svg_icon('info')}</span><span class="ds-nav-txt">{_h('Sobre o Projeto' if lang == 'pt_BR' else 'About')}</span></a>
    <div class="ds-nav-item disabled"><span class="ds-nav-ic">{load_svg_icon('layers')}</span><span class="ds-nav-txt">{_h('Stack Tecnológico' if lang == 'pt_BR' else 'Technology Stack')}</span></div>
  </div>
</div>
""",
        unsafe_allow_html=True,
    )

    # Contexto (demo)
    labels = get_labels(st.session_state.lang)
    st.sidebar.markdown(
        f"""
<div class="ds-side-footer">
  <div><strong>{_h('Ambiente' if lang == 'pt_BR' else 'Environment')}:</strong> {_h(labels['demo'])}</div>
  <div><strong>{_h('Dados' if lang == 'pt_BR' else 'Data')}:</strong> {_h(labels['synthetic'])}</div>
  <div style="margin-top: 10px;">
    <a href="https://github.com/samuelmaia-analytics" target="_blank">GitHub</a> •
    <a href="https://www.samuelmaia-analytics.com.br" target="_blank">Portfólio</a>
  </div>
</div>
""",
        unsafe_allow_html=True,
    )


# ============================================================================
# Header
# ============================================================================


def render_header(title: str, subtitle: str, *, show_demo_button: bool = True, labels: dict[str, str] | None = None, data_updated_at=None, **_ignored: object) -> None:
    ensure_session_defaults()
    labels = labels or get_labels(st.session_state.lang)
    lang = st.session_state.get("lang", "pt_BR")

    # Waves SVG (decorativo)
    waves = """
<svg class="ds-header-waves" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 260" fill="none">
  <path d="M40 210C150 140 220 250 330 180C420 130 460 70 560 40" stroke="#00D9D0" stroke-opacity="0.55" stroke-width="2"/>
  <path d="M70 230C180 150 250 260 360 190C450 140 490 80 590 50" stroke="#0078D4" stroke-opacity="0.55" stroke-width="2"/>
  <path d="M10 190C120 120 190 230 300 160C390 110 430 50 530 20" stroke="#00D9D0" stroke-opacity="0.35" stroke-width="2"/>
  <path d="M120 250C250 170 300 260 420 210C500 175 540 120 600 90" stroke="#0078D4" stroke-opacity="0.35" stroke-width="2"/>
</svg>
"""

    # Nunca usar horario de renderizacao como "Atualizado em".
    chip_time = ""
    if data_updated_at is not None:
        try:
            updated_str = data_updated_at.strftime("%d/%m/%Y %H:%M:%S")
        except Exception:
            updated_str = str(data_updated_at)
        chip_time = f"<span class='ds-chip'>{load_svg_icon('calendar')} {_h(labels['updated_at'])}: {_h(updated_str)}</span>"

    chip_demo = f"<span class='ds-chip'>{load_svg_icon('layers')} {_h(labels['demo'])}</span>"
    chip_data = f"<span class='ds-chip'>{load_svg_icon('catalog')} {_h(labels['synthetic'])}</span>"

    # Indicador de estado (informativo). NUNCA simula mudanca de ambiente.
    demo_state_chip = ""
    if show_demo_button:
        state_label = "Ativo" if lang == "pt_BR" else "Active"
        demo_state_chip = f"<span class='ds-chip'>{load_svg_icon('gate')} {_h(labels['demo_mode'])}: {state_label}</span>"

    left_html = f"""
<div class="ds-header">
  {waves}
  <h1>{_h(title)}</h1>
  <p>{_h(subtitle)}</p>
  <div class="ds-chips">{chip_demo}{chip_data}{chip_time}{demo_state_chip}</div>
</div>
"""

    st.markdown(left_html, unsafe_allow_html=True)

# ============================================================================
# Componentes (cards / badges / plotly)
# ============================================================================


def render_section_title(title: str, subtitle: str = "", right_slot_html: str = "") -> None:
    sub = f"<p class='sub'>{_h(subtitle)}</p>" if subtitle else ""
    right = right_slot_html or ""
    st.markdown(
        f"<div class='ds-section'><div><h2>{_h(title)}</h2>{sub}</div><div>{right}</div></div>",
        unsafe_allow_html=True,
    )

def _sparkline_svg(values: list[float]) -> str:
    if not values:
        values = [0, 0]
    vmin = min(values)
    vmax = max(values)
    span = (vmax - vmin) or 1.0
    pts = []
    for i, v in enumerate(values):
        x = (i / max(1, len(values) - 1)) * 68
        y = 28 - ((v - vmin) / span) * 22
        pts.append((x, y))
    d = "M " + " L ".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    return (
        "<svg class='ds-spark' viewBox='0 0 70 32' xmlns='http://www.w3.org/2000/svg'>"
        "<path d='" + d + "' fill='none' stroke='" + COLORS_DARK["teal"] + "' stroke-width='2.2' stroke-linecap='round'/>"
        "</svg>"
    )


def render_kpi_card(
    *,
    title: str,
    value: str,
    icon: str,
    delta_text: str,
    delta_kind: Literal["pos", "neg", "neu"] = "neu",
    spark_values: Optional[list[float]] = None,
) -> None:
    icon_svg = load_svg_icon(icon)

    # Sparkline: somente quando houver dados reais (sem fallback artificial)
    spark = _sparkline_svg(spark_values) if spark_values else ""
    spark_block = f"<div>{spark}</div>" if spark else "<div style='width:70px;height:32px'></div>"

    pill_cls = {"pos": "pos", "neg": "neg", "neu": "neu"}.get(delta_kind, "neu")
    delta_html = (
        f"<div class=\"ds-kpi-delta\"><span class=\"ds-pill {pill_cls}\">{_h(delta_text)}</span></div>"
        if delta_text
        else ""
    )

    st.markdown(
        f"""
<div class="ds-kpi">
  <div class="ds-kpi-top">
    <div class="ds-kpi-left">
      <div class="ds-kpi-icon">{icon_svg}</div>
      <div>
        <div class="ds-kpi-label">{_h(title)}</div>
        <div class="ds-kpi-value">{_h(value)}</div>
      </div>
    </div>
    {spark_block}
  </div>
  {delta_html}
</div>
""",
        unsafe_allow_html=True,
    )

def status_badge(status: Literal["success", "warning", "danger"], text: str) -> str:
    colors = {
        "success": "rgba(34,197,94,0.18)",
        "warning": "rgba(245,158,11,0.18)",
        "danger": "rgba(239,68,68,0.18)",
    }
    fg = {
        "success": COLORS_DARK["success"],
        "warning": COLORS_DARK["warning"],
        "danger": COLORS_DARK["danger"],
    }
    safe_text = _h(text)
    return (
        f"<span style='display:inline-flex;align-items:center;gap:8px;"
        f"padding:4px 10px;border-radius:999px;font-size:12px;font-weight:900;"
        f"background:linear-gradient({colors[status]},{colors[status]}),#102031;"
        f"color:{fg[status]};border:1px solid rgba(255,255,255,0.10)'>"
        f"{safe_text}</span>"
    )

def plotly_apply_theme(fig) -> None:
    """Aplica tema Plotly coerente com a paleta aprovada."""
    colors = get_colors(st.session_state.get("theme", "dark"))
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor=colors["card"],
        font=dict(color=colors["text"], family="Segoe UI, Inter, system-ui", size=12),
        margin=dict(l=20, r=20, t=36, b=20),
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            font=dict(color=colors["text_muted"]),
            orientation="h",
            yanchor="bottom",
            y=-0.18,
        ),
        xaxis=dict(
            gridcolor="rgba(255,255,255,0.06)",
            zerolinecolor="rgba(255,255,255,0.12)",
            linecolor="rgba(255,255,255,0.10)",
            tickfont=dict(color=colors["text_muted"]),
        ),
        yaxis=dict(
            gridcolor="rgba(255,255,255,0.06)",
            zerolinecolor="rgba(255,255,255,0.12)",
            linecolor="rgba(255,255,255,0.10)",
            tickfont=dict(color=colors["text_muted"]),
        ),
    )


def render_medallion_diagram() -> None:
    """Diagrama Medallion (SVG local)."""
    svg = load_svg_diagram("medallion")
    components.html(f"<div class='ds-panel'>{svg}</div>", height=280, scrolling=False)

def render_dark_table(headers: list[str], rows: list[list[str]]) -> None:
    thead = "".join(f"<th>{_h(h)}</th>" for h in headers)
    body_rows = []
    for r in rows:
        tds = "".join(f"<td>{_h(c)}</td>" for c in r)
        body_rows.append(f"<tr>{tds}</tr>")
    tbody = "".join(body_rows)
    st.markdown(
        f"<table class='ds-table'><thead><tr>{thead}</tr></thead><tbody>{tbody}</tbody></table>",
        unsafe_allow_html=True,
    )


def render_divider() -> None:
    """Divisor visual padrão do design system."""
    st.markdown('<div class="ds-divider"></div>', unsafe_allow_html=True)



def render_footer(labels: dict[str, str] | None = None, **_ignored: object) -> None:
    """Rodapé institucional simples (sem dados sensíveis)."""
    labels = get_labels(st.session_state.get("lang", "pt_BR"))
    st.markdown(
        f'<div class="ds-footer">{_h(labels.get("footer", "Lakehouse Governado"))}</div>',
        unsafe_allow_html=True,
    )



def render_metric_card(
    title: str,
    value: str,
    icon: str = "",
    subtitle: str = "",
    variant: str = "primary",
    spark_values: Optional[list[float]] = None,
) -> None:
    """Compat: wrapper para páginas legadas que chamam `render_metric_card`.

    Contrato legado (posicional): (title, value, icon, subtitle, variant)
    - Não inventa tendências: `spark_values` só é exibido quando informado.
    - `variant` é aceito por compatibilidade, mas não muda lógica de dados.
    """
    _ = variant  # preserva contrato sem alterar comportamento
    icon_name = (icon or "info").replace(".svg", "")
    render_kpi_card(
        title=title,
        value=value,
        icon=icon_name,
        delta_text=subtitle,
        delta_kind="neu",
        spark_values=spark_values,
    )

