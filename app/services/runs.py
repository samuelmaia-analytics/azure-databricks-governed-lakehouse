"""Lê as execuções reais gravadas por ``python -m src.demo_runs``, sem abrir o Spark."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

RUNS_FILE = Path(__file__).resolve().parents[1] / "data" / "pipeline_runs.json"
PIPELINE = ("bronze", "silver", "gold")  # O que a execução completa percorre.
STAGES = (*PIPELINE, "serving")


def load_runs(path: Path = RUNS_FILE) -> dict:
    """Versão do Spark e execuções, da mais antiga para a mais recente."""
    content = json.loads(path.read_text(encoding="utf-8"))
    for run in content["runs"]:
        run["started_at"] = datetime.fromisoformat(run["started_at"])
    return content


def stage_situation(run: dict, stage: str) -> str:
    """DONE, STOPPED, NOT_STARTED ou NOT_REQUESTED, conforme o que foi registrado."""
    requested = PIPELINE if run["requested_stage"] == "full" else (run["requested_stage"],)
    if stage not in requested:
        return "NOT_REQUESTED"
    if stage in run["details"]["stages"]:
        return "DONE"
    return "STOPPED" if run["failed_stage"] == stage else "NOT_STARTED"


def written_rows(run: dict, stage: str) -> int | None:
    """Soma das linhas gravadas na etapa; None quando o registro não traz a contagem."""
    rows = run["details"]["stages"].get(stage, {}).get("rows")
    return None if not rows or None in rows.values() else sum(rows.values())


def failed_verifications(run: dict) -> list[tuple[str, str, int]]:
    """Conjunto, regra ou check e linhas com falha."""
    quality = run["details"].get("quality", {"rules": [], "checks": []})
    found = [(item["dataset"], item["rule"], item["failed_rows"]) for item in quality["rules"]]
    found += [(item["dataset"], item["check_name"], item["failed_rows"]) for item in quality["checks"]]
    return [item for item in found if item[2]]
