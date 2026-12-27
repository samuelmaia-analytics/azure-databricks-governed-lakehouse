"""Run history: one Delta row per execution, using the real pipeline on synthetic files."""

import json
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from src.bronze.ingest import DATASETS
from src.common.runtime import RuntimeConfig
from src.diagnostics.openai_provider import CATEGORIES as PROVIDER_CATEGORIES
from src.pipelines import stages
from src.pipelines.history import CATEGORIES, failure_category, history_path, record_run
from src.pipelines.run import PipelineFailure, run_pipeline
from src.quality.rules import get_rules
from tests.pipelines.test_lineage import make_config


def history(spark, config):
    frame = spark.read.format("delta").load(history_path(config))
    return [row.asDict() for row in frame.orderBy("started_at").collect()]


@pytest.fixture(scope="module")
def recorded(spark, tmp_path_factory):
    """One approved run, then one refused by a row rule and a duplicate item."""
    config = make_config(tmp_path_factory.mktemp("history"))
    approved = run_pipeline(config=config, spark=spark)
    with (Path(config.raw) / "orders.csv").open("a", encoding="utf-8") as file:
        file.write("4,2,test,2,9,10,1\n")
    with (Path(config.raw) / "order_products__prior.csv").open("a", encoding="utf-8") as file:
        file.write("1,10,1,0\n")
    with pytest.raises(PipelineFailure) as exc:
        run_pipeline(config=config, spark=spark)
    return config, approved, exc.value.report, history(spark, config)


def test_every_run_appends_one_row(recorded):
    _, approved, refused, rows = recorded
    assert [row["run_id"] for row in rows] == [approved["run_id"], refused["run_id"]]
    assert [row["status"] for row in rows] == ["SUCCESS", "FAILED"]
    assert [row["requested_stage"] for row in rows] == ["full", "full"]
    assert (rows[1]["failed_stage"], rows[1]["error_type"]) == ("silver", "GateRejected")
    assert (rows[0]["error_category"], rows[1]["error_category"]) == (None, "GATE_REJECTED")
    for row, report in zip(rows, (approved, refused)):
        assert row["batch_id"] == report["stages"]["bronze"]["batch_id"]
        assert row["started_at"] <= row["finished_at"] and row["duration_seconds"] > 0
        assert report["history"] == {"status": "RECORDED"}
        json.dumps(report)


def test_timings_include_the_failed_stage_and_stay_out_of_stage_results(recorded):
    _, approved, refused, _ = recorded
    assert list(approved["timings"]) == ["bronze", "silver", "gold"]
    assert list(refused["timings"]) == ["bronze", "silver"]
    for timing in (*approved["timings"].values(), *refused["timings"].values()):
        assert timing["seconds"] > 0 and timing["started_at"] < timing["finished_at"]
    # Repeated runs are compared by stage result, which must not vary with time.
    assert set(approved["stages"]["gold"]) == {"status", "rows"}


def test_bronze_rows_come_from_the_write(recorded):
    _, approved, refused, _ = recorded
    assert approved["stages"]["bronze"]["rows"] == {
        "orders": 3,
        "products": 1,
        "aisles": 1,
        "departments": 1,
        "order_products_prior": 1,
        "order_products_train": 1,
    }
    assert refused["stages"]["bronze"]["rows"]["orders"] == 4


def test_every_rule_and_check_result_is_kept(recorded):
    _, _, _, rows = recorded
    approved, refused = (json.loads(row["details"])["quality"] for row in rows)
    expected = {(name, rule.name) for name in DATASETS for rule in get_rules(name)}
    for quality in (approved, refused):
        assert {(rule["dataset"], rule["rule"]) for rule in quality["rules"]} == expected
        assert len(quality["checks"]) == 14
    assert not any(item["failed_rows"] for item in approved["rules"] + approved["checks"])
    failed_rules = [rule for rule in refused["rules"] if rule["failed_rows"]]
    assert [(rule["dataset"], rule["failed_rows"]) for rule in failed_rules] == [("orders", 1)]
    failed = [check for check in refused["checks"] if check["status"] == "FAIL"]
    assert [(check["dataset"], check["failed_rows"]) for check in failed] == [
        ("order_products_prior", 2)
    ]


def test_history_keeps_no_storage_paths(recorded):
    config, _, refused, rows = recorded
    location = Path(refused["quarantine"]["orders"]["path"])
    assert location.is_relative_to(config.quarantine)
    details = json.loads(rows[1]["details"])
    assert details["quarantine"] == {"orders": {"rows": 1}}
    assert location.name not in rows[1]["details"]


