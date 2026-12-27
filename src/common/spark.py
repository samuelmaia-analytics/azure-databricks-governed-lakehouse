"""Acquire a local Delta session or reuse the platform's Databricks session."""

import os
from pathlib import Path

from pyspark.sql import SparkSession

from src.common.paths import to_spark_path as to_spark_path
from src.common.runtime import PROJECT_ROOT, RuntimeEnv, runtime_env


def _ensure_hadoop_home():
    """Configure HADOOP_HOME for Windows if unset (required for Spark on Windows)."""
    if os.name != "nt":
        return
    if os.environ.get("HADOOP_HOME"):
        return

    candidate = Path("C:/hadoop").resolve()
    if not candidate.exists():
        raise RuntimeError(
            "HADOOP_HOME not set and C:\\hadoop not found. "
            "Install Hadoop or set HADOOP_HOME environment variable. "
            "See: https://wiki.apache.org/hadoop/WindowsProblems"
        )

    hadoop_home = str(candidate)
    os.environ["HADOOP_HOME"] = hadoop_home
    if "PATH" in os.environ:
        os.environ["PATH"] = f"{hadoop_home}\\bin;{os.environ['PATH']}"
    else:
        os.environ["PATH"] = f"{hadoop_home}\\bin"


def get_spark_session(
    app_name: str,
    *,
    runtime: RuntimeEnv | None = None,
    existing: SparkSession | None = None,
) -> SparkSession:
    """Create or reuse a local session; importing this module starts nothing."""
    if existing is not None:
        return existing

    selected = RuntimeEnv(runtime) if runtime is not None else runtime_env()

    if selected == RuntimeEnv.DATABRICKS:
        active = SparkSession.getActiveSession()
        if active is None:
            raise RuntimeError(
                "No active Databricks SparkSession; pass the platform spark explicitly"
            )
        return active

    _ensure_hadoop_home()

    from delta import configure_spark_with_delta_pip

    # Temp directory inside the project: the disk root is not writable on Linux.
    local_dir = PROJECT_ROOT / ".spark-tmp"
    local_dir.mkdir(parents=True, exist_ok=True)

    builder = (
        SparkSession.builder.appName(app_name)
        .master("local[4]")
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.sql.shuffle.partitions", "4")
        .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
        .config(
            "spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog"
        )
        .config("spark.local.dir", str(local_dir))
    )
    return configure_spark_with_delta_pip(builder).getOrCreate()
