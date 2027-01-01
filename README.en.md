# Azure Databricks Governed Lakehouse

[Português](README.md) · **English** · [Portfolio](https://www.samuelmaia-analytics.com.br/)

A join without a defined grain multiplies rows and distorts the analysis without raising an error. I built this lakehouse in PySpark and Delta Lake for data teams that need to trust their counts: each layer checks the data before writing, and publication stops when something does not add up.

[![CI](https://github.com/samuelmaia-analytics/azure-databricks-governed-lakehouse/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/samuelmaia-analytics/azure-databricks-governed-lakehouse/actions/workflows/ci.yml) On December 31, 2026, 568 automated tests and 43 browser tests passed in CI, with synthetic data.

The linked documents and the animation are in Portuguese.

<img src="docs/architecture/executive/architecture.gif" width="900" alt="Animated flow: files are received, recorded and checked; approved data moves on to the summaries; in another run, the Gate blocks publication and the rows with errors go to quarantine">

The animation shows one approved run and one refused run. It illustrates the order of the steps, not time or volume. See also the [technical diagram](docs/architecture/technical/architecture.png) and the [evidence in the code](docs/architecture/EVIDENCE.md).

## How it works

| Layer | What it does |
|---|---|
| Raw | Keeps the original CSV files, read-only |
| Bronze | Reads with an explicit schema and records file, batch and ingestion time |
| Data Quality | Applies 35 row rules, 8 referential integrity checks and 6 uniqueness checks |
| Publication Gate | Approves, asks for review or blocks each dataset |
| Silver | Receives approved datasets only |
| Gold | A product dimension, item and order facts, and a summary by user |

An integrity or uniqueness error blocks publication, and so do more than 1% of invalid rows. Below that, the dataset is held for review. The main runner stores the invalid rows in quarantine before refusing publication. [Full rules](docs/data_quality.md).

## Technical decisions

- **Orders and items in separate facts:** items are aggregated by order before the join, so orders are not multiplied. A duplicate key raises an error, with no silent deduplication.
- **Unknown content does not become zero:** 75,000 orders in the source do not list their items. Their basket metrics stay null instead of looking like empty baskets.
- **Explicit schema and reads that fail:** types are not inferred, and a file in the wrong format stops ingestion.
- **Gates evaluated before the first write:** one refused dataset prevents the others from being published. Each table has its own transaction, so there is no atomicity across tables. See [failure recovery](docs/recovery.md).
- **Lineage by table:** each run records the versions it read, and the origin can be traced back to the CSV files. [How to query it](docs/lineage.md).

## What was validated

| Where | Data | Result |
|---|---|---|
| Local computer, December 27, 2026 | Full Instacart dataset | 3,421,083 orders and 33,819,106 product occurrences; same totals as the September run, which had no lost or multiplied rows |
| Azure Databricks, December 27, 2026 | Synthetic | Seven checks passed, including Gate refusal, a rerun without duplicates and totals recalculated outside Spark |
| Databricks Free Edition, December 27, 2026 | Synthetic | The same seven checks passed |
| GitHub Actions, December 31, 2026 | Synthetic | 568 tests and 43 browser tests passed; 8 others depend on the real dataset and do not run in CI |

An occurrence is one product in one order, not the quantity sold. Details: [Silver](docs/silver_publication.md), [Gold](docs/gold_model.md), [lineage](docs/lineage.md#execução-local-com-o-instacart) and [Databricks](docs/databricks_execution.md#execuções-no-databricks).

## Limits

- The Databricks runs were manual and small, in environments created only for the test.
- Keeping one run a day would cost about US$39 per month, [according to the estimate of December 27, 2026](docs/databricks_execution.md#quanto-custaria-manter-agendado), almost all of it in networking.
- [Alerts](docs/run_history.md#alertas) run on command.
- The dashboard uses synthetic data, separate from the Instacart run.
- The dataset has no price, revenue, location or full dates, so it cannot support claims about revenue, growth or seasonality.

### Next steps

- [ ] Operation on Azure Databricks: scheduling, role-based permissions, managed tables and real volume
- [ ] Full CI/CD, with continuous deployment
- [ ] Automatic alert delivery, which depends on scheduling
- [ ] Dashboard with the approved aggregates of the real run, if Instacart authorizes it

## How to run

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

Dashboard with synthetic data:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app/streamlit_app.py
```

Lint and tests, without the real dataset:

```powershell
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m pytest -q --ignore=tests/playwright
```

To run the tests without querying Maven, set `LAKEHOUSE_TEST_DELTA_JARS` to the paths of the Delta JARs, separated by commas. The browser tests need `pytest-playwright`, Chromium and the dashboard open on port 8504:

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/playwright/test_pages_simple.py --browser chromium
```

Full pipeline with the real dataset: copy the six CSV files to `data/raw/` and use 8 GiB of memory, because the default setting failed in the Silver step. Without the two path variables, the command replaces the tables in `data/`:

```powershell
$env:PYSPARK_SUBMIT_ARGS = "--driver-memory 8g pyspark-shell"
$env:DATA_BASE_PATH = "F:/lakehouse-instacart"
$env:RAW_PATH = "data/raw"
.\.venv\Scripts\python.exe -c "from src.common.spark import get_spark_session; from src.pipelines.run import run_pipeline; spark = get_spark_session('Instacart'); spark.conf.set('spark.sql.shuffle.partitions', '64'); print(run_pipeline('full', spark=spark)); spark.stop()"
```

To repeat it on Databricks, follow the [step-by-step guide](docs/databricks_execution.md#como-repetir).

## Data

- **Instacart Market Basket Analysis:** real orders with no customer identification, available on [Kaggle](https://www.kaggle.com/c/instacart-market-basket-analysis). Used only in the local run.
- **Synthetic data:** generated by `src/demo_data.py`, used in the tests, the dashboard and Databricks.

### Terms of use of the Instacart dataset

Summary of the [terms of May 15, 2017](https://gist.github.com/jeremystan/582eba13d6ee27ed465c43dc78934700), read on December 27, 2026 in a copy on GitHub. The official page did not open (error 404), and the Kaggle competition rules were not read.

| Topic | What the terms say | How the project handles it |
|---|---|---|
| Purpose | Non-commercial use only | Personal study project |
| Sharing | The dataset may not be given to third parties | CSV files and tables stay out of GitHub and the cloud |
| Identification | Trying to identify people is forbidden | The project does not do it |
| Publishing results | Not mentioned | Only counts and validation indicators already published remain; new results depend on authorization from Instacart |

## Author

Personal project by **Samuel de Andrade Maia**. I have worked at Avanade since October 2026, as Analyst, Data Engineering. The code, data and results here do not represent deliverables of Avanade or its clients.

[LinkedIn](https://www.linkedin.com/in/samuelmaia-analytics/) · [Portfolio](https://www.samuelmaia-analytics.com.br/) · [Resume in PDF, in Portuguese](https://www.samuelmaia-analytics.com.br/assets/Samuel_Maia_Curriculo.pdf)
