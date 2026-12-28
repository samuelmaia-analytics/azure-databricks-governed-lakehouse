"""Publish the Serving aggregates from one Gold run, without Spark needed to read them.

All aggregates are computed and checked before any file is promoted. Any failure
raises and leaves the previously published release available.
"""

import hashlib
import json
from datetime import datetime, timezone

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

from src.common.lineage import read_version, table_id, table_version
from src.common.runtime import RuntimeConfig
from src.common.spark import get_spark_session
from src.pipelines.stages import layer_runs, require_single_run
from src.serving_layer import ServingLayer, ServingMetadata


class EmptySource(ValueError):
    """A required source table has no rows."""


GOLD_TABLES = (
    "gold_dim_product",
    "gold_fact_order_items",
    "gold_fact_orders",
    "gold_user_behavior",
)


def gold_summary(gold: dict[str, DataFrame]) -> list[dict]:
    """Totals of the whole Gold; the basket average ignores orders with unknown items."""
    orders = gold["gold_fact_orders"].agg(
        F.count("*").alias("total"),
        F.sum(F.col("items_available").cast("long")).alias("with_items"),
    ).first()
    items = gold["gold_fact_order_items"].agg(
        F.count("*").alias("total"), F.sum("reordered").alias("reordered")
    ).first()
    if not orders["with_items"]:
        raise ValueError("Serving publication found items but no order with a known basket")
    return [
        {
            "total_orders": orders["total"],
            "total_items": items["total"],
            "total_users": gold["gold_user_behavior"].select("user_id").distinct().count(),
            "total_products": gold["gold_dim_product"].count(),
            "reordered_items": int(items["reordered"]),
            "reorder_rate": items["reordered"] / items["total"],
            "avg_items_per_order": items["total"] / orders["with_items"],
        }
    ]


def orders_by_eval_set(gold: dict[str, DataFrame]) -> list[dict]:
    counts = gold["gold_fact_orders"].groupBy("eval_set").agg(F.count("*").alias("order_count"))
    return [row.asDict() for row in counts.orderBy("eval_set").collect()]


def product_summary(gold: dict[str, DataFrame]) -> list[dict]:
    """Every catalog product, including those that appear in no order."""
    counts = gold["gold_fact_order_items"].groupBy("product_id").agg(
        F.count("*").alias("order_count")
    )
    products = (
        gold["gold_dim_product"]
        .join(counts, "product_id", "left")
        .fillna(0, subset=["order_count"])
        .select(
            "product_id",
            "product_name",
            "aisle_id",
            "department_id",
            "aisle",
            "department",
            "order_count",
        )
        .orderBy("product_id")
    )
    return [row.asDict() for row in products.collect()]


# Each aggregate and the Gold tables it reads.
AGGREGATES = {
    "gold_summary": (gold_summary, GOLD_TABLES),
    "orders_by_eval_set": (orders_by_eval_set, ("gold_fact_orders",)),
    "product_summary": (product_summary, ("gold_dim_product", "gold_fact_order_items")),
}


class GoldToServingIntegration:
    """Bridge from Gold Delta tables to the Serving Layer via transactional reads."""

    def __init__(
        self,
        runtime_config: RuntimeConfig,
        *,
        serving: ServingLayer | None = None,
        spark: SparkSession | None = None,
    ):
        """Initialize integration with runtime config."""
        self.config = runtime_config
        self.serving = serving if serving is not None else ServingLayer()
        self.spark = spark

    def _get_spark(self) -> SparkSession:
        """Get or reuse Spark session for transactional reads."""
        if self.spark is None:
            self.spark = get_spark_session("gold-to-serving-integration", runtime=self.config.runtime)
        return self.spark

    def publish_all(self, run_id: str | None = None) -> dict[str, int]:
        """Publish the three aggregates together and return the rows of each one."""
        spark = self._get_spark()
        paths = {name: self.config.dataset("gold", name) for name in GOLD_TABLES}
        versions = {name: table_version(spark, path) for name, path in paths.items()}
        runs = layer_runs(spark, self.config, "gold", versions)
        require_single_run(runs, "gold")
        # Fixed versions keep the three aggregates and their recorded origin on the same data.
        gold = {name: read_version(spark, path, versions[name]) for name, path in paths.items()}
        for name, frame in gold.items():
            if frame.isEmpty():
                raise EmptySource(f"Serving publication refuses empty Gold table: {name}")

        sources = {
            name: {"id": table_id(spark, path), "version": versions[name]}
            for name, path in paths.items()
        }
        created_at = datetime.now(timezone.utc).isoformat()
        release = {}
        for aggregate, (build, tables) in AGGREGATES.items():
            rows = build(gold)
            origin = json.dumps({name: sources[name] for name in tables}, sort_keys=True)
            metadata = ServingMetadata(
                version=1,
                source_tables=list(tables),
                source_versions={name: versions[name] for name in tables},
                source_hash=hashlib.sha256(origin.encode()).hexdigest(),
                gold_run_id=runs[tables[0]],
                run_id=run_id,
                created_at=created_at,
                record_count=len(rows),
            )
            release[aggregate] = (metadata, rows)
        self.serving.publish(release)
        return {name: len(rows) for name, (_, rows) in release.items()}

    def close(self):
        """Close resources."""
        self.serving.close()
