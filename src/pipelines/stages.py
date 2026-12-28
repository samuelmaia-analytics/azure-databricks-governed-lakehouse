"""Stage orchestration using existing transformations and publication contracts."""

from functools import reduce
from uuid import uuid4

from pyspark.sql import functions as F

from src.bronze.ingest import DATASETS, run_bronze_ingestion, write_delta
from src.common.lineage import (
    commit_metadata,
    new_run_id,
    parse_commit_metadata,
    read_version,
    recorded_lineage,
    table_history,
    table_version,
)
from src.common.paths import join_path
from src.common.runtime import RuntimeEnv
from src.gold.common import require_key
from src.gold.dim_product import build_dim_product
from src.gold.fact_order_items import build_fact_order_items
from src.gold.fact_orders import build_fact_orders
from src.gold.user_behavior import build_user_behavior
from src.quality.quarantine import persist_quarantine
from src.quality.checks import run_dataset_checks
from src.quality.engine import apply_quality_rules, build_quality_summary, split_valid_invalid
from src.quality.publication_gate import PublicationStatus, evaluate_publication_gate
from src.quality.rules import get_rules
from src.silver.publish import publish_silver


ORDER_SOURCES = ("orders", "order_products_prior", "order_products_train")
# Silver datasets behind each Gold table, including those read through another fact.
GOLD_SOURCES = {
    "gold_dim_product": ("products", "aisles", "departments"),
    "gold_fact_order_items": ORDER_SOURCES,
    "gold_fact_orders": ORDER_SOURCES,
    "gold_user_behavior": ORDER_SOURCES,
}


class GateRejected(RuntimeError):
    def __init__(self, decisions, quarantine=None, quality=None):
        self.decisions = {
            name: {"status": gate.status.value, "reason": gate.reason}
            for name, gate in decisions.items()
        }
        self.quarantine = quarantine or {}
        self.quality = quality
        super().__init__("Silver publication refused by Publication Gate")


class MixedBatches(RuntimeError):
    """Bronze datasets do not share one ingestion batch; None marks rows without it."""

    def __init__(self, batches):
        self.batches = batches
        super().__init__("Bronze datasets come from different batches; run Bronze again")


class MixedRuns(RuntimeError):
    """Tables of a layer do not share one pipeline run; None marks an unrecorded origin."""

    def __init__(self, runs, layer="silver"):
        self.runs = runs
        name = layer.capitalize()
        super().__init__(f"{name} datasets come from different runs; run {name} again")


class PublicationWriteFailure(RuntimeError):
    """Completed writes are known; the failed destination may have committed."""

    def __init__(self, layer, completed, failed_dataset, quality=None):
        self.quality = quality
        self.publication = {
            "layer": layer,
            "completed_datasets": list(completed),
            "failed_dataset": failed_dataset,
            "failed_destination_state": "UNKNOWN",
            "recovery_required": True,
        }
        super().__init__(f"Partial {layer} publication; inspect destinations before retry")


def write_outputs(layer, outputs, writer, quality=None):
    completed = []
    for name, output in outputs.items():
        try:
            writer(name, output)
        except Exception as exc:
            raise PublicationWriteFailure(layer, completed, name, quality) from exc
        completed.append(name)


def layer_versions(spark, config, layer):
    return {name: table_version(spark, config.dataset(layer, name)) for name in DATASETS}


def read_layer(spark, config, layer, versions):
    """Read fixed versions, so checks, writes and lineage refer to the same data."""
    return {
        name: read_version(spark, config.dataset(layer, name), versions[name]) for name in DATASETS
    }


