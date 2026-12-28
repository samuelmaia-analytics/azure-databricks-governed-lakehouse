"""Lineage from CSV to Serving, using the real pipeline on synthetic files."""

import json
from unittest.mock import MagicMock

import pytest
from delta.tables import DeltaTable
from pyspark.sql import functions as F

from src.bronze.ingest import DATASETS, ingest_dataset, write_delta
from src.common.lineage import commit_metadata
from src.common.runtime import RuntimeConfig
from src.gold_to_serving import GoldToServingIntegration
from src.pipelines.run import PipelineFailure, run_pipeline
from src.serving_layer import ServingLayer

ROWS = {
    "orders": "1,1,prior,1,0,8,\n2,1,train,2,1,9,1\n3,2,test,1,2,10,\n",
    "products": "10,Apple,1,1\n",
    "aisles": "1,fruit\n",
    "departments": "1,produce\n",
    "order_products_prior": "1,10,1,0\n",
    "order_products_train": "2,10,1,1\n",
}


def make_config(base):
    config = RuntimeConfig.from_env({"RUNTIME_ENV": "LOCAL", "DATA_BASE_PATH": str(base)})
    raw = base / "raw"
    raw.mkdir(parents=True)
    for name, dataset in DATASETS.items():
        header = ",".join(dataset.schema.fieldNames())
        (raw / dataset.filename).write_text(f"{header}\n{ROWS[name]}", encoding="utf-8")
    return config


def commits(spark, config, layer, name):
    rows = DeltaTable.forPath(spark, config.dataset(layer, name)).history().collect()
    return {row["version"]: json.loads(row["userMetadata"] or "null") for row in rows}


@pytest.fixture(scope="module")
def executed(spark, tmp_path_factory):
    """Two complete runs, so version 0 and version 1 have different origins."""
    config = make_config(tmp_path_factory.mktemp("lineage"))
    return config, [run_pipeline(config=config, spark=spark) for _ in range(2)]


def test_reports_identify_run_and_batch(executed):
    _, reports = executed
    assert reports[0]["run_id"] != reports[1]["run_id"]
    for report in reports:
        batch = report["stages"]["bronze"]["batch_id"]
        assert batch and report["stages"]["silver"]["batch_id"] == batch
        json.dumps(report)


def test_each_commit_records_run_batch_and_input_versions(spark, executed):
    config, reports = executed
    for version, report in enumerate(reports):
        run, batch = report["run_id"], report["stages"]["bronze"]["batch_id"]
        expected = {
            ("bronze", "orders"): {"raw.orders": "orders.csv"},
            ("silver", "orders"): {"bronze.orders": version},
            ("gold", "gold_dim_product"): dict.fromkeys(
                ("silver.products", "silver.aisles", "silver.departments"), version
            ),
            ("gold", "gold_user_behavior"): dict.fromkeys(
                ("silver.orders", "silver.order_products_prior", "silver.order_products_train"),
                version,
            ),
        }
        for (layer, name), inputs in expected.items():
            recorded = commits(spark, config, layer, name)[version]["lineage"]
            assert recorded["run_id"] == run
            assert recorded["inputs"] == inputs
            if layer != "gold":
                assert recorded["batch_id"] == batch


def test_lineage_does_not_add_gold_columns(spark, executed):
    config, _ = executed
    frame = spark.read.format("delta").load(config.dataset("gold", "gold_dim_product"))
    assert not [column for column in frame.columns if column.startswith("_")]


@pytest.mark.parametrize("damage", ["other_batch", "missing_batch"])
def test_silver_refuses_mixed_batches_before_writing(spark, tmp_path, damage):
    config = make_config(tmp_path)
    run_pipeline("bronze", config=config, spark=spark)
    if damage == "other_batch":
        ingest_dataset(spark, "orders", config.raw, config.bronze, "other-batch")
    else:
        path = config.dataset("bronze", "orders")
        frame = spark.read.format("delta").load(path)
        write_delta(frame.withColumn("_batch_id", F.lit(None).cast("string")), path)
    with pytest.raises(PipelineFailure) as exc:
        run_pipeline("silver", config=config, spark=spark)
    assert exc.value.report["error_type"] == "MixedBatches"
    assert set(exc.value.report["batches"]) == set(DATASETS)
    json.dumps(exc.value.report)
    assert not (tmp_path / "silver").exists()
    assert not (tmp_path / "quarantine").exists()


