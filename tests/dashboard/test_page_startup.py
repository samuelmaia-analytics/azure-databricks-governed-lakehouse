"""Regressões de inicialização e exibição das páginas do Streamlit."""

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from app.design_system import get_colors
from src.bronze.ingest import DATASETS
from src.gold_to_serving import GOLD_TABLES
from src.quality.checks import REFERENTIAL_CHECKS, UNIQUENESS_CHECKS
from src.quality.rules import get_rules
from app.services.demo_quality import demo_datasets
from src.demo_data import generate_demo_aggregates

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PAGES_DIR = PROJECT_ROOT / "app" / "views"
SCRIPTS = [PROJECT_ROOT / "app" / "streamlit_app.py", *sorted(PAGES_DIR.glob("0*.py"))]

# Executado com "python -I": sem PYTHONPATH, sem diretório atual e sem a raiz do projeto.
ISOLATED_RUN = """
import os
import sys

script, root = sys.argv[1:]


def root_entries():
    target = os.path.normcase(os.path.abspath(root))
    return sum(os.path.normcase(os.path.abspath(entry)) == target for entry in sys.path)


assert root_entries() == 0, "a raiz do projeto já estava no sys.path"

from streamlit.testing.v1 import AppTest

page = AppTest.from_file(script, default_timeout=60)
for _ in range(2):
    page.run()
    if page.exception:
        sys.exit("; ".join(f"{error.type}: {error.message}" for error in page.exception))
assert root_entries() == 1, f"raiz repetida no sys.path: {root_entries()} entradas"
"""


@pytest.mark.parametrize("script", SCRIPTS, ids=lambda path: path.stem)
def test_page_starts_without_project_root_on_path(script, tmp_path):
    """Um processo por página: outra página já aberta esconderia o erro."""
    result = subprocess.run(
        [sys.executable, "-I", "-c", ISOLATED_RUN, str(script), str(PROJECT_ROOT)],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )
    assert result.returncode == 0, result.stderr.strip().splitlines()[-1]


def test_every_page_has_a_first_access_shortcut():
    """Sem o atalho, o primeiro link direto depois de ligar o servidor mostraria um erro."""
    shortcuts = {path.name: path.read_text(encoding="utf-8") for path in (PROJECT_ROOT / "app" / "pages").glob("*.py")}
    assert shortcuts.keys() == {path.name for path in SCRIPTS[1:]}
    assert len(set(shortcuts.values())) == 1 and "streamlit_app.py" in next(iter(shortcuts.values()))


def _run_page(name, lang="pt_BR"):
    page = AppTest.from_file(str(PAGES_DIR / name), default_timeout=60)
    page.session_state["lang"] = lang
    page.run()
    assert not page.exception
    return page


def _heading(page):
    return [title.value for title in page.title]


def _displayed_reorder_rate(page):
    values = [item.value for item in page.metric if item.label in ("Taxa de recompra", "Reorder rate")]
    assert len(values) == 1, values
    return values[0]


@pytest.mark.parametrize(("lang", "expected"), [("pt_BR", "37,42%"), ("en", "37.42%")])
def test_reorder_rate_matches_between_pages(lang, expected):
    """2.417 de 6.459 itens sintéticos: a origem entrega a fração 0,37421."""
    executive = _displayed_reorder_rate(_run_page("01_visao_executiva.py", lang))
    gate = _displayed_reorder_rate(_run_page("06_publication_gate.py", lang))
    assert gate == executive == expected


def test_home_highlights_match_the_code():
    """Os números em destaque no Início acompanham as regras, os checks e as tabelas do código."""
    rules = sum(len(get_rules(name)) for name in DATASETS)
    checks = len(REFERENTIAL_CHECKS) + len(UNIQUENESS_CHECKS)
    page = _run_page(str(SCRIPTS[0]))
    shown = {item.label: item.value for item in page.metric}
    assert shown["Conjuntos aprovados"] == f"{len(DATASETS)} de {len(DATASETS)}"
    assert shown["Verificações"] == str(rules + checks)
    assert shown["Tabelas Gold"] == str(len(GOLD_TABLES))
    notes = [item.value for item in page.caption]
    assert f"{rules} regras de linha e {checks} checks de conjunto." in notes


