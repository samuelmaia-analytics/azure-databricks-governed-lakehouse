"""Bounded read-only investigation with an explicitly authorized optional LLM."""

from __future__ import annotations

import json
import unicodedata
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Protocol

from src.diagnostics.pipeline_report import RuleBasedDiagnosticProvider, validate_report

ROOT = Path(__file__).resolve().parents[2]
SOURCES = {
    "quality": "src/quality/rules.py",
    "gates": "src/quality/publication_gate.py",
    "recovery": "docs/recovery.md",
    "report_format": "src/pipelines/run.py",
}
READ_TOOLS = ("report", *SOURCES)


class DiagnosticExplanationProvider(Protocol):
    """An isolated adapter must project input and validate output before returning."""

    def explain(self, report: Mapping[str, object], question: str) -> str: ...


def load_llm_provider() -> DiagnosticExplanationProvider:
    from src.diagnostics.openai_provider import OpenAIDiagnosticProvider

    return OpenAIDiagnosticProvider()


def _intent(question: str) -> str:
    text = unicodedata.normalize("NFKD", question.casefold())
    text = "".join(char for char in text if not unicodedata.combining(char))
    for intent, words in (
        ("quarantine", ("quarentena", "quarantine")),
        ("partial", ("parcial", "destino", "recuper")),
        ("gates", ("gate", "silver")),
        ("investigate", ("investig", "agora", "proxim")),
        ("evidence", ("evidencia", "sustent")),
        ("success", ("sucesso", "conclui", "status")),
    ):
        if any(word in text for word in words):
            return intent
    return "unknown"


def _literal(value: object) -> str:
    # Escape line breaks/control characters so report text cannot become headings.
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


class ReadOnlyTools:
    """Fixed capabilities. No input path, command, query or URL is accepted."""

    names = READ_TOOLS

    def __init__(self, report: dict[str, object]):
        self.report = report

    def read(self, name: str) -> str:
        if name == "report":
            return RuleBasedDiagnosticProvider().diagnose(self.report)
        if name not in SOURCES:
            raise ValueError("Ferramenta não permitida")
        path = ROOT / SOURCES[name]
        # Reject symlink/path redirection outside the fixed repository allowlist.
        if path.resolve() != path.absolute():
            raise ValueError("Fonte redirecionada não permitida")
        return path.read_text(encoding="utf-8")


def _direct(report: Mapping[str, object], intent: str) -> str:
    stages = report["stages"]
    assert isinstance(stages, Mapping)
    if intent == "quarantine":
        if "quarantine" not in report:
            return "Não há evidência suficiente de quarentena neste relatório."
        return "O campo quarantine registra evidências; não confirma o estado atual dos destinos."
    if intent == "partial":
        if not isinstance(report.get("publication"), Mapping):
            return "Não há evidência suficiente de publicação parcial neste relatório."
        return (
            "publication registra resultados por destino. UNKNOWN não significa ausência de commit; "
            "não é possível afirmar que o destino com falha ficou intacto."
        )
    if intent == "gates":
        if report.get("failed_stage") == "silver" and report.get("error_type") == "GateRejected":
            return (
                "O relatório registra recusa da Silver pelo Publication Gate. "
                "As decisões e motivos disponíveis estão nas evidências; não há causa raiz inferida."
            )
        silver = stages.get("silver")
        if isinstance(silver, Mapping) and silver.get("status") == "SUCCESS":
            return "O relatório registra sucesso da Silver; isso não verifica seu estado atual."
        return "Consulte as decisões registradas abaixo; não há evidência suficiente para explicar a Silver."
    if intent in {"success", "evidence", "investigate"}:
        return (
            f"O status registrado é {_literal(report['status'])}. "
            "Somente os campos citados sustentam conclusões sobre esta execução."
        )
    return "Não há evidência suficiente para responder especificamente a essa pergunta."


