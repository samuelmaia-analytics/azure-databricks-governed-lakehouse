"""Os diagramas publicados precisam acompanhar o gerador e o código que descrevem."""

import re
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest

from app.design_system import COLORS_DARK, COLORS_LIGHT
from src.bronze.ingest import DATASETS
from src.gold_to_serving import AGGREGATES, GOLD_TABLES
from src.quality.checks import REFERENTIAL_CHECKS, UNIQUENESS_CHECKS
from src.quality.publication_gate import DEFAULT_POLICY, PublicationStatus
from src.quality.rules import get_rules

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import generate_architecture_diagrams as generator  # noqa: E402
from architecture_spec import DASHBOARD, DIAGRAMS, EXECUTIVE, EXECUTIVE_EN, TECHNICAL  # noqa: E402

EVERY = (*DIAGRAMS, EXECUTIVE_EN, *DASHBOARD.values())
NODES = {
    node["id"]: " ".join([node["tech"], *node["lines"], node["detail"]]) for node in TECHNICAL["nodes"]
}


@pytest.mark.parametrize("diagram", DIAGRAMS, ids=lambda diagram: diagram["id"])
def test_published_files_match_the_generator(diagram):
    for name, content in generator.text_outputs(diagram).items():
        published = generator.OUTPUT / diagram["id"] / name
        assert published.read_text(encoding="utf-8") == content, f"Regenere {published}"


def test_english_page_matches_the_generator():
    for name, content in generator.english_outputs().items():
        published = generator.OUTPUT / "executive" / name
        assert published.read_text(encoding="utf-8") == content, f"Regenere {published}"


def test_english_view_translates_every_visible_text():
    same = {"Data Quality", "Publication Gate", "Azure Databricks", "Free Edition"}
    visible = {"title", "subtitle", "caption", "label", "lines", "tech", "detail", "text", "rows", "pill"}

    def texts(value, shown=False):
        """Textos visíveis, na ordem do modelo."""
        if isinstance(value, str):
            return [value] if shown else []
        if isinstance(value, dict):
            return [found for key, item in value.items() if key != "evidence"
                    for found in texts(item, key in visible)]
        if isinstance(value, list | tuple):
            return [found for item in value for found in texts(item, shown)]
        return []

    identifiers = {node["id"] for node in EXECUTIVE["nodes"]} | {"ok", "bad", "windows", "databricks"}
    pairs = list(zip(texts(EXECUTIVE), texts(EXECUTIVE_EN), strict=True))
    assert len(pairs) > 80
    assert not [pt for pt, en in pairs if pt == en and pt not in same | identifiers]
    page = generator.html_page(EXECUTIVE_EN)
    assert not [name for name, _ in generator.STATES.values() if name in page]
    assert not [name for name in generator.KINDS.values() if f">{name}<" in page]
    for left, right in zip(EXECUTIVE["nodes"], EXECUTIVE_EN["nodes"], strict=True):
        assert (left["id"], left["at"], left["evidence"]) == (right["id"], right["at"], right["evidence"])


def test_dashboard_files_match_the_generator():
    for name, content in generator.dashboard_outputs().items():
        published = generator.DASHBOARD_OUTPUT / name
        assert published.read_text(encoding="utf-8") == content, f"Regenere {published}"


def test_evidence_exists_and_report_lists_the_same_files():
    # O gerador falha se um trecho sumir. A linha pode mudar sem invalidar o relatório.
    def without_lines(content):
        return re.sub(r":\d+`", "`", content)

    published = (generator.OUTPUT / "EVIDENCE.md").read_text(encoding="utf-8")
    assert without_lines(published) == without_lines(generator.evidence_report())


def test_missing_evidence_stops_the_generation():
    with pytest.raises(ValueError, match="Evidência não encontrada"):
        generator.locate(("README.md", "trecho que não existe no arquivo"))


