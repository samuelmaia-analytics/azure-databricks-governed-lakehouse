"""Origin of each Delta write, kept in the table history by the same commit."""

import json
from collections.abc import Mapping
from uuid import uuid4

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F


def new_run_id() -> str:
    return uuid4().hex


def commit_metadata(
    run_id: str, inputs: Mapping[str, int | str], batch_id: str | None = None
) -> str:
    """Serialize the run and its direct inputs: Delta versions or a source file name."""
    lineage: dict[str, object] = {"run_id": run_id, "inputs": dict(inputs)}
    if batch_id is not None:
        lineage["batch_id"] = batch_id
    return json.dumps({"lineage": lineage}, sort_keys=True)


def parse_commit_metadata(value: str | None) -> dict | None:
    """Return the recorded lineage; None when the commit was not written with one."""
    try:
        content = json.loads(value or "null")
    except json.JSONDecodeError:
        return None  # userMetadata is free text and may belong to another writer.
    lineage = content.get("lineage") if isinstance(content, dict) else None
    if not isinstance(lineage, dict) or not isinstance(lineage.get("inputs"), dict):
        return None
    return lineage


# Commits that reorganize or clean files without changing the data or its origin.
MAINTENANCE = ("OPTIMIZE", "VACUUM START", "VACUUM END")


def recorded_lineage(history: DataFrame, version: int) -> dict | None:
    """Lineage of the last write up to a version, skipping only table maintenance."""
    operation = F.coalesce(F.col("operation"), F.lit(""))
    commit = (
        history.filter((F.col("version") <= version) & ~operation.isin(*MAINTENANCE))
        .orderBy(F.col("version").desc())
        .select("userMetadata")
        .first()
    )
    return parse_commit_metadata(commit["userMetadata"]) if commit else None


def table_history(spark: SparkSession, path: str) -> DataFrame:
    from delta.tables import DeltaTable

    return DeltaTable.forPath(spark, path).history()


def table_version(spark: SparkSession, path: str) -> int:
    from delta.tables import DeltaTable

    return DeltaTable.forPath(spark, path).history(1).first()["version"]


def table_id(spark: SparkSession, path: str) -> str:
    """Identify the table itself: a recreated table restarts its versions at zero."""
    from delta.tables import DeltaTable

    return DeltaTable.forPath(spark, path).detail().first()["id"]


def read_version(spark: SparkSession, path: str, version: int) -> DataFrame:
    return spark.read.format("delta").option("versionAsOf", version).load(path)
