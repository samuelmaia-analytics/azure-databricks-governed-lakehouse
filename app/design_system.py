"""Design system do dashboard: cores, tipografia, componentes e preferências.

Uma cor de destaque; verde, amarelo e vermelho só indicam status e sempre com texto.
Os componentes não calculam valores: tudo o que mostram vem das páginas e dos serviços.
"""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Literal

import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

# ============================================================================
# Paleta
# ============================================================================

COLORS_LIGHT: dict[str, str] = {
    "bg": "#FFFFFF",
    "sidebar": "#F5F7F9",
    "card": "#FFFFFF",
    "surface": "#E9EEF3",
    "border": "#C9D2DB",
    "accent": "#0B62B0",
    "text": "#17212C",
    "text_muted": "#51606F",
    "success_text": "#166534",
    "warning_text": "#7A4F00",
    "danger_text": "#B3261E",
}

COLORS_DARK: dict[str, str] = {
    "bg": "#0F1720",
    "sidebar": "#131D28",
    "card": "#17212C",
    "surface": "#22303E",
    "border": "#3A4958",
    "accent": "#5BA7EE",
    "text": "#E8EDF2",
    "text_muted": "#A9B6C4",
    "success_text": "#5CC98A",
    "warning_text": "#E5B454",
    "danger_text": "#F0938A",
}


# ============================================================================
# Labels (PT-BR / EN)
# ============================================================================

LABELS_PT_BR: dict[str, str] = {
    "nav_analysis": "Análise",
    "nav_trust": "Confiança nos dados",
    "nav_platform": "Plataforma",
    "nav_project": "Projeto",
    "nav_home": "Início",
    "nav_overview": "Visão Executiva",
    "nav_quality": "Qualidade",
    "nav_gate": "Publication Gate",
    "nav_runs": "Execuções",
    "nav_architecture": "Arquitetura",
    "nav_catalog": "Catálogo",
    "nav_about": "Sobre",
    "metric_orders": "Pedidos com itens",
    "metric_items": "Itens em pedidos",
    "metric_reorder_rate": "Taxa de recompra",
    "metric_items_per_order": "Itens por pedido",
}

LABELS_EN: dict[str, str] = {
    "nav_analysis": "Analysis",
    "nav_trust": "Data trust",
    "nav_platform": "Platform",
    "nav_project": "Project",
    "nav_home": "Home",
    "nav_overview": "Executive Overview",
    "nav_quality": "Quality",
    "nav_gate": "Publication Gate",
    "nav_runs": "Runs",
    "nav_architecture": "Architecture",
    "nav_catalog": "Catalog",
    "nav_about": "About",
    "metric_orders": "Orders with items",
    "metric_items": "Items in orders",
    "metric_reorder_rate": "Reorder rate",
    "metric_items_per_order": "Items per order",
}


def get_labels(lang: str) -> dict[str, str]:
    return LABELS_PT_BR if (lang or "pt_BR") == "pt_BR" else LABELS_EN


def get_colors(theme: str) -> dict[str, str]:
    return COLORS_LIGHT if theme == "light" else COLORS_DARK


def _h(value) -> str:
    # Escape seguro para conteudo dinamico em HTML.
    return html.escape(str(value), quote=True)


# ============================================================================
# CSS / Theme
# ============================================================================

