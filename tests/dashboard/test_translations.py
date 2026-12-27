"""Todo texto da interface precisa existir em português e em inglês."""

import ast
import json
import re
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from app import design_system, presentation
from src.quality.checks import REFERENTIAL_CHECKS, UNIQUENESS_CHECKS
from src.quality.rules import RULES

APP_DIR = Path(__file__).resolve().parents[2] / "app"
ENTRY = APP_DIR / "streamlit_app.py"
SCRIPTS = [ENTRY, *sorted((APP_DIR / "pages").glob("0*.py"))]
SOURCES = [*SCRIPTS, APP_DIR / "home.py", APP_DIR / "design_system.py"]

# Nomes próprios e termos técnicos escritos do mesmo modo nos dois idiomas.
SAME_IN_BOTH = {
    "Publication Gate", "Bronze", "Silver", "Gold", "Serving", "SHA-256", "Status",
    "GitHub · Portfolio", "DEMO_SYNTHETIC_DETERMINISTIC",
}


def rendered_texts(script, lang):
    """Rótulos, textos e células de uma página, na ordem em que aparecem."""
    page = AppTest.from_file(str(script), default_timeout=60)
    page.session_state["lang"] = lang
    page.run()
    assert not page.exception
    texts = []
    for item in [*page.main, *page.sidebar]:
        if item.type == "plotly_chart":
            layout = json.loads(item.proto.spec)["layout"]
            texts += [layout[axis]["title"].get("text", "") for axis in ("xaxis", "yaxis")]
            continue
        # O seletor sempre tem um valor; o texto interno de seleção vazia não aparece.
        fields = ("label", "value") if item.type == "selectbox" else ("label", "value", "placeholder")
        for field in fields:
            text = getattr(item, field, None)
            if isinstance(text, str) and "<style>" not in text:
                texts += re.split(r"<[^>]+>|\n", text)
    return [text.strip() for text in texts if text.strip()]


def is_neutral(text):
    """Números, identificadores e caminhos não têm idioma."""
    return (
        text in SAME_IN_BOTH
        or not re.search(r"[A-Za-zÀ-ÿ]{2}", text)
        or re.fullmatch(r"[a-z0-9]+([_/.][a-z0-9_]+)+", text) is not None
        or re.fullmatch(r"[0-9a-f]{64}", text) is not None
        or text in {"pt_BR", "en", "dark", "light", "all", "reordered", "aisle", "department"}
    )


@pytest.mark.parametrize("script", SCRIPTS, ids=lambda path: path.stem)
def test_every_rendered_text_changes_with_the_language(script):
    portuguese, english = (rendered_texts(script, lang) for lang in ("pt_BR", "en"))
    assert len(portuguese) == len(english) > 5
    untranslated = [
        text for text, other in zip(portuguese, english, strict=True)
        if text == other and not is_neutral(text)
    ]
    assert not untranslated


def literal(node):
    """Texto fixo de uma string ou f-string, sem as partes calculadas."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        return "".join(part.value for part in node.values if isinstance(part, ast.Constant))
    return None


def translation_calls(tree):
    return [
        node for node in ast.walk(tree)
        if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "tr"
    ]


@pytest.mark.parametrize("source", SOURCES, ids=lambda path: path.stem)
def test_translation_calls_have_two_different_texts(source):
    """Cobre também os textos que só aparecem em caso de falha ou busca vazia."""
    for call in translation_calls(ast.parse(source.read_text(encoding="utf-8-sig"))):
        texts = [literal(argument) for argument in call.args]
        assert len(texts) == 2 and all(texts), f"linha {call.lineno}: falta um idioma"
        assert texts[0].strip() and texts[1].strip(), f"linha {call.lineno}: texto vazio"
        assert texts[0] != texts[1], f"linha {call.lineno}: textos iguais"


@pytest.mark.parametrize("source", [*SCRIPTS[1:], APP_DIR / "home.py"], ids=lambda path: path.stem)
def test_visible_literals_are_inside_a_translation(source):
    """Uma frase passada direto a um componente existiria em um só idioma."""
    tree = ast.parse(source.read_text(encoding="utf-8-sig"))
    translated = {id(child) for call in translation_calls(tree) for child in ast.walk(call)}
    loose = [
        (node.lineno, text)
        for call in ast.walk(tree)
        if isinstance(call, ast.Call)
        and (
            getattr(getattr(call.func, "value", None), "id", "") == "st"
            or getattr(call.func, "id", "").startswith("render_")
        )
        for node in ast.walk(call)
        if id(node) not in translated
        and (text := literal(node))
        and re.search(r"[A-Za-zÀ-ÿ]{2,} [A-Za-zÀ-ÿ]{2,}", re.sub(r"\]\([^)]*\)", "]", text))
        and text not in SAME_IN_BOTH
        and not text.startswith("Samuel Maia: ")
    ]
    assert not loose


def test_labels_and_data_names_have_both_languages():
    assert design_system.LABELS_PT_BR.keys() == design_system.LABELS_EN.keys()
    for names in (presentation.DATASETS, presentation.VERIFICATIONS, presentation.GATE_REASONS):
        assert all(pt.strip() and en.strip() and pt != en for pt, en in names.values())
    for _, pt, en in presentation.PUBLICATION_STATUS.values():
        assert pt.strip() and en.strip() and pt != en


def test_every_dataset_and_verification_has_a_name():
    assert presentation.DATASETS.keys() == RULES.keys()
    names = {rule.name for rules in RULES.values() for rule in rules}
    names |= {check.name for check in (*REFERENTIAL_CHECKS, *UNIQUENESS_CHECKS)}
    assert presentation.VERIFICATIONS.keys() == names


@pytest.mark.parametrize(
    ("reason", "portuguese", "english"),
    [
        ("Taxa de erro 2.00% excede 1.00%", "2,00% das linhas com erro; o limite é 1,00%",
         "2.00% of rows have errors; the limit is 1.00%"),
        ("ERROR: primary_key_unique; Há registros com WARNING",
         "Não passou em: Chave sem repetição; Há linhas com aviso",
         "Did not pass: Key has no duplicates; Some rows have warnings"),
        ("motivo novo", "motivo novo", "motivo novo"),
    ],
)
def test_gate_reason_keeps_its_meaning(reason, portuguese, english):
    assert presentation.gate_reason(reason) == portuguese
    assert presentation.gate_reason(reason, "en") == english