def test_history_failure_does_not_change_the_result(spark, tmp_path):
    config = make_config(tmp_path)
    spark.range(1).write.format("delta").save(history_path(config))
    report = run_pipeline("bronze", config=config, spark=spark)
    assert report["status"] == "SUCCESS"
    assert report["history"]["status"] == "FAILED"
    assert set(report["history"]) == {"status", "error_type", "error_category"}


def test_unserializable_report_does_not_hide_the_stage_failure(monkeypatch, tmp_path):
    config = RuntimeConfig.from_env({"DATA_BASE_PATH": str(tmp_path)})
    monkeypatch.setattr(stages, "run_bronze", lambda *args: {"batch_id": object()})
    monkeypatch.setattr(stages, "run_silver", MagicMock(side_effect=OSError("offline")))
    with pytest.raises(PipelineFailure) as exc:
        run_pipeline(config=config, spark=MagicMock())
    assert exc.value.report["failed_stage"] == "silver"
    assert exc.value.report["history"]["error_type"] == "TypeError"


def test_quality_is_kept_when_the_silver_write_fails(spark, tmp_path, monkeypatch):
    config = make_config(tmp_path)
    run_pipeline("bronze", config=config, spark=spark)
    monkeypatch.setattr(stages, "publish_silver", MagicMock(side_effect=PermissionError("denied")))
    with pytest.raises(PipelineFailure) as exc:
        run_pipeline("silver", config=config, spark=spark)
    assert len(exc.value.report["quality"]["checks"]) == 14
    assert exc.value.report["error_type"] == "PublicationWriteFailure"
    assert exc.value.report["error_category"] == "PERMISSION_DENIED"


def test_spark_start_failure_still_has_a_report(monkeypatch, tmp_path):
    config = RuntimeConfig.from_env({"DATA_BASE_PATH": str(tmp_path)})
    monkeypatch.setattr(
        "src.pipelines.run.get_spark_session", MagicMock(side_effect=RuntimeError("no Java"))
    )
    with pytest.raises(PipelineFailure) as exc:
        run_pipeline(config=config)
    report = exc.value.report
    assert (report["status"], report["failed_stage"]) == ("FAILED", "spark_session")
    assert report["history"] == {"status": "UNAVAILABLE"}
    assert "no Java" not in json.dumps(report)


def test_history_is_optional_when_only_layer_paths_are_set():
    paths = {f"{x.upper()}_PATH": f"/Volumes/a/b/{x}" for x in stages_paths()}
    config = RuntimeConfig.from_env({"RUNTIME_ENV": "DATABRICKS", **paths})
    assert config.history is None
    assert record_run(MagicMock(), config, {}, "full") == {"status": "NOT_CONFIGURED"}
    named = RuntimeConfig.from_env(
        {"RUNTIME_ENV": "DATABRICKS", **paths, "HISTORY_PATH": "/Volumes/a/b/history"}
    )
    assert history_path(named) == "/Volumes/a/b/history/pipeline_runs"
    with pytest.raises(ValueError):
        RuntimeConfig.from_env(
            {"RUNTIME_ENV": "DATABRICKS", **paths, "HISTORY_PATH": "/Volumes/a/b/gold/history"}
        )


def stages_paths():
    return ("raw", "bronze", "silver", "gold", "quarantine")


def wrapped(cause):
    error = stages.PublicationWriteFailure("gold", [], "gold_fact_orders")
    error.__cause__ = cause
    return error


@pytest.mark.parametrize(
    ("error", "category"),
    [
        (stages.MixedBatches({}), "MIXED_BATCHES"),
        (stages.MixedRuns({}), "MIXED_RUNS"),
        (FileNotFoundError("orders.csv"), "SOURCE_NOT_FOUND"),
        (MemoryError(), "OUT_OF_MEMORY"),
        (RuntimeError("Not enough memory to build and broadcast the table"), "OUT_OF_MEMORY"),
        (RuntimeError("java.lang.OutOfMemoryError: Java heap space"), "OUT_OF_MEMORY"),
        (wrapped(OSError("No space left on device")), "DISK_FULL"),
        (wrapped(ConnectionResetError()), "CONNECTION_LOST"),
        (ValueError("customer 123"), "UNKNOWN"),
    ],
)
def test_failure_category_uses_a_fixed_vocabulary(error, category):
    assert failure_category(error) == category


def test_every_category_is_known_to_the_provider():
    assert CATEGORIES == PROVIDER_CATEGORIES


def test_wrong_csv_header_is_an_invalid_source(spark, tmp_path):
    config = make_config(tmp_path)
    (Path(config.raw) / "aisles.csv").write_text("aisle_id,other\n1,fruit\n", encoding="utf-8")
    with pytest.raises(PipelineFailure) as exc:
        run_pipeline("bronze", config=config, spark=spark)
    assert exc.value.report["error_category"] == "INVALID_SOURCE"