# Base visual do app: aplicada uma vez, no ponto de entrada, para todas as páginas.
_BASE_CSS = """
<style>
:root {{
  --bg: {bg}; --sidebar: {sidebar}; --card: {card}; --surface: {surface}; --border: {border};
  --accent: {accent}; --text: {text}; --text-muted: {text_muted};
  --success-text: {success_text}; --warning-text: {warning_text}; --danger-text: {danger_text};
}}

/* O tema nativo é fixo em config.toml; estas regras seguem a escolha Claro/Escuro. */
.stApp, [data-testid="stHeader"] {{ background: var(--bg); color: var(--text); }}
[data-testid="stDecoration"] {{ display: none; }}
.block-container {{ max-width: 1120px; padding: 3rem 1.5rem 3rem; }}
.stApp h1, .stApp h2, .stApp h3, .stApp [data-testid="stMarkdownContainer"],
.stApp [data-testid="stWidgetLabel"], .stApp [data-testid="stMetricValue"],
.stApp [data-testid="stExpander"] summary, .stApp table {{ color: var(--text); }}
.stApp h1 {{ font-size: 2rem; padding: 0 0 .25rem; }}
.stApp h2 {{ font-size: 1.35rem; padding: 1.5rem 0 .5rem; }}
.stApp h3 {{ font-size: 1.1rem; padding: 1rem 0 .5rem; }}
.stApp [data-testid="stCaptionContainer"], .stApp [data-testid="stCaptionContainer"] *,
.stApp [data-testid="stMetricLabel"] * {{ color: var(--text-muted); }}
.stApp [data-testid="stExpander"] details {{ border-color: var(--border); }}
.stApp [data-testid="stExpander"] summary:hover {{ color: var(--accent); }}
.stApp th, .stApp td {{ border-color: var(--border) !important; color: var(--text) !important; }}
.stApp button svg, [data-testid="stSidebarCollapsedControl"] svg {{ color: var(--text); fill: var(--text); }}

/* Indicadores: rótulo e valor nunca são cortados */
[data-testid="stMetricLabel"] *, [data-testid="stMetricValue"] * {{ white-space: normal; overflow: visible; }}
@media (max-width: 1000px) {{
  [data-testid="stColumn"] {{ min-width: 100%; }}
  [data-testid="stColumn"]:has([data-testid="stMetric"]) {{ min-width: calc(50% - 1rem); }}
}}

/* Menu nativo */
[data-testid="stSidebar"] {{ background: var(--sidebar); border-right: 1px solid var(--border); }}
[data-testid="stSidebarNavLink"] span, [data-testid="stNavSectionHeader"] {{ color: var(--text) !important; }}
[data-testid="stNavSectionHeader"] {{ color: var(--text-muted) !important; }}
[data-testid="stSidebarNavLink"][aria-current="page"], [data-testid="stSidebarNavLink"]:hover {{ background: var(--surface); }}
[data-testid="stSidebarNavSeparator"] {{ border-color: var(--border); }}
/* Em 768 px o Streamlit abre o menu sobre o conteúdo; aqui ele fica ao lado. */
@media (width: 768px) {{ [data-testid="stMain"] {{ position: static; }} }}

/* Seletores: a lista aberta fica fora de .stApp */
div[data-baseweb="select"] > div {{ background: var(--surface); border-color: var(--border); color: var(--text); }}
div[data-baseweb="select"] svg {{ fill: var(--text); }}
[data-baseweb="popover"] ul, [data-baseweb="popover"] li {{ background: var(--card); color: var(--text); }}
[data-baseweb="popover"] li:hover, [data-baseweb="popover"] li[aria-selected="true"] {{ background: var(--surface); }}

/* Links e foco */
.stApp [data-testid="stMarkdownContainer"] a {{ color: var(--accent); text-decoration: underline; }}
[data-testid="stPageLink-NavLink"] {{ padding-left: 0; }}
[data-testid="stPageLink-NavLink"] * {{ white-space: normal; overflow: visible; }}
[data-testid="stPageLink-NavLink"] p {{ color: var(--accent); font-weight: 600; text-decoration: underline; }}
.stApp :focus-visible {{ outline: 2px solid var(--accent); outline-offset: -2px; }}
div[data-baseweb="select"]:focus-within {{ outline: 2px solid var(--accent); border-radius: 8px; }}

/* Campos e botões */
.stApp [data-baseweb="input"], .stApp [data-baseweb="base-input"], .stApp input {{ background: var(--surface); color: var(--text); }}
.stApp [data-baseweb="input"] {{ border-color: var(--border); }}
.stApp input::placeholder {{ color: var(--text-muted); opacity: 1; }}
.stApp [data-testid="stBaseButton-secondary"] {{ background: var(--surface); border-color: var(--border); color: var(--text); }}
.stApp [data-testid="stMarkdownContainer"] code {{ background: var(--surface); color: var(--text); overflow-wrap: anywhere; white-space: normal; }}

/* Tabelas: em telas estreitas cada linha vira um bloco, sem rolagem lateral */
.stApp table.app-table {{ width: 100%; border-collapse: collapse; margin: .25rem 0 1rem; font-size: .95rem; }}
.stApp table.app-table th, .stApp table.app-table td {{ border: 0; border-bottom: 1px solid var(--border); padding: .55rem .75rem .55rem 0; text-align: left; vertical-align: top; overflow-wrap: anywhere; }}
.stApp table.app-table thead th {{ color: var(--text-muted) !important; font-weight: 600; overflow-wrap: normal; }}
.stApp table.app-table tbody th {{ font-weight: 600; }}
@media (max-width: 1000px) {{
  .stApp table.app-table thead {{ position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }}
  .stApp table.app-table tr {{ display: block; padding: .5rem 0; border-bottom: 1px solid var(--border); }}
  .stApp table.app-table tbody th, .stApp table.app-table td {{ display: block; border: 0; padding: .1rem 0; }}
  .stApp table.app-table td::before {{ content: attr(data-label) ": "; color: var(--text-muted); }}
}}

/* Componentes próprios */
.app-notice {{ font-size: .85rem; color: var(--text-muted); margin: 0; }}
.app-lead {{ border-left: 3px solid var(--accent); padding: .1rem 0 .1rem 1rem; margin: .75rem 0 1rem; font-size: 1.1rem; line-height: 1.5; }}
.app-status {{ font-weight: 600; }}
.app-status.ok {{ color: var(--success-text); }}
.app-status.warn {{ color: var(--warning-text); }}
.app-status.error {{ color: var(--danger-text); }}
.stApp ol.app-flow {{ display: flex; gap: 2rem; list-style: none; margin: .5rem 0 1rem; padding: 0; }}
.stApp ol.app-flow li {{ position: relative; flex: 1; margin: 0; padding: .9rem 1rem; border: 1px solid var(--border); border-radius: 8px; background: var(--card); font-size: .95rem; }}
.stApp ol.app-flow li.key {{ border: 2px solid var(--accent); }}
.stApp ol.app-flow li strong {{ display: block; margin-bottom: .25rem; font-size: 1rem; }}
.stApp ol.app-flow li:not(:last-child)::after {{ content: "→"; position: absolute; right: -1.6rem; top: 50%; transform: translateY(-50%); color: var(--text-muted); }}
@media (max-width: 1000px) {{
  .stApp ol.app-flow {{ flex-direction: column; }}
  .stApp ol.app-flow li:not(:last-child)::after {{ content: "↓"; right: auto; left: 1rem; top: auto; bottom: -1.75rem; transform: none; }}
}}
</style>
"""


