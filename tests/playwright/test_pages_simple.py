"""Smoke + screenshots por página.

Usa fixtures do plugin pytest-playwright (page) e não inicializa sync_playwright.

Pré-requisito: app Streamlit rodando em http://127.0.0.1:8504.
"""

from __future__ import annotations

import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest

STREAMLIT_URL = "http://127.0.0.1:8504"

PAGES = {
    "home": f"{STREAMLIT_URL}/",
    "visao_executiva": f"{STREAMLIT_URL}/?p=01_visao_executiva",
    "arquitetura_lakehouse": f"{STREAMLIT_URL}/?p=02_arquitetura_lakehouse",
    "catalogo_dados": f"{STREAMLIT_URL}/?p=03_catalogo_dados",
    "qualidade_dados": f"{STREAMLIT_URL}/?p=04_qualidade_dados",
    "publication_gate": f"{STREAMLIT_URL}/?p=06_publication_gate",
    "execucoes": f"{STREAMLIT_URL}/?p=07_execucoes",
    "sobre": f"{STREAMLIT_URL}/?p=05_sobre",
}

@pytest.fixture(autouse=True)
def local_requests_only(page):
    def route_request(route):
        if route.request.url.startswith("http://127.0.0.1:"):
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
            complete = page.get_by_role("heading", name="Por onde continuar")
        else:
            complete = page.locator(".ds-footer")
        error = page.get_by_test_id("stException")
        complete.or_(error).first.wait_for(timeout=30000)
        assert error.count() == 0, error.all_inner_texts()
        assert app_path(page) == ("/" if slug == "home" else f"/{slug}"), "endereço antigo"

        screenshot = tmp_path / f"smoke_{slug}_1920x1080.png"
        page.screenshot(path=str(screenshot), full_page=False)
        assert screenshot.exists(), f"Screenshot não salvo: {screenshot}"

        assert not console_errors, f"Erros no console: {console_errors}"

    def test_responsive_resolutions(self, page, tmp_path):
        """Captura screenshots nas três resoluções exigidas."""
        for w, h, name in [(3440, 1440, "3440x1440"), (1920, 1080, "1920x1080"), (1366, 768, "1366x768")]:
            page.set_viewport_size({"width": w, "height": h})
            page.goto(PAGES["visao_executiva"], wait_until="domcontentloaded", timeout=30000)
            page.get_by_test_id("stMetric").first.wait_for(timeout=30000)
            screenshot = tmp_path / f"visao_executiva_{name}.png"
            page.screenshot(path=str(screenshot), full_page=False)
            assert screenshot.exists()


MENU = {
    "Executive Overview": "/visao_executiva",
    "Quality": "/qualidade_dados",
    "Publication Gate": "/publication_gate",
    "Runs": "/execucoes",
    "Architecture": "/arquitetura_lakehouse",
    "Catalog": "/catalogo_dados",
    "About": "/sobre",
    "Home": "/",
}


def app_path(page):
    return page.url.removeprefix(STREAMLIT_URL)


def choose(page, label, option):
    page.get_by_test_id("stSidebar").get_by_label(label).click()
    page.get_by_role("option", name=option).click()


def brightness(locator, prop):
    """Média dos canais RGB de uma cor calculada, de 0 a 255."""
    return locator.evaluate(
        "(node, prop) => { const c = getComputedStyle(node)[prop].match(/[\\d.]+/g).map(Number);"
        " return (c[0] + c[1] + c[2]) / 3; }",
        prop,
    )


def wait_for_light_theme(page):
    """O título aparece antes da cor: espera o tema claro e falha se ele não vier em 5 s."""
    page.wait_for_function(
        "getComputedStyle(document.querySelector('.stApp')).backgroundColor == 'rgb(255, 255, 255)'",
        timeout=5000,
    )


def background(page):
    return page.get_by_test_id("stApp").evaluate("node => getComputedStyle(node).backgroundColor")


