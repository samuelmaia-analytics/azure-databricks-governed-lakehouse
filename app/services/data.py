"""Small, cache-friendly Spark queries for the Streamlit dashboard."""

from collections.abc import Iterable, Mapping

from pyspark.sql import DataFrame, SparkSession, functions as F

from src.common.runtime import RuntimeConfig

GOLD_TABLES = (
    "gold_dim_product",
    "gold_fact_order_items",
    "gold_fact_orders",
    "gold_user_behavior",
)


def load_gold_tables(spark: SparkSession, config: RuntimeConfig) -> dict[str, DataFrame]:
    """Load lightweight DataFrame references while the supplied Spark is alive."""
    return {
        name: spark.read.format("delta").load(config.dataset("gold", name)) for name in GOLD_TABLES
    }


def load_gold_table(spark: SparkSession, config: RuntimeConfig, name: str) -> DataFrame:
    """Load one Gold table so page queries do not create unused references."""
    if name not in GOLD_TABLES:
        raise ValueError(f"Unknown Gold table: {name}")
    return spark.read.format("delta").load(config.dataset("gold", name))


def filter_eval_sets(dataframe: DataFrame, eval_sets: Iterable[str]) -> DataFrame:
    """Filter a Gold frame when a selection exists; an empty selection means all."""
    selected = tuple(eval_sets)
    return dataframe if not selected else dataframe.filter(F.col("eval_set").isin(*selected))


def available_eval_sets(orders: DataFrame) -> list[str]:
    """Return the source coverage labels in stable order."""
    return [
        row.eval_set for row in orders.select("eval_set").distinct().orderBy("eval_set").collect()
    ]


def gold_summary(tables: Mapping[str, DataFrame]) -> dict[str, int | float]:
    """Calculate dashboard KPIs from Gold facts and dimensions."""
    items = tables["gold_fact_order_items"]
    orders = tables["gold_fact_orders"]
    products = tables["gold_dim_product"]
    users = tables["gold_user_behavior"]
    item_metrics = items.agg(
        F.count("*").alias("total_items"),
        F.sum("reordered").cast("long").alias("reordered_items"),
    ).first()
    order_metrics = orders.agg(
        F.count("*").alias("total_orders"),
        F.avg(F.when(F.col("items_available"), F.col("item_count"))).alias("avg_items_per_order"),
    ).first()
    total_items = int(item_metrics.total_items or 0)
    reordered_items = int(item_metrics.reordered_items or 0)
    total_orders = int(order_metrics.total_orders or 0)
    average_items = order_metrics.avg_items_per_order
    return {
        "total_orders": total_orders,
        "total_items": total_items,
        "total_users": users.select("user_id").distinct().count(),
        "total_products": products.count(),
        "reordered_items": reordered_items,
        "reorder_rate": reordered_items / total_items if total_items else 0.0,
        "avg_items_per_order": float(average_items) if average_items is not None else 0.0,
    }


def orders_by_eval_set(orders: DataFrame, eval_sets: Iterable[str]) -> list[dict]:
    """Count orders by the dataset coverage label."""
    return _records(
        filter_eval_sets(orders, eval_sets).groupBy("eval_set").count().orderBy("eval_set")
    )


def orders_by_hour(orders: DataFrame, eval_sets: Iterable[str]) -> list[dict]:
    """Count orders by the source order hour."""
    return _records(
        filter_eval_sets(orders, eval_sets)
        .groupBy("order_hour_of_day")
        .count()
        .orderBy("order_hour_of_day")
    )


def orders_page_summary(
    orders: DataFrame, eval_sets: Iterable[str]
) -> dict[str, list[dict] | dict]:
    """Produce all order-page outputs from one distributed aggregation."""
    return orders_snapshot_view(orders_grouped_records(orders), eval_sets)