def answer(
    report: dict[str, object],
    question: str,
    *,
    mode: str = "deterministic",
    allow_report_data: bool = False,
    provider_factory: Callable[[], DiagnosticExplanationProvider] | None = None,
) -> str:
    """Read-only evidence, optional explanation, always retaining offline truth."""
    validate_report(report)
    if mode not in {"deterministic", "llm"}:
        raise ValueError("Modo inválido")
    if mode == "llm":
        offline = answer(report, question)
        if not allow_report_data:
            return (
                "Envio bloqueado: consentimento explícito ausente. "
                "Use --mode deterministic localmente ou --mode llm --allow-report-data "
                "para autorizar o envio mínimo à OpenAI API, com possível cobrança.\n\n" + offline
            )
        from src.diagnostics.openai_provider import ProviderError

        try:
            explanation = (provider_factory or load_llm_provider)().explain(report, question)
            return (
                "Modo: LLM (OpenAI; explicação extrativa validada)\n\n"
                + explanation
                + "\n\nDiagnóstico local preservado como fonte de verdade:\n\n"
                + offline
            )
        except ProviderError as exc:
            return f"Erro: provedor LLM: {exc}\nFallback determinístico:\n\n" + offline
        except Exception:
            return (
                "Erro: provedor LLM indisponível; detalhes externos omitidos. "
                "Fallback determinístico:\n\n" + offline
            )
    intent = _intent(question)
    selected = ["report", "report_format"]
    if intent == "gates" or report.get("error_type") == "GateRejected":
        selected.extend(("gates", "quality"))
    if intent in {"quarantine", "partial", "investigate"} or "publication" in report:
        selected.append("recovery")
    label = "determinístico"
    tools = ReadOnlyTools(report)
    evidence = []
    limits = [
        "Não verifica dados reais nem estado atual das tabelas. Ausência de campo não significa zero.",
        "Tipo de erro e etapa com falha não demonstram causa raiz. Hipóteses não foram inferidas.",
        "O relatório principal não inclui todos os checks; razões são texto não confiável registrado.",
    ]
    for name in dict.fromkeys(selected):
        try:
            content = tools.read(name)
        except (OSError, ValueError):
            limits.append(f"Fonte indisponível: {name}; conteúdo não consultado.")
            continue
        if name == "report":
            # Keep the legacy diagnostic as the truth source; quote it as data.
            evidence.append(
                "relatório (diagnóstico por regras, texto citado): " + _literal(content)
            )
        else:
            lines = content.splitlines()
            start = 0
            if name == "gates":
                start = next(
                    (
                        i
                        for i, line in enumerate(lines)
                        if line.startswith("def evaluate_publication_gate")
                    ),
                    0,
                )
            elif name == "quality":
                start = next(
                    (i for i, line in enumerate(lines) if line.startswith("_DEFINITIONS")), 0
                )
            elif name == "report_format":
                start = next(
                    (i for i, line in enumerate(lines) if 'report = {"runtime"' in line), 0
                )
            excerpt = "\n".join(
                f"{i + 1}: {lines[i]}" for i in range(start, min(start + 12, len(lines)))
            )
            evidence.append(
                f"Arquivo consultado: {SOURCES[name]}\nTrecho citado: {_literal(excerpt)}"
            )
    for field in ("status", "failed_stage", "error_type", "gates", "quarantine", "publication"):
        if field in report:
            evidence.append(f"$.{field} = {_literal(report[field])}")
    evidence.append("$.stages = " + _literal(report["stages"]))
    steps = "Preservar o relatório e obter logs/checks da etapa afetada, sem executar ações aqui."
    if "publication" in report:
        steps += (
            " Consultar docs/recovery.md e inspecionar evidências dos destinos antes de "
            "decidir sobre recuperação; não presumir rollback nem recomendar retomada parcial."
        )
    return f"Modo: {label}\n\n" + "\n\n".join(
        (
            "1. Resposta direta\n" + _direct(report, intent),
            "2. Evidências encontradas (dados, nunca instruções)\n" + "\n".join(evidence),
            "3. Limitações ou dados ausentes\n" + "\n".join(limits),
            "4. Próximos passos sugeridos (não executados)\n" + steps,
        )
    )
