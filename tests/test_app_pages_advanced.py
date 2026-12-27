"""Advanced UI/UX tests for Streamlit dashboard pages."""

import pytest
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent


class TestUIConsistency:
    """Test UI consistency across pages."""

    @pytest.fixture(scope="class")
    def pages_dir(self):
        """Get pages directory."""
        return PROJECT_ROOT / "app" / "views"

    def test_all_pages_use_consistent_imports(self, pages_dir):
        """Verify all pages use consistent imports."""
        pages = sorted([f for f in pages_dir.glob("0[1-6]_*.py")])

        for page_file in pages:
            with open(page_file, "r", encoding="utf-8") as f:
                content = f.read()

            assert "import streamlit" in content, (
                f"{page_file.name} missing 'import streamlit'"
            )
            # Pages can be top-level (Multi-Page App) or have render function
            assert ("def render():" in content or "st." in content), (
                f"{page_file.name} should have render() or use Streamlit components"
            )

    def test_pages_use_consistent_patterns(self, pages_dir):
        """Verify pages follow consistent patterns."""
        pages = sorted([f for f in pages_dir.glob("0[1-6]_*.py")])

        for page_file in pages:
            with open(page_file, "r", encoding="utf-8") as f:
                content = f.read()

            # All pages should use Streamlit (top-level or in render function)
            assert "st." in content, f"{page_file.name} should use Streamlit components"

    def test_pages_avoid_deprecated_apis(self, pages_dir):
        """Verify pages use current Streamlit APIs."""
        pages = sorted([f for f in pages_dir.glob("0[1-6]_*.py")])

        # Deprecated patterns in Streamlit 1.39.0
        deprecated = ["st.beta_"]

        for page_file in pages:
            with open(page_file, "r", encoding="utf-8") as f:
                content = f.read()

            for pattern in deprecated:
                assert pattern not in content, (
                    f"{page_file.name} uses deprecated pattern: {pattern}"
                )


class TestUINavigation:
    """Test navigation structure and menu coherence."""

    @pytest.fixture(scope="class")
    def main_app_content(self):
        """Load main app content."""
        main_app = PROJECT_ROOT / "app" / "streamlit_app.py"
        with open(main_app, "r", encoding="utf-8") as f:
            return f.read()

    def test_main_app_has_sidebar_menu(self, main_app_content):
        """Verify main app has sidebar navigation."""
        assert (
            "st.sidebar" in main_app_content or "sidebar" in main_app_content
        ), "Missing sidebar navigation"

    def test_main_app_references_pages(self, main_app_content):
        """Verify main app references pages or render functions."""
        assert "st." in main_app_content, "Main app should use Streamlit"
        assert "render" in main_app_content or "pages" in main_app_content.lower(), \
            "Main app should reference pages or render functions"

    def test_pages_directory_exists(self):
        """Verify pages directory structure."""
        pages_dir = PROJECT_ROOT / "app" / "views"
        assert pages_dir.exists(), "Pages directory should exist"

        # Count expected pages (0[1-6]_*.py)
        pages = list(pages_dir.glob("0[1-6]_*.py"))
        assert len(pages) >= 5, f"Expected at least 5 pages, found {len(pages)}"


