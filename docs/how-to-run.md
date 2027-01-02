# How to run

[Português](como-executar.md) · **English** · [Back to the project](../README.en.md)

## Set up the environment

Requirements: Python 3.11 and Java 17, with `JAVA_HOME` set. In PowerShell, from the project root:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

On Windows, Spark also needs the Hadoop utilities (`winutils.exe` and `hadoop.dll`), here in `C:\hadoop\bin`:

```powershell
$env:HADOOP_HOME = "C:\hadoop"
$env:PATH = "C:\hadoop\bin;$env:PATH"
```

Also tell Spark which Python to use. Without it, some tests fail with `Python worker failed to connect back`:

```powershell
$env:PATH = "$PWD\.venv\Scripts;$env:PATH"
$env:PYSPARK_PYTHON = "python"
```

The dashboard with synthetic data only needs Python. Java and Hadoop are for the tests and the pipeline.

## Open the dashboard

With synthetic data:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app/streamlit_app.py
```

## Run the tests

Lint and tests, without the real dataset:

```powershell
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m pytest -q --ignore=tests/playwright
```

To run the tests without querying Maven, set `LAKEHOUSE_TEST_DELTA_JARS` to the paths of the Delta JARs, separated by commas. The browser tests need `pytest-playwright`, Chromium and the dashboard open on port 8504:

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/playwright/test_pages_simple.py --browser chromium
```

## Run the full pipeline

You need to already have the Instacart dataset, because it is not distributed here. Copy the six CSV files to `data/raw/` and use 8 GiB of memory, because the default setting failed in the Silver step. Without the two path variables, the command replaces the tables in `data/`:

```powershell
$env:PYSPARK_SUBMIT_ARGS = "--driver-memory 8g pyspark-shell"
$env:DATA_BASE_PATH = "F:/lakehouse-instacart"
$env:RAW_PATH = "data/raw"
.\.venv\Scripts\python.exe -c "from src.common.spark import get_spark_session; from src.pipelines.run import run_pipeline; spark = get_spark_session('Instacart'); spark.conf.set('spark.sql.shuffle.partitions', '64'); print(run_pipeline('full', spark=spark)); spark.stop()"
```

## Repeat it on Databricks

To repeat it on Databricks, follow the [step-by-step guide, in Portuguese](databricks_execution.md#como-repetir).

## Terms of use of the Instacart dataset

Summary of the [terms of May 15, 2017](https://gist.github.com/jeremystan/582eba13d6ee27ed465c43dc78934700), read on December 27, 2026 in a copy on GitHub. The official page did not open (error 404). The Kaggle competition page did not open on January 1, 2027 either, and its rules were not read.

| Topic | What the terms say | How the project handles it |
|---|---|---|
| Purpose | Non-commercial use only | Personal study project |
| Sharing | The dataset may not be given to third parties | CSV files and tables stay out of GitHub and the cloud |
| Identification | Trying to identify people is forbidden | The project does not do it |
| Publishing results | Not mentioned | Only counts and validation indicators already published remain; new results depend on authorization from Instacart |
