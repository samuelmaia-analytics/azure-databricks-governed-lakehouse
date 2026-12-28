"""Serving as a pipeline stage: every publication attempt leaves one history row."""

import json
from unittest.mock import MagicMock

import pytest

from src import serving_layer
from src.bronze.ingest import write_delta
from src.common.lineage import commit_metadata
from src.common.runtime import RuntimeConfig
from src.pipelines.run import PipelineFailure, run_pipeline
from src.serving_layer import ServingLayer
from tests.pipelines.test_history import history
from tests.pipelines.test_lineage import make_config


def test_serving_path_changes_the_destination(tmp_path, monkeypatch):
    monkeypatch.delenv("SERVING_PATH", raising=False)
    assert serving_layer.ServingLayer().directory == serving_layer.SERVING_DIR
    monkeypatch.setenv("SERVING_PATH", str(tmp_path / "other"))
    assert serving_layer.ServingLayer().directory == tmp_path / "other"
    assert serving_layer.ServingLayer(tmp_path / "given").directory == tmp_path / "given"


@pytest.fixture(scope="module")
def executed(spark, tmp_path_factory):
    """Real Bronze to Gold, one valid publication and one refusal for each known cause."""
    base = tmp_path_factory.mktemp("serving_stage")
    config = make_config(base)
    products = config.dataset("gold", "gold_dim_product")
    with pytest.MonkeyPatch.context() as patch:
        patch.delenv("SERVING_PATH", raising=False)
        patch.setattr(serving_layer, "SERVING_DIR", base / "serving")
        full = run_pipeline(config=config, spark=spark)
        assert not (base / "serving").exists()  # "full" still ends at Gold.
        published = run_pipeline("serving", config=config, spark=spark)

        def refuse():
            with pytest.raises(PipelineFailure) as exc:
                run_pipeline("serving", config=config, spark=spark)
            return exc.value.report

        frame = spark.read.format("delta").load(products)
        write_delta(frame, products, commit_metadata("other-run", {}))
        failures = {"MIXED_RUNS": refuse()}
        write_delta(frame.limit(0), products, commit_metadata(full["run_id"], {}))
        failures["EMPTY_SOURCE"] = refuse()
        (base / "gold" / "gold_dim_product").rename(base / "moved")
        failures["SOURCE_NOT_FOUND"] = refuse()
    return base, config, full, published, failures


def test_publication_reports_rows_and_the_gold_it_used(executed):
    base, _, full, published, _ = executed
    assert published["stages"]["serving"] == {
        "status": "SUCCESS",
        "rows": {"gold_summary": 1, "orders_by_eval_set": 3, "product_summary": 1},
        "gold_run_id": full["run_id"],
    }
    assert list(published["timings"]) == ["serving"]
    serving = ServingLayer(base / "serving")
    try:
        manifest = serving.get_artifact_metadata("gold_summary")
    finally:
        serving.close()
    # The failures that came later did not replace the valid release.
    assert (manifest["run_id"], manifest["gold_run_id"]) == (published["run_id"], full["run_id"])


def test_each_failure_has_its_own_category(executed):
    *_, failures = executed
    for category, report in failures.items():
        assert (report["failed_stage"], report["error_category"]) == ("serving", category)
        assert report["timings"]["serving"]["seconds"] > 0
        assert report["history"] == {"status": "RECORDED"}
    assert failures["MIXED_RUNS"]["runs"]["gold_dim_product"] == "other-run"


def test_every_attempt_is_in_the_history(spark, executed):
    base, config, full, published, failures = executed
    rows = history(spark, config)
    reports = [full, published, *failures.values()]
    assert [row["run_id"] for row in rows] == [report["run_id"] for report in reports]
    assert [row["requested_stage"] for row in rows] == ["full"] + ["serving"] * 4
    assert [row["error_category"] for row in rows] == [None, None, *failures]
    assert json.loads(rows[1]["details"])["stages"] == published["stages"]
    assert not any(base.name in row["details"] for row in rows)


def test_databricks_publication_is_refused(monkeypatch):
    """Serving writes to local disk, which a cluster discards with its result."""
    config = RuntimeConfig.from_env(
        {"RUNTIME_ENV": "DATABRICKS", "DATABRICKS_BASE_PATH": "/Volumes/a/b/c"}
    )
    monkeypatch.setattr("src.pipelines.run.record_run", lambda *args: {"status": "RECORDED"})
    with pytest.raises(PipelineFailure) as exc:
        run_pipeline("serving", config=config, spark=MagicMock())
    assert "local runtime" in str(exc.value.__cause__)
