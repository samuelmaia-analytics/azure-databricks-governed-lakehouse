"""Gold → Serving Layer integration with transactional Delta Lake reads.

Reads authorized Gold tables via PySpark (transactional snapshot reads)
and populates analytics-ready serving aggregates with metadata,
versioning, and integrity validation.
"""

import hashlib
import json
from datetime import datetime, timezone

from pyspark.sql import SparkSession, DataFrame
from pyspark.sql import functions as F

from src.common.lineage import read_version, table_id, table_version
from src.common.runtime import RuntimeConfig
from src.common.spark import get_spark_session
from src.serving_layer import ServingLayer, ServingMetadata


class GoldToServingIntegration:
    """Bridge from Gold Delta tables to Serving Layer via transactional reads."""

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
        self._sources: dict[str, dict] = {}

    def _get_spark(self) -> SparkSession:
        """Get or reuse Spark session for transactional reads."""
        if self.spark is None:
            self.spark = get_spark_session("gold-to-serving-integration", runtime=self.config.runtime)
        return self.spark

    def _read_delta_table(self, table_name: str) -> DataFrame | None:
        """Read Delta table via transactional snapshot (uses transaction log)."""
        try:
            spark = self._get_spark()
            table_path = str(self.config.dataset("gold", table_name))

            # Read via Delta format - enforces transactional snapshot
            version = table_version(spark, table_path)
            df = read_version(spark, table_path, version)
            self._sources[table_name] = {"id": table_id(spark, table_path), "version": version}
            df.cache()
            count = df.count()
            print(f"[OK] Read {table_name}: {count} records (transactional snapshot)")
            return df

        except Exception as e:
            print(f"[ERROR] Failed to read {table_name}: {e}")
            import traceback
            traceback.print_exc()
            return None

    def _source_metadata(self, *tables: str) -> dict:
        """Identify the exact Gold versions read; any new commit changes the hash."""
        sources = {name: self._sources[name] for name in tables}
        content = json.dumps(sources, sort_keys=True)
        return {
            "source_tables": list(tables),
            "source_versions": {name: source["version"] for name, source in sources.items()},
            "source_hash": hashlib.sha256(content.encode()).hexdigest(),
        }

    def publish_gold_summary(self) -> bool:
        """Compute and publish gold summary aggregate."""
        try:
            print("[INFO] Publishing gold_summary...")

            # Read all Gold tables (transactional snapshots)
            orders_df = self._read_delta_table("gold_fact_orders")
            items_df = self._read_delta_table("gold_fact_order_items")
            products_df = self._read_delta_table("gold_dim_product")
            users_df = self._read_delta_table("gold_user_behavior")

            if not all([orders_df, items_df, products_df, users_df]):
                print("[ERROR] Failed to read one or more Gold tables")
                return False

            # Compute KPIs from DataFrames
            total_orders = orders_df.count()
            total_items = items_df.count()
            total_products = products_df.count()
            total_users = users_df.select(F.countDistinct("user_id")).collect()[0][0]

            reordered_items = items_df.filter(F.col("reordered") == 1).count()

            if total_items > 0:
                reorder_rate = reordered_items / total_items
            else:
                reorder_rate = 0.0

            if total_orders > 0:
                avg_items = total_items / total_orders
            else:
                avg_items = 0.0

            summary_data = [
                {
                    "total_orders": int(total_orders),
                    "total_items": int(total_items),
                    "total_users": int(total_users),
                    "total_products": int(total_products),
                    "reordered_items": int(reordered_items),
                    "reorder_rate": float(reorder_rate),
                    "avg_items_per_order": float(avg_items),
                }
            ]

            metadata = ServingMetadata(
                version=1,
                **self._source_metadata(
                    "gold_fact_orders",
                    "gold_fact_order_items",
                    "gold_dim_product",
                    "gold_user_behavior",
                ),
                created_at=datetime.now(timezone.utc).isoformat(),
                record_count=total_orders + total_items + total_products + total_users,
                is_valid=True,
            )

            success = self.serving.create_aggregate("gold_summary", metadata, summary_data)
            if success:
                print(f"[OK] Published gold_summary (source: {metadata.source_hash[:8]}...)")
            return success

        except Exception as e:
            print(f"[ERROR] Error publishing gold_summary: {e}")
            import traceback
            traceback.print_exc()
            return False

    def publish_orders_by_eval_set(self) -> bool:
        """Compute and publish orders by eval_set aggregate."""
        try:
            print("[INFO] Publishing orders_by_eval_set...")

            orders_df = self._read_delta_table("gold_fact_orders")
            if orders_df is None:
                return False

            # Group by eval_set
            by_eval_set = orders_df.groupBy("eval_set").count().collect()

            data = [
                {"eval_set": row["eval_set"], "order_count": int(row["count"])}
                for row in by_eval_set
            ]
            data = sorted(data, key=lambda x: x["eval_set"])

            metadata = ServingMetadata(
                version=1,
                **self._source_metadata("gold_fact_orders"),
                created_at=datetime.now(timezone.utc).isoformat(),
                record_count=len(data),
                is_valid=True,
            )

            success = self.serving.create_aggregate("orders_by_eval_set", metadata, data)
            if success:
                print(f"[OK] Published orders_by_eval_set ({len(data)} groups)")
            return success

        except Exception as e:
            print(f"[ERROR] Error publishing orders_by_eval_set: {e}")
            import traceback
            traceback.print_exc()
            return False

    def publish_product_summary(self) -> bool:
        """Compute and publish product summary aggregate."""
        try:
            print("[INFO] Publishing product_summary...")

            products_df = self._read_delta_table("gold_dim_product")
            items_df = self._read_delta_table("gold_fact_order_items")

            if not products_df or not items_df:
                return False

            # Count items per product
            items_per_product = (
                items_df.groupBy("product_id")
                .count()
                .withColumnRenamed("count", "order_count")
            )

            # Join with products
            summary_df = (
                products_df.join(
                    items_per_product,
                    on="product_id",
                    how="left"
                )
                .fillna(0, subset=["order_count"])
                .select(
                    "product_id",
                    "product_name",
                    "aisle_id",
                    "department_id",
                    "aisle",
                    "department",
                    "order_count"
                )
                .orderBy("product_id")
            )

            # Convert to list of dicts
            data = [
                {
                    "product_id": int(row["product_id"]),
                    "product_name": row["product_name"],
                    "aisle_id": int(row["aisle_id"]) if row["aisle_id"] else None,
                    "department_id": int(row["department_id"]) if row["department_id"] else None,
                    "aisle": row["aisle"],
                    "department": row["department"],
                    "order_count": int(row["order_count"]),
                }
                for row in summary_df.collect()
            ]

            metadata = ServingMetadata(
                version=1,
                **self._source_metadata("gold_dim_product", "gold_fact_order_items"),
                created_at=datetime.now(timezone.utc).isoformat(),
                record_count=len(data),
                is_valid=True,
            )

            success = self.serving.create_aggregate("product_summary", metadata, data)
            if success:
                print(f"[OK] Published product_summary ({len(data)} products)")
            return success

        except Exception as e:
            print(f"[ERROR] Error publishing product_summary: {e}")
            import traceback
            traceback.print_exc()
            return False

    def publish_all(self) -> dict[str, bool]:
        """Publish all aggregates to serving layer."""
        return {
            "gold_summary": self.publish_gold_summary(),
            "orders_by_eval_set": self.publish_orders_by_eval_set(),
            "product_summary": self.publish_product_summary(),
        }

    def close(self):
        """Close resources."""
        self.serving.close()
