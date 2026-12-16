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
            df = spark.read.format("delta").load(table_path)
            df.cache()
            count = df.count()
            print(f"[OK] Read {table_name}: {count} records (transactional snapshot)")
            return df

        except Exception as e:
            print(f"[ERROR] Failed to read {table_name}: {e}")
            import traceback
            traceback.print_exc()
            return None

    def _compute_data_hash(self, df: DataFrame) -> str:
        """Compute SHA-256 hash of DataFrame schema + row count."""
        try:
            # Hash: schema + row count (more efficient than full data hash)
            schema_str = json.dumps(df.schema.jsonValue(), sort_keys=True)
            count = df.count()
            content = f"{schema_str}:{count}"
            return hashlib.sha256(content.encode()).hexdigest()
        except Exception as e:
            print(f"[WARNING] Could not compute data hash: {e}")
            return "unknown"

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

            # Compute hashes
            orders_hash = self._compute_data_hash(orders_df)
            items_hash = self._compute_data_hash(items_df)
            products_hash = self._compute_data_hash(products_df)
            users_hash = self._compute_data_hash(users_df)

            combined = f"{orders_hash}{items_hash}{products_hash}{users_hash}"
            combined_hash = hashlib.sha256(combined.encode()).hexdigest()

            metadata = ServingMetadata(
                version=1,
                source_tables=[
                    "gold_fact_orders",
                    "gold_fact_order_items",
                    "gold_dim_product",
                    "gold_user_behavior",
                ],
                created_at=datetime.now(timezone.utc).isoformat(),
                source_hash=combined_hash,
                record_count=total_orders + total_items + total_products + total_users,
                is_valid=True,
            )

            success = self.serving.create_aggregate("gold_summary", metadata, summary_data)
            if success:
                print(f"[OK] Published gold_summary (SHA-256: {combined_hash[:8]}...)")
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

            orders_hash = self._compute_data_hash(orders_df)
            metadata = ServingMetadata(
                version=1,
                source_tables=["gold_fact_orders"],
                created_at=datetime.now(timezone.utc).isoformat(),
                source_hash=orders_hash,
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

            products_hash = self._compute_data_hash(products_df)
            items_hash = self._compute_data_hash(items_df)
            combined = f"{products_hash}{items_hash}"
            combined_hash = hashlib.sha256(combined.encode()).hexdigest()

            metadata = ServingMetadata(
                version=1,
                source_tables=["gold_dim_product", "gold_fact_order_items"],
                created_at=datetime.now(timezone.utc).isoformat(),
                source_hash=combined_hash,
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
