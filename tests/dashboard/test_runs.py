"""Página Execuções: tudo o que aparece vem do registro gravado pelo pipeline."""

import json
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from app import presentation
from app.services import azure_cost
from app.services.runs import PIPELINE, RUNS_FILE, STAGES, load_runs, stage_situation, written_rows
from src.demo_data import generate_demo_aggregates
from src.demo_runs import INVALID_ORDERS, OUTPUT, export_history
from src.gold_to_serving import AGGREGATES
from src.pipelines import alerts
from src.pipelines.history import CATEGORIES, record_run
from tests.pipelines.test_lineage import make_config

ROOT = Path(__file__).resolve().parents[2]
PAGE = ROOT / "app" / "views" / "07_execucoes.py"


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
        ("serving", None),
        ("full", "GATE_REJECTED"),
        ("full", None),
        ("silver", "MIXED_BATCHES"),
        ("full", None),
        ("serving", None),
    ]
    assert [[alert["kind"] for alert in run["alerts"]] for run in runs] == [
        [],
        [],
        ["FAILED_STAGE"],
        ["OUTDATED_SERVING"],
        ["FAILED_STAGE", "OUTDATED_SERVING"],
        ["OUTDATED_SERVING"],
        [],
    ]
    assert [run["started_at"] for run in runs] == sorted(run["started_at"] for run in runs)
    assert len({run["run_id"] for run in runs}) == len(runs)


def test_record_matches_the_demo_generator():
    """Se o gerador mudar, o registro precisa ser gravado de novo."""
    demo = generate_demo_aggregates()
    for run in load_runs()["runs"]:
        if run["requested_stage"] == "full" and run["status"] == "SUCCESS":
            rows = run["details"]["stages"]["gold"]["rows"]
            assert rows["gold_fact_orders"] == len(demo["orders_snapshot"])
            assert rows["gold_fact_order_items"] == len(demo["items_snapshot"])
            assert written_rows(run, "bronze") == written_rows(run, "silver")


def test_serving_runs_point_to_the_latest_gold():
    runs = load_runs()["runs"]
    products = len(generate_demo_aggregates()["products_snapshot"])
    for serving, gold in ((1, 0), (6, 5)):
        stage = runs[serving]["details"]["stages"]["serving"]
        assert stage["gold_run_id"] == runs[gold]["run_id"]
        assert stage["rows"].keys() == AGGREGATES.keys()
        assert (stage["rows"]["gold_summary"], stage["rows"]["product_summary"]) == (1, products)


def test_record_has_no_local_paths():
    text = RUNS_FILE.read_text(encoding="utf-8")
    assert not [part for part in (":/", ":\\", "\\\\", "/home", "Users") if part in text]


def test_summary_and_list_follow_the_record():
    page = open_page()
    assert [item.value for item in page.metric] == ["7", "5", "2", "0"]
    latest = load_runs()["runs"][-1]["duration_seconds"]
    assert f"{latest:.1f} s".replace(".", ",") in html(page)
    assert "calculados com a Gold da execução 6" in " ".join(item.value for item in page.caption)
    # Cinco execuções concluídas e a única etapa da última, a Serving.
    assert html(page).count('class="app-status ok">Concluída<') == 6
    assert html(page).count('class="app-status warn">Recusada<') == 2


def test_gate_refusal_shows_rule_reason_and_quarantine():
    content = html(open_page(3))
    assert "2,00% das linhas com erro; o limite é 1,00%" in content
    assert "Hora entre 0 e 23" in content
    assert f"As {INVALID_ORDERS} linhas inválidas foram para a quarentena" in content
    assert "Não iniciada" in content


def test_mixed_batches_show_which_dataset_differs():
    content = html(open_page(5, "en"))
    assert "Which batches were mixed?" not in content  # é subtítulo, não texto
    assert content.count("Not requested") == 3
    row = content[content.index("another-batch") :]
    assert "Orders" in row and "Products" not in row


@pytest.mark.parametrize(
    ("requested", "failed", "done", "expected"),
    [
        ("full", None, PIPELINE, ["DONE"] * 3 + ["NOT_REQUESTED"]),
        ("full", "gold", PIPELINE[:2], ["DONE", "DONE", "STOPPED", "NOT_REQUESTED"]),
        ("full", "spark_session", (), ["NOT_STARTED"] * 3 + ["NOT_REQUESTED"]),
        ("gold", "gold", (), ["NOT_REQUESTED", "NOT_REQUESTED", "STOPPED", "NOT_REQUESTED"]),
        ("serving", None, ("serving",), ["NOT_REQUESTED"] * 3 + ["DONE"]),
    ],
)
def test_stage_situation(requested, failed, done, expected):
    run = {
        "requested_stage": requested,
        "failed_stage": failed,
        "details": {"stages": {stage: {} for stage in done}},
    }
    assert [stage_situation(run, stage) for stage in STAGES] == expected


def test_alerts_explain_meaning_and_action():
    page = open_page(5)
    content = html(page)
    assert "Falha, Serving atrasada" in content
    assert "A última tentativa dessa etapa não terminou" in content
    assert "Publicar a Serving de novo" in content
    assert "Nenhum. As etapas executadas estavam em dia." in html(open_page(7))


def test_every_alert_kind_has_a_text():
    now = 100 * 3600
    base = {
        "runtime": "LOCAL",
        "error_category": None,
        "status": "SUCCESS",
        "failed_stage": None,
        "finished": 0,
        "gold_run_id": None,
        **dict.fromkeys(alerts.ALL_STAGES, False),
    }
    runs = [
        {**base, "run_id": "s", "requested_stage": "serving", "serving": True, "gold_run_id": "old",
         "started": 0, "duration_seconds": 1.0},
        *(
            {**base, "run_id": f"g{n}", "requested_stage": "gold", "gold": True, "started": n, "finished": n,
             "duration_seconds": 100.0 if n == 6 else 10.0}
            for n in range(1, 7)
        ),
        {**base, "run_id": "f", "requested_stage": "bronze", "bronze": True, "started": 7,
         "duration_seconds": 1.0, "status": "FAILED", "failed_stage": "bronze",
         "error_category": "UNKNOWN"},
    ]
    kinds = {alert.kind for alert in alerts.find_alerts(runs, now, max_hours=1)}
    assert kinds == presentation.ALERTS.keys()
    for texts in presentation.ALERTS.values():
        assert all(pt.strip() and en.strip() and pt != en for pt, en in texts)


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
    assert run["alerts"] == []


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
