"""Smoke + screenshots por página.

Usa fixtures do plugin pytest-playwright (page) e não inicializa sync_playwright.

Pré-requisito: app Streamlit rodando em http://127.0.0.1:8504.
"""

from __future__ import annotations

import pytest

STREAMLIT_URL = "http://127.0.0.1:8504"

PAGES = {
    "home": f"{STREAMLIT_URL}/",
    "visao_executiva": f"{STREAMLIT_URL}/?p=01_visao_executiva",
    "arquitetura_lakehouse": f"{STREAMLIT_URL}/?p=02_arquitetura_lakehouse",
    "catalogo_dados": f"{STREAMLIT_URL}/?p=03_catalogo_dados",
    "qualidade_dados": f"{STREAMLIT_URL}/?p=04_qualidade_dados",
    "publication_gate": f"{STREAMLIT_URL}/?p=06_publication_gate",
    "sobre": f"{STREAMLIT_URL}/?p=05_sobre",
}

@pytest.fixture(autouse=True)
def local_requests_only(page):
    def route_request(route):
        if route.request.url.startswith(f"{STREAMLIT_URL}/"):
            route.continue_()
        else:
            route.abort()

    page.route("**/*", route_request)


class TestPageValidation:
    @pytest.mark.parametrize("slug", PAGES)
    def test_pages_load_and_screenshot(self, page, tmp_path, slug):
        """Carrega cada página e captura screenshot."""
        page.set_viewport_size({"width": 1920, "height": 1080})

        console_errors: list[str] = []

        def on_console(msg):
            if msg.type == "error":
                console_errors.append(msg.text)

        page.on("console", on_console)

        page.goto(PAGES[slug], wait_until="domcontentloaded", timeout=30000)
        if slug == "home":
            complete = page.get_by_role("heading", name="Stack Tecnológico")
        else:
            complete = page.locator(".ds-footer")
        error = page.get_by_test_id("stException")
        complete.or_(error).first.wait_for(timeout=30000)
        assert error.count() == 0, error.all_inner_texts()

        screenshot = tmp_path / f"smoke_{slug}_1920x1080.png"
        page.screenshot(path=str(screenshot), full_page=False)
        assert screenshot.exists(), f"Screenshot não salvo: {screenshot}"

        assert not console_errors, f"Erros no console: {console_errors}"

    def test_responsive_resolutions(self, page, tmp_path):
        """Captura screenshots nas três resoluções exigidas."""
        for w, h, name in [(3440, 1440, "3440x1440"), (1920, 1080, "1920x1080"), (1366, 768, "1366x768")]:
            page.set_viewport_size({"width": w, "height": h})
            page.goto(PAGES["visao_executiva"], wait_until="domcontentloaded", timeout=30000)
            page.locator(".ds-kpi").first.wait_for(timeout=30000)
            screenshot = tmp_path / f"visao_executiva_{name}.png"
            page.screenshot(path=str(screenshot), full_page=False)
            assert screenshot.exists()