def test_executive_charts_show_computed_values():
    """Os gráficos somam os próprios dados da demonstração, sem fórmula fixa."""
    demo = generate_demo_aggregates()
    charts = _run_page("01_visao_executiva.py").get("plotly_chart")
    sizes, top = (json.loads(chart.proto.spec)["data"][0] for chart in charts)

    expected = dict.fromkeys(("1–5", "6–10", "11–15", "16–20"), 0)
    for order in demo["orders_snapshot"]:
        if order["item_count"]:
            expected[list(expected)[(order["item_count"] - 1) // 5]] += 1
    assert dict(zip(sizes["x"], sizes["y"], strict=True)) == expected
    assert sum(sizes["y"]) == demo["gold_summary"]["total_orders"]

    totals = {item["product_name"]: item["total_orders"] for item in demo["products_snapshot"]}
    assert top["x"] == sorted(totals.values(), reverse=True)[:5]
    assert top["x"] == [totals[name] for name in top["y"]]


@pytest.mark.parametrize("name", [path.stem for path in SCRIPTS[1:]])
def test_page_has_one_heading_and_no_internal_html_link(name):
    """Link interno em HTML abre outra aba; a navegação usa só componentes nativos."""
    page = _run_page(f"{name}.py")
    assert len(_heading(page)) == 1
    assert not re.search(r"""href=["']/""", "\n".join(block.value for block in page.markdown))


@pytest.mark.parametrize(("theme", "lang"), [("dark", "pt_BR"), ("light", "en")])
def test_entry_point_applies_shared_preferences(theme, lang):
    app = AppTest.from_file(str(SCRIPTS[0]), default_timeout=60)
    app.session_state["theme"] = theme
    app.session_state["lang"] = lang
    for _ in range(2):
        app.run()
        assert not app.exception
        assert [box.value for box in app.sidebar.selectbox] == [lang, theme]
        styles = "\n".join(block.value for block in app.markdown)
        assert f"--bg: {get_colors(theme)['bg']}" in styles


def test_about_page_states_synthetic_totals():
    """Os números escritos na página devem acompanhar o gerador da demonstração."""
    demo = generate_demo_aggregates()
    summary = demo["gold_summary"]
    departments = {product["department_id"] for product in demo["products_snapshot"]}
    text = "\n".join(block.value for block in _run_page("05_sobre.py").markdown)
    for value, label in (
        (summary["total_orders"], "pedidos com itens"),
        (summary["total_users"], "usuários distintos"),
        (summary["total_items"], "itens em pedidos"),
        (summary["total_products"], "produtos no catálogo"),
        (len(departments), "departamentos"),
    ):
        assert f"- {value:,} {label}".replace(",", ".") in text


@pytest.mark.parametrize(("lang", "passed", "failed"), [("pt_BR", "Aprovado", "Reprovado"), ("en", "Passed", "Failed")])
def test_quality_page_shows_only_executed_results(lang, passed, failed, monkeypatch):
    """Cada "Aprovado" corresponde a uma verificação executada; uma falha muda a página."""

    def results(page):
        html = "\n".join(block.value for block in page.markdown)
        return html.count(f'class="app-status ok">{passed}<'), html.count(f'class="app-status error">{failed}<')

    st.cache_resource.clear()
    # 49 verificações e 6 conjuntos.
    assert results(_run_page("04_qualidade_dados.py", lang)) == (55, 0)

    datasets = demo_datasets()
    datasets["orders"].loc[0, "order_hour_of_day"] = 25
    monkeypatch.setattr("app.services.demo_quality.demo_datasets", lambda: datasets)
    st.cache_resource.clear()
    try:
        assert results(_run_page("04_qualidade_dados.py", lang)) == (53, 2)
    finally:
        st.cache_resource.clear()


def test_gate_page_shows_decision_reason_and_consequence():
    html = "\n".join(block.value for block in _run_page("06_publication_gate.py").markdown)
    # Seis conjuntos aprovados e, nos critérios, a linha que explica a aprovação.
    assert html.count('class="app-status ok">Aprovado<') == 7
    assert "2,00% das linhas com erro; o limite é 1,00%" in html
    assert "Não passou em: Chave sem repetição" in html
    assert html.count('class="app-status ok">Liberado<') == 1
    assert html.count('class="app-status error">Recusado<') == 1


def test_catalog_search_filter_and_empty_state():
    page = _run_page("03_catalogo_dados.py")
    assert len(page.expander) == 8
    # O total de departamentos vem dos dados.
    departments = {item["department_id"] for item in generate_demo_aggregates()["products_snapshot"]}
    assert any(f"em {len(departments)} departamentos" in block.value for block in page.markdown)

    page.text_input[0].set_value("REORDERED").run()
    assert [item.label for item in page.expander] == [
        "Itens do histórico · order_products_prior", "Itens de treino · order_products_train",
    ]
    page.text_input[0].set_value("historico").run()
    assert len(page.expander) == 1
    page.selectbox[0].set_value("artifact").run()
    assert not page.expander
    assert any("Nenhum item encontrado" in block.value for block in page.markdown)
    page.button[0].click().run()
    assert not page.exception
    assert len(page.expander) == 8


@pytest.mark.parametrize("theme", ["dark", "light"])
def test_charts_use_theme_colors(theme):
    """Texto e barras seguem o tema escolhido; o fundo transparente mostra a cor do painel."""
    page = AppTest.from_file(str(PAGES_DIR / "01_visao_executiva.py"), default_timeout=60)
    page.session_state["theme"] = theme
    page.run()
    colors = get_colors(theme)
    charts = page.get("plotly_chart")
    assert len(charts) == 2
    for chart in charts:
        figure = json.loads(chart.proto.spec)
        assert figure["layout"]["paper_bgcolor"] == figure["layout"]["plot_bgcolor"] == "rgba(0,0,0,0)"
        assert figure["layout"]["font"]["color"] == colors["text"]
        assert figure["data"][0]["marker"]["color"] == colors["accent"]


@pytest.mark.parametrize(
    ("address", "expected"),
    [
        ({}, ["pt_BR", "dark"]),
        ({"lang": "en", "theme": "light"}, ["en", "light"]),
        ({"lang": "fr", "theme": "<script>"}, ["pt_BR", "dark"]),
    ],
)
def test_address_restores_only_known_preferences(address, expected):
    app = AppTest.from_file(str(SCRIPTS[0]), default_timeout=60)
    for key, value in address.items():
        app.query_params[key] = value
    app.run()
    assert not app.exception
    assert [box.value for box in app.sidebar.selectbox] == expected