def require_single_batch(datasets):
    """Return the batch shared by all rows; empty datasets are left to the Gate."""
    summaries = [
        frame.agg(
            F.min("_batch_id").alias("first"),
            F.max("_batch_id").alias("last"),
            F.count(F.when(F.col("_batch_id").isNull(), 1)).alias("missing"),
        ).select(F.lit(name).alias("dataset"), "*")
        for name, frame in datasets.items()
    ]
    batches = {}
    for row in reduce(lambda left, right: left.unionByName(right), summaries).collect():
        found = sorted({row["first"], row["last"]} - {None})
        batches[row["dataset"]] = found + ([None] if row["missing"] else [])
    distinct = {batch for found in batches.values() for batch in found}
    if len(distinct) > 1 or None in distinct:
        raise MixedBatches(batches)
    return next(iter(distinct), None)


def layer_runs(spark, config, layer, versions):
    """Return the run recorded for each version; None when it was not recorded."""
    runs = {}
    for name in versions:
        history = table_history(spark, config.dataset(layer, name))
        runs[name] = (recorded_lineage(history, versions[name]) or {}).get("run_id")
    return runs


def require_single_run(runs, layer="silver"):
    if None in runs.values() or len(set(runs.values())) != 1:
        raise MixedRuns(runs, layer)


def written_rows(spark, config, layer, run_id):
    """Rows each commit of this run reported; None when the writer kept no such metric."""
    rows = {}
    for name in DATASETS:
        commits = (
            table_history(spark, config.dataset(layer, name))
            .orderBy(F.col("version").desc())
            .select("userMetadata", "operationMetrics")
            .limit(10)
            .collect()
        )
        metrics = next(
            (
                commit["operationMetrics"] or {}
                for commit in commits
                if (parse_commit_metadata(commit["userMetadata"]) or {}).get("run_id") == run_id
            ),
            {},
        )
        count = metrics.get("numOutputRows")
        rows[name] = None if count is None else int(count)
    return rows


def run_bronze(spark, config, run_id=None):
    run_id = run_id or new_run_id()
    batch_id = run_bronze_ingestion(spark=spark, config=config, run_id=run_id)
    return {
        "status": "SUCCESS",
        "datasets_written": len(DATASETS),
        "rows": written_rows(spark, config, "bronze", run_id),
        "batch_id": batch_id,
    }


CHECK_FIELDS = (
    "dataset",
    "check_name",
    "check_type",
    "severity",
    "status",
    "failed_rows",
    "total_rows",
    "failure_rate",
)


def quality_results(summaries, checks):
    """Every rule and check result, including those that passed."""
    return {
        "rules": [
            {
                "dataset": name,
                "rule": rule.name,
                "severity": rule.severity.value,
                "failed_rows": summary["rule_failures"][rule.name],
                "total_rows": summary["total_rows"],
            }
            for name, summary in summaries.items()
            for rule in get_rules(name)
        ],
        "checks": [{field: check[field] for field in CHECK_FIELDS} for check in checks],
    }


def run_silver(spark, config, run_id=None):
    run_id = run_id or new_run_id()
    versions = layer_versions(spark, config, "bronze")
    bronze = read_layer(spark, config, "bronze", versions)
    batch_id = require_single_batch(bronze)
    # Only the 14 small check summaries cross the driver boundary.
    checks = [row.asDict() for row in run_dataset_checks(bronze).collect()]
    checked = {name: apply_quality_rules(frame, name) for name, frame in bronze.items()}
    summaries = {
        name: build_quality_summary(frame, name, get_rules(name)).first().asDict(recursive=True)
        for name, frame in checked.items()
    }
    quality = quality_results(summaries, checks)
    decisions = {
        name: evaluate_publication_gate(
            summary, [check for check in checks if check["dataset"] == name]
        )
        for name, summary in summaries.items()
    }
    # Preserve rejected row evidence in a unique destination per attempt.
    # Dataset-level failures alone do not quarantine an entire table.
    quarantine = {}
    attempt_id = uuid4().hex
    for name, gate in decisions.items():
        if gate.invalid_rows:
            _, invalid = split_valid_invalid(checked[name])
            result = persist_quarantine(
                invalid,
                name,
                join_path(config.dataset("quarantine", name), attempt_id),
                attempt_id,
            )
            quarantine[name] = {"rows": result.row_count, "path": str(result.destination_path)}
    # Complete every gate before publishing any Silver dataset.
    if any(gate.status != PublicationStatus.APPROVED for gate in decisions.values()):
        raise GateRejected(decisions, quarantine, quality)
    counts = {}

    def publish(name, frame):
        valid, _ = split_valid_invalid(frame)
        lineage = commit_metadata(run_id, {f"bronze.{name}": versions[name]}, batch_id)
        result = publish_silver(
            valid, name, config.dataset("silver", name), decisions[name], lineage
        )
        if not result.written:
            raise RuntimeError(f"Silver publication did not write {name}")
        counts[name] = result.row_count

    write_outputs("silver", checked, publish, quality)
    return {
        "status": "SUCCESS",
        "rows": counts,
        "gates": {name: gate.status.value for name, gate in decisions.items()},
        "quality": quality,
        "batch_id": batch_id,
    }