# Valores aceitos no endereço; o primeiro de cada lista é o padrão.
ARCHITECTURE_HEIGHT = 920
PREFERENCES = {"lang": ("pt_BR", "en"), "theme": ("dark", "light")}


def ensure_session_defaults() -> None:
    """Uma sessão nova lê o endereço (?lang=en&theme=light); valor não previsto é ignorado."""
    for key, options in PREFERENCES.items():
        if key not in st.session_state:
            value = st.query_params.get(key)
            st.session_state[key] = value if value in options else options[0]


def remember_preferences(page: str) -> None:
    """Grava no endereço as escolhas diferentes do padrão, para sobreviverem ao recarregar.

    ``st.query_params`` criaria uma entrada no histórico a cada página e prenderia o botão
    Voltar; ``replaceState`` atualiza a entrada atual. O nome da página muda o conteúdo do
    componente, o que faz o script rodar de novo a cada troca.
    """
    chosen = {
        key: st.session_state[key]
        for key, options in PREFERENCES.items()
        if st.session_state[key] in options[1:]
    }
    components.html(
        f"""<script>
        // {json.dumps(page)}
        const url = new URL(parent.location.href);
        {json.dumps(list(PREFERENCES))}.forEach((key) => url.searchParams.delete(key));
        Object.entries({json.dumps(chosen)}).forEach(([key, value]) => url.searchParams.set(key, value));
        parent.history.replaceState(parent.history.state, "", url);
        </script>""",
        height=0,
    )


def tr(pt_text: str, en_text: str) -> str:
    """Texto no idioma escolhido."""
    return pt_text if st.session_state.get("lang", "pt_BR") == "pt_BR" else en_text


def apply_base_styles() -> None:
    st.markdown(_BASE_CSS.format(**get_colors(st.session_state.theme)), unsafe_allow_html=True)


def _preference(state_key: str, label: str, options: dict[str, str]) -> None:
    """A escolha fica fora do seletor, que é recriado quando o rótulo muda de idioma."""
    widget_key = f"{state_key}_select"

    def save() -> None:
        st.session_state[state_key] = st.session_state[widget_key]

    st.session_state[widget_key] = st.session_state[state_key]
    st.selectbox(label, list(options), key=widget_key, format_func=options.get, on_change=save)


def render_preferences() -> None:
    """Idioma, tema e links externos, comuns a todas as páginas."""
    with st.sidebar:
        _preference("lang", tr("Idioma", "Language"), {"pt_BR": "Português", "en": "English"})
        _preference(
            "theme",
            tr("Tema", "Theme"),
            {"light": tr("Claro", "Light"), "dark": tr("Escuro", "Dark")},
        )
        st.markdown(
            "[GitHub](https://github.com/samuelmaia-analytics) · "
            f"[{tr('Portfólio', 'Portfolio')}](https://www.samuelmaia-analytics.com.br)"
        )


