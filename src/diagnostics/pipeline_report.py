"""Explain a pipeline JSON report without accessing or changing the Lakehouse."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Protocol

STAGE_ORDER = ("bronze", "silver", "gold", "serving")
GATE_STATUSES = {"APPROVED", "NEEDS_REVIEW", "BLOCKED"}


class ReportValidationError(ValueError):
    """The input is not a usable pipeline report."""


class DiagnosticProvider(Protocol):
    """Extension point for a future local or remote language provider."""

    def diagnose(self, report: Mapping[str, object]) -> str: ...


def load_report(source: str | Path | None) -> dict[str, object]:
    """Load one JSON object from a file, or stdin when source is '-' or omitted."""
    try:
        text = (
            sys.stdin.read()
            if source is None or str(source) == "-"
            else Path(source).read_text(encoding="utf-8")
        )
    except OSError as exc:
        raise ReportValidationError(f"não foi possível ler o relatório: {exc}") from exc
    try:
        report = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ReportValidationError(
            f"JSON inválido na linha {exc.lineno}, coluna {exc.colno}: {exc.msg}"
        ) from exc
    return validate_report(report)


def validate_report(value: object) -> dict[str, object]:
    """Validate the stable envelope emitted by src.pipelines.run."""
    if not isinstance(value, dict):
        raise ReportValidationError("o relatório deve ser um objeto JSON")
    missing = [field for field in ("status", "stages") if field not in value]
    if missing:
        raise ReportValidationError(f"campos obrigatórios ausentes: {', '.join(missing)}")
    if not isinstance(value["status"], str) or not value["status"].strip():
        raise ReportValidationError("o campo 'status' deve ser texto não vazio")
    if not isinstance(value["stages"], dict):
        raise ReportValidationError("o campo 'stages' deve ser um objeto JSON")
    if value["status"] == "FAILED":
        failed = value.get("failed_stage")
        if not isinstance(failed, str) or not failed.strip():
            raise ReportValidationError("relatório FAILED requer 'failed_stage' não vazio")
    gates = value.get("gates")
    if gates is not None and not isinstance(gates, dict):
        raise ReportValidationError("o campo 'gates' deve ser um objeto JSON")
    return value


def _display(value: object) -> str:
    """Render report data literally; it is never interpreted as an instruction."""
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    if value is None:
        return "null"
    if isinstance(value, bool):
        return str(value).lower()
    return str(value)


def _stage_lines(report: Mapping[str, object]) -> list[str]:
    stages = report["stages"]
    assert isinstance(stages, Mapping)
    lines = []
    for name in (*STAGE_ORDER, *(key for key in stages if key not in STAGE_ORDER)):
        if name not in stages:
            continue
        result = stages[name]
        if isinstance(result, Mapping):
            status = result.get("status", "não informado")
            details = [
                f"{key}={_display(value)}" for key, value in result.items() if key != "status"
            ]
            suffix = f"; {', '.join(details)}" if details else ""
            lines.append(f"- {name}: status={_display(status)}{suffix}")
        else:
            lines.append(f"- {name}: resultado={_display(result)}")
    failed = report.get("failed_stage")
    if failed:
        error = report.get("error_type", "não informado")
        line = f"- Etapa com falha: {_display(failed)}; tipo de erro={_display(error)}"
        if "error_category" in report:
            line += f"; categoria={_display(report['error_category'])}"
        lines.append(line)
    if not lines:
        lines.append("- O relatório não contém etapas concluídas.")
    return lines


def _gate_lines(report: Mapping[str, object]) -> list[str]:
    candidates: object = report.get("gates")
    if candidates is None:
        silver = report.get("stages", {}).get("silver")  # type: ignore[union-attr]
        candidates = silver.get("gates") if isinstance(silver, Mapping) else None
    if not isinstance(candidates, Mapping) or not candidates:
        return ["- O relatório não contém decisões do Publication Gate."]
    lines = []
    for dataset, decision in candidates.items():
        if isinstance(decision, Mapping):
            status = decision.get("status", "não informado")
            reason = decision.get("reason")
        else:
            status, reason = decision, None
        text = f"- {_display(dataset)}: {_display(status)}"
        text += (
            f" — motivo registrado: {_display(reason)}"
            if reason is not None
            else (" — o relatório não contém o motivo da decisão.")
        )
        lines.append(text)
    return lines


def _find_checks(value: object) -> list[Mapping[str, object]]:
    found = []
    if isinstance(value, Mapping):
        checks = value.get("checks")
        if isinstance(checks, Sequence) and not isinstance(checks, (str, bytes)):
            found.extend(check for check in checks if isinstance(check, Mapping))
        for key, child in value.items():
            if key != "checks":
                found.extend(_find_checks(child))
    elif isinstance(value, list):
        for child in value:
            found.extend(_find_checks(child))
    return found


def _failed_rule_lines(report: Mapping[str, object]) -> list[str]:
    quality = report.get("quality")
    rules = quality.get("rules") if isinstance(quality, Mapping) else None
    if not isinstance(rules, list):
        return []
    fields = ("dataset", "rule", "severity", "failed_rows", "total_rows")
    return [
        "- " + ", ".join(f"{field}={_display(rule[field])}" for field in fields if field in rule)
        for rule in rules
        if isinstance(rule, Mapping) and rule.get("failed_rows")
    ]


def _quality_lines(report: Mapping[str, object]) -> list[str]:
    lines = _failed_rule_lines(report)
    failed = [check for check in _find_checks(report) if check.get("status") == "FAIL"]
    if not failed and not lines:
        return ["- O relatório não contém checks de qualidade com status FAIL."]
    for check in failed:
        fields = (
            "dataset",
            "check_name",
            "check_type",
            "severity",
            "failed_rows",
            "total_rows",
            "failure_rate",
        )
        evidence = [f"{field}={_display(check[field])}" for field in fields if field in check]
        lines.append(f"- {', '.join(evidence) if evidence else _display(check)}")
    return lines


# Known causes only; anything else keeps the generic suggestion.
GUIDANCE = {
    "MIXED_BATCHES": "reexecutar a Bronze inteira e depois a Silver; as tabelas Bronze são de "
    "lotes diferentes (docs/recovery.md).",
    "MIXED_RUNS": "reexecutar a Silver inteira e depois a Gold; as tabelas Silver são de "
    "execuções diferentes ou sem origem registrada (docs/recovery.md).",
    "OUT_OF_MEMORY": "aumentar a memória do Spark; o README mostra a configuração usada com a "
    "base completa.",
    "DISK_FULL": "liberar espaço no disco usado pelo Spark e pelas tabelas.",
    "SOURCE_NOT_FOUND": "conferir se os arquivos e as tabelas de entrada existem no caminho "
    "configurado.",
    "EMPTY_SOURCE": "conferir por que uma tabela de entrada ficou vazia e reexecutar a etapa "
    "anterior; nada foi publicado.",
    "INVALID_SOURCE": "conferir o cabeçalho e o formato dos arquivos CSV de origem.",
    "PERMISSION_DENIED": "conferir a permissão de acesso aos caminhos configurados.",
    "CONNECTION_LOST": "conferir se o processo do Spark foi encerrado; os logs dele mostram o motivo.",
}
SERVING_MIXED_RUNS = (
    "reexecutar a Gold inteira e depois a Serving; as tabelas Gold são de execuções diferentes "
    "ou sem origem registrada (docs/recovery.md)."
)
ERROR_CATEGORIES = {"MixedBatches": "MIXED_BATCHES", "MixedRuns": "MIXED_RUNS"}


def _guidance(report: Mapping[str, object]) -> str | None:
    category = report.get("error_category")
    if not isinstance(category, str):  # Reports written before the category existed.
        error = report.get("error_type")
        category = ERROR_CATEGORIES.get(error) if isinstance(error, str) else None
    if category == "MIXED_RUNS" and report.get("failed_stage") == "serving":
        return SERVING_MIXED_RUNS
    return GUIDANCE.get(category) if category else None


def _suggestions(report: Mapping[str, object]) -> list[str]:
    suggestions = []
    failed = report.get("failed_stage")
    guidance = _guidance(report)
    if failed and guidance:
        suggestions.append(f"- Sugestão: {guidance}")
    elif failed:
        suggestions.append(
            f"- Sugestão: investigar os logs da etapa {_display(failed)} e o erro "
            f"{_display(report.get('error_type', 'não informado'))}; o relatório não contém a causa raiz."
        )
    gates = report.get("gates")
    if isinstance(gates, Mapping):
        for dataset, decision in gates.items():
            status = decision.get("status") if isinstance(decision, Mapping) else decision
            if status in GATE_STATUSES - {"APPROVED"}:
                suggestions.append(
                    f"- Sugestão: revisar as evidências registradas para {_display(dataset)} antes de "
                    "qualquer nova tentativa de publicação; este diagnóstico não altera o Gate."
                )
    if not suggestions:
        suggestions.append(
            "- Sugestão: preservar o relatório como evidência e monitorar a próxima execução; "
            "nenhuma investigação específica é indicada pelos dados presentes."
        )
    return suggestions


class RuleBasedDiagnosticProvider:
    """Deterministic, read-only diagnostic using only values in the supplied report."""

    def diagnose(self, report: Mapping[str, object]) -> str:
        status = _display(report["status"])
        runtime = _display(report["runtime"]) if "runtime" in report else "não informado"
        summary = [f"- Status geral: {status}", f"- Runtime: {runtime}"]
        if "duration_seconds" in report:
            summary.append(f"- Duração: {_display(report['duration_seconds'])} s")
        sections = [
            ("1. Resumo da execução", summary),
            ("2. Etapas concluídas e falha", _stage_lines(report)),
            ("3. Decisões do Publication Gate", _gate_lines(report)),
            ("4. Problemas de qualidade", _quality_lines(report)),
            ("5. Próximos passos sugeridos", _suggestions(report)),
        ]
        return "\n\n".join(f"{title}\n" + "\n".join(lines) for title, lines in sections)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", nargs="?", default="-", help="arquivo JSON; use - para stdin")
    parser.add_argument("--question", "--pergunta", help="pergunta em português")
    parser.add_argument("--mode", choices=("deterministic", "llm"), default="deterministic")
    parser.add_argument(
        "--allow-report-data",
        action="store_true",
        help="autoriza envio mínimo à OpenAI API, com possível cobrança",
    )
    args = parser.parse_args(argv)
    try:
        report = load_report(args.report)
    except ReportValidationError as exc:
        parser.exit(2, f"Erro no relatório: {exc}\n")
    if args.question is not None or args.mode == "llm":
        from src.diagnostics.agent import answer

        print(
            answer(
                report,
                args.question or "Qual o status da execução?",
                mode=args.mode,
                allow_report_data=args.allow_report_data,
            )
        )
    else:
        print("Modo: determinístico\n\n" + RuleBasedDiagnosticProvider().diagnose(report))
    return 0


if __name__ == "__main__":
    main()
