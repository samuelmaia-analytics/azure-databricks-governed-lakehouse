"""Os diagramas publicados precisam acompanhar o gerador e o código que descrevem."""

import re
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest

from src.bronze.ingest import DATASETS
from src.gold_to_serving import AGGREGATES, GOLD_TABLES
from src.quality.checks import REFERENTIAL_CHECKS, UNIQUENESS_CHECKS
from src.quality.publication_gate import DEFAULT_POLICY, PublicationStatus
from src.quality.rules import get_rules

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import generate_architecture_diagrams as generator  # noqa: E402
from architecture_spec import DASHBOARD, DIAGRAMS, TECHNICAL  # noqa: E402

EVERY = (*DIAGRAMS, *DASHBOARD.values())
NODES = {node["id"]: node for node in TECHNICAL["nodes"]}


@pytest.mark.parametrize("diagram", DIAGRAMS, ids=lambda diagram: diagram["id"])
def test_published_files_match_the_generator(diagram):
    for name, content in generator.text_outputs(diagram).items():
        published = generator.OUTPUT / diagram["id"] / name
        assert published.read_text(encoding="utf-8") == content, f"Regenere {published}"


def test_dashboard_files_match_the_generator():
    for name, content in generator.dashboard_outputs().items():
        published = generator.DASHBOARD_OUTPUT / name
        assert published.read_text(encoding="utf-8") == content, f"Regenere {published}"


def test_dashboard_languages_share_the_flow_and_differ_in_text():
    pt, en = DASHBOARD["pt_BR"], DASHBOARD["en"]
    assert generator.LABELS["pt"].keys() == generator.LABELS["en"].keys()
    assert [node["id"] for node in pt["nodes"]] == [node["id"] for node in en["nodes"]]
    for left, right in zip(pt["nodes"], en["nodes"], strict=True):
        assert left["detail"] != right["detail"] and left["title"] != right["title"]
        for path in left["code"].split(", "):
            assert (ROOT / path).exists(), path
    for left, right in zip(pt["scenes"], en["scenes"], strict=True):
        assert left["text"] != right["text"]
        assert (left["nodes"], left["edges"]) == (right["nodes"], right["edges"])
    page = generator.html_page(en)
    assert '<html lang="en" data-theme="light" data-embed>' in page
    assert not [text for text in ("Aprovado", "Pausar", "Etapa", "Dados") if text in page]


@pytest.mark.parametrize("diagram", EVERY, ids=lambda diagram: diagram["id"])
def test_scenes_and_edges_refer_to_existing_items(diagram):
    nodes = {node["id"] for node in diagram["nodes"]}
    edges = {edge["id"]: edge for edge in diagram["edges"]}
    assert all({edge["from"], edge["to"]} <= nodes for edge in edges.values())
    for scene in diagram["scenes"]:
        assert set(scene["nodes"]) <= nodes and set(scene["edges"]) <= set(edges)
        assert all(edges[name]["kind"] != "inactive" for name in scene["edges"])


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
    assert f"{rules} regras" in " ".join(NODES["quality"]["lines"])
    assert f"{checks} verificações" in " ".join(NODES["quality"]["lines"])
    assert f"{len(REFERENTIAL_CHECKS)} verificações" in NODES["quality"]["detail"]
    assert f"{len(UNIQUENESS_CHECKS)} de unicidade" in NODES["quality"]["detail"]
    assert NODES["source"]["lines"][0].startswith(f"{len(DATASETS)} conjuntos")
    assert f"{len(DATASETS)} tabelas" in NODES["bronze"]["tech"]
    assert f"{len(DATASETS)} tabelas" in NODES["silver"]["tech"]
    assert f"{len(GOLD_TABLES)} tabelas" in NODES["gold"]["tech"]
    assert f"{len(AGGREGATES)} agregados" in NODES["serving"]["lines"][0]
    assert all(status.value in " ".join(NODES["gate"]["lines"]) for status in PublicationStatus)
    assert f"{DEFAULT_POLICY.max_error_rate:.0%}" in NODES["gate"]["detail"]


def test_versions_and_paths_match_the_project():
    requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    label = TECHNICAL["groups"][0]["label"]
    assert f"pyspark=={label.rsplit(' ', 1)[1]}" in requirements
    for node in TECHNICAL["nodes"]:
        for reference in node["code"].split(" e "):
            module = reference.removeprefix("python -m ")
            path = module if module == reference else module.replace(".", "/") + ".py"
            assert (ROOT / path).exists(), path
