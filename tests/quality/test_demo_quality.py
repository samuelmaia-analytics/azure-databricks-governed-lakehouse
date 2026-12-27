"""As verificações exibidas no dashboard precisam dar o mesmo resultado do pipeline."""

import pytest

from app.services.demo_quality import demo_datasets, evaluate_quality, simulate_failures
from src.quality.checks import run_dataset_checks
from src.quality.engine import apply_quality_rules, build_quality_summary
from src.quality.publication_gate import evaluate_publication_gate


@pytest.fixture(scope="module")
def datasets():
    return demo_datasets()


def test_demo_passes_every_pipeline_verification(datasets):
    report = evaluate_quality(datasets)
    kinds = [item.kind for item in report.verifications]
    assert (kinds.count("ROW_RULE"), len(kinds)) == (35, 49)
    assert report.failures == []
    assert {gate.status.value for gate in report.decisions.values()} == {"APPROVED"}
    assert {name: gate.total_rows for name, gate in report.decisions.items()} == {
        name: len(frame) for name, frame in datasets.items()
    }


def test_simulated_failures_change_the_decision(datasets):
    before = {name: frame.copy() for name, frame in datasets.items()}
    decisions = simulate_failures(datasets)
    assert {name: (gate.status.value, gate.invalid_rows) for name, gate in decisions.items()} == {
        "one_invalid_hour": ("NEEDS_REVIEW", 1),
        "ten_invalid_hours": ("BLOCKED", 10),
        "repeated_item": ("BLOCKED", 0),
    }
    assert all(datasets[name].equals(frame) for name, frame in before.items())


def test_missing_dataset_is_not_reported_as_passed(datasets):
    with pytest.raises(ValueError, match="aisles"):
        evaluate_quality({name: frame for name, frame in datasets.items() if name != "aisles"})


def test_results_match_the_spark_engine(spark, datasets):
    """Dados com regra violada, nulo, chave repetida e referência inexistente."""
    damaged = {name: frame.copy() for name, frame in datasets.items()}
    damaged["orders"].loc[:2, "order_hour_of_day"] = 25
    damaged["orders"].loc[1, "user_id"] = None
    damaged["products"].loc[0, "product_name"] = "  "
    damaged["products"].loc[5, "aisle_id"] = 999
    damaged["order_products_train"].loc[1] = damaged["order_products_train"].loc[0]
    damaged["order_products_train"].loc[2, "product_id"] = 999
    # Pedido de treino dentro do conjunto prior.
    damaged["order_products_prior"].loc[0, "order_id"] = 495
    report = evaluate_quality(damaged)

    frames = {
        name: spark.createDataFrame(
            [
                tuple(None if value is None or value != value else value for value in row)
                for row in frame.astype(object).where(frame.notna(), None).itertuples(index=False)
            ],
            ", ".join(
                f"{column} {'STRING' if str(kind) == 'string' else 'INT'}"
                for column, kind in frame.dtypes.items()
            ),
        ).coalesce(1).cache()
        for name, frame in damaged.items()
    }
    checks = [row.asDict() for row in run_dataset_checks(frames).collect()]
    actual = {
        (item.dataset, item.name): item.failed_rows
        for item in report.verifications
        if item.kind != "ROW_RULE"
    }
    assert actual == {(row["dataset"], row["check_name"]): row["failed_rows"] for row in checks}
    assert sum(value > 0 for value in actual.values()) >= 4

    for name, frame in frames.items():
        checked = apply_quality_rules(frame, name).cache()
        failed = [rule for row in checked.select("_dq_failed_rules").collect() for rule in row[0]]
        assert {
            item.name: item.failed_rows
            for item in report.verifications
            if item.dataset == name and item.kind == "ROW_RULE"
        } == {
            item.name: failed.count(item.name)
            for item in report.verifications
            if item.dataset == name and item.kind == "ROW_RULE"
        }
        expected = evaluate_publication_gate(
            build_quality_summary(checked, name).first().asDict(),
            [row for row in checks if row["dataset"] == name],
        )
        decision = report.decisions[name]
        assert (decision.status, decision.reason, decision.invalid_rows) == (
            expected.status, expected.reason, expected.invalid_rows,
        )
        checked.unpersist()
