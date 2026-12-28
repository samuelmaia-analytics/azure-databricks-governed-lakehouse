"""Serving publication: all aggregates from one Gold run, or the previous release intact."""

import json

import pytest

from src.common.lineage import commit_metadata
from src.common.runtime import RuntimeConfig
from src.gold_to_serving import GOLD_TABLES, GoldToServingIntegration
from src.pipelines.stages import MixedRuns
from src.serving_layer import ServingLayer

AGGREGATES = ("gold_summary", "orders_by_eval_set", "product_summary")
# Two baskets with three items, plus one test order whose basket is unknown.
GOLD = {
    "gold_fact_orders": """SELECT * FROM VALUES (1, 'prior', true), (2, 'train', true),
        (3, 'test', false) AS t(order_id, eval_set, items_available)""",
    "gold_fact_order_items": """SELECT * FROM VALUES (1, 10, 0), (1, 20, 0), (2, 10, 1)
        AS t(order_id, product_id, reordered)""",
    "gold_dim_product": """SELECT * FROM VALUES (10, 'Apple', 1, 1, 'fruit', 'produce'),
        (20, 'Pear', 1, 1, 'fruit', 'produce'), (30, 'Fig', 1, 1, 'fruit', 'produce')
        AS t(product_id, product_name, aisle_id, department_id, aisle, department)""",
    "gold_user_behavior": """SELECT * FROM VALUES (1, 'prior'), (1, 'train'), (2, 'test')
        AS t(user_id, eval_set)""",
}


def write_gold(spark, config, run_id, tables=GOLD, where="true"):
    for name in tables:
        writer = spark.sql(GOLD[name]).where(where).write.format("delta").mode("overwrite")
        if run_id:
            writer = writer.option("userMetadata", commit_metadata(run_id, {}))
        writer.save(config.dataset("gold", name))


@pytest.fixture
def config(tmp_path):
    return RuntimeConfig.from_env({"RUNTIME_ENV": "LOCAL", "DATA_BASE_PATH": str(tmp_path)})


@pytest.fixture
def serving(tmp_path):
    layer = ServingLayer(tmp_path / "serving")
    try:
        yield layer
    finally:
        layer.close()


@pytest.fixture
def published(spark, config, serving):
    """A valid release, so each failure can prove it was left untouched."""
    write_gold(spark, config, "run-a")
    integration = GoldToServingIntegration(config, serving=serving, spark=spark)
    assert integration.publish_all() == {
        "gold_summary": 1,
        "orders_by_eval_set": 3,
        "product_summary": 3,
    }
    return integration


def release(serving):
    return {
        name: (serving.get_artifact_metadata(name), serving.load_aggregate(name))
        for name in AGGREGATES
    }


def test_values_and_origin_of_the_release(published, serving):
    (summary,) = serving.load_aggregate("gold_summary")
    assert summary == {
        "total_orders": 3,
        "total_items": 3,
        "total_users": 2,
        "total_products": 3,
        "reordered_items": 1,
        "reorder_rate": pytest.approx(1 / 3),
        "avg_items_per_order": 1.5,  # The test order has no known basket.
    }
    products = {row["product_id"]: row["order_count"] for row in serving.load_aggregate("product_summary")}
    assert products == {10: 2, 20: 1, 30: 0}
    for name in AGGREGATES:
        manifest = serving.get_artifact_metadata(name)
        assert manifest["gold_run_id"] == "run-a"
        assert manifest["record_count"] == len(serving.load_aggregate(name))


@pytest.mark.parametrize("name", GOLD_TABLES)
def test_empty_gold_table_is_refused(spark, config, published, serving, name):
    before = release(serving)
    write_gold(spark, config, "run-a", [name], where="false")
    with pytest.raises(ValueError, match=f"empty Gold table: {name}"):
        published.publish_all()
    assert release(serving) == before


@pytest.mark.parametrize("run_id", ["run-b", None])
def test_gold_from_different_runs_is_refused(spark, config, published, serving, run_id):
    before = release(serving)
    write_gold(spark, config, run_id, ["gold_dim_product"])
    with pytest.raises(MixedRuns, match="run Gold again") as exc:
        published.publish_all()
    assert exc.value.runs == {**dict.fromkeys(GOLD_TABLES, "run-a"), "gold_dim_product": run_id}
    assert release(serving) == before


def test_missing_gold_table_is_an_error(config, published, serving, tmp_path):
    before = release(serving)
    (tmp_path / "gold" / "gold_fact_order_items").rename(tmp_path / "moved")
    with pytest.raises(Exception, match="(?i)delta|path"):
        published.publish_all()
    assert release(serving) == before


@pytest.mark.parametrize("failing", ["second_parquet", "manifest"])
def test_failed_write_keeps_the_previous_release(
    spark, config, published, serving, monkeypatch, failing
):
    from pathlib import Path

    before = release(serving)
    write_gold(spark, config, "run-b")
    replace = Path.replace
    written = []

    def fail(source, target):
        written.append(Path(target).name)
        stop = len(written) == 2 if failing == "second_parquet" else target.suffix == ".json"
        if stop:
            raise PermissionError("destination in use")
        return replace(source, target)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "replace", fail)
        with pytest.raises(PermissionError):
            published.publish_all()
    assert release(serving) == before
    published.publish_all()
    assert {item[0]["gold_run_id"] for item in release(serving).values()} == {"run-b"}


def test_release_is_promoted_by_one_file(published, serving):
    manifests = [path.name for path in serving.directory.glob("*.json")]
    assert manifests == ["release.manifest.json"]
    content = json.loads((serving.directory / manifests[0]).read_text(encoding="utf-8"))
    assert set(content["artifacts"]) == set(AGGREGATES)
