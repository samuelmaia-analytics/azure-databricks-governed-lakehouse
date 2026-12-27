"""Test HADOOP_HOME configuration for Windows Spark initialization."""

import os
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from src.common import spark


def test_ensure_hadoop_home_sets_env_when_unset_and_default_exists(monkeypatch, tmp_path):
    """When HADOOP_HOME is unset and C:/hadoop exists, configure it."""
    environ = {"PATH": "original-path"}
    monkeypatch.setattr(spark, "os", SimpleNamespace(name="nt", environ=environ))
    monkeypatch.setattr(spark, "Path", lambda _: tmp_path)

    spark._ensure_hadoop_home()
    assert environ["HADOOP_HOME"] == str(tmp_path)
    assert environ["PATH"] == f"{tmp_path}\\bin;original-path"


def test_ensure_hadoop_home_skips_on_non_windows(monkeypatch):
    """On non-Windows systems, HADOOP_HOME configuration is not needed."""
    monkeypatch.delenv("HADOOP_HOME", raising=False)
    monkeypatch.setattr(spark, "os", SimpleNamespace(name="posix", environ=os.environ))
    original_env = dict(os.environ)

    spark._ensure_hadoop_home()

    assert os.environ == original_env


def test_ensure_hadoop_home_skips_when_already_set(monkeypatch):
    """When HADOOP_HOME is already set, do not change it."""
    monkeypatch.setenv("HADOOP_HOME", "/custom/hadoop")
    monkeypatch.setattr(spark, "os", SimpleNamespace(name="nt", environ=os.environ))

    spark._ensure_hadoop_home()

    assert os.environ["HADOOP_HOME"] == "/custom/hadoop"


def test_ensure_hadoop_home_raises_when_not_found(monkeypatch, tmp_path):
    """When HADOOP_HOME is unset and C:/hadoop does not exist, raise RuntimeError."""
    monkeypatch.delenv("HADOOP_HOME", raising=False)
    monkeypatch.setattr(spark, "os", SimpleNamespace(name="nt", environ=os.environ))
    monkeypatch.setattr(spark, "Path", lambda _: tmp_path / "missing")

    with pytest.raises(RuntimeError, match="HADOOP_HOME"):
        spark._ensure_hadoop_home()


def test_get_spark_session_ensures_hadoop_home_on_windows_local(monkeypatch, tmp_path):
    """When creating a local Spark session, HADOOP_HOME is configured."""
    configure_home = MagicMock()
    builder = MagicMock()
    monkeypatch.setattr(spark, "_ensure_hadoop_home", configure_home)
    monkeypatch.setattr(spark, "SparkSession", SimpleNamespace(builder=builder))
    monkeypatch.setattr(spark, "to_spark_path", lambda _: str(tmp_path / "root"))
    monkeypatch.setattr("delta.configure_spark_with_delta_pip", lambda _: builder)

    assert spark.get_spark_session("test-hadoop", runtime=spark.RuntimeEnv.LOCAL) is (
        builder.getOrCreate.return_value
    )
    configure_home.assert_called_once_with()
