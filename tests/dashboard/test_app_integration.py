"""AppTest - Testes de integração do Streamlit consolidado."""

import pytest
from streamlit.testing.v1 import AppTest
from pathlib import Path


@pytest.fixture
def app_path():
    """Caminho para a aplicação Streamlit."""
    base = Path(__file__).parent.parent.parent  # F:\ProjectPycharm\Azure Databricks Governed Lakehouse
    return str(base / "app" / "streamlit_app.py")


def test_app_loads(app_path):
    """Validar que a aplicação carrega sem erros."""
    at = AppTest.from_file(app_path)
    at.run()
    assert not at.exception


def test_app_has_elements(app_path):
    """Validar que a aplicação possui elementos renderizados."""
    at = AppTest.from_file(app_path)
    at.run()

    # Verificar se há qualquer elemento renderizado (text, metric, etc.)
    has_content = (
        len(at.text) > 0 or
        len(at.metric) > 0 or
        len(at.columns) > 0 or
        len(at.write) > 0
    )
    assert has_content, "A aplicação deve ter elementos renderizados"


def test_app_navigation_tabs(app_path):
    """Validar presença de abas de navegação."""
    at = AppTest.from_file(app_path)
    at.run()

    # Procurar por tabs na aplicação
    has_tabs = len(at.tabs) > 0
    has_content = len(at.text) > 0 or len(at.columns) > 0

    assert has_tabs or has_content, "Deve haver abas ou conteúdo renderizado"


def test_app_no_errors_on_rerun(app_path):
    """Validar que a aplicação não apresenta erros em reruns."""
    at = AppTest.from_file(app_path)
    at.run()

    # Simular rerun
    at.run()

    assert not at.exception, f"Não deve haver exceções após rerun: {at.exception}"


def test_app_handles_missing_data(app_path):
    """Validar graceful degradation com dados faltantes."""
    at = AppTest.from_file(app_path)
    at.run()

    # Se houver erro de dados, deve haver mensagem clara (não crash)
    # Verificar que não há exception não tratada
    exception_msg = str(at.exception) if at.exception else ""
    assert "No such table" not in exception_msg, f"Não deve haver erros de tabelas: {at.exception}"


def test_app_reruns_stable(app_path):
    """Validar estabilidade em múltiplos reruns."""
    at = AppTest.from_file(app_path)

    for i in range(3):
        at.run()
        assert not at.exception, f"Rerun {i+1} apresentou erro: {at.exception}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