def orders_grouped_records(orders: DataFrame) -> list[dict]:
    """Aggregate orders once to the small eval-set/hour grain."""
    grouped = (
        orders.groupBy("eval_set", "order_hour_of_day")
        .agg(
            F.count("order_id").alias("orders"),
            F.sum(F.when(F.col("items_available"), F.col("item_count"))).alias("items"),
            F.sum(F.when(F.col("items_available"), 1).otherwise(0)).alias("eligible_orders"),
            F.sum(F.when(F.col("has_reordered_item"), 1).otherwise(0)).alias("reorder_orders"),
        )
        .orderBy("eval_set", "order_hour_of_day")
    )
    return _records(grouped)


def orders_snapshot_view(records: list[dict], eval_sets: Iterable[str]) -> dict:
    """Derive order-page views from already aggregated records."""
    selected = set(eval_sets)
    records = (
        records
        if not selected
        else [record for record in records if record["eval_set"] in selected]
    )
    by_eval = {}
    by_hour = {}
    total_items = 0
    eligible_orders = 0
    reorder_orders = 0
    for record in records:
        eval_set = record["eval_set"]
        by_eval[eval_set] = by_eval.get(eval_set, 0) + record["orders"]
        hour = record["order_hour_of_day"]
        by_hour[hour] = by_hour.get(hour, 0) + record["orders"]
        total_items += record["items"] or 0
        eligible_orders += record["eligible_orders"] or 0
        reorder_orders += record["reorder_orders"] or 0
    return {
        "metrics": {
            "total_orders": sum(by_eval.values()),
            "avg_items": total_items / eligible_orders if eligible_orders else None,
            "reorder_orders": reorder_orders / eligible_orders if eligible_orders else None,
        },
        "by_eval_set": [
            {"eval_set": key, "count": value} for key, value in sorted(by_eval.items())
        ],
        "by_hour": [
            {"order_hour_of_day": key, "count": value} for key, value in sorted(by_hour.items())
        ],
    }


def top_products(
    items: DataFrame, products: DataFrame, eval_sets: Iterable[str], limit: int = 10
) -> list[dict]:
    """Rank products by distinct orders containing the product."""
    ranked = (
        filter_eval_sets(items, eval_sets)
        .groupBy("product_id")
        .agg(F.countDistinct("order_id").alias("orders"))
        .join(products.select("product_id", "product_name"), ["product_id"])
        .orderBy(F.desc("orders"), "product_id")
        .limit(limit)
    )
    return _records(ranked)


def top_departments(
    items: DataFrame, products: DataFrame, eval_sets: Iterable[str], limit: int = 10
) -> list[dict]:
    """Rank departments by item occurrences in the selected coverage."""
    ranked = (
        filter_eval_sets(items, eval_sets)
        .join(products.select("product_id", "department"), ["product_id"])
        .groupBy("department")
        .count()
        .withColumnRenamed("count", "item_occurrences")
        .orderBy(F.desc("item_occurrences"), "department")
        .limit(limit)
    )
    return _records(ranked)


def products_page_summary(
    items: DataFrame, products: DataFrame, eval_sets: Iterable[str], limit: int = 10
) -> dict[str, list[dict]]:
    """Produce product and department rankings from one item aggregation."""
    return products_snapshot_view(product_grouped_records(items, products), eval_sets, limit)


def product_grouped_records(items: DataFrame, products: DataFrame) -> list[dict]:
    """Aggregate items once to the small eval-set/product grain."""
    grouped = (
        items.join(products.select("product_id", "product_name", "department"), ["product_id"])
        .groupBy("eval_set", "product_id", "product_name", "department")
        .agg(
            F.countDistinct("order_id").alias("orders"),
            F.count("*").alias("item_occurrences"),
            F.sum("reordered").alias("reordered_items"),
        )
    )
    return _records(grouped)


