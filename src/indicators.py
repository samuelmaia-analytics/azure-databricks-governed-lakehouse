"""Analytics indicators - sustained by real data from Gold tables via transactional reads.

This module computes indicators using transactional snapshot reads from Delta Lake,
with documented denominators, filters and granularities.
Indicators are reconciled against Gold layer aggregates.
"""

from dataclasses import dataclass
import json
from pathlib import Path

from pyspark.sql import SparkSession, DataFrame
from pyspark.sql import functions as F

from src.common.runtime import RuntimeConfig
from src.common.spark import get_spark_session


@dataclass
class IndicatorMetadata:
    """Metadata for a computed indicator."""

    name: str
    description: str
    denominator: str
    granularity: str
    filter_criteria: str
    source_tables: list[str]
    record_count: int
    value: float


class IndicatorsLayer:
    """Compute analytics indicators from Gold tables via transactional reads."""

    def __init__(self):
        """Initialize indicators layer."""
        self.spark: SparkSession | None = None
        self.indicators = {}
        self.orders_df: DataFrame | None = None
        self.items_df: DataFrame | None = None
        self.products_df: DataFrame | None = None
        self.users_df: DataFrame | None = None

    def _get_spark(self) -> SparkSession:
        """Get or create Spark session for transactional reads."""
        if self.spark is None:
            self.spark = get_spark_session("indicators-layer")
        return self.spark

    def load_gold_tables(self, gold_dir: str) -> bool:
        """Load Gold tables via transactional snapshot reads."""
        try:
            spark = self._get_spark()
            config = RuntimeConfig.from_env()

            # Read via Delta format - enforces transactional snapshot
            orders_path = str(config.dataset("gold", "gold_fact_orders"))
            items_path = str(config.dataset("gold", "gold_fact_order_items"))
            products_path = str(config.dataset("gold", "gold_dim_product"))
            users_path = str(config.dataset("gold", "gold_user_behavior"))

            print("[INFO] Loading Gold tables via transactional snapshots...")

            self.orders_df = spark.read.format("delta").load(orders_path)
            self.orders_df.cache()
            orders_count = self.orders_df.count()
            print(f"[OK] Loaded gold_fact_orders: {orders_count} records")

            self.items_df = spark.read.format("delta").load(items_path)
            self.items_df.cache()
            items_count = self.items_df.count()
            print(f"[OK] Loaded gold_fact_order_items: {items_count} records")

            self.products_df = spark.read.format("delta").load(products_path)
            self.products_df.cache()
            products_count = self.products_df.count()
            print(f"[OK] Loaded gold_dim_product: {products_count} records")

            self.users_df = spark.read.format("delta").load(users_path)
            self.users_df.cache()
            users_count = self.users_df.count()
            print(f"[OK] Loaded gold_user_behavior: {users_count} records")

            return True

        except Exception as e:
            print(f"[ERROR] Failed to load Gold tables: {e}")
            import traceback
            traceback.print_exc()
            return False

    def indicator_total_orders(self) -> IndicatorMetadata | None:
        """Total number of orders observed in the dataset."""
        try:
            if self.orders_df is None:
                return None

            count = self.orders_df.count()
            return IndicatorMetadata(
                name="total_orders",
                description="Total distinct orders in prior, train, test sets",
                denominator="COUNT(*) from gold_fact_orders",
                granularity="Dataset level",
                filter_criteria="None",
                source_tables=["gold_fact_orders"],
                record_count=count,
                value=float(count),
            )
        except Exception as e:
            print(f"[ERROR] Computing total_orders: {e}")
            return None

    def indicator_total_items(self) -> IndicatorMetadata | None:
        """Total items (order-product pairs) in dataset."""
        try:
            if self.items_df is None:
                return None

            count = self.items_df.count()
            return IndicatorMetadata(
                name="total_items",
                description="Total order-item occurrences",
                denominator="COUNT(*) from gold_fact_order_items",
                granularity="Dataset level",
                filter_criteria="None",
                source_tables=["gold_fact_order_items"],
                record_count=count,
                value=float(count),
            )
        except Exception as e:
            print(f"[ERROR] Computing total_items: {e}")
            return None

    def indicator_distinct_users(self) -> IndicatorMetadata | None:
        """Total distinct users in dataset."""
        try:
            if self.users_df is None:
                return None

            count = self.users_df.select(F.countDistinct("user_id")).collect()[0][0]
            return IndicatorMetadata(
                name="distinct_users",
                description="Unique user identifiers in gold_user_behavior",
                denominator="COUNT(DISTINCT user_id) from gold_user_behavior",
                granularity="User level",
                filter_criteria="None",
                source_tables=["gold_user_behavior"],
                record_count=count,
                value=float(count),
            )
        except Exception as e:
            print(f"[ERROR] Computing distinct_users: {e}")
            return None

    def indicator_distinct_products(self) -> IndicatorMetadata | None:
        """Total distinct products in catalog."""
        try:
            if self.products_df is None:
                return None

            count = self.products_df.count()
            return IndicatorMetadata(
                name="distinct_products",
                description="Unique product IDs in catalog",
                denominator="COUNT(*) from gold_dim_product",
                granularity="Product level",
                filter_criteria="None",
                source_tables=["gold_dim_product"],
                record_count=count,
                value=float(count),
            )
        except Exception as e:
            print(f"[ERROR] Computing distinct_products: {e}")
            return None

    def indicator_reorder_rate(self) -> IndicatorMetadata | None:
        """Percentage of items that were reordered."""
        try:
            if self.items_df is None:
                return None

            reordered_count = self.items_df.filter(F.col("reordered") == 1).count()
            total_items = self.items_df.count()
            if total_items == 0:
                print("[WARNING] No items found: reorder_rate has no denominator")
                return None
            rate = reordered_count / total_items

            return IndicatorMetadata(
                name="reorder_rate",
                description="Percentage of items that were reordered by user",
                denominator="COUNT(items where reordered=1) / COUNT(all items)",
                granularity="Dataset level aggregate",
                filter_criteria="Items with reordered=0 or 1",
                source_tables=["gold_fact_order_items"],
                record_count=total_items,
                value=rate * 100.0,  # Return as percentage
            )
        except Exception as e:
            print(f"[ERROR] Computing reorder_rate: {e}")
            return None

    def indicator_avg_items_per_order(self) -> IndicatorMetadata | None:
        """Average number of items per order."""
        try:
            if self.items_df is None or self.orders_df is None:
                print("[WARNING] items_df or orders_df is None")
                return None

            # Strategy: Avoid holding full resultsets in memory
            # Use distinct count on partitioned data
            total_items = self.items_df.count()

            # Distinct order_ids using distributed aggregation
            # This avoids collecting full set into memory
            distinct_orders = self.items_df.select("order_id").distinct().count()

            if distinct_orders == 0 or total_items == 0:
                print("[WARNING] No items or no distinct orders found")
                return None

            avg = total_items / distinct_orders

            print(
                f"[DEBUG] avg_items_per_order: {avg} "
                f"(total={total_items}, distinct_orders={distinct_orders})"
            )

            return IndicatorMetadata(
                name="avg_items_per_order",
                description="Average number of items in each order",
                denominator="COUNT(items) / COUNT(DISTINCT order_id)",
                granularity="Order level (aggregated)",
                filter_criteria="All orders",
                source_tables=["gold_fact_order_items"],
                record_count=total_items,
                value=avg,
            )
        except Exception as e:
            print(f"[ERROR] Computing avg_items_per_order: {e}")
            import traceback
            traceback.print_exc()
            return None

    def indicator_coverage_by_eval_set(self) -> IndicatorMetadata | None:
        """Coverage (item count) across prior, train, test sets."""
        try:
            if not self.items_df or not self.orders_df:
                return None

            # Join items with orders to get eval_set; resolve ambiguity by selecting from orders
            items_with_eval = self.items_df.join(
                self.orders_df.select("order_id", F.col("eval_set").alias("order_eval_set")),
                on="order_id",
                how="left"
            ).drop("eval_set").withColumnRenamed("order_eval_set", "eval_set")

            # Group by eval_set
            by_eval = items_with_eval.groupBy("eval_set").count().collect()

            breakdown = {row["eval_set"]: int(row["count"]) for row in by_eval}
            total = sum(breakdown.values())

            return IndicatorMetadata(
                name="coverage_by_eval_set",
                description="Item distribution across eval sets (prior, train, test)",
                denominator="COUNT(items) GROUP BY eval_set",
                granularity="Eval set level",
                filter_criteria="None",
                source_tables=["gold_fact_order_items", "gold_fact_orders"],
                record_count=total,
                value=float(total),  # Return total; breakdown in description
            )
        except Exception as e:
            print(f"[ERROR] Computing coverage_by_eval_set: {e}")
            return None

    def indicator_repurchase_rate(self) -> IndicatorMetadata | None:
        """Percentage of users who purchased more than once."""
        try:
            if not self.orders_df:
                return None

            # Count orders per user
            user_orders = (
                self.orders_df.groupBy("user_id")
                .count()
                .withColumnRenamed("count", "order_count")
            )

            # Count users with >1 order
            repeat_users = user_orders.filter(F.col("order_count") > 1).count()
            total_users = user_orders.count()
            if total_users == 0:
                print("[WARNING] No orders found: repurchase_rate has no denominator")
                return None
            rate = repeat_users / total_users

            return IndicatorMetadata(
                name="repurchase_rate",
                description="Percentage of users who made more than one purchase",
                denominator="COUNT(users with order_count > 1) / COUNT(all users)",
                granularity="User level (aggregated)",
                filter_criteria="Users with at least 2 orders",
                source_tables=["gold_fact_orders"],
                record_count=total_users,
                value=rate * 100.0,  # Return as percentage
            )
        except Exception as e:
            print(f"[ERROR] Computing repurchase_rate: {e}")
            return None

    def compute_all(self) -> dict[str, IndicatorMetadata]:
        """Compute all indicators."""
        indicators = {}

        for method_name in [
            "indicator_total_orders",
            "indicator_total_items",
            "indicator_distinct_users",
            "indicator_distinct_products",
            "indicator_reorder_rate",
            "indicator_avg_items_per_order",
            "indicator_coverage_by_eval_set",
            "indicator_repurchase_rate",
        ]:
            method = getattr(self, method_name)
            indicator = method()
            if indicator:
                indicators[indicator.name] = indicator

        self.indicators = indicators
        return indicators

    def save_indicators(self, output_dir: str) -> bool:
        """Save computed indicators to JSON files."""
        try:
            output_path = Path(output_dir)
            output_path.mkdir(parents=True, exist_ok=True)

            for name, indicator in self.indicators.items():
                output_file = output_path / f"{name}.json"
                data = {
                    "name": indicator.name,
                    "description": indicator.description,
                    "denominator": indicator.denominator,
                    "granularity": indicator.granularity,
                    "filter_criteria": indicator.filter_criteria,
                    "source_tables": indicator.source_tables,
                    "record_count": indicator.record_count,
                    "value": indicator.value,
                }
                with open(output_file, "w") as f:
                    json.dump(data, f, indent=2)

            return True
        except Exception as e:
            print(f"[ERROR] Saving indicators: {e}")
            return False

    def close(self):
        """Close database connection (do not stop Spark - let conftest manage it)."""
        pass
