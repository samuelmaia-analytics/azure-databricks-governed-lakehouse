"""AppTest - Testes de UI Streamlit para páginas (sem dependências Spark)."""

import sys
import tomllib
from pathlib import Path

import pytest


# Adicionar raiz do projeto ao path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


@pytest.fixture(scope="session")
def app_root():
    """Obter raiz da aplicação."""
    return PROJECT_ROOT / "app"


def test_config_keeps_the_default_port():
    """O Streamlit Community Cloud só encontra o app na porta padrão, 8501."""
    config = tomllib.loads((PROJECT_ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8"))
    assert "port" not in config["server"]


def test_page_01_visao_executiva_exists(app_root):
    """Validar que página de Visão Executiva existe."""
    page_file = app_root / "views" / "01_visao_executiva.py"
    assert page_file.exists(), f"Página {page_file} não existe"


def test_page_02_arquitetura_lakehouse_exists(app_root):
    """Validar que página de Arquitetura existe."""
    page_file = app_root / "views" / "02_arquitetura_lakehouse.py"
    assert page_file.exists(), f"Página {page_file} não existe"


def test_page_03_catalogo_dados_exists(app_root):
    """Validar que página de Catálogo existe."""
    page_file = app_root / "views" / "03_catalogo_dados.py"
    assert page_file.exists(), f"Página {page_file} não existe"


def test_page_04_qualidade_dados_exists(app_root):
    """Validar que página de Qualidade existe."""
    page_file = app_root / "views" / "04_qualidade_dados.py"
    assert page_file.exists(), f"Página {page_file} não existe"


def test_page_05_sobre_exists(app_root):
    """Validar que página Sobre existe."""
    page_file = app_root / "views" / "05_sobre.py"
    assert page_file.exists(), f"Página {page_file} não existe"


def test_page_06_publication_gate_exists(app_root):
    """Validar que página Publication Gate existe."""
    page_file = app_root / "views" / "06_publication_gate.py"
    assert page_file.exists(), f"Página {page_file} não existe"


def test_page_01_has_render_function():
    """Validar que página 01 tem conteúdo top-level ou função render()."""
    page_file = PROJECT_ROOT / "app" / "views" / "01_visao_executiva.py"
    with open(page_file, "r", encoding="utf-8") as f:
        content = f.read()
    # Aceitar ambas: função render() ou código top-level com st.markdown/render_header
    assert any(name in content for name in ("def render():", "render_header(", "render_page_intro(")), (
        "Página 01 deve ter função render() ou usar render_header top-level"
    )


def test_page_02_has_render_function():
    """Validar que página 02 tem conteúdo top-level ou função render()."""
    page_file = PROJECT_ROOT / "app" / "views" / "02_arquitetura_lakehouse.py"
    with open(page_file, "r", encoding="utf-8") as f:
        content = f.read()
    # Aceitar ambas: função render() ou código top-level com st.markdown/render_header
    assert any(name in content for name in ("def render():", "render_header(", "render_page_intro(")), (
        "Página 02 deve ter função render() ou usar render_header top-level"
    )


def test_page_03_has_render_function():
    """Validar que página 03 tem conteúdo top-level ou função render()."""
    page_file = PROJECT_ROOT / "app" / "views" / "03_catalogo_dados.py"
    with open(page_file, "r", encoding="utf-8") as f:
        content = f.read()
    # Aceitar ambas: função render() ou código top-level
    assert ("def render():" in content or "st.markdown(" in content), (
        "Página 03 deve ter função render() ou conteúdo top-level"
    )


def test_page_04_has_render_function():
    """Validar que página 04 tem conteúdo top-level ou função render()."""
    page_file = PROJECT_ROOT / "app" / "views" / "04_qualidade_dados.py"
    with open(page_file, "r", encoding="utf-8") as f:
        content = f.read()
    # Aceitar ambas: função render() ou código top-level
    assert ("def render():" in content or "st.markdown(" in content), (
        "Página 04 deve ter função render() ou conteúdo top-level"
    )


def test_page_05_has_render_function():
    """Validar que página 05 tem conteúdo top-level ou função render()."""
    page_file = PROJECT_ROOT / "app" / "views" / "05_sobre.py"
    with open(page_file, "r", encoding="utf-8") as f:
        content = f.read()
    # Aceitar ambas: função render() ou código top-level
    assert ("def render():" in content or "st.markdown(" in content), (
        "Página 05 deve ter função render() ou conteúdo top-level"
    )


def test_page_06_has_render_function():
    """Validar que página 06 tem conteúdo top-level ou função render()."""
    page_file = PROJECT_ROOT / "app" / "views" / "06_publication_gate.py"
    with open(page_file, "r", encoding="utf-8") as f:
        content = f.read()
    # Aceitar ambas: função render() ou código top-level
    assert ("def render():" in content or "st.markdown(" in content), (
        "Página 06 deve ter função render() ou conteúdo top-level"
    )


def test_all_pages_have_streamlit_import():
    """Validar que todas as páginas importam streamlit."""
    pages_dir = PROJECT_ROOT / "app" / "views"
    for page_file in pages_dir.glob("0[1-6]_*.py"):
        with open(page_file, "r", encoding="utf-8") as f:
            content = f.read()
        assert "import streamlit" in content, f"{page_file.name} não importa streamlit"


def test_pages_no_spark_initialization():
    """Validar que páginas não inicializam Spark diretamente."""
    pages_dir = PROJECT_ROOT / "app" / "views"
    for page_file in pages_dir.glob("0[1-6]_*.py"):
        with open(page_file, "r", encoding="utf-8") as f:
            content = f.read()
        # Páginas não devem inicializar Spark diretamente
        # Apenas AnalyticsDataService deve lidar com Spark
        assert "SparkSession.builder" not in content, (
            f"{page_file.name} inicializa Spark diretamente"
        )


def test_pages_use_analytics_service():
    """Validar que páginas usam AnalyticsDataService ou design_system."""
    pages_dir = PROJECT_ROOT / "app" / "views"
    for page_file in pages_dir.glob("0[1-6]_*.py"):
        with open(page_file, "r", encoding="utf-8") as f:
            content = f.read()
        # Excetar página Sobre que é conteúdo estático
        if page_file.name != "05_sobre.py":
            # Páginas podem usar AnalyticsDataService ou design_system
            assert ("AnalyticsDataService" in content or "design_system" in content), (
                f"{page_file.name} não usa dados ou design system"
            )


def test_main_app_exists():
    """Validar que app/streamlit_app.py existe."""
    main_app = PROJECT_ROOT / "app" / "streamlit_app.py"
    assert main_app.exists(), f"Arquivo {main_app} não existe"