def products_snapshot_view(
    records: list[dict], eval_sets: Iterable[str], limit: int = 10
) -> dict[str, list[dict]]:
    """Derive product and department rankings from aggregated records."""
    selected = set(eval_sets)
    grouped = (
        records
        if not selected
        else [record for record in records if record["eval_set"] in selected]
    )
    product_counts = {}
    for row in grouped:
        key = row["product_id"]
        current = product_counts.setdefault(
            key,
            {
                "product_id": key,
                "product_name": row["product_name"],
                "orders": 0,
            },
        )
        current["orders"] += row["orders"]
    product_rows = sorted(
        product_counts.values(),
        key=lambda row: (-row["orders"], row["product_id"]),
    )[:limit]
    department_counts = {}
    for row in grouped:
        department = row["department"]
        department_counts[department] = (
            department_counts.get(department, 0) + row["item_occurrences"]
        )
    department_rows = [
        {"department": department, "item_occurrences": count}
        for department, count in sorted(
            department_counts.items(), key=lambda item: (-item[1], item[0])
        )[:limit]
    ]
    return {"products": product_rows, "departments": department_rows}


def user_behavior_by_eval_set(users: DataFrame) -> list[dict]:
    """Summarize the user-behavior Gold by coverage label."""
    summary = (
        users.groupBy("eval_set")
        .agg(
            F.count("*").alias("users"),
            F.avg("orders_observed").alias("avg_orders_observed"),
            F.avg("total_items").alias("avg_total_items"),
            F.avg("reorder_rate").alias("avg_reorder_rate"),
        )
        .orderBy("eval_set")
    )
    return _records(summary)


def user_order_buckets(users: DataFrame) -> list[dict]:
    """Group users by observed order count without inventing user segments."""
    bucketed = users.withColumn(
        "orders_bucket",
        F.when(F.col("orders_observed") == 1, "1")
        .when(F.col("orders_observed") == 2, "2")
        .when(F.col("orders_observed") == 3, "3")
        .when(F.col("orders_observed") <= 5, "4-5")
        .otherwise("6+"),
    )
    return _records(
        bucketed.groupBy("orders_bucket")
        .count()
        .withColumnRenamed("count", "users")
        .orderBy(F.col("orders_bucket"))
    )


def users_page_summary(users: DataFrame) -> dict[str, list[dict]]:
    """Produce user coverage and order buckets from one grouped aggregation."""
    bucketed = users.withColumn(
        "orders_bucket",
        F.when(F.col("orders_observed") == 1, "1")
        .when(F.col("orders_observed") == 2, "2")
        .when(F.col("orders_observed") == 3, "3")
        .when(F.col("orders_observed") <= 5, "4-5")
        .otherwise("6+"),
    )
    grouped = (
        bucketed.groupBy("eval_set", "orders_bucket")
        .agg(
            F.count("*").alias("users"),
            F.sum("orders_observed").alias("orders_observed"),
            F.sum("total_items").alias("total_items"),
            F.sum("reorder_rate").alias("reorder_rate_sum"),
            F.count("reorder_rate").alias("reorder_rate_count"),
        )
        .orderBy("eval_set", "orders_bucket")
        .collect()
    )
    behavior = {}
    buckets = []
    for row in grouped:
        current = behavior.setdefault(
            row.eval_set,
            {
                "eval_set": row.eval_set,
                "users": 0,
                "orders_observed": 0,
                "total_items": 0,
                "reorder_rate_sum": 0.0,
                "reorder_rate_count": 0,
            },
        )
        current["users"] += row.users
        current["orders_observed"] += row.orders_observed or 0
        current["total_items"] += row.total_items or 0
        current["reorder_rate_sum"] += row.reorder_rate_sum or 0.0
        current["reorder_rate_count"] += row.reorder_rate_count
        buckets.append({"orders_bucket": row.orders_bucket, "users": row.users})
    behavior_rows = []
    for current in behavior.values():
        behavior_rows.append(
            {
                "eval_set": current["eval_set"],
                "users": current["users"],
                "avg_orders_observed": current["orders_observed"] / current["users"],
                "avg_total_items": (
                    current["total_items"] / current["users"] if current["users"] else None
                ),
                "avg_reorder_rate": (
                    current["reorder_rate_sum"] / current["reorder_rate_count"]
                    if current["reorder_rate_count"]
                    else None
                ),
            }
        )
    return {"behavior": behavior_rows, "buckets": buckets}


def _records(dataframe: DataFrame) -> list[dict]:
    return [row.asDict() for row in dataframe.collect()]