def run_gold(spark, config, run_id=None):
    run_id = run_id or new_run_id()
    versions = layer_versions(spark, config, "silver")
    require_single_run(layer_runs(spark, config, "silver", versions))
    silver = read_layer(spark, config, "silver", versions)
    dim = build_dim_product(silver["products"], silver["aisles"], silver["departments"])
    items = build_fact_order_items(
        silver["order_products_prior"], silver["order_products_train"], silver["orders"]
    )
    orders = build_fact_orders(silver["orders"], items)
    users = build_user_behavior(orders, items)
    outputs = {
        "gold_dim_product": (dim, ("product_id",)),
        "gold_fact_order_items": (items, ("order_id", "product_id")),
        "gold_fact_orders": (orders, ("order_id",)),
        "gold_user_behavior": (users, ("user_id", "eval_set")),
    }
    counts = {}
    for name, (frame, key) in outputs.items():
        require_key(frame, key, name)
        counts[name] = frame.count()
        if not counts[name]:
            raise ValueError(f"Gold publication refuses empty output: {name}")
    expected_items = silver["order_products_prior"].count() + silver["order_products_train"].count()
    if (
        counts["gold_dim_product"] != silver["products"].count()
        or counts["gold_fact_order_items"] != expected_items
        or counts["gold_fact_orders"] != silver["orders"].count()
    ):
        raise ValueError("Gold/source row reconciliation failed")
    if not items.join(dim.select("product_id"), ["product_id"], "left_anti").isEmpty():
        raise ValueError("Gold product coverage failed")
    item_totals = items.agg(F.sum("reordered")).first()
    order_totals = orders.agg(F.sum("item_count"), F.sum("reordered_item_count")).first()
    user_totals = users.agg(
        F.sum("orders_observed"), F.sum("total_items"), F.sum("reordered_items")
    ).first()
    if (
        order_totals[0] != expected_items
        or order_totals[1] != item_totals[0]
        or user_totals[0] != counts["gold_fact_orders"]
        or user_totals[1] != expected_items
        or user_totals[2] != item_totals[0]
    ):
        raise ValueError("Gold cross-table reconciliation failed")

    def publish(name, output):
        inputs = {f"silver.{source}": versions[source] for source in GOLD_SOURCES[name]}
        write_delta(output[0], config.dataset("gold", name), commit_metadata(run_id, inputs))

    # No publication until all outputs and reconciliations above have passed.
    write_outputs("gold", outputs, publish)
    return {"status": "SUCCESS", "rows": counts}


def run_serving(spark, config, run_id=None):
    """Publish the aggregates of the current Gold to local files read without Spark."""
    from src.gold_to_serving import GoldToServingIntegration  # It imports this module.

    if config.runtime != RuntimeEnv.LOCAL:
        raise ValueError("Serving publication supports only the local runtime")
    integration = GoldToServingIntegration(config, spark=spark)
    try:
        rows = integration.publish_all(run_id)
        manifest = integration.serving.get_artifact_metadata("gold_summary")
    finally:
        integration.close()
    return {"status": "SUCCESS", "rows": rows, "gold_run_id": manifest["gold_run_id"]}