@pytest.fixture
def new_server(tmp_path):
    """Servidor recém-ligado: a navegação só é registrada no primeiro acesso."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    with (tmp_path / "streamlit.log").open("wb") as log:
        process = subprocess.Popen(
            [sys.executable, "-m", "streamlit", "run", "app/streamlit_app.py", f"--server.port={port}",
             "--server.headless=true", "--server.address=127.0.0.1"],
            cwd=Path(__file__).resolve().parents[2], stdout=log, stderr=log,
        )
        try:
            for _ in range(60):
                try:
                    urllib.request.urlopen(f"http://127.0.0.1:{port}/_stcore/health", timeout=2)
                    break
                except OSError:
                    time.sleep(0.5)
            yield f"http://127.0.0.1:{port}"
        finally:
            process.terminate()
            process.wait(timeout=20)


class TestFirstAccess:
    def test_direct_link_opens_with_menu_theme_and_language(self, page, new_server):
        """Um link direto pode ser o primeiro acesso depois de o servidor ligar."""
        page.goto(f"{new_server}/execucoes?lang=en&theme=light")
        page.get_by_role("heading", name="Runs", level=1).or_(
            page.get_by_role("heading", name="Execuções", level=1)
        ).wait_for()
        page.locator(".ds-footer").wait_for()
        assert page.get_by_test_id("stSidebarNav").get_by_role("link", name="Home", exact=True).count() == 1
        assert background(page) == "rgb(255, 255, 255)"
        assert page.get_by_role("dialog").count() == 0


class TestRuns:
    def test_choosing_a_refused_run_explains_it(self, page):
        page.goto(PAGES["execucoes"])
        page.get_by_role("tab", name="Detalhe de uma execução").click()
        page.get_by_test_id("stMain").get_by_role("combobox").click()
        page.get_by_role("option", name="3 · Bronze à Gold · Recusada").click()
        page.get_by_role("heading", name="Por que o Gate recusou?").wait_for()
        assert page.get_by_role("row", name="Hora entre 0 e 23").count() == 1


class TestArchitecture:
    @pytest.mark.parametrize(
        ("query", "theme", "pause", "title"),
        [("", "dark", "Pausar", "Decisão"), ("?lang=en&theme=light", "light", "Pause", "Decision")],
    )
    def test_diagram_follows_page_and_explains_a_component(self, page, query, theme, pause, title):
        page.goto(f"{STREAMLIT_URL}/arquitetura_lakehouse{query}")
        diagram = page.frame_locator("iframe[srcdoc*='particles']")
        diagram.locator(f"html[data-theme='{theme}']").wait_for()
        diagram.get_by_role("button", name=pause, exact=True).click()
        diagram.locator("#n-decision").click()
        diagram.get_by_role("heading", name=title, exact=True).wait_for()
        assert "publication_gate.py" in diagram.locator("#detail").inner_text()


class TestNavigation:
    def test_menu_keeps_single_tab_theme_and_language(self, page):
        page.set_viewport_size({"width": 1440, "height": 1000})
        page.goto(STREAMLIT_URL)
        page.get_by_role("heading", name="Por onde continuar").wait_for()
        choose(page, "Tema", "Claro")
        wait_for_light_theme(page)
        choose(page, "Idioma", "English")
        menu = page.get_by_test_id("stSidebarNav")
        menu.get_by_role("link", name="Home").wait_for()

        for name, path in MENU.items():
            menu.get_by_role("link", name=name, exact=True).click()
            # O endereço guarda as duas escolhas diferentes do padrão.
            page.wait_for_url(f"{STREAMLIT_URL}{path}?lang=en&theme=light")
            page.locator(".ds-footer").wait_for(state="attached")
            page.wait_for_function("!document.querySelector('[data-stale=true]')")
            assert len(page.context.pages) == 1, f"{name} abriu outra aba"
            assert background(page) == "rgb(255, 255, 255)", f"{name} perdeu o tema"
            assert menu.get_by_role("link", name="Home").is_visible(), f"{name} perdeu o idioma"

    def test_home_links_open_in_same_tab(self, page):
        for index in range(5):
            page.goto(STREAMLIT_URL)
            page.get_by_test_id("stPageLink-NavLink").nth(4).wait_for()
            page.get_by_test_id("stPageLink-NavLink").nth(index).click()
            page.wait_for_url(lambda url: url.rstrip("/") != STREAMLIT_URL)
            assert len(page.context.pages) == 1

    def test_direct_address_reload_back_and_forward(self, page):
        page.set_viewport_size({"width": 1440, "height": 1000})
        title = page.get_by_role("heading", name="Visão Executiva", level=1)
        page.goto(f"{STREAMLIT_URL}/visao_executiva")
        title.wait_for()
        page.reload()
        title.wait_for()
        page.get_by_test_id("stSidebarNav").get_by_role("link", name="Sobre").click()
        page.wait_for_url("**/sobre")
        page.go_back()
        title.wait_for()
        assert app_path(page) == "/visao_executiva"
        page.go_forward()
        page.wait_for_url("**/sobre")
        title.wait_for(state="hidden")

    def test_theme_and_language_survive_reload_and_back(self, page):
        page.set_viewport_size({"width": 1440, "height": 1000})
        page.goto(f"{STREAMLIT_URL}/visao_executiva")
        page.get_by_role("heading", name="Visão Executiva", level=1).wait_for()
        choose(page, "Tema", "Claro")
        choose(page, "Idioma", "English")
        page.wait_for_url("**/visao_executiva?lang=en&theme=light")
        page.reload()
        overview = page.get_by_role("heading", name="Executive Overview", level=1)
        overview.wait_for()
        wait_for_light_theme(page)

        page.get_by_test_id("stSidebarNav").get_by_role("link", name="About").click()
        page.wait_for_url("**/sobre?lang=en&theme=light")
        # Um único Voltar basta: gravar a preferência não cria entrada no histórico.
        page.go_back()
        overview.wait_for()
        page.wait_for_url("**/visao_executiva?lang=en&theme=light")
        wait_for_light_theme(page)

    @pytest.mark.parametrize("query,dark", [("", True), ("?theme=light", False)])
    def test_tabs_and_options_follow_the_theme(self, page, query, dark):
        """O estilo depende do HTML do Streamlit, que pode mudar a cada versão."""
        page.goto(f"{STREAMLIT_URL}/arquitetura_lakehouse{query}")
        tab = page.get_by_role("tab", selected=False).first.locator("p")
        tab.wait_for()
        if not dark:
            wait_for_light_theme(page)
        assert (brightness(tab, "color") > 128) is dark
        page.get_by_test_id("stSelectbox").last.get_by_role("combobox").click()
        option = page.get_by_role("option").first
        option.wait_for()
        assert (brightness(option, "color") > 128) is dark
        assert (brightness(option, "backgroundColor") < 128) is dark

    def test_unknown_preference_in_address_is_ignored(self, page):
        page.goto(f"{STREAMLIT_URL}/visao_executiva?lang=fr&theme=neon")
        page.get_by_role("heading", name="Visão Executiva", level=1).wait_for()
        page.wait_for_url(f"{STREAMLIT_URL}/visao_executiva")

    def test_only_external_links_open_new_tab(self, page):
        page.goto(STREAMLIT_URL)
        page.get_by_role("heading", name="Por onde continuar").wait_for()
        targets = page.locator("a[target=_blank]").evaluate_all("links => links.map(a => a.href)")
        assert len(targets) == 2
        assert not [url for url in targets if url.startswith(STREAMLIT_URL)]

    @pytest.mark.parametrize("width", [1440, 768, 390])
    @pytest.mark.parametrize("path", sorted(MENU.values()))
    def test_content_is_not_covered_or_cut(self, page, width, path):
        """O menu não cobre o conteúdo ao abrir e não há rolagem lateral."""
        page.set_viewport_size({"width": width, "height": 900})
        page.goto(f"{STREAMLIT_URL}{path}")
        page.locator(".ds-footer").wait_for(state="attached")
        sidebar = page.get_by_test_id("stSidebar").bounding_box()
        lead = page.locator(".app-lead").bounding_box()
        assert sidebar["x"] + sidebar["width"] <= lead["x"]
        main = page.get_by_test_id("stMain")
        assert main.evaluate("node => node.scrollWidth <= node.clientWidth")
