from app.services.data import (
    filter_eval_sets,
    gold_summary,
    orders_by_eval_set,
    products_snapshot_view,
    user_order_buckets,
)


def test_filter_eval_sets_preserves_all_when_selection_is_empty(spark):
    orders = spark.sql("SELECT * FROM VALUES (1, 'prior'), (2, 'test') AS t(order_id, eval_set)")

    assert filter_eval_sets(orders, []).count() == 2
    assert filter_eval_sets(orders, ["prior"]).select("order_id").collect()[0].order_id == 1


def test_orders_by_eval_set_returns_small_aggregate_for_selected_values(spark):
    orders = spark.sql("""
        SELECT * FROM VALUES
            (1, 'prior'), (2, 'prior'), (3, 'test')
        AS t(order_id, eval_set)
    """)

    assert orders_by_eval_set(orders, ["prior"]) == [{"eval_set": "prior", "count": 2}]


def test_orders_by_eval_set_handles_empty_input(spark):
    orders = spark.sql("SELECT CAST(NULL AS INT) order_id, CAST(NULL AS STRING) eval_set").limit(0)

    assert orders_by_eval_set(orders, []) == []


def test_products_snapshot_view_combines_eval_sets_by_product():
    records = [
        {
            "eval_set": "prior",
            "product_id": 10,
            "product_name": "Apple",
            "department": "produce",
            "orders": 2,
            "item_occurrences": 2,
        },
        {
            "eval_set": "train",
            "product_id": 10,
            "product_name": "Apple",
            "department": "produce",
            "orders": 1,
            "item_occurrences": 1,
        },
    ]

    result = products_snapshot_view(records, [])

    assert result["products"] == [{"product_id": 10, "product_name": "Apple", "orders": 3}]
    assert result["departments"] == [{"department": "produce", "item_occurrences": 3}]


def test_gold_summary_handles_null_and_zero_rows(spark):
    items = spark.sql("SELECT CAST(NULL AS INT) product_id, CAST(NULL AS INT) reordered").limit(0)
    orders = spark.sql("""
        SELECT CAST(NULL AS INT) order_id, CAST(NULL AS BIGINT) item_count,
            CAST(NULL AS BOOLEAN) items_available
    """).limit(0)
    products = spark.sql("SELECT CAST(NULL AS INT) product_id").limit(0)
    users = spark.sql("SELECT CAST(NULL AS INT) user_id").limit(0)

    assert gold_summary(
        {
            "gold_fact_order_items": items,
            "gold_fact_orders": orders,
            "gold_dim_product": products,
            "gold_user_behavior": users,
        }
    ) == {
        "total_orders": 0,
        "total_items": 0,
        "total_users": 0,
        "total_products": 0,
        "reordered_items": 0,
        "reorder_rate": 0.0,
        "avg_items_per_order": 0.0,
    }


def test_user_order_buckets_uses_real_order_count_boundaries(spark):
    users = spark.sql("""
        SELECT * FROM VALUES
            (1, 1), (2, 2), (3, 3), (4, 4), (5, 5), (6, 6)
        AS t(user_id, orders_observed)
    """)

    result = {row["orders_bucket"]: row["users"] for row in user_order_buckets(users)}

    assert result == {"1": 1, "2": 1, "3": 1, "4-5": 2, "6+": 1}
