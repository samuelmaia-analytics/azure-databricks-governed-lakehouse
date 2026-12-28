"""Run history: one appended Delta row per execution, without messages, paths or data."""

import json
from datetime import datetime

from src.common.paths import join_path
from src.common.spark import to_spark_path
from src.gold_to_serving import EmptySource
from src.pipelines.stages import GateRejected, MixedBatches, MixedRuns

TABLE = "pipeline_runs"
SCHEMA = """run_id STRING, runtime STRING, requested_stage STRING, status STRING,
    started_at TIMESTAMP, finished_at TIMESTAMP, duration_seconds DOUBLE, batch_id STRING,
    failed_stage STRING, error_type STRING, error_category STRING, details STRING"""

UNKNOWN = "UNKNOWN"
CONNECTION_LOST = "CONNECTION_LOST"
BY_TYPE = (
    (GateRejected, "GATE_REJECTED"),
    (MixedBatches, "MIXED_BATCHES"),
    (MixedRuns, "MIXED_RUNS"),
    (EmptySource, "EMPTY_SOURCE"),
    (FileNotFoundError, "SOURCE_NOT_FOUND"),
    (PermissionError, "PERMISSION_DENIED"),
    (MemoryError, "OUT_OF_MEMORY"),
    (ConnectionError, CONNECTION_LOST),
)
# Spark reports these through generic exceptions, so only the text tells them apart.
BY_TEXT = (
    ("OutOfMemoryError", "OUT_OF_MEMORY"),
    ("Not enough memory to build and broadcast", "OUT_OF_MEMORY"),
    ("No space left on device", "DISK_FULL"),
    ("PATH_NOT_FOUND", "SOURCE_NOT_FOUND"),
    ("DELTA_MISSING_DELTA_TABLE", "SOURCE_NOT_FOUND"),
    ("CSV header does not conform to the schema", "INVALID_SOURCE"),
    ("Malformed records are detected", "INVALID_SOURCE"),
)
CATEGORIES = frozenset({UNKNOWN, *dict(BY_TYPE).values(), *dict(BY_TEXT).values()})


def failure_category(error):
    """Classify the error and its causes; the message is read here and never returned."""
    from py4j.protocol import Py4JError

    while error is not None:
        for kind, category in BY_TYPE:
            if isinstance(error, kind):
                return category
        try:
            text = str(error)
        except (Py4JError, OSError):
            return CONNECTION_LOST  # A Java error asks the JVM for its text.
        for marker, category in BY_TEXT:
            if marker in text:
                return category
        error = error.__cause__
    return UNKNOWN


def history_path(config):
    return join_path(config.history, TABLE)


def _details(report):
    """Everything the columns do not hold; quarantine keeps counts, not locations."""
    names = ("stages", "timings", "quality", "gates", "batches", "runs", "publication")
    details = {name: report[name] for name in names if name in report}
    if "quarantine" in report:
        details["quarantine"] = {
            name: {"rows": item["rows"]} for name, item in report["quarantine"].items()
        }
    return json.dumps(details, ensure_ascii=False, sort_keys=True)


def record_run(spark, config, report, requested_stage):
    """Append the finished run and return the outcome, which never replaces the run's own."""
    if config.history is None:
        return {"status": "NOT_CONFIGURED"}
    try:
        batches = [stage.get("batch_id") for stage in report["stages"].values()]
        row = (
            report["run_id"],
            report["runtime"],
            requested_stage,
            report["status"],
            datetime.fromisoformat(report["started_at"]),
            datetime.fromisoformat(report["finished_at"]),
            report["duration_seconds"],
            next((batch for batch in batches if batch), None),
            report.get("failed_stage"),
            report.get("error_type"),
            report.get("error_category"),
            _details(report),
        )
        frame = spark.createDataFrame([row], SCHEMA).coalesce(1)
        frame.write.format("delta").mode("append").save(to_spark_path(history_path(config)))
    except Exception as exc:  # Any failure here is reported, but must not hide the run result.
        return {
            "status": "FAILED",
            "error_type": type(exc).__name__,
            "error_category": failure_category(exc),
        }
    return {"status": "RECORDED"}
