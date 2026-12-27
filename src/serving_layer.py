"""Serving Layer - Analysis-ready aggregates independent of Spark.

This layer precomputes and caches analytics aggregates in Parquet/DuckDB
format, allowing Streamlit to work without initializing Spark on every request.
"""

import hashlib
import json
import re
from dataclasses import dataclass, asdict, field
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Optional

from src.quality.publication_gate import PublicationStatus

try:
    import duckdb  # type: ignore
except Exception:  # pragma: no cover
    duckdb = None


SERVING_DIR = Path(__file__).parent.parent / "serving"


@dataclass
class ServingMetadata:
    """Metadata for a serving layer artifact."""

    version: int
    source_tables: list[str]
    created_at: str
    source_hash: str  # Source fingerprint, separate from the Parquet digest
    record_count: int
    is_valid: bool = True
    source_versions: dict[str, int] = field(default_factory=dict)  # Gold Delta versions


class ServingLayer:
    """Analytics serving layer without Spark."""

    def __init__(self, directory: Path = SERVING_DIR):
        """Initialize serving layer."""
        self.directory = directory
        self.db = duckdb.connect(':memory:') if duckdb is not None else None

    def create_aggregate(self, name: str, metadata: ServingMetadata, data: list[dict]) -> bool:
        """Publish the manifest last, after the content-addressed Parquet exists."""
        if self.db is None or not re.fullmatch(r"[a-z][a-z0-9_]*", name):
            return False

        try:
            import pandas as pd

            self.directory.mkdir(parents=True, exist_ok=True)
            with TemporaryDirectory(dir=self.directory) as staging:
                parquet = Path(staging) / "artifact.parquet"
                self.db.from_df(pd.DataFrame(data)).write_parquet(str(parquet))
                with parquet.open("rb") as stream:
                    digest = hashlib.file_digest(stream, "sha256").hexdigest()
                manifest = {
                    **asdict(metadata),
                    "artifact_id": name,
                    "publication_status": (
                        PublicationStatus.APPROVED if metadata.is_valid is True
                        else PublicationStatus.BLOCKED
                    ).value,
                    "sha256": digest,
                }
                manifest_file = Path(staging) / "manifest.json"
                manifest_file.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
                parquet.replace(self.directory / f"{name}.{digest}.parquet")
                manifest_file.replace(self.directory / f"{name}.manifest.json")
        except (OSError, ValueError, duckdb.Error):
            return False
        return True

    def load_aggregate(self, name: str) -> Optional[list[dict]]:
        """Return only rows from the exact bytes approved by the manifest."""
        if self.db is None:
            return None
        try:
            manifest = self._approved_manifest(name)
            if manifest is None:
                return None
            digest = manifest["sha256"]
            content = (self.directory / f"{name}.{digest}.parquet").read_bytes()
            if hashlib.sha256(content).hexdigest() != digest:
                return None
            with TemporaryDirectory() as snapshot:
                verified = Path(snapshot) / "artifact.parquet"
                verified.write_bytes(content)
                relation = self.db.read_parquet(str(verified))
                columns = relation.columns
                return [dict(zip(columns, row)) for row in relation.fetchall()]
        except (OSError, ValueError, duckdb.Error):
            return None

    def _approved_manifest(self, name: str) -> Optional[dict]:
        if not re.fullmatch(r"[a-z][a-z0-9_]*", name):
            return None
        manifest = json.loads(
            (self.directory / f"{name}.manifest.json").read_text(encoding="utf-8")
        )
        if not isinstance(manifest, dict):
            return None
        digest = manifest.get("sha256")
        if (
            manifest.get("artifact_id") == name
            and manifest.get("publication_status") == PublicationStatus.APPROVED
            and manifest.get("is_valid") is True
            and isinstance(digest, str)
            and re.fullmatch(r"[0-9a-f]{64}", digest)
        ):
            return manifest
        return None

    def get_artifact_metadata(self, name: str) -> Optional[dict]:
        """Return the declared approval metadata; load_aggregate verifies the bytes."""
        try:
            return self._approved_manifest(name)
        except (OSError, ValueError):
            return None

    def close(self) -> None:
        if self.db is not None:
            self.db.close()


def compute_gold_summary(gold_tables_data: dict) -> dict:
    """Compute dashboard KPIs from Gold data.

    Args:
        gold_tables_data: Dict with 'orders', 'items', 'products', 'users' keys

    Returns:
        Dictionary with KPIs
    """
    orders = gold_tables_data.get("gold_fact_orders", [])
    items = gold_tables_data.get("gold_fact_order_items", [])
    products = gold_tables_data.get("gold_dim_product", [])
    users = gold_tables_data.get("gold_user_behavior", [])

    total_items = len(items)
    reordered_items = sum(1 for i in items if i.get("reordered"))
    total_orders = len(orders)
    total_users = len(set(u.get("user_id") for u in users))
    total_products = len(products)

    # Calculate average items per order
    if total_orders > 0:
        avg_items = total_items / total_orders
    else:
        avg_items = 0.0

    return {
        "total_orders": total_orders,
        "total_items": total_items,
        "total_users": total_users,
        "total_products": total_products,
        "reordered_items": reordered_items,
        "reorder_rate": reordered_items / total_items if total_items else 0.0,
        "avg_items_per_order": avg_items,
    }


def compute_orders_by_eval_set(orders: list[dict]) -> list[dict]:
    """Group orders by eval_set."""
    from collections import Counter

    counts = Counter(o.get("eval_set") for o in orders)
    return [{"eval_set": k, "count": v} for k, v in sorted(counts.items())]


def compute_gold_products_snapshot(products: list[dict], items: list[dict]) -> list[dict]:
    """Snapshot of products with order counts."""
    from collections import Counter

    # Count orders per product
    product_counts = Counter(i.get("product_id") for i in items)

    result = []
    for product in products:
        product_id = product.get("product_id")
        result.append(
            {
                **product,
                "total_orders": product_counts.get(product_id, 0),
            }
        )

    return result


def metadata_hash(source_data: dict) -> str:
    """Compute SHA-256 hash of source data for integrity."""
    source_json = json.dumps(source_data, sort_keys=True, default=str)
    return hashlib.sha256(source_json.encode()).hexdigest()
