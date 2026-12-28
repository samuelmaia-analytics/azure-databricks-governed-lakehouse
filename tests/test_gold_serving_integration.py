"""Test Gold to Serving integration."""

import json

import pytest

from app.services import analytics_service
from src.common.lineage import commit_metadata
from src.common.paths import to_spark_path
from src.common.runtime import RuntimeConfig
from src.gold_to_serving import GoldToServingIntegration
from src.serving_layer import ServingLayer, ServingMetadata


@pytest.fixture
def serving(tmp_path):
    layer = ServingLayer(tmp_path / "serving")
    try:
        yield layer
    finally:
        layer.close()


def test_gold_to_serving_integration(spark, tmp_path, serving):
    """Publish synthetic Gold snapshots without touching repository data."""
    config = RuntimeConfig.from_env({"RUNTIME_ENV": "LOCAL", "DATA_BASE_PATH": str(tmp_path)})
    tables = {
        "gold_fact_orders": "SELECT 1 order_id, 'train' eval_set, true items_available",
        "gold_fact_order_items": "SELECT 1 order_id, 1 product_id, 1 reordered",
        "gold_dim_product": (
            "SELECT 1 product_id, 'Sample' product_name, 1 aisle_id, 1 department_id, "
            "'Sample aisle' aisle, 'Sample department' department"
        ),
        "gold_user_behavior": "SELECT 1 user_id",
    }
    for name, query in tables.items():
        writer = spark.sql(query).write.format("delta")
        writer = writer.option("userMetadata", commit_metadata("run", {}))
        writer.save(to_spark_path(config.dataset("gold", name)))

    integration = GoldToServingIntegration(config, serving=serving, spark=spark)
    assert all(integration.publish_all().values())
    assert serving.load_aggregate("gold_summary")[0]["total_orders"] == 1
    assert serving.load_aggregate("orders_by_eval_set") == [{"eval_set": "train", "order_count": 1}]
    assert serving.load_aggregate("product_summary")[0]["product_name"] == "Sample"


@pytest.mark.parametrize("failure", ["legacy", "review", "blocked", "changed_parquet"])
def test_real_summary_fails_closed(failure, serving, monkeypatch):
    metadata = ServingMetadata(1, ["gold_fact_orders"], "2026-01-01", "source-hash", 1)
    name = "gold_summary"
    serving.publish({name: (metadata, [{"total_orders": 5}])})
    monkeypatch.setattr(analytics_service, "ServingLayer", lambda: serving)
    service = analytics_service.AnalyticsDataService(use_demo=False)
    assert service.get_governed_summary() == (True, {"total_orders": 5}, "Autorizado")

    manifest_path = serving.directory / "release.manifest.json"
    release = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest = release["artifacts"][name]
    parquet = serving.directory / f"{name}.{manifest['sha256']}.parquet"
    if failure == "legacy":
        parquet.rename(serving.directory / f"{name}.parquet")
        manifest_path.rename(serving.directory / f"{name}.json")
    elif failure == "changed_parquet":
        parquet.write_bytes(parquet.read_bytes() + b"extra")
    else:
        manifest["publication_status"] = {"review": "NEEDS_REVIEW", "blocked": "BLOCKED"}[failure]
        manifest_path.write_text(json.dumps(release), encoding="utf-8")
    assert service.get_gold_summary() == {}
    assert service.get_governed_summary()[:2] == (False, {})

