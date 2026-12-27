"""Show where a table or Serving aggregate came from, down to the source files.

python -m src.pipelines.trace --table gold.gold_fact_orders [--version 3]
python -m src.pipelines.trace --aggregate gold_summary
"""

import argparse

from src.common.lineage import parse_commit_metadata, table_history
from src.common.runtime import RuntimeConfig, RuntimeEnv
from src.common.spark import get_spark_session
from src.serving_layer import ServingLayer

LAYERS = ("bronze", "silver", "gold")


def trace_table(spark, config, table, version=None):
    """Follow recorded input versions; never infer an origin that was not recorded."""
    layer, _, name = table.partition(".")
    if layer not in LAYERS or not name:
        raise ValueError("Table must be bronze.<name>, silver.<name> or gold.<name>")
    history = table_history(spark, config.dataset(layer, name))
    if version is not None:
        history = history.filter(history["version"] == version)
    commit = history.orderBy(history["version"].desc()).select("version", "userMetadata").first()
    if commit is None:
        raise ValueError(f"{table}: version {version} is not in the table history")
    node = {"table": table, "version": commit["version"]}
    lineage = parse_commit_metadata(commit["userMetadata"])
    if lineage is None:
        return {**node, "recorded": False}
    node["run_id"] = lineage.get("run_id")
    if "batch_id" in lineage:
        node["batch_id"] = lineage["batch_id"]
    node["inputs"] = [
        {"table": source, "file": origin}
        if source.startswith("raw.")
        else trace_table(spark, config, source, origin)
        for source, origin in lineage["inputs"].items()
    ]
    return node


def trace_aggregate(spark, config, serving, name):
    manifest = serving.get_artifact_metadata(name)
    if manifest is None:
        raise ValueError(f"Approved aggregate not found: {name}")
    node = {"table": f"serving.{name}"}
    versions = manifest.get("source_versions")
    if not versions:
        return {**node, "recorded": False}
    node["inputs"] = [
        trace_table(spark, config, f"gold.{table}", version) for table, version in versions.items()
    ]
    return node


def format_trace(node, depth=0):
    details = []
    if "version" in node:
        details.append(f"versão {node['version']}")
    if "file" in node:
        details.append(f"arquivo {node['file']}")
    if node.get("run_id"):
        details.append(f"execução {node['run_id']}")
    if node.get("batch_id"):
        details.append(f"lote {node['batch_id']}")
    if node.get("recorded") is False:
        details.append("origem não registrada")
    suffix = f" ({', '.join(details)})" if details else ""
    lines = [f"{'  ' * depth}{node['table']}{suffix}"]
    lines += [format_trace(source, depth + 1) for source in node.get("inputs", [])]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--table")
    target.add_argument("--aggregate")
    parser.add_argument("--version", type=int)
    args = parser.parse_args(argv)
    if args.aggregate and args.version is not None:
        parser.error("--version applies only to --table")
    config = RuntimeConfig.from_env()
    spark = get_spark_session("Lineage trace", runtime=config.runtime)
    try:
        if args.table:
            node = trace_table(spark, config, args.table, args.version)
        else:
            serving = ServingLayer()
            try:
                node = trace_aggregate(spark, config, serving, args.aggregate)
            finally:
                serving.close()
        print(format_trace(node))
    finally:
        if config.runtime == RuntimeEnv.LOCAL:
            spark.stop()


if __name__ == "__main__":
    main()
