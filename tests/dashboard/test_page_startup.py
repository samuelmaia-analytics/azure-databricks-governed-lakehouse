"""Regressões de inicialização e exibição das páginas do Streamlit."""

import re
import subprocess
import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from app.design_system import get_colors
from src.demo_data import generate_demo_aggregates

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PAGES_DIR = PROJECT_ROOT / "app" / "pages"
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


def _run_page(name, lang="pt_BR"):
    page = AppTest.from_file(str(PAGES_DIR / name), default_timeout=60)
    page.session_state["lang"] = lang
    page.run()
    assert not page.exception
    return page


def _displayed_reorder_rate(page):
    html = "\n".join(block.value for block in page.markdown)
    values = re.findall(
        r'ds-kpi-label">Taxa de recompra</div>\s*<div class="ds-kpi-value">([^<]+)<',
        html,
        flags=re.IGNORECASE,
    )
    assert len(values) == 1, values
    return values[0]


@pytest.mark.parametrize(("lang", "expected"), [("pt_BR", "39,96%"), ("en", "39.96%")])
def test_reorder_rate_matches_between_pages(lang, expected):
    """5.374 de 13.450 itens sintéticos: a origem entrega a fração 0,39955."""
    executive = _displayed_reorder_rate(_run_page("01_visao_executiva.py", lang))
    gate = _displayed_reorder_rate(_run_page("06_publication_gate.py", lang))
    assert gate == executive == expected


def test_simulated_charts_are_labelled():
    notices = [notice.value for notice in _run_page("01_visao_executiva.py").info]
    assert len([text for text in notices if "simulad" in text and "fórmula fixa" in text]) == 2


@pytest.mark.parametrize("name", [path.stem for path in SCRIPTS[1:]])
def test_page_uses_shared_theme_and_menu(name):
    """O identificador passado por cada página precisa existir no menu."""
    page = _run_page(f"{name}.py")
    assert any(".ds-header" in block.value for block in page.main.markdown), "tema ausente"
    menu = "\n".join(block.value for block in page.sidebar.markdown)
    assert re.search(rf"class='ds-nav-item active' href='/\?p={name}'", menu), "menu ausente"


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


@pytest.mark.parametrize(("lang", "prefix"), [("pt_BR", "Ilustrativo"), ("en", "Illustrative")])
def test_quality_page_labels_fixed_values(lang, prefix):
    """Três métricas, validações, controles, duas reconciliações e quarentena."""
    captions = [caption.value for caption in _run_page("04_qualidade_dados.py", lang).caption]
    assert len([text for text in captions if text.startswith(prefix)]) == 8


@pytest.mark.parametrize("theme", ["dark", "light"])
def test_charts_use_theme_colors(theme):
    """A página pede estas chaves; se faltarem, os gráficos voltam ao fundo branco."""
    colors = get_colors(theme)
    assert colors["bg_primary"] == colors["bg_secondary"] == colors["card"]
    assert colors["text_primary"] == colors["text"]
    assert colors["text_secondary"] == colors["text_muted"]
