"""Executa as regras, os checks e o Gate do pipeline sobre os dados da demonstração.

As condições vêm do catálogo em ``src/quality`` e rodam no DuckDB, sem sessão Spark. A
decisão é a mesma função usada pelo pipeline, por isso nenhum resultado é escrito à mão.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

import duckdb
import pandas as pd

from src.demo_data import generate_demo_aggregates
from src.quality.checks import REFERENTIAL_CHECKS, UNIQUENESS_CHECKS
from src.quality.publication_gate import PublicationDecision, evaluate_publication_gate
from src.quality.rules import RULES

ORDER_COLUMNS = [
    "order_id", "user_id", "eval_set", "order_number", "order_dow", "order_hour_of_day",
    "days_since_prior_order",
]
PRODUCT_COLUMNS = ["product_id", "product_name", "aisle_id", "department_id"]


@dataclass(frozen=True)
class Verification:
    dataset: str
    name: str
    kind: str  # ROW_RULE, REFERENTIAL_INTEGRITY ou UNIQUENESS
    columns: tuple[str, ...]
    failed_rows: int
    total_rows: int

    @property
    def passed(self) -> bool:
        return self.failed_rows == 0


@dataclass(frozen=True)
class QualityReport:
    verifications: tuple[Verification, ...]
    decisions: Mapping[str, PublicationDecision]

    @property
    def failures(self) -> list[Verification]:
        return [item for item in self.verifications if not item.passed]


def demo_datasets(demo: Mapping | None = None) -> dict[str, pd.DataFrame]:
    """Monta os seis conjuntos do pipeline a partir do gerador da demonstração."""
    demo = demo or generate_demo_aggregates()
    orders = pd.DataFrame(demo["orders_snapshot"])
    items = pd.DataFrame(demo["items_snapshot"])
    origin = items["order_id"].map(orders.set_index("order_id")["eval_set"])
    frames = {
        "orders": orders[ORDER_COLUMNS],
        "products": pd.DataFrame(demo["products_snapshot"])[PRODUCT_COLUMNS],
        "aisles": pd.DataFrame(demo["aisles_snapshot"]),
        "departments": pd.DataFrame(demo["departments_snapshot"]),
        "order_products_prior": items[origin == "prior"],
        "order_products_train": items[origin == "train"],
    }
    # Tipos anuláveis: intervalo ausente chega ao SQL como NULL, e não como NaN.
    return {name: frame.reset_index(drop=True).convert_dtypes() for name, frame in frames.items()}


def evaluate_quality(datasets: Mapping[str, pd.DataFrame]) -> QualityReport:
    """Roda as 35 regras e os 14 checks e pede ao Gate a decisão de cada conjunto."""
    if missing := RULES.keys() - datasets.keys():
        raise ValueError(f"Missing datasets for quality checks: {sorted(missing)}")
    results: list[Verification] = []
    invalid_rows: dict[str, int] = {}
    with duckdb.connect() as db:
        for name, frame in datasets.items():
            db.register(name, frame)

        def count(query: str) -> int:
            return int(db.execute(query).fetchone()[0])

        for dataset, rules in RULES.items():
            # Condição nula conta como falha, igual ao motor em PySpark.
            failed = {rule.name: f"NOT coalesce(({rule.condition}), false)" for rule in rules}
            counts = db.execute(
                "SELECT "
                + ", ".join(f"count(*) FILTER (WHERE {condition})" for condition in failed.values())
                + f", count(*) FILTER (WHERE {' OR '.join(failed.values())}) FROM {dataset}"
            ).fetchone()
            invalid_rows[dataset] = int(counts[-1])
            results += [
                Verification(dataset, rule, "ROW_RULE", (), int(value), len(datasets[dataset]))
                for rule, value in zip(failed, counts[:-1], strict=True)
            ]
        for check in REFERENTIAL_CHECKS:
            keys = " AND ".join(
                f"source.{local} = reference.{remote}"
                for local, remote in zip(check.columns, check.reference_columns, strict=True)
            )
            condition = check.reference_condition or "true"
            failures = count(
                f"SELECT count(*) FROM {check.dataset} source WHERE NOT EXISTS (SELECT 1 FROM "
                f"{check.reference_dataset} reference WHERE {keys} AND {condition})"
            )
            total = len(datasets[check.dataset])
            results.append(
                Verification(
                    check.dataset, check.name, "REFERENTIAL_INTEGRITY", check.columns, failures, total
                )
            )
        for check in UNIQUENESS_CHECKS:
            failures = count(
                "SELECT coalesce(sum(n), 0) FROM (SELECT count(*) AS n "
                f"FROM {check.dataset} GROUP BY {', '.join(check.columns)} HAVING count(*) > 1)"
            )
            total = len(datasets[check.dataset])
            results.append(
                Verification(check.dataset, check.name, "UNIQUENESS", check.columns, failures, total)
            )

    decisions = {}
    for dataset, invalid in invalid_rows.items():
        total = len(datasets[dataset])
        decisions[dataset] = evaluate_publication_gate(
            {
                "dataset": dataset,
                "total_rows": total,
                "valid_rows": total - invalid,
                "invalid_rows": invalid,
                "error_rate": invalid / total if total else 0.0,
                "warning_rows": 0,  # todas as regras do catálogo são ERROR
            },
            [
                {
                    "dataset": dataset,
                    "check_name": item.name,
                    "check_type": item.kind,
                    "status": "PASS" if item.passed else "FAIL",
                    "severity": "ERROR",
                }
                for item in results
                if item.dataset == dataset and item.kind != "ROW_RULE"
            ],
        )
    return QualityReport(tuple(results), decisions)


def simulate_failures(datasets: Mapping[str, pd.DataFrame]) -> dict[str, PublicationDecision]:
    """Introduz falhas em cópias dos dados para mostrar como o Gate reage a cada uma."""

    def invalid_hours(rows: int) -> PublicationDecision:
        orders = datasets["orders"].copy()
        orders.loc[: rows - 1, "order_hour_of_day"] = 25
        return evaluate_quality({**datasets, "orders": orders}).decisions["orders"]

    items = datasets["order_products_prior"]
    repeated = pd.concat([items, items.head(1)], ignore_index=True)
    return {
        "one_invalid_hour": invalid_hours(1),
        "ten_invalid_hours": invalid_hours(10),
        "repeated_item": evaluate_quality(
            {**datasets, "order_products_prior": repeated}
        ).decisions["order_products_prior"],
    }
