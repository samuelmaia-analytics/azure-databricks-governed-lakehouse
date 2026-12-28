"""Alerts computed from the run history, with the agreed limits at their edges."""

from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

import pytest

from src.common.runtime import RuntimeConfig
from src.pipelines import alerts
from src.pipelines.history import record_run

FULL = ("bronze", "silver", "gold")


def run(number, stage="full", failed=None, seconds=10.0, gold=None, runtime="LOCAL"):
    """Run ``number`` starts at that hour; a failure stops the stages that follow it."""
    attempted = FULL if stage == "full" else (stage,)
    if failed in attempted:
        attempted = attempted[: attempted.index(failed) + 1]
    return {
        "run_id": f"run-{number}",
        "runtime": runtime,
        "requested_stage": stage,
        "status": "FAILED" if failed else "SUCCESS",
        "failed_stage": failed,
        "error_category": "GATE_REJECTED" if failed else None,
        "duration_seconds": seconds,
        "started": number * 3600.0,
        "finished": number * 3600.0 + seconds,
        "gold_run_id": gold,
        **{name: name in attempted for name in alerts.ALL_STAGES},
    }


def kinds(runs, now=0.0, max_hours=None):
    return [alert.text.partition(":")[0] for alert in alerts.find_alerts(runs, now, max_hours)]


def test_healthy_history_has_no_alerts():
    assert kinds([]) == []
    assert kinds([run(1), run(2, "serving", gold="run-1")]) == []


def test_failure_names_the_stage_category_and_run():
    (alert,) = alerts.find_alerts([run(1), run(2, failed="silver")], 0)
    text = alert.text
    assert (alert.kind, alert.stage) == ("FAILED_STAGE", "silver")
    assert text.startswith("FALHA") and "silver" in text
    assert "GATE_REJECTED" in text and "run-2" in text


def test_failure_ends_only_when_that_stage_succeeds():
    failed = [run(1), run(2, failed="silver")]
    assert kinds([*failed, run(3, "bronze")]) == ["FALHA"]
    assert kinds([*failed, run(3, "silver")]) == []
    assert kinds([*failed, run(3)]) == []


def test_serving_is_outdated_after_a_newer_gold():
    published = [run(1), run(2, "serving", gold="run-1")]
    assert kinds([*published, run(3)]) == ["SERVING ATRASADA"]
    assert kinds([*published, run(3, "gold")]) == ["SERVING ATRASADA"]
    assert kinds([*published, run(3), run(4, "serving", gold="run-3")]) == []
    assert kinds([*published, run(3, failed="gold")]) == ["FALHA"]
    # A failed publication keeps the older release, so both facts are reported.
    late = [*published, run(3), run(4, "serving", failed="serving")]
    assert kinds(late) == ["FALHA", "SERVING ATRASADA"]


def test_serving_that_was_never_published_or_used_an_unrecorded_gold_is_not_outdated():
    assert kinds([run(1), run(2)]) == []
    assert kinds([run(1), run(2, "serving", gold="unrecorded")]) == []


@pytest.mark.parametrize(("seconds", "expected"), [(20.0, []), (20.1, ["LENTIDÃO"])])
def test_slow_means_more_than_twice_the_median(seconds, expected):
    durations = (10, 10, 10, 11, 90)  # One outlier does not move the median.
    previous = [run(i, seconds=float(value)) for i, value in enumerate(durations)]
    assert kinds([*previous, run(9, seconds=seconds)]) == expected


def test_slow_needs_five_comparable_successes():
    assert kinds([run(i) for i in range(4)] + [run(9, seconds=99.0)]) == []
    other = [run(i, "bronze") for i in range(5)]
    cloud = [run(i, runtime="DATABRICKS") for i in range(5)]
    failed = [run(i, failed="gold") for i in range(5)]
    for previous in (other, cloud, failed):
        assert kinds([*previous, run(9, seconds=99.0)]) == []
    old = [run(i, seconds=99.0) for i in range(5)] + [run(i) for i in range(5, 10)]
    assert kinds([*old, run(11, seconds=50.0)]) == ["LENTIDÃO"]  # Only the last five count.


