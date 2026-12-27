"""Data service for Streamlit - Works with Serving Layer instead of Spark."""

from __future__ import annotations

from typing import Optional, Iterable, Dict, Any

import pandas as pd

from src.serving_layer import ServingLayer
from src.demo_data import generate_demo_aggregates
from src.quality.governed_serving import GovernedServingLayer


class AnalyticsDataService:
    """Serve dados sintéticos ou agregados Parquet aprovados, sem iniciar Spark."""

    def __init__(self, use_demo: bool = True, use_duckdb: bool = True):
        """Initialize the selected data source.

        The legacy use_duckdb flag selected a fast path over a DuckDB-backed
        fallback. Both paths now use the same governed reader.
        """
        self.use_demo = use_demo
        self.serving = None if use_demo else ServingLayer()
        self.governed_serving = GovernedServingLayer()
        self._demo_data = generate_demo_aggregates() if use_demo else {}
        if use_demo:
            self._publish_demo_artifacts()

    def get_gold_summary(self) -> dict:
        """Get dashboard KPIs."""
        if self.use_demo:
            return self._demo_data.get("gold_summary", {})

        result = self.serving.load_aggregate("gold_summary")
        return result[0] if result else {}

    def get_orders_by_eval_set(self, eval_sets: Optional[Iterable[str]] = None) -> list[dict]:
        """Get order counts by eval_set."""
        if self.use_demo:
            data = self._demo_data.get("orders_by_eval_set", [])
        else:
            data = self.serving.load_aggregate("orders_by_eval_set") or []
            data.sort(key=lambda row: row["eval_set"])
        if eval_sets:
            selected = set(eval_sets)
            return [row for row in data if row.get("eval_set") in selected]
        return data

    def get_products_snapshot(self) -> list[dict]:
        """Get products with order counts (list format)."""
        df = self.get_product_summary()
        return df.to_dict(orient="records") if df is not None else []

    def get_product_summary(self, limit: int = 100) -> Optional[pd.DataFrame]:
        """Get products with order counts as DataFrame."""
        if self.use_demo:
            data = self._demo_data.get("products_snapshot", [])
            return pd.DataFrame(data) if data else None

        if limit <= 0:
            return None
        result = self.serving.load_aggregate("product_summary")
        if not result:
            return None
        return pd.DataFrame(result).sort_values("order_count", ascending=False).head(limit)

    def get_orders_snapshot(self, eval_sets: Optional[Iterable[str]] = None) -> list[dict]:
        """Get orders data."""
        if self.use_demo:
            data = self._demo_data.get("orders_snapshot", [])
            if eval_sets:
                selected = set(eval_sets)
                data = [o for o in data if o.get("eval_set") in selected]
            return data

        # Usar dados de orders_by_eval_set como proxy
        return self.get_orders_by_eval_set(eval_sets)

    def get_available_eval_sets(self) -> list[str]:
        """Get available eval_set values."""
        orders = self.get_orders_snapshot()
        return sorted(set(o.get("eval_set") for o in orders if o.get("eval_set")))

    def _publish_demo_artifacts(self) -> None:
        """Publish demo artifacts to governed layer with manifests."""
        if not self._demo_data:
            return

        try:
            # Publish gold_summary
            summary = self._demo_data.get("gold_summary", {})
            self.governed_serving.publish_artifact(
                artifact_id="gold_summary_demo",
                artifact_type="gold_summary",
                version="1.0.0",
                source="DEMO_SYNTHETIC_DETERMINISTIC",
                content=summary,
                created_by="demo_generator",
                publication_status="APPROVED",
                publication_reason="",
                dataset_summary={
                    "total_rows": summary.get("total_orders", 0),
                    "source": summary.get("_source", "UNKNOWN"),
                },
            )

            # Publish orders_by_eval_set
            orders_by_eval = self._demo_data.get("orders_by_eval_set", [])
            self.governed_serving.publish_artifact(
                artifact_id="orders_by_eval_set_demo",
                artifact_type="orders_by_eval_set",
                version="1.0.0",
                source="DEMO_SYNTHETIC_DETERMINISTIC",
                content={"orders_by_eval_set": orders_by_eval},
                created_by="demo_generator",
                publication_status="APPROVED",
                publication_reason="",
            )
        except Exception as e:
            print(f"[WARNING] Failed to publish demo artifacts: {e}")

    def get_governed_summary(self) -> tuple[bool, dict, str]:
        """Get summary with governance validation.

        Returns:
            (is_authorized, summary_dict, reason_message)
        """
        summary = self.get_gold_summary()
        if not self.use_demo:
            if summary:
                return True, summary, "Autorizado"
            return False, {}, "Resumo real indisponível ou sem aprovação verificável."
        is_authorized, _, reason = self.governed_serving.get_artifact(
            "gold_summary_demo", summary, enforce_authorization=True
        )
        return is_authorized, summary, reason

    def get_manifests_all(self) -> list[dict]:
        """Get all artifact manifests."""
        manifests = self.governed_serving.list_manifests()
        return [m.to_dict() for m in manifests]

    def get_blocked_artifacts(self) -> list[dict]:
        """Get list of blocked artifacts."""
        blocked = self.governed_serving.list_blocked()
        return [m.to_dict() for m in blocked]

    def get_artifact_metadata(self, name: str) -> Optional[Dict[str, Any]]:
        """Get metadata for an artifact."""
        if self.serving is not None:
            return self.serving.get_artifact_metadata(name)
        return None

    def close(self):
        """Clean up resources."""
        if self.serving is not None:
            self.serving.close()


# Convenience functions to match old API


def get_analytics_service(use_demo: bool = True) -> AnalyticsDataService:
    """Get analytics service instance."""
    return AnalyticsDataService(use_demo=use_demo)


def gold_summary() -> dict:
    """Get gold summary (demo mode)."""
    service = get_analytics_service(use_demo=True)
    return service.get_gold_summary()


def orders_grouped_records() -> list[dict]:
    """Get orders grouped by eval_set (demo mode)."""
    service = get_analytics_service(use_demo=True)
    return service.get_orders_by_eval_set()


def products_snapshot_view() -> list[dict]:
    """Get products snapshot (demo mode)."""
    service = get_analytics_service(use_demo=True)
    return service.get_products_snapshot()


def orders_snapshot_view() -> list[dict]:
    """Get orders snapshot (demo mode)."""
    service = get_analytics_service(use_demo=True)
    return service.get_orders_snapshot()


def users_page_summary() -> list[dict]:
    """Get users summary (demo mode)."""
    service = get_analytics_service(use_demo=True)
    return service.get_users_summary()
