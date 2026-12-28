"""Serving Layer - Analysis-ready aggregates independent of Spark.

This layer precomputes and caches analytics aggregates in Parquet/DuckDB
format, allowing Streamlit to work without initializing Spark on every request.
"""

import hashlib
import json
import os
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
RELEASE_FILE = "release.manifest.json"  # One file approves all aggregates of a release.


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
    gold_run_id: str | None = None  # Pipeline run that wrote those versions
    run_id: str | None = None  # Pipeline run that published this aggregate


class ServingLayer:
    """Analytics serving layer without Spark."""

    def __init__(self, directory: Path | None = None):
        """Initialize serving layer."""
        self.directory = Path(directory or os.environ.get("SERVING_PATH") or SERVING_DIR)
        self.db = duckdb.connect(':memory:') if duckdb is not None else None

    def publish(self, artifacts: dict[str, tuple[ServingMetadata, list[dict]]]) -> None:
        """Write every Parquet, then promote all of them by replacing one manifest.

        Any failure raises before the manifest changes, so readers keep the previous
        release. Aggregates left out of ``artifacts`` are no longer served.
        """
        if self.db is None:
            raise RuntimeError("Serving publication requires duckdb")
        if not artifacts:
            raise ValueError("Serving publication requires at least one aggregate")
        for name in artifacts:
            if not re.fullmatch(r"[a-z][a-z0-9_]*", name):
                raise ValueError(f"Invalid aggregate name: {name}")

        import pandas as pd

        self.directory.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=self.directory) as staging:
            manifests = {}
            for name, (metadata, rows) in artifacts.items():
                parquet = Path(staging) / f"{name}.parquet"
                self.db.from_df(pd.DataFrame(rows)).write_parquet(str(parquet))
                with parquet.open("rb") as stream:
                    digest = hashlib.file_digest(stream, "sha256").hexdigest()
                manifests[name] = {
                    **asdict(metadata),
                    "artifact_id": name,
                    "publication_status": (
                        PublicationStatus.APPROVED if metadata.is_valid is True
                        else PublicationStatus.BLOCKED
                    ).value,
                    "sha256": digest,
                }
            for name, manifest in manifests.items():
                target = self.directory / f"{name}.{manifest['sha256']}.parquet"
                (Path(staging) / f"{name}.parquet").replace(target)
            release = Path(staging) / RELEASE_FILE
            release.write_text(json.dumps({"artifacts": manifests}, indent=2), encoding="utf-8")
            release.replace(self.directory / RELEASE_FILE)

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
        release = json.loads((self.directory / RELEASE_FILE).read_text(encoding="utf-8"))
        artifacts = release.get("artifacts") if isinstance(release, dict) else None
        manifest = artifacts.get(name) if isinstance(artifacts, dict) else None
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