def test_missing_run_is_checked_only_with_a_deadline():
    runs = [run(1, seconds=0.0)]
    day_later = 25 * 3600.0
    assert kinds(runs, day_later) == []
    assert kinds(runs, day_later, 24) == []
    assert kinds(runs, day_later + 1, 24) == ["SEM EXECUÇÃO"]
    assert kinds([], day_later, 24) == ["SEM EXECUÇÃO"]


def report(run_id, started, stages, failed=None):
    result = {
        "run_id": run_id,
        "runtime": "LOCAL",
        "status": "FAILED" if failed else "SUCCESS",
        "started_at": started.isoformat(),
        "finished_at": (started + timedelta(seconds=5)).isoformat(),
        "duration_seconds": 5.0,
        "stages": {name: value for name, value in stages.items() if name != failed},
        "timings": {name: {"seconds": 1.0} for name in stages},
    }
    if failed:
        result.update(failed_stage=failed, error_type="ValueError", error_category="UNKNOWN")
    return result


def test_history_is_read_as_the_pipeline_records_it(spark, tmp_path):
    config = RuntimeConfig.from_env({"RUNTIME_ENV": "LOCAL", "DATA_BASE_PATH": str(tmp_path)})
    with pytest.raises(alerts.HistoryNotFound):
        alerts.load_runs(spark, config)
    start = datetime(2026, 12, 27, 23, 30, tzinfo=timezone.utc)
    recorded = [
        ("full", report("a", start, dict.fromkeys(FULL, {}))),
        ("serving", report("b", start + timedelta(hours=1), {"serving": {"gold_run_id": "a"}})),
        ("full", report("c", start + timedelta(hours=2), {"bronze": {}, "silver": {}}, "silver")),
    ]
    for stage, content in reversed(recorded):  # The write order must not matter.
        assert record_run(spark, config, content, stage) == {"status": "RECORDED"}
    runs = alerts.load_runs(spark, config)
    assert [item["run_id"] for item in runs] == ["a", "b", "c"]
    assert [item["started"] for item in runs] == [
        (start + timedelta(hours=hours)).timestamp() for hours in range(3)
    ]
    assert [[stage for stage in alerts.ALL_STAGES if item[stage]] for item in runs] == [
        ["bronze", "silver", "gold"],
        ["serving"],
        ["bronze", "silver"],
    ]
    assert runs[1]["gold_run_id"] == "a"
    (alert,) = alerts.find_alerts(runs, 0)
    text = alert.text
    assert (alert.kind, alert.stage) == ("FAILED_STAGE", "silver")
    assert "etapa silver" in text and "execução c" in text


@pytest.mark.parametrize(
    ("history", "code", "message"),
    [
        ([run(1)], 0, "Nenhum alerta em 1 execuções."),
        ([run(1, failed="bronze")], 1, "FALHA"),
        (alerts.HistoryNotFound("sem histórico"), 2, "NÃO VERIFICADO: sem histórico"),
    ],
)
def test_command_exit_code_and_session(monkeypatch, capsys, history, code, message):
    session = MagicMock()
    monkeypatch.setenv("RUNTIME_ENV", "LOCAL")
    monkeypatch.setattr(alerts, "get_spark_session", lambda *args, **kwargs: session)
    failed = isinstance(history, Exception)
    load = MagicMock(side_effect=history) if failed else MagicMock(return_value=history)
    monkeypatch.setattr(alerts, "load_runs", load)
    assert alerts.main([]) == code
    assert message in capsys.readouterr().out
    session.stop.assert_called_once_with()


@pytest.mark.parametrize("value", ["0", "-1", "nan", "inf", "dia"])
def test_deadline_must_be_a_positive_number(value):
    with pytest.raises(SystemExit) as exc:
        alerts.main(["--max-hours", value])
    assert exc.value.code == 2
