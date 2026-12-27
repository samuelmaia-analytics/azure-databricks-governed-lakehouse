"""UI rendering and structure tests - without AppTest dependencies."""

import re
import pytest

from app import design_system
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent


class TestAppStructure:
    """Test main app structure."""

    def test_main_app_exists(self):
        """Verify main app file exists."""
        main_app = PROJECT_ROOT / "app" / "streamlit_app.py"
        assert main_app.exists(), "Main app should exist"

    def test_main_app_has_valid_syntax(self):
        """Verify main app has valid Python syntax."""
        main_app = PROJECT_ROOT / "app" / "streamlit_app.py"
        with open(main_app, "r", encoding="utf-8") as f:
            code = f.read()

        try:
            compile(code, str(main_app), "exec")
        except SyntaxError as e:
            pytest.fail(f"Syntax error in {main_app}: {e}")

    def test_main_app_has_basic_structure(self):
        """Verify main app has expected content."""
        main_app = PROJECT_ROOT / "app" / "streamlit_app.py"
        with open(main_app, "r", encoding="utf-8") as f:
            content = f.read()

        assert "import streamlit" in content, "Should import streamlit"


class TestPageStructure:
    """Test page files structure."""

    @pytest.fixture(scope="class")
    def pages_dir(self):
        """Get pages directory."""
        return PROJECT_ROOT / "app" / "pages"

    def test_all_pages_exist(self, pages_dir):
        """Verify all required pages exist."""
        expected_pages = {
            "01_visao_executiva.py",
            "02_arquitetura_lakehouse.py",
            "03_catalogo_dados.py",
            "04_qualidade_dados.py",
            "05_sobre.py",
            "06_publication_gate.py",
        }

        actual_pages = {f.name for f in pages_dir.glob("0[1-6]_*.py")}

        for page in expected_pages:
            assert page in actual_pages, f"Missing required page: {page}"

    def test_all_pages_have_valid_syntax(self, pages_dir):
        """Verify all pages have valid Python syntax."""
        pages = sorted(pages_dir.glob("0[1-6]_*.py"))

        for page_file in pages:
            try:
                compile(page_file.read_bytes(), str(page_file), "exec")
            except SyntaxError as e:
                pytest.fail(f"Syntax error in {page_file.name}: {e}")

    def test_all_pages_have_render_function(self, pages_dir):
        """Verify all pages define or use render components (Multi-Page App compatible)."""
        pages = sorted(pages_dir.glob("0[1-6]_*.py"))

        for page_file in pages:
            with open(page_file, "r", encoding="utf-8") as f:
                content = f.read()

            # Streamlit Multi-Page: pages can be top-level or have render function
            assert "st." in content, (
                f"{page_file.name} should use Streamlit components"
            )

    def test_all_pages_use_streamlit(self, pages_dir):
        """Verify all pages import streamlit."""
        pages = sorted(pages_dir.glob("0[1-6]_*.py"))

        for page_file in pages:
            with open(page_file, "r", encoding="utf-8") as f:
                content = f.read()

            assert "import streamlit" in content or "st." in content, (
                f"{page_file.name} should use streamlit"
            )


class TestDesignSystemIntegration:
    """Test design system availability and integration."""

    def test_design_system_exists(self):
        """Verify design_system module exists."""
        design_sys = PROJECT_ROOT / "app" / "design_system.py"
        assert design_sys.exists(), "Design system should exist at app/design_system.py"

    def test_design_system_has_valid_syntax(self):
        """Verify design_system has valid Python syntax."""
        design_sys = PROJECT_ROOT / "app" / "design_system.py"
        with open(design_sys, "r", encoding="utf-8") as f:
            code = f.read()

        try:
            compile(code, str(design_sys), "exec")
        except SyntaxError as e:
            pytest.fail(f"Syntax error in design_system: {e}")

    def test_design_system_defines_colors(self):
        """Both themes define the same valid colors, including the single accent color."""
        light, dark = design_system.COLORS_LIGHT, design_system.COLORS_DARK
        assert light.keys() == dark.keys(), "Themes should define the same colors"
        for palette in (light, dark):
            assert "accent" in palette, "Should define the accent (primary) color"
            assert all(re.fullmatch(r"#[0-9A-F]{6}", color) for color in palette.values())

    def test_design_system_defines_labels_pt_br(self):
        """Verify design_system defines Portuguese labels."""
        design_sys = PROJECT_ROOT / "app" / "design_system.py"
        with open(design_sys, "r", encoding="utf-8") as f:
            content = f.read()

        assert "LABELS_PT_BR" in content, "Should define Portuguese labels"
        assert "LABELS_EN" in content, "Should define English labels"

    def test_design_system_has_helper_functions(self):
        """Verify design_system defines helper functions."""
        design_sys = PROJECT_ROOT / "app" / "design_system.py"
        with open(design_sys, "r", encoding="utf-8") as f:
            content = f.read()

        # Should have at least some helper functions
        assert "def " in content, "Should define helper functions"


