"""Shared Spark lifecycle; test data remains isolated in per-test tmp_path directories."""

import logging
import os
import pytest
from pyspark.sql import SparkSession

from src.common.spark import _ensure_hadoop_home, to_spark_path
from delta import configure_spark_with_delta_pip
from pathlib import Path

# Suppress noisy Ivy/Spark startup logs
logging.getLogger("py4j").setLevel(logging.ERROR)


@pytest.fixture(scope="session")
def spark(tmp_path_factory):
    root = tmp_path_factory.mktemp("spark_session")
    with pytest.MonkeyPatch.context() as patch:
        patch.chdir(root)

        _ensure_hadoop_home()

        local_dir = str(Path(".spark-tmp").resolve())
        Path(local_dir).mkdir(parents=True, exist_ok=True)

        builder = (
            SparkSession.builder.appName("Synthetic project tests")
            .master("local[4]")
            .config("spark.driver.memory", "2g")
            .config("spark.executor.memory", "2g")
            .config("spark.sql.session.timeZone", "UTC")
            .config("spark.sql.shuffle.partitions", "4")
            .config("spark.databricks.delta.snapshotPartitions", "2")
            .config("spark.sql.warehouse.dir", to_spark_path(root / "warehouse"))
            .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
            .config(
                "spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog"
            )
            .config("spark.local.dir", local_dir)
        )

        local_jars = os.environ.get("LAKEHOUSE_TEST_DELTA_JARS")
        if local_jars:
            builder.config("spark.jars", local_jars)
        else:
            builder = configure_spark_with_delta_pip(builder)
        session = builder.getOrCreate()

    try:
        yield session
    finally:
        try:
            session.stop()
        except Exception as e:
            pytest.fail(f"SparkSession cleanup failed: {e}", pytrace=False)
