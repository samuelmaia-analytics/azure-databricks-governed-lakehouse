"""CLI and Databricks-callable orchestration: python -m src.pipelines.run --stage full."""

import argparse
import json
from datetime import datetime, timezone
from time import perf_counter

from src.common.lineage import new_run_id
from src.common.runtime import RuntimeConfig, RuntimeEnv
from src.common.spark import get_spark_session
from src.pipelines import stages
from src.pipelines.history import failure_category, record_run

STAGES = ("bronze", "silver", "gold")
CHOICES = (*STAGES, "serving", "full")  # "full" ends at Gold; Serving is requested apart.


class PipelineFailure(RuntimeError):
    def __init__(self, report):
        self.report = report
        super().__init__(f"Pipeline failed at {report['failed_stage']}")


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def _fail(report, stage, exc):
    report.update(
        status="FAILED",
        failed_stage=stage,
        error_type=type(exc).__name__,
        error_category=failure_category(exc),
    )


def _finish(report, start):
    report.update(finished_at=_now(), duration_seconds=round(perf_counter() - start, 3))


def run_pipeline(stage="full", *, config=None, spark=None):
    """Run one stage, or Bronze to Gold; never stop a caller/platform-owned session.

    Stages commit tables individually. Earlier successful writes are not rolled
    back on failure. Stage-only runs require valid inputs from the preceding layer.
    The finished run is appended to the history, even when it failed; a history
    failure appears in the report and does not change the run status.
    """
    if stage not in CHOICES:
        raise ValueError(f"Unknown stage: {stage}")
    config = config or RuntimeConfig.from_env()
    owns_session = spark is None and config.runtime == RuntimeEnv.LOCAL
    run_id = new_run_id()
    start = perf_counter()
    report = {
        "run_id": run_id,
        "runtime": config.runtime.value,
        "status": "RUNNING",
        "started_at": _now(),
        "stages": {},
        "timings": {},
    }
    try:
        session = get_spark_session("Governed Lakehouse", runtime=config.runtime, existing=spark)
    except Exception as exc:
        _fail(report, "spark_session", exc)
        _finish(report, start)
        report["history"] = {"status": "UNAVAILABLE"}  # Writing it requires Spark.
        raise PipelineFailure(report) from exc
    try:
        for name in STAGES if stage == "full" else (stage,):
            stage_started, stage_start = _now(), perf_counter()
            try:
                result = getattr(stages, f"run_{name}")(session, config, run_id)
                if "quality" in result:
                    report["quality"] = result.pop("quality")
                report["stages"][name] = result
            except Exception as exc:
                _fail(report, name, exc)
                if getattr(exc, "quality", None):
                    report["quality"] = exc.quality
                if isinstance(exc, stages.GateRejected):
                    report["gates"] = exc.decisions
                    report["quarantine"] = exc.quarantine
                if isinstance(exc, stages.MixedBatches):
                    report["batches"] = exc.batches
                if isinstance(exc, stages.MixedRuns):
                    report["runs"] = exc.runs
                if isinstance(exc, stages.PublicationWriteFailure):
                    report["publication"] = exc.publication
                raise PipelineFailure(report) from exc
            finally:
                report["timings"][name] = {
                    "started_at": stage_started,
                    "finished_at": _now(),
                    "seconds": round(perf_counter() - stage_start, 3),
                }
        report["status"] = "SUCCESS"
        return report
    finally:
        try:
            if report["status"] != "RUNNING":  # An interrupted run has no result to record.
                _finish(report, start)
                report["history"] = record_run(session, config, report, stage)
        finally:
            if owns_session:
                session.stop()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=CHOICES, default="full")
    args = parser.parse_args(argv)
    try:
        report = run_pipeline(args.stage)
    except PipelineFailure as exc:
        print(json.dumps(exc.report, ensure_ascii=False))
        raise
    print(json.dumps(report, ensure_ascii=False))
    return report


if __name__ == "__main__":
    main()
