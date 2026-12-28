"""Check the run history and exit with an error when something needs attention.

python -m src.pipelines.alerts [--max-hours 24]

Exit codes: 0 without alerts, 1 with alerts, 2 when the history could not be checked.
The command only reads; sending the result to someone is up to whoever schedules it.
"""

import argparse
import time
from statistics import median
from typing import NamedTuple

from pyspark.sql import functions as F

from src.common.runtime import RuntimeConfig, RuntimeEnv
from src.common.spark import get_spark_session, to_spark_path
from src.pipelines.history import history_path
from src.pipelines.run import STAGES

ALL_STAGES = (*STAGES, "serving")
SLOW_FACTOR = 2
SLOW_BASELINE = 5


class HistoryNotFound(RuntimeError):
    """Without a history there is nothing to check, which is not the same as no alerts."""


class Alert(NamedTuple):
    kind: str
    text: str
    stage: str | None = None


def load_runs(spark, config):
    """Runs from oldest to newest; times are epoch seconds, free of session time zones."""
    from delta.tables import DeltaTable

    if config.history is None:
        raise HistoryNotFound("histórico sem local definido; configure HISTORY_PATH")
    path = to_spark_path(history_path(config))
    if not DeltaTable.isDeltaTable(spark, path):
        raise HistoryNotFound("nenhuma execução registrada no local configurado")
    attempted = [
        F.get_json_object("details", f"$.timings.{stage}").isNotNull().alias(stage)
        for stage in ALL_STAGES
    ]
    rows = (
        spark.read.format("delta")
        .load(path)
        .select(
            "run_id",
            "runtime",
            "requested_stage",
            "status",
            "failed_stage",
            "error_category",
            "duration_seconds",
            F.col("started_at").cast("double").alias("started"),
            F.col("finished_at").cast("double").alias("finished"),
            F.get_json_object("details", "$.stages.serving.gold_run_id").alias("gold_run_id"),
            *attempted,
        )
        .orderBy("started")
        .collect()
    )
    return [row.asDict() for row in rows]


def failed_stages(runs):
    """Stages whose latest attempt failed, whichever command attempted them."""
    for stage in ALL_STAGES:
        latest = next((run for run in reversed(runs) if run[stage]), None)
        if latest and latest["failed_stage"] == stage:
            yield Alert(
                "FAILED_STAGE",
                f"FALHA: a última tentativa da etapa {stage} falhou "
                f"({latest['error_category']}, execução {latest['run_id']})",
                stage,
            )


def outdated_serving(runs):
    """A Gold finished after the current Serving started; never published is not outdated."""

    def latest(stage):
        return next(
            (run for run in reversed(runs) if run[stage] and run["failed_stage"] != stage), None
        )

    gold, serving = latest("gold"), latest("serving")
    if (
        gold
        and serving
        and gold["run_id"] != serving["gold_run_id"]
        and gold["finished"] > serving["started"]
    ):
        yield Alert(
            "OUTDATED_SERVING",
            f"SERVING ATRASADA: a Gold da execução {gold['run_id']} é mais nova que a publicada "
            f"({serving['gold_run_id']})",
        )


def slow_runs(runs):
    """Latest success against the previous ones of the same command and runtime."""
    groups = {}
    for run in runs:
        if run["status"] == "SUCCESS":
            groups.setdefault((run["runtime"], run["requested_stage"]), []).append(run)
    for (runtime, stage), group in groups.items():
        *previous, latest = group
        if len(previous) < SLOW_BASELINE:
            continue
        usual = median(run["duration_seconds"] for run in previous[-SLOW_BASELINE:])
        if latest["duration_seconds"] > SLOW_FACTOR * usual:
            yield Alert(
                "SLOW_RUN",
                f"LENTIDÃO: {stage} em {runtime} levou {latest['duration_seconds']:.0f} s; a mediana "
                f"das {SLOW_BASELINE} anteriores é {usual:.0f} s (execução {latest['run_id']})",
            )


def missing_runs(runs, now, max_hours):
    if max_hours is None:
        return
    if not runs:
        yield Alert("MISSING_RUN", "SEM EXECUÇÃO: o histórico está vazio")
        return
    hours = (now - max(run["finished"] for run in runs)) / 3600
    if hours > max_hours:
        yield Alert(
            "MISSING_RUN",
            f"SEM EXECUÇÃO: a última terminou há {hours:.1f} h; o prazo é {max_hours:g} h",
        )


def find_alerts(runs, now, max_hours=None):
    return [
        *failed_stages(runs),
        *outdated_serving(runs),
        *slow_runs(runs),
        *missing_runs(runs, now, max_hours),
    ]


def positive_hours(value):
    hours = float(value)
    if not 0 < hours < float("inf"):
        raise argparse.ArgumentTypeError("informe um número de horas maior que zero")
    return hours


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--max-hours", type=positive_hours, help="prazo máximo sem execução; sem ele, não verifica"
    )
    args = parser.parse_args(argv)
    config = RuntimeConfig.from_env()
    spark = get_spark_session("Run alerts", runtime=config.runtime)
    try:
        runs = load_runs(spark, config)
    except HistoryNotFound as exc:
        print(f"NÃO VERIFICADO: {exc}")
        return 2
    finally:
        if config.runtime == RuntimeEnv.LOCAL:
            spark.stop()
    alerts = find_alerts(runs, time.time(), args.max_hours)
    print("\n".join(alert.text for alert in alerts) if alerts else f"Nenhum alerta em {len(runs)} execuções.")
    return 1 if alerts else 0


if __name__ == "__main__":
    raise SystemExit(main())