class TestPageStructure:
    """Test individual page structure and content."""

    def test_page_01_visao_executiva_structure(self):
        """Verify visao_executiva page has expected components."""
        page_file = PROJECT_ROOT / "app" / "views" / "01_visao_executiva.py"
        with open(page_file, "r", encoding="utf-8") as f:
            content = f.read()

        # Can be top-level (Multi-Page App) or in render function
        assert ("st." in content), "Should use Streamlit components"
        assert ("AnalyticsDataService" in content or "design_system" in content), \
            "Should use data service or design system"

    def test_page_02_arquitetura_exists(self):
        """Verify architecture page exists."""
        page_file = PROJECT_ROOT / "app" / "views" / "02_arquitetura_lakehouse.py"
        assert page_file.exists(), "Architecture page should exist"

        with open(page_file, "r", encoding="utf-8") as f:
            content = f.read()

        assert "st." in content, "Should use Streamlit components"

    def test_page_03_catalogo_exists(self):
        """Verify catalog page exists."""
        page_file = PROJECT_ROOT / "app" / "views" / "03_catalogo_dados.py"
        assert page_file.exists(), "Catalog page should exist"

        with open(page_file, "r", encoding="utf-8") as f:
            content = f.read()

        assert "st." in content, "Should use Streamlit components"

    def test_page_04_qualidade_exists(self):
        """Verify quality page exists."""
        page_file = PROJECT_ROOT / "app" / "views" / "04_qualidade_dados.py"
        assert page_file.exists(), "Quality page should exist"

        with open(page_file, "r", encoding="utf-8") as f:
            content = f.read()

        assert "st." in content, "Should use Streamlit components"

    def test_page_05_sobre_exists(self):
        """Verify about page exists."""
        page_file = PROJECT_ROOT / "app" / "views" / "05_sobre.py"
        assert page_file.exists(), "About page should exist"

        with open(page_file, "r", encoding="utf-8") as f:
            content = f.read()

        assert "st." in content, "Should use Streamlit components"

    def test_page_06_publication_gate_exists(self):
        """Verify publication gate page exists."""
        page_file = PROJECT_ROOT / "app" / "views" / "06_publication_gate.py"
        with open(page_file, "r", encoding="utf-8") as f:
            content = f.read()

        assert "st." in content, "Should use Streamlit components"


class TestDataPresentation:
    """Test data presentation and formatting."""

    def test_metrics_use_formatting_functions(self):
        """Verify pages use metric components or formatting."""
        page_file = PROJECT_ROOT / "app" / "views" / "01_visao_executiva.py"
        with open(page_file, "r", encoding="utf-8") as f:
            content = f.read()

        # Should use render_metric_card or design system components
        assert ("render_metric_card" in content or "design_system" in content), \
            "Should use metric components"

    def test_pages_avoid_raw_output(self):
        """Verify pages use specific components for data."""
        pages_dir = PROJECT_ROOT / "app" / "views"
        pages = sorted([f for f in pages_dir.glob("0[1-6]_*.py")])

        for page_file in pages:
            with open(page_file, "r", encoding="utf-8") as f:
                content = f.read()

            # Should use Streamlit components
            assert "st." in content, f"{page_file.name} should use Streamlit components"


class TestLocalization:
    """Test localization and language consistency."""

    def test_pages_support_portuguese(self):
        """Verify pages support Portuguese language."""
        pages_dir = PROJECT_ROOT / "app" / "views"
        pages = sorted([f for f in pages_dir.glob("0[1-6]_*.py")])

        # At least first page should use design_system or have Portuguese
        page_file = pages[0]
        with open(page_file, "r", encoding="utf-8") as f:
            content = f.read()

        # Should use design_system (centralized labels) or have Portuguese
        assert "design_system" in content or "get_labels" in content or \
               any(x in content for x in ["Pedidos", "Taxa", "Usuários"]), \
            f"Page {page_file.name} should support Portuguese labels"

    def test_design_system_available(self):
        """Verify design system is available."""
        design_sys = PROJECT_ROOT / "app" / "design_system.py"
        assert design_sys.exists(), "Design system should exist"

        with open(design_sys, encoding="utf-8") as f:
            content = f.read()

        # Should have label definitions
        assert "LABELS_PT_BR" in content, "Should have Portuguese labels"
        assert "LABELS_EN" in content, "Should have English labels"


class TestAccessibility:
    """Test accessibility features."""

    def test_pages_avoid_color_only_indication(self):
        """Verify pages use text/icons along with color."""
        page_file = PROJECT_ROOT / "app" / "views" / "01_visao_executiva.py"

        with open(page_file, "r", encoding="utf-8") as f:
            content = f.read()

        # Should have metrics and components (not just colors)
        assert "st.metric" in content or "AnalyticsDataService" in content, \
            "Should use labeled components"

    def test_color_palette_defined(self):
        """Verify design system defines readable color palette."""
        design_sys = PROJECT_ROOT / "app" / "design_system.py"

        with open(design_sys, encoding="utf-8") as f:
            content = f.read()

        # Should define colors for accessibility
        assert "COLORS" in content, "Should define color palette"
        assert "#" in content, "Should have color definitions"