def test_dashboard_languages_share_the_flow_and_differ_in_text():
    pt, en = DASHBOARD["pt_BR"], DASHBOARD["en"]
    assert generator.LABELS["pt"].keys() == generator.LABELS["en"].keys()
    assert [node["id"] for node in pt["nodes"]] == [node["id"] for node in en["nodes"]]
    for left, right in zip(pt["nodes"], en["nodes"], strict=True):
        assert left["detail"] != right["detail"] and left["title"] != right["title"]
        assert left["evidence"] == right["evidence"]
    for left, right in zip(pt["scenes"], en["scenes"], strict=True):
        assert left["text"] != right["text"]
        assert (left["nodes"], left["edges"]) == (right["nodes"], right["edges"])
    page = generator.html_page(en)
    assert '<html lang="en" data-theme="light" data-embed>' in page
    portuguese = ("Aprovado", "Pausar", "Etapa", "Dados", "Validado", "Evidências", "Logotipos")
    assert not [text for text in portuguese if text in page]


def test_dashboard_diagram_uses_the_page_background():
    assert {"light": COLORS_LIGHT["bg"], "dark": COLORS_DARK["bg"]} == generator.EMBED_BG


@pytest.mark.parametrize("diagram", EVERY, ids=lambda diagram: diagram["id"])
def test_scenes_and_edges_refer_to_existing_items(diagram):
    nodes = {node["id"] for node in diagram["nodes"]}
    edges = {edge["id"]: edge for edge in diagram["edges"]}
    assert all({edge["from"], edge["to"]} <= nodes for edge in edges.values())
    for scene in diagram["scenes"]:
        assert set(scene["nodes"]) <= nodes and set(scene["edges"]) <= set(edges)
        assert all(edges[name]["kind"] != "off" for name in scene["edges"])


@pytest.mark.parametrize("diagram", EVERY, ids=lambda diagram: diagram["id"])
def test_quarantine_only_moves_after_the_gate_decides(diagram):
    """Ordem de src/pipelines/stages.py: decidir, gravar a quarentena e só então recusar."""
    order = [name for scene in diagram["scenes"] for name in scene["edges"]]
    before = order[: order.index("isolate")]
    last_check = max(i for i, name in enumerate(before) if name in ("verify", "check"))
    assert "decide" in before[last_check:]


@pytest.mark.parametrize("diagram", EVERY, ids=lambda diagram: diagram["id"])
def test_files_are_well_formed_and_need_no_network(diagram):
    root = ET.fromstring(generator.drawio(diagram))
    cells = {cell.get("id") for cell in root.iter("mxCell")}
    for cell in root.iter("mxCell"):
        assert {cell.get("source"), cell.get("target")} - {None} <= cells
    ET.fromstring(generator.static_svg(diagram))
    page = generator.html_page(diagram).replace("http://www.w3.org/2000/svg", "")
    assert not re.search(r"https?://|src=|@import|url\((?!#)|\{\{", page)


def test_quantities_match_the_code():
    rules = sum(len(get_rules(name)) for name in DATASETS)
    checks = len(REFERENTIAL_CHECKS) + len(UNIQUENESS_CHECKS)
    assert f"{rules} regras" in NODES["quality"]
    assert f"{len(REFERENTIAL_CHECKS)} referências" in NODES["quality"]
    assert f"{len(UNIQUENESS_CHECKS)} chaves" in NODES["quality"]
    assert f"{len(DATASETS)} conjuntos" in NODES["source"]
    assert f"{len(DATASETS)} tabelas" in NODES["bronze"]
    assert f"{len(DATASETS)} tabelas" in NODES["silver"]
    assert f"{len(GOLD_TABLES)} tabelas" in NODES["gold"]
    assert f"{len(AGGREGATES)} agregados" in NODES["serving"]
    assert all(status.value in NODES["gate"] for status in PublicationStatus)
    assert f"{DEFAULT_POLICY.max_error_rate:.0%}" in NODES["gate"]
    for lang, words in (("pt_BR", ("regras", "verificações", "agregados")),
                        ("en", ("row rules", "checks", "aggregates"))):
        lines = " ".join(line for node in DASHBOARD[lang]["nodes"] for line in node["lines"])
        for number, word in zip((rules, checks, len(AGGREGATES)), words, strict=True):
            assert f"{number} {word}" in lines


def test_versions_match_the_project():
    requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    label = TECHNICAL["groups"][0]["label"]
    for package, name in (("pyspark", "PySpark"), ("delta-spark", "Delta Lake")):
        version = re.search(rf"{name} ([\d.]+)", label)[1]
        assert f"{package}=={version}" in requirements
