"""Record real pipeline runs on synthetic data for the dashboard.

Usage: python -m src.demo_runs. It runs in a temporary folder and rewrites one JSON file.
"""

import csv
import json
import os
import tempfile
from datetime import timezone
from pathlib import Path

from src.bronze.ingest import DATASETS, ingest_dataset
from src.common.runtime import PROJECT_ROOT, RuntimeConfig
from src.common.spark import get_spark_session
from src.demo_data import generate_demo_aggregates
from src.pipelines.alerts import find_alerts, load_runs
from src.pipelines.history import history_path
from src.pipelines.run import PipelineFailure, run_pipeline

OUTPUT = PROJECT_ROOT / "app" / "data" / "pipeline_runs.json"
INVALID_ORDERS = 10


def demo_sources():
    demo = generate_demo_aggregates()
    origin = {order["order_id"]: order["eval_set"] for order in demo["orders_snapshot"]}
    items = demo["items_snapshot"]
    return {
        "orders": demo["orders_snapshot"],
        "products": demo["products_snapshot"],
        "aisles": demo["aisles_snapshot"],
        "departments": demo["departments_snapshot"],
        "order_products_prior": [i for i in items if origin[i["order_id"]] == "prior"],
        "order_products_train": [i for i in items if origin[i["order_id"]] == "train"],
    }


def write_sources(config, sources):
    Path(config.raw).mkdir(parents=True, exist_ok=True)
    for name, dataset in DATASETS.items():
        path = Path(config.raw) / dataset.filename
        with path.open("w", newline="", encoding="utf-8") as file:
            fields = dataset.schema.fieldNames()
            writer = csv.DictWriter(file, fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(sources[name])


def expect(status, stage, config, spark):
    """Run and stop if the outcome differs from the scenario being demonstrated."""
    try:
        report = run_pipeline(stage, config=config, spark=spark)
    except PipelineFailure as failure:
        report = failure.report
    found = report.get("error_category", report["status"])
    if found != status or report["history"]["status"] != "RECORDED":
        raise RuntimeError(f"Expected {status}, found {found}; history: {report['history']}")


def record_scenarios(spark, config):
    """Two provoked refusals, each followed by the run that corrects it, and the Serving."""
    sources = demo_sources()
    write_sources(config, sources)
    expect("SUCCESS", "full", config, spark)
    expect("SUCCESS", "serving", config, spark)

    orders = [
        {**order, "order_hour_of_day": 25} if index < INVALID_ORDERS else order
        for index, order in enumerate(sources["orders"])
    ]
    write_sources(config, {**sources, "orders": orders})
    expect("GATE_REJECTED", "full", config, spark)

    write_sources(config, sources)
    expect("SUCCESS", "full", config, spark)

    ingest_dataset(spark, "orders", config.raw, config.bronze, "another-batch")
    expect("MIXED_BATCHES", "silver", config, spark)
    expect("SUCCESS", "full", config, spark)
    expect("SUCCESS", "serving", config, spark)


def export_history(spark, config):
    """Copy the history as recorded, plus the alerts the command would show after each run."""
    checked = load_runs(spark, config)
    rows = spark.read.format("delta").load(history_path(config)).orderBy("started_at").collect()
    runs = []
    for position, row in enumerate(rows, start=1):
        run = row.asDict()
        for field in ("started_at", "finished_at"):
            run[field] = run[field].astimezone(timezone.utc).isoformat(timespec="seconds")
        alerts = [
            {"kind": alert.kind, "stage": alert.stage}
            for alert in find_alerts(checked[:position], now=0)
        ]
        runs.append({**run, "details": json.loads(run["details"]), "alerts": alerts})
    return {"spark": spark.version, "runs": runs}


def main():
    spark = get_spark_session("Demo runs")
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            os.environ["SERVING_PATH"] = str(Path(folder) / "serving")
            config = RuntimeConfig.from_env({"RUNTIME_ENV": "LOCAL", "DATA_BASE_PATH": folder})
            record_scenarios(spark, config)
            content = export_history(spark, config)
    finally:
        spark.stop()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(content, ensure_ascii=False, indent=1)
    OUTPUT.write_text(text + "\n", encoding="utf-8", newline="\n")
    print(f"{len(content['runs'])} runs written to {OUTPUT}")


if __name__ == "__main__":
    main()
