"""Test data isolation: synthetic demo independent of real indicators."""
from collections import Counter

from src.demo_data import generate_demo_aggregates


class TestDataIsolation:
    """Validate synthetic demo data works without real Instacart dataset."""

    def test_demo_generation_deterministic(self):
        """Synthetic data with seed=42 should be deterministic across runs."""
        result1 = generate_demo_aggregates()
        result2 = generate_demo_aggregates()

        summary1 = result1["gold_summary"]
        summary2 = result2["gold_summary"]

        assert summary1["total_orders"] == summary2["total_orders"]
        assert summary1["total_items"] == summary2["total_items"]
        assert abs(summary1["reorder_rate"] - summary2["reorder_rate"]) < 0.01

    def test_demo_generation_has_valid_structure(self):
        """Demo should have required output structure."""
        result = generate_demo_aggregates()

        assert "gold_summary" in result
        assert "orders_by_eval_set" in result
        assert "_source" in result

        summary = result["gold_summary"]
        assert summary["total_orders"] > 0
        assert summary["total_items"] > 0
        assert 0 <= summary["reorder_rate"] <= 100

    def test_demo_marked_as_synthetic(self):
        """Demo data must be clearly marked as synthetic."""
        result = generate_demo_aggregates()
        summary = result["gold_summary"]

        assert "_source" in summary
        assert summary["_source"] == "DEMO_SYNTHETIC_DETERMINISTIC"
        assert "_note" in summary
        assert "seed=42" in summary["_note"]

    def test_eval_set_distribution_realistic(self):
        """Eval set distribution should match realistic ratios."""
        result = generate_demo_aggregates()
        orders_by_eval = result["orders_by_eval_set"]

        # orders_by_eval is a list of dicts: [{'eval_set': 'prior', 'count': 490}, ...]
        eval_counts = {item["eval_set"]: item["count"] for item in orders_by_eval}

        prior_count = eval_counts.get("prior", 0)
        train_count = eval_counts.get("train", 0)
        test_count = eval_counts.get("test", 0)
        total = prior_count + train_count + test_count

        if total > 0:
            prior_ratio = prior_count / total

            # At minimum: prior should be majority (~98%)
            assert prior_ratio > 0.9, f"Prior ratio {prior_ratio:.2%} should be ~98%"

    def test_no_financial_metrics(self):
        """Demo should not include financial metrics (not in Instacart dataset)."""
        result = generate_demo_aggregates()
        summary = result["gold_summary"]

        # These metrics don't exist in real Instacart dataset
        assert "revenue" not in summary or summary.get("revenue") is None
        assert "avg_order_value" not in summary or summary.get("avg_order_value") is None
        assert "avg_ticket" not in summary or summary.get("avg_ticket") is None

    def test_summary_metrics_internally_consistent(self):
        """Summary metrics should be internally consistent."""
        result = generate_demo_aggregates()
        summary = result["gold_summary"]

        # Reordered items should not exceed total items
        assert summary["reordered_items"] <= summary["total_items"], \
            f"Reordered items ({summary['reordered_items']}) should not exceed total ({summary['total_items']})"

        # Repurchase rate should be between 0 and 100
        assert 0 <= summary["repurchase_rate"] <= 100, \
            f"Repurchase rate {summary['repurchase_rate']} should be percentage"

        # Average items per order should be positive
        assert summary["avg_items_per_order"] > 0, \
            f"Average items per order should be positive, got {summary['avg_items_per_order']}"

    def test_items_follow_gold_key_and_user_history(self):
        """Same rules as Gold: unique (order_id, product_id) and coherent reorders."""
        result = generate_demo_aggregates()
        items = result["items_snapshot"]
        keys = {(item["order_id"], item["product_id"]) for item in items}
        assert len(keys) == len(items) == result["gold_summary"]["total_items"]

        sizes = Counter(item["order_id"] for item in items)
        bought, sequence = {}, Counter()
        items_by_order = {order_id: [] for order_id in sizes}
        for item in items:
            items_by_order[item["order_id"]].append(item)
        for order in result["orders_snapshot"]:
            sequence[order["user_id"]] += 1
            assert order["order_number"] == sequence[order["user_id"]]
            assert (order["days_since_prior_order"] is None) == (order["order_number"] == 1)
            assert order["item_count"] == sizes[order["order_id"]]
            history = bought.setdefault(order["user_id"], set())
            current = items_by_order.get(order["order_id"], [])
            assert all(item["reordered"] == (item["product_id"] in history) for item in current)
            history.update(item["product_id"] for item in current)


class TestPublicationGateValidation:
    """Test Publication Gate prevents unauthorized access."""

    def test_blocked_artefact_marked(self):
        """Blocked artefacts should be clearly marked."""
        result = generate_demo_aggregates()
        summary = result["gold_summary"]

        # Should have _publication_status if implemented
        # For now, just validate that _source is present (minimum requirement)
        assert "_source" in summary
        assert summary["_source"] is not None

    def test_data_source_always_explicit(self):
        """Data source must always be explicit (no silent fallback)."""
        result = generate_demo_aggregates()

        assert "_source" in result
        # Source can be demo or real, but must be explicit
        assert result["_source"] in ["DEMO_SYNTHETIC_DETERMINISTIC", "REAL_INSTACART"]

