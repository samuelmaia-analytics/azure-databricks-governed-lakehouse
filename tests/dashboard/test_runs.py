"""Página Execuções: tudo o que aparece vem do registro gravado pelo pipeline."""

import json
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from app import presentation
from app.services import azure_cost
from app.services.runs import RUNS_FILE, STAGES, load_runs, stage_situation, written_rows
from src.demo_data import generate_demo_aggregates
from src.demo_runs import INVALID_ORDERS, OUTPUT, export_history
from src.pipelines.history import CATEGORIES, record_run
from tests.pipelines.test_lineage import make_config

ROOT = Path(__file__).resolve().parents[2]
PAGE = next((ROOT / "app").glob("*/07_execucoes.py"))


def html(page):
    return "\n".join(block.value for block in page.markdown)


def open_page(position=None, lang="pt_BR"):
    page = AppTest.from_file(str(PAGE), default_timeout=60)
    page.session_state["lang"] = lang
    page.run()
    if position:
        page.selectbox[0].set_value(position).run()
    assert not page.exception
    return page


def test_record_holds_the_demonstrated_sequence():
    assert RUNS_FILE == OUTPUT
    runs = load_runs()["runs"]
    outcomes = [(run["requested_stage"], run["error_category"]) for run in runs]
    assert outcomes == [
        ("full", None),
        ("full", "GATE_REJECTED"),
        ("full", None),
        ("silver", "MIXED_BATCHES"),
        ("full", None),
    ]
    assert [run["started_at"] for run in runs] == sorted(run["started_at"] for run in runs)
    assert len({run["run_id"] for run in runs}) == len(runs)


def test_record_matches_the_demo_generator():
    """Se o gerador mudar, o registro precisa ser gravado de novo."""
    demo = generate_demo_aggregates()
    for run in load_runs()["runs"]:
        if run["status"] == "SUCCESS":
            rows = run["details"]["stages"]["gold"]["rows"]
            assert rows["gold_fact_orders"] == len(demo["orders_snapshot"])
            assert rows["gold_fact_order_items"] == len(demo["items_snapshot"])
            assert written_rows(run, "bronze") == written_rows(run, "silver")


def test_record_has_no_local_paths():
    text = RUNS_FILE.read_text(encoding="utf-8")
    assert not [part for part in (":/", ":\\", "\\\\", "/home", "Users") if part in text]


def test_summary_and_list_follow_the_record():
    page = open_page()
    assert [item.value for item in page.metric][:3] == ["5", "3", "2"]
    latest = load_runs()["runs"][-1]["duration_seconds"]
    assert page.metric[3].value == f"{latest:.1f} s".replace(".", ",")
    # Três execuções concluídas e as três etapas da última.
    assert html(page).count('class="app-status ok">Concluída<') == 6
    assert html(page).count('class="app-status warn">Recusada<') == 2


def test_gate_refusal_shows_rule_reason_and_quarantine():
    content = html(open_page(2))
    assert "2,00% das linhas com erro; o limite é 1,00%" in content
    assert "Hora entre 0 e 23" in content
    assert f"As {INVALID_ORDERS} linhas inválidas foram para a quarentena" in content
    assert "Não iniciada" in content


def test_mixed_batches_show_which_dataset_differs():
    content = html(open_page(4, "en"))
    assert "Which batches were mixed?" not in content  # é subtítulo, não texto
    assert content.count("Not requested") == 2
    row = content[content.index("another-batch") :]
    assert "Orders" in row and "Products" not in row


@pytest.mark.parametrize(
    ("requested", "failed", "done", "expected"),
    [
        ("full", None, STAGES, ["DONE"] * 3),
        ("full", "gold", STAGES[:2], ["DONE", "DONE", "STOPPED"]),
        ("full", "spark_session", (), ["NOT_STARTED"] * 3),
        ("gold", "gold", (), ["NOT_REQUESTED", "NOT_REQUESTED", "STOPPED"]),
    ],
)
def test_stage_situation(requested, failed, done, expected):
    run = {
        "requested_stage": requested,
        "failed_stage": failed,
        "details": {"stages": {stage: {} for stage in done}},
    }
    assert [stage_situation(run, stage) for stage in STAGES] == expected


def test_missing_row_count_is_not_zero():
    run = {"details": {"stages": {"bronze": {"rows": {"orders": 3, "aisles": None}}}}}
    assert written_rows(run, "bronze") is None
    assert written_rows(run, "gold") is None


def test_every_category_has_a_reason_and_failures_differ_from_refusals():
    assert presentation.FAILURE_REASONS.keys() == CATEGORIES
    assert all(pt.strip() and en.strip() and pt != en for pt, en in presentation.FAILURE_REASONS.values())
    assert presentation.run_result("FAILED", "MIXED_RUNS") == ("warn", "Recusada")
    assert presentation.run_result("FAILED", "OUT_OF_MEMORY", "en") == ("error", "Failed")


def test_export_keeps_what_the_history_recorded(spark, tmp_path):
    config = make_config(tmp_path)
    report = {
        "run_id": "abc",
        "runtime": "LOCAL",
        "status": "SUCCESS",
        "started_at": "2026-01-02T03:04:05.678+00:00",
        "finished_at": "2026-01-02T03:04:07.678+00:00",
        "duration_seconds": 2.0,
        "stages": {"bronze": {"rows": {"orders": 3}, "batch_id": "b1"}},
    }
    assert record_run(spark, config, report, "bronze") == {"status": "RECORDED"}
    content = json.loads(json.dumps(export_history(spark, config)))
    (run,) = content["runs"]
    assert content["spark"] == spark.version
    assert run["started_at"] == "2026-01-02T03:04:05+00:00"
    assert (run["run_id"], run["batch_id"], run["duration_seconds"]) == ("abc", "b1", 2.0)
    assert run["details"]["stages"] == report["stages"]


def test_cost_estimate_is_the_same_in_pages_and_documentation():
    compute, network, total = (
        f"US$ {value:.2f}".replace(".", ",")
        for value in (azure_cost.compute_month(), azure_cost.network_month(), azure_cost.total_month())
    )
    assert (compute, network, total) == ("US$ 2,98", "US$ 36,00", "US$ 38,98")
    documentation = (ROOT / "docs" / "databricks_execution.md").read_text(encoding="utf-8")
    page = AppTest.from_file(str(PAGE.with_name("02_arquitetura_lakehouse.py"))).run(timeout=60)
    assert not page.exception
    for text in (html(page), documentation):
        assert all(value in text for value in (compute, network, total))
