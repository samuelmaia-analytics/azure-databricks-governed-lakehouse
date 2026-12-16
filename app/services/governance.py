"""Read-only governance evidence produced by the local publication flow."""

import json
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
AUDIT_PATH = PROJECT_ROOT / "docs" / "silver_publication_audit.json"
GOLD_AUDIT_PATH = PROJECT_ROOT / "docs" / "gold_publication_audit.json"


def load_publication_audit(path: Path = AUDIT_PATH) -> dict[str, Any]:
    """Load the existing Silver publication audit without recomputing quality."""
    with path.open(encoding="utf-8") as audit_file:
        return json.load(audit_file)


def load_gold_publication_audit(path: Path = GOLD_AUDIT_PATH) -> dict[str, Any]:
    """Load real Gold counts and observed metrics from its publication audit."""
    with path.open(encoding="utf-8") as audit_file:
        return json.load(audit_file)
