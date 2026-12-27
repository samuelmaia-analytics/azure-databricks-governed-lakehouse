"""Gold must only combine Silver tables written by the same pipeline run."""

import json

import pytest
from delta.tables import DeltaTable

from src.bronze.ingest import DATASETS, write_delta
from src.common.lineage import commit_metadata
from src.pipelines import stages
from src.pipelines.run import PipelineFailure, run_pipeline
from src.pipelines.trace import trace_table
from tests.pipelines.test_lineage import make_config


@pytest.fixture(scope="module")
def silver_ready(spark, tmp_path_factory):
    config = make_config(tmp_path_factory.mktemp("runs"))
    run_pipeline("bronze", config=config, spark=spark)
    return config, run_pipeline("silver", config=config, spark=spark)["run_id"]


def rewrite_orders(spark, config, metadata, files=1):
    path = config.dataset("silver", "orders")
    frame = spark.read.format("delta").load(path)
    write_delta(frame.repartition(files), path, metadata)


def refused_report(spark, config):
    with pytest.raises(PipelineFailure) as exc:
        run_pipeline("gold", config=config, spark=spark)
    report = exc.value.report
    assert report["error_type"] == "MixedRuns" and report["failed_stage"] == "gold"
    json.dumps(report)
    return report["runs"]


@pytest.mark.parametrize("origin", ["other_run", "not_recorded"])
def test_gold_refuses_mixed_silver_runs_before_writing(spark, silver_ready, origin):
    config, run_id = silver_ready
    metadata = commit_metadata("other", {"bronze.orders": 0}) if origin == "other_run" else None
    rewrite_orders(spark, config, metadata)
    expected = dict.fromkeys(DATASETS, run_id)
    expected["orders"] = "other" if origin == "other_run" else None
    assert refused_report(spark, config) == expected
    assert not DeltaTable.isDeltaTable(spark, config.dataset("gold", "gold_dim_product"))


def test_table_maintenance_keeps_the_recorded_run(spark, silver_ready):
    config, run_id = silver_ready
    rewrite_orders(spark, config, commit_metadata(run_id, {"bronze.orders": 0}), files=2)
    path = config.dataset("silver", "orders")
    before = stages.table_version(spark, path)
    DeltaTable.forPath(spark, path).optimize().executeCompaction()
    assert stages.table_version(spark, path) > before
    assert stages.layer_runs(
        spark, config, "silver", stages.layer_versions(spark, config, "silver")
    ) == dict.fromkeys(DATASETS, run_id)
    assert trace_table(spark, config, "silver.orders")["run_id"] == run_id


def test_partial_silver_failure_blocks_gold_until_silver_is_rerun(spark, tmp_path, monkeypatch):
    config = make_config(tmp_path)
    first = run_pipeline(config=config, spark=spark)["run_id"]
    gold = config.dataset("gold", "gold_fact_orders")
    published = stages.table_version(spark, gold)
    publish = stages.publish_silver

    def fail_on_aisles(frame, name, *args):
        if name == "aisles":
            raise OSError("storage disconnected")
        return publish(frame, name, *args)

    with monkeypatch.context() as patch:
        patch.setattr(stages, "publish_silver", fail_on_aisles)
        with pytest.raises(PipelineFailure) as exc:
            run_pipeline("silver", config=config, spark=spark)
    partial = exc.value.report["run_id"]
    completed = exc.value.report["publication"]["completed_datasets"]
    assert completed
    assert refused_report(spark, config) == {
        name: partial if name in completed else first for name in DATASETS
    }
    assert stages.table_version(spark, gold) == published

    run_pipeline("silver", config=config, spark=spark)
    assert run_pipeline("gold", config=config, spark=spark)["status"] == "SUCCESS"
    assert stages.table_version(spark, gold) == published + 1