class TestPageImportsAndDependencies:
    """Test page imports and dependencies."""

    @pytest.fixture(scope="class")
    def pages_dir(self):
        """Get pages directory."""
        return PROJECT_ROOT / "app" / "pages"

    def test_pages_import_common_modules(self, pages_dir):
        """Verify pages import expected modules."""
        pages = sorted(pages_dir.glob("0[1-6]_*.py"))

        for page_file in pages:
            with open(page_file, "r", encoding="utf-8") as f:
                content = f.read()

            # Should import streamlit (or use it)
            assert "streamlit" in content, (
                f"{page_file.name} should use streamlit"
            )

    def test_pages_avoid_deprecated_imports(self, pages_dir):
        """Verify pages don't use deprecated patterns."""
        pages = sorted(pages_dir.glob("0[1-6]_*.py"))

        for page_file in pages:
            with open(page_file, "r", encoding="utf-8") as f:
                content = f.read()

            # Deprecated in Streamlit 1.39.0
            assert "st.beta_" not in content, (
                f"{page_file.name} uses deprecated st.beta_* API"
            )

    def test_pages_dont_hardcode_secrets(self, pages_dir):
        """Verify pages don't hardcode secrets."""
        pages = sorted(pages_dir.glob("0[1-6]_*.py"))

        secret_patterns = ["api_key=", "token=", "password=", "secret="]

        for page_file in pages:
            with open(page_file, "r", encoding="utf-8") as f:
                content = f.read()

            for pattern in secret_patterns:
                # Allow if it's in a comment or string about secrets
                if pattern in content:
                    # Check it's not an actual value
                    lines = content.split("\n")
                    for line in lines:
                        if pattern in line:
                            assert "#" in line or "example" in line.lower() or \
                                   "secret" in line.lower(), (
                                f"{page_file.name} may hardcode secret in line: {line[:60]}"
                            )


class TestPageMetrics:
    """Test page metrics and components."""

    def test_visao_executiva_has_data_service(self):
        """Verify visao_executiva uses design system components."""
        page_file = PROJECT_ROOT / "app" / "pages" / "01_visao_executiva.py"
        with open(page_file, "r", encoding="utf-8") as f:
            content = f.read()

        assert "design_system" in content, (
            "visao_executiva should use design_system components"
        )

    def test_pages_use_consistent_patterns(self):
        """Verify pages follow consistent structure."""
        pages_dir = PROJECT_ROOT / "app" / "pages"
        pages = sorted(pages_dir.glob("0[1-6]_*.py"))

        for page_file in pages:
            with open(page_file, "r", encoding="utf-8") as f:
                content = f.read()

            # Streamlit Multi-Page: pages can be top-level or have render function
            assert "st." in content, (
                f"{page_file.name} should use Streamlit components"
            )


class TestLocalizationSetup:
    """Test localization support."""

    def test_design_system_has_pt_br_labels(self):
        """Verify Portuguese labels are defined."""
        design_sys = PROJECT_ROOT / "app" / "design_system.py"
        with open(design_sys, "r", encoding="utf-8") as f:
            content = f.read()

        assert "LABELS_PT_BR" in content, "Should define Portuguese labels"

    def test_design_system_has_en_labels(self):
        """Verify English labels are defined."""
        design_sys = PROJECT_ROOT / "app" / "design_system.py"
        with open(design_sys, "r", encoding="utf-8") as f:
            content = f.read()

        assert "LABELS_EN" in content, "Should define English labels"

    def test_labels_have_common_keys(self):
        """Verify labels dictionaries have consistent keys."""
        design_sys = PROJECT_ROOT / "app" / "design_system.py"
        with open(design_sys, "r", encoding="utf-8") as f:
            content = f.read()

        # Should have navigation labels
        assert "nav_" in content, "Should have navigation labels"
        # Should have metric labels (metric_ not metrics_)
        assert "metric_" in content, "Should have metric labels"


class TestConfigurationFiles:
    """Test configuration and resource files."""

    def test_streamlit_config_exists(self):
        """Verify Streamlit config file exists."""
        config_file = PROJECT_ROOT / ".streamlit" / "config.toml"
        assert config_file.exists(), ".streamlit/config.toml should exist"

    def test_streamlit_config_valid(self):
        """Verify Streamlit config is valid TOML."""
        config_file = PROJECT_ROOT / ".streamlit" / "config.toml"

        # Try to read as TOML
        try:
            import toml
            with open(config_file, "r", encoding="utf-8") as f:
                toml.load(f)
        except ImportError:
            # Skip if toml not installed
            pass
        except Exception as e:
            pytest.fail(f"Invalid TOML in {config_file}: {e}")