def render_synthetic_notice() -> None:
    """Única indicação permanente da origem dos dados, igual em todas as páginas."""
    st.markdown(
        f'<p class="app-notice">{_h(tr("Demonstração com dados sintéticos", "Demo with synthetic data"))}</p>',
        unsafe_allow_html=True,
    )


def render_page_intro(title: str, purpose: str, conclusion: str) -> None:
    """Abertura comum: título, propósito em uma frase e conclusão principal."""
    st.title(title, anchor=False)
    st.markdown(_h(purpose))
    st.markdown(f'<p class="app-lead">{_h(conclusion)}</p>', unsafe_allow_html=True)


def status_text(kind: Literal["ok", "warn", "error"], text: str) -> str:
    """Status sempre escrito; a cor apenas reforça."""
    return f'<span class="app-status {kind}">{_h(text)}</span>'


def render_flow(steps: list[tuple[str, str, bool]]) -> None:
    """Etapas em sequência: nome, função e se é o ponto de controle."""
    items = "".join(
        f'<li{" class=key" if key else ""}><strong>{_h(name)}</strong>{_h(text)}</li>'
        for name, text, key in steps
    )
    st.markdown(f'<ol class="app-flow">{items}</ol>', unsafe_allow_html=True)


def render_architecture(lang: str) -> None:
    """Diagrama gravado por scripts/generate_architecture_diagrams.py, no idioma e tema da página."""
    path = Path(__file__).with_name("assets") / "diagrams" / f"architecture.{lang}.html"
    theme = st.session_state.get("theme", "dark")
    page = path.read_text(encoding="utf-8").replace('data-theme="light"', f'data-theme="{theme}"', 1)
    components.html(page, height=ARCHITECTURE_HEIGHT, scrolling=True)


def render_table(headers: list[str], rows: list[list]) -> None:
    """Tabela de texto. Uma célula de status é o par (tipo, texto) de ``status_text``."""

    def cell(value) -> str:
        return status_text(*value) if isinstance(value, tuple) else _h(value)

    head = "".join(f'<th scope="col">{_h(header)}</th>' for header in headers)
    body = "".join(
        f'<tr><th scope="row">{cell(row[0])}</th>'
        + "".join(
            f'<td data-label="{_h(header)}">{cell(value)}</td>'
            for header, value in zip(headers[1:], row[1:], strict=True)
        )
        + "</tr>"
        for row in rows
    )
    st.markdown(
        f'<table class="app-table"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>',
        unsafe_allow_html=True,
    )


def render_metrics(items: list[tuple[str, str, str]]) -> None:
    """Até quatro indicadores em destaque: rótulo, valor e recorte."""
    for column, (label, value, note) in zip(st.columns(len(items)), items, strict=True):
        with column:
            st.metric(label, value)
            st.caption(note)


def render_source(text: str) -> None:
    """Origem dos números, no fim da página."""
    st.markdown(f'<p class="app-notice ds-footer">{_h(text)}</p>', unsafe_allow_html=True)


def render_bar_chart(
    labels: list[str], values: list[float], *, x_title: str, y_title: str, texts: list[str],
    key: str, horizontal: bool = False, height: int = 320,
) -> None:
    """Modelo único dos gráficos: uma série, uma cor e valores escritos nas barras."""
    colors = get_colors(st.session_state.get("theme", "dark"))
    x, y = (values, labels) if horizontal else (labels, values)
    fig = go.Figure(
        go.Bar(
            x=x, y=y, orientation="h" if horizontal else "v", text=texts, textposition="outside",
            marker=dict(color=colors["accent"], cornerradius=4), cliponaxis=False,
            hovertemplate="%{y}: %{x}<extra></extra>" if horizontal else "%{x}: %{y}<extra></extra>",
        )
    )
    value_axis = dict(gridcolor=colors["border"], zeroline=False, rangemode="tozero")
    name_axis = dict(type="category", showgrid=False)
    fig.update_layout(
        height=height, bargap=0.25, separators=tr(",.", ".,"), margin=dict(l=8, r=32, t=24, b=8), showlegend=False,
        paper_bgcolor=colors["bg"], plot_bgcolor=colors["bg"],
        font=dict(color=colors["text"], size=13),
        xaxis={**(value_axis if horizontal else name_axis), "title": x_title, "automargin": True},
        yaxis={**(name_axis if horizontal else value_axis), "title": y_title, "automargin": True},
    )
    if horizontal:
        fig.update_yaxes(autorange="reversed")
    st.plotly_chart(
        fig, use_container_width=True, theme=None, key=key, config={"displayModeBar": False}
    )