def test_layer_is_read_at_the_recorded_version(spark, tmp_path):
    from src.pipelines import stages

    config = make_config(tmp_path)
    run_pipeline("bronze", config=config, spark=spark)
    versions = stages.layer_versions(spark, config, "bronze")
    frames = stages.read_layer(spark, config, "bronze", versions)
    write_delta(
        spark.read.format("delta").load(config.dataset("bronze", "orders")).limit(1),
        config.dataset("bronze", "orders"),
    )
    assert versions == dict.fromkeys(DATASETS, 0)
    assert frames["orders"].count() == 3


def test_trace_goes_from_aggregate_to_source_file(spark, executed, tmp_path):
    from src.pipelines.trace import format_trace, trace_aggregate

    config, reports = executed
    serving = ServingLayer(tmp_path / "serving")
    try:
        integration = GoldToServingIntegration(config, serving=serving, spark=spark)
        assert all(integration.publish_all().values())
        node = trace_aggregate(spark, config, serving, "orders_by_eval_set")
        with pytest.raises(ValueError, match="missing"):
            trace_aggregate(spark, config, serving, "missing")
    finally:
        serving.close()
    assert node["table"] == "serving.orders_by_eval_set"
    (fact,) = node["inputs"]
    assert fact["table"] == "gold.gold_fact_orders"
    sources = ("orders", "order_products_prior", "order_products_train")
    assert {source["table"] for source in fact["inputs"]} == {f"silver.{x}" for x in sources}
    for silver in fact["inputs"]:
        (bronze,) = silver["inputs"]
        (raw,) = bronze["inputs"]
        name = silver["table"].removeprefix("silver.")
        assert bronze["table"] == f"bronze.{name}"
        assert raw == {"table": f"raw.{name}", "file": DATASETS[name].filename}
    text = format_trace(trace_table_of(spark, config))
    assert reports[1]["run_id"] in text and "orders.csv" in text


def trace_table_of(spark, config, version=None):
    from src.pipelines.trace import trace_table

    return trace_table(spark, config, "gold.gold_fact_orders", version)


def test_trace_keeps_the_origin_of_older_versions(spark, executed):
    config, reports = executed
    for version, report in enumerate(reports):
        node = trace_table_of(spark, config, version)
        assert node["run_id"] == report["run_id"]
        source = next(item for item in node["inputs"] if item["table"] == "silver.orders")
        assert source["inputs"][0]["batch_id"] == report["stages"]["bronze"]["batch_id"]


def test_trace_does_not_invent_missing_origin(spark, tmp_path):
    from src.pipelines.trace import format_trace

    config = make_config(tmp_path)
    write_delta(spark.range(1), config.dataset("gold", "gold_fact_orders"))
    node = trace_table_of(spark, config)
    assert node == {"table": "gold.gold_fact_orders", "version": 0, "recorded": False}
    assert "origem não registrada" in format_trace(node)
    with pytest.raises(ValueError, match="version 7"):
        trace_table_of(spark, config, 7)


def test_trace_command_prints_and_closes_the_local_session(monkeypatch, capsys):
    from src.pipelines import trace

    session = MagicMock()
    monkeypatch.setenv("RUNTIME_ENV", "LOCAL")
    monkeypatch.setattr(trace, "get_spark_session", lambda *args, **kwargs: session)
    node = {"table": "gold.gold_fact_orders", "version": 2, "recorded": False}
    execute = MagicMock(return_value=node)
    monkeypatch.setattr(trace, "trace_table", execute)
    trace.main(["--table", "gold.gold_fact_orders", "--version", "2"])
    assert execute.call_args.args[2:] == ("gold.gold_fact_orders", 2)
    assert "gold.gold_fact_orders (versão 2, origem não registrada)" in capsys.readouterr().out
    session.stop.assert_called_once_with()


@pytest.mark.parametrize("table", ["orders", "raw.orders", "gold."])
def test_trace_rejects_unknown_layers(table):
    from src.pipelines.trace import trace_table

    with pytest.raises(ValueError, match="Table must be"):
        trace_table(MagicMock(), MagicMock(), table)


def test_source_hash_changes_when_only_values_change(spark, executed, tmp_path):
    config, reports = executed
    same_run = commit_metadata(reports[1]["run_id"], {})
    path = config.dataset("gold", "gold_fact_order_items")
    serving = ServingLayer(tmp_path / "serving")
    manifests = []
    try:
        for _ in range(2):
            integration = GoldToServingIntegration(config, serving=serving, spark=spark)
            assert integration.publish_all()["product_summary"]
            manifests.append(serving.get_artifact_metadata("product_summary"))
            frame = spark.read.format("delta").load(path)
            write_delta(frame.withColumn("reordered", F.col("reordered") * 0), path, same_run)
    finally:
        serving.close()
    before, after = manifests
    assert before["source_hash"] != after["source_hash"]
    table = "gold_fact_order_items"
    assert after["source_versions"][table] == before["source_versions"][table] + 1
