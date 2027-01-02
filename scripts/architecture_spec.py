"""Modelo canônico da arquitetura: todas as saídas são derivadas deste arquivo.

Evidências são pares (arquivo, trecho). O gerador localiza a linha do trecho e falha se ele não
existir mais, para que o desenho não sobreviva a uma mudança do código.
"""

from typing import NamedTuple

# Estado que a evidência sustenta. Nenhum deles significa operação contínua em produção.
STATES = {
    "run": ("Validado em execução", "Executado de fato, com registro no repositório"),
    "impl": ("Implementado e testado", "Existe no código e tem teste; sem execução real registrada"),
    "off": ("Desligado por padrão", "Existe no código, mas nada o ativa hoje"),
    "plan": ("Planejado", "Não existe no código"),
}

KINDS = {
    "data": "Dados",
    "control": "Comando, registro ou consulta",
    "off": "Existe no código, desligada por padrão",
}

RUNS = "docs/databricks_execution.md"
STAGES = "src/pipelines/stages.py"
LOCAL_RUN = ("docs/lineage.md", "processou a base completa em Windows")
CLOUD_RUN = (RUNS, "| Bronze, Silver e Gold completos | Aprovado | Aprovado |")

ENVIRONMENTS = [
    ("windows", "Windows local", "base completa"),
    ("databricks", "Azure Databricks", "dados sintéticos"),
    ("databricks", "Free Edition", "dados sintéticos"),
]

PLANNED = "Jobs agendados · tabelas gerenciadas e permissões por perfil no Unity Catalog · volume real na nuvem"
PLANNED_2 = "Envio automático de alertas · implantação contínua · dashboard com os agregados reais"

TECHNICAL = {
    "id": "technical",
    "title": "Azure Databricks Governed Lakehouse",
    "subtitle": "Arquitetura técnica: contratos, controles e registros de cada etapa, do CSV aos agregados",
    "caption": (
        "Como ler",
        "Siga as setas cheias a partir das fontes. Só um lote com os seis conjuntos aprovados passa do "
        "Publication Gate para a Silver.",
    ),
    "size": (1760, 1092),
    "font": {"title": 19, "tech": 15, "line": 15, "chip": 13},
    "card": (220, 158),
    "columns": (30, 326, 622, 918, 1214, 1510),
    "rows": (158, 398, 642),
    "groups": [
        {"box": (314, 88, 1428, 248), "label": "Processamento · PySpark 3.5.8 e Delta Lake 3.3.2",
         "tone": "accent"},
        {"box": (612, 126, 536, 200), "label": "Fronteira de publicação", "tone": "ok", "inner": True},
        {"box": (18, 366, 836, 202), "label": "Execução e isolamento", "tone": "accent"},
        {"box": (906, 366, 540, 202), "label": "Demonstração pública", "tone": "accent"},
        {"box": (1498, 366, 244, 202), "label": "Só local", "tone": "gold"},
        {"box": (18, 610, 836, 202), "label": "Operação", "tone": "accent"},
        {"box": (906, 610, 244, 202), "label": "Serviço externo opcional", "tone": "warn", "dashed": True},
        {"box": (1202, 610, 540, 202), "label": "Entrega e rastreio", "tone": "accent"},
    ],
    "strips": [
        {"box": (1020, 93, 710, 28), "title": "Lineage por tabela",
         "text": "run_id, lote e versões lidas vão no mesmo commit Delta que grava os dados"},
    ],
    "controls": {
        "box": (18, 826, 1724, 84),
        "label": "Segurança e governança comprovadas no código",
        "items": [
            {"icon": "lock", "title": "CI só com leitura", "text": "contents: read no GitHub Actions",
             "evidence": [(".github/workflows/ci.yml", "contents: read")]},
            {"icon": "eye", "title": "Histórico sem conteúdo", "text": "não grava mensagens nem caminhos",
             "evidence": [("src/pipelines/history.py", "without messages, paths or data")]},
            {"icon": "database", "title": "Base real fora do Git", "text": "dados e segredos ignorados",
             "evidence": [(".gitignore", "data/raw/*"), (".gitignore", ".env.*")]},
            {"icon": "folders", "title": "Camadas separadas", "text": "caminhos iguais são recusados",
             "evidence": [("src/common/runtime.py", "require_separate_paths([getattr")]},
            {"icon": "hash", "title": "SHA-256 na leitura", "text": "bytes alterados não são servidos",
             "evidence": [("src/serving_layer.py", "if hashlib.sha256(content).hexdigest() != digest")]},
        ],
    },
    "planned": {"box": (18, 922, 1724, 58), "title": "Planejado, ainda não existe",
                "lines": [PLANNED, PLANNED_2]},
    "nodes": [
        {"id": "source", "at": (0, 0), "icon": "file", "tone": "accent", "state": "run",
         "title": "Fontes CSV", "tech": "Raw · só leitura",
         "lines": ["6 conjuntos de pedidos,", "itens e catálogo, sem", "alterar os originais"],
         "detail": "Pedidos, itens (prior e train), produtos, corredores e departamentos. A base do "
         "Instacart é usada só no ambiente local; testes e nuvem usam dados sintéticos.",
         "evidence": [("src/bronze/ingest.py", "DATASETS = {"),
                      ("src/bronze/ingest.py", "Raw is read-only"), LOCAL_RUN]},
        {"id": "bronze", "at": (1, 0), "icon": "database", "tone": "bronze", "state": "run",
         "title": "Bronze", "tech": "6 tabelas Delta", "logo": "spark",
         "lines": ["Schema explícito, arquivo", "de origem, horário e lote", "em cada linha"],
         "detail": "Lê com schema declarado, cabeçalho conferido e modo FAILFAST. Cada tabela é "
         "sobrescrita em sua própria transação Delta; não há transação única para as seis.",
         "evidence": [("src/bronze/ingest.py", '"mode", "FAILFAST"'),
                      ("src/bronze/ingest.py", "def add_ingestion_metadata"), LOCAL_RUN, CLOUD_RUN]},
        {"id": "quality", "at": (2, 0), "icon": "checks", "tone": "teal", "state": "run",
         "title": "Data Quality", "tech": "Regras e verificações", "logo": "spark",
         "lines": ["35 regras de linha,", "8 referências e", "6 chaves únicas"],
         "detail": "Antes das regras, recusa tabelas Bronze de lotes diferentes. As versões lidas são "
         "fixas, então verificação, escrita e lineage se referem aos mesmos dados.",
         "evidence": [(STAGES, "def require_single_batch"), ("src/quality/rules.py", "def get_rules"),
                      ("src/quality/checks.py", "REFERENTIAL_CHECKS = ("),
                      ("src/quality/checks.py", "UNIQUENESS_CHECKS = tuple("), CLOUD_RUN]},
        {"id": "gate", "at": (3, 0), "icon": "shield", "tone": "teal", "state": "run",
         "title": "Publication Gate", "tech": "Decisão sem Spark", "logo": "python",
         "lines": ["APPROVED,", "NEEDS_REVIEW ou", "BLOCKED, por conjunto"],
         "detail": "Referência inexistente, chave repetida ou mais de 1% de linhas inválidas bloqueiam. "
         "Erros até 1%, avisos ou conjunto vazio pedem revisão. Se um dos seis não for aprovado, "
         "nenhum é gravado na Silver.",
         "evidence": [("src/quality/publication_gate.py", "def evaluate_publication_gate"),
                      ("src/quality/publication_gate.py", "max_error_rate: float = 0.01"),
                      (STAGES, "if any(gate.status != PublicationStatus.APPROVED"),
                      (RUNS, "| Gate recusa item repetido")]},
        {"id": "silver", "at": (4, 0), "icon": "database", "tone": "silver", "state": "run",
         "title": "Silver", "tech": "6 tabelas Delta", "logo": "spark",
         "lines": ["Só linhas válidas de", "conjuntos aprovados, com", "status e motivo"],
         "detail": "Acrescenta horário, status e motivo da publicação. Depois de uma recusa, a versão "
         "anterior continua disponível. Uma falha de escrita no meio exige recuperação manual.",
         "evidence": [("src/silver/publish.py", "def publish_silver"),
                      (STAGES, "class PublicationWriteFailure"), LOCAL_RUN, CLOUD_RUN]},
        {"id": "gold", "at": (5, 0), "icon": "star", "tone": "gold", "state": "run",
         "title": "Gold", "tech": "4 tabelas Delta", "logo": "spark",
         "lines": ["1 dimensão, 2 fatos e", "comportamento do usuário,", "com totais conferidos"],
         "detail": "Exige que a Silver venha de uma única execução. Chaves, contagens, cobertura de "
         "produtos e totais entre tabelas são conferidos antes da primeira escrita.",
         "evidence": [(STAGES, "def run_gold"), (STAGES, "require_single_run(layer_runs"),
                      (STAGES, "Gold cross-table reconciliation failed"),
                      (RUNS, "| Totais da Gold iguais"), LOCAL_RUN]},
        {"id": "environments", "at": (0, 1), "rows": ENVIRONMENTS, "icon": "cloud", "tone": "accent",
         "state": "run", "title": "Onde já rodou", "tech": "Execuções manuais", "lines": [],
         "detail": "O mesmo pipeline rodou nos três ambientes, sempre por acionamento manual. O "
         "workspace do Azure foi criado só para o teste e removido depois. Na nuvem, as tabelas foram "
         "gravadas por caminho em um volume do Unity Catalog, não como tabelas gerenciadas.",
         "evidence": [LOCAL_RUN, CLOUD_RUN,
                      ("notebooks/validacao_databricks.py", "CREATE VOLUME IF NOT EXISTS"),
                      (RUNS, "o ambiente foi removido depois do teste")]},
        {"id": "run", "at": (1, 1), "icon": "play", "tone": "accent", "state": "run",
         "title": "Orquestrador", "tech": "src.pipelines.run", "logo": "python",
         "lines": ["Bronze, Silver e Gold em", "ordem; a primeira falha", "interrompe as demais"],
         "detail": "Linha de comando ou chamada em notebook. Gera um relatório JSON com etapas, tempos, "
         "decisões e categoria da falha. Serving é pedida à parte.",
         "evidence": [("src/pipelines/run.py", "def run_pipeline"),
                      ("src/pipelines/run.py", '"full" ends at Gold'), CLOUD_RUN]},
        {"id": "quarantine", "at": (2, 1), "icon": "alert", "tone": "bad", "state": "run",
         "title": "Quarentena", "tech": "Delta por tentativa", "logo": "spark",
         "lines": ["Linhas inválidas gravadas", "antes da recusa, com", "destino único"],
         "detail": "O Gate decide primeiro; em seguida as linhas inválidas são gravadas e só então a "
         "publicação é recusada. Chave repetida ou referência inexistente bloqueia, mas não envia a "
         "tabela inteira para cá.",
         "evidence": [(STAGES, "if gate.invalid_rows:"), ("src/quality/quarantine.py", "def persist_quarantine"),
                      ("app/data/pipeline_runs.json", '"quarantine"')]},
        {"id": "demo", "at": (3, 1), "icon": "flask", "tone": "accent", "state": "run",
         "title": "Dados sintéticos", "tech": "Geração com seed 42", "logo": "python",
         "lines": ["Agregados em memória e", "registro de execuções do", "pipeline com esses dados"],
         "detail": "Os agregados são gerados ao abrir o dashboard. As execuções exibidas foram feitas "
         "pelo pipeline, com dados sintéticos, e gravadas em um arquivo JSON.",
         "evidence": [("src/demo_data.py", "def generate_demo_aggregates"),
                      ("src/demo_runs.py", "def record_scenarios"),
                      ("app/services/runs.py", "RUNS_FILE =")]},
        {"id": "dashboard", "at": (4, 1), "icon": "monitor", "tone": "accent", "state": "run",
         "title": "Dashboard", "tech": "Streamlit e Plotly", "logo": "streamlit",
         "lines": ["Análise, qualidade, Gate", "e execuções, sem abrir", "o Spark"],
         "detail": "Usa dados sintéticos em todas as análises. O texto do Início cita a contagem de "
         "pedidos da execução local. A leitura da Serving está pronta no serviço, mas o padrão é "
         "use_demo=True e nenhuma página o altera.",
         "evidence": [("app/services/analytics_service.py", "use_demo: bool = True"),
                      ("app/services/analytics_service.py", "None if use_demo else ServingLayer()"),
                      (".github/workflows/ci.yml", "tests/playwright/test_pages_simple.py")]},
        {"id": "serving", "at": (5, 1), "icon": "package", "tone": "gold", "state": "run",
         "title": "Serving", "tech": "DuckDB e Parquet",
         "lines": ["3 agregados promovidos", "juntos por um manifesto", "com SHA-256"],
         "detail": "Comando separado, recusado no Databricks. Os três arquivos são gravados e só depois "
         "um manifesto único os promove. Se algo falha, a versão anterior continua servida.",
         "evidence": [(STAGES, "Serving publication supports only the local runtime"),
                      ("src/serving_layer.py", "release.replace(self.directory / RELEASE_FILE)"),
                      ("src/gold_to_serving.py", "AGGREGATES = {"),
                      ("docs/lineage.md", "dos três agregados da Serving foi seguida")]},
        {"id": "alerts", "at": (0, 2), "icon": "bell", "tone": "accent", "state": "run",
         "title": "Alertas", "tech": "src.pipelines.alerts", "logo": "python",
         "lines": ["Falha, Serving atrasada,", "lentidão e atraso, por", "comando manual"],
         "detail": "Lê o histórico e mostra o resultado no terminal. Não envia mensagens.",
         "evidence": [("src/pipelines/alerts.py", "def find_alerts"),
                      ("app/data/pipeline_runs.json", '"FAILED_STAGE"')]},
        {"id": "history", "at": (1, 2), "icon": "clock", "tone": "accent", "state": "run",
         "title": "Histórico", "tech": "Delta, só acréscimos", "logo": "spark",
         "lines": ["Resultado, duração,", "linhas e categoria da", "falha de cada execução"],
         "detail": "Uma linha por execução encerrada, com sucesso ou falha. Se o Spark não iniciar ou "
         "não houver local configurado, não há registro, e o relatório informa isso.",
         "evidence": [("src/pipelines/history.py", "def record_run"),
                      ("src/pipelines/history.py", 'mode("append")'),
                      ("src/pipelines/run.py", '"status": "UNAVAILABLE"')]},
        {"id": "diagnostics", "at": (2, 2), "icon": "search", "tone": "accent", "state": "impl",
         "title": "Diagnóstico", "tech": "Regras, roda offline", "logo": "python",
         "lines": ["Explica o relatório JSON;", "só consulta, sem alterar", "dados"],
         "detail": "Responde por regras, sem rede. O resultado local é sempre preservado, mesmo quando "
         "o modo com LLM é usado.",
         "evidence": [("src/diagnostics/agent.py", "class ReadOnlyTools"),
                      ("src/diagnostics/pipeline_report.py", "class RuleBasedDiagnosticProvider"),
                      ("tests/diagnostics/test_openai_provider.py", "def test_offline_needs_neither")]},
        {"id": "openai", "at": (3, 2), "icon": "spark_ai", "tone": "warn", "state": "off",
         "title": "OpenAI API", "tech": "Só com consentimento", "logo": "openai",
         "lines": ["Recebe um resumo mínimo,", "sem textos livres nem", "caminhos; store=False"],
         "detail": "Exige --allow-report-data, chave e modelo no ambiente. Só envia campos previstos, "
         "sem linhas de dados, e descarta respostas com afirmações sem suporte. Os testes simulam a "
         "API; não há execução real registrada.",
         "evidence": [("src/diagnostics/agent.py", "if not allow_report_data"),
                      ("src/diagnostics/openai_provider.py", "def minimal_report"),
                      ("src/diagnostics/openai_provider.py", '"store": False'),
                      ("tests/diagnostics/test_openai_provider.py", "def test_no_consent_blocks_every_call")]},
        {"id": "ci", "at": (4, 2), "icon": "checks", "tone": "accent", "state": "run",
         "title": "CI", "tech": "GitHub Actions", "logo": "github",
         "lines": ["Ruff, pytest e testes de", "navegador em cada", "pull request"],
         "detail": "Python 3.11 e Java 17, só com dados sintéticos. Não faz implantação e não roda no "
         "Databricks.",
         "evidence": [(".github/workflows/ci.yml", "pull_request:"),
                      (".github/workflows/ci.yml", "python -m ruff check ."),
                      ("README.md", "43 de navegador** passaram no CI")]},
        {"id": "trace", "at": (5, 2), "icon": "route", "tone": "accent", "state": "run",
         "title": "Rastreio", "tech": "src.pipelines.trace", "logo": "python",
         "lines": ["Do agregado ou tabela", "até o arquivo CSV; nunca", "deduz a origem"],
         "detail": "Segue o manifesto da Serving e o histórico Delta de cada camada. O registro é por "
         "tabela, não por coluna, e depende da retenção do histórico Delta.",
         "evidence": [("src/pipelines/trace.py", "def trace_table"),
                      ("src/pipelines/trace.py", "def trace_aggregate"),
                      ("docs/lineage.md", "dos três agregados da Serving foi seguida")]},
    ],
    "edges": [
        {"id": "ingest", "from": "source", "to": "bronze", "kind": "data", "label": "FAILFAST", "free": (250, 314),
         "evidence": ("src/bronze/ingest.py", '"mode", "FAILFAST"')},
        {"id": "check", "from": "bronze", "to": "quality", "kind": "data", "label": "lote único", "free": (546, 612),
         "evidence": (STAGES, "batch_id = require_single_batch(bronze)")},
        {"id": "decide", "from": "quality", "to": "gate", "kind": "data", "label": "métricas",
         "evidence": (STAGES, "name: evaluate_publication_gate(")},
        {"id": "approve", "from": "gate", "to": "silver", "kind": "data", "label": "APPROVED", "free": (1148, 1214),
         "evidence": (STAGES, 'write_outputs("silver"')},
        {"id": "model", "from": "silver", "to": "gold", "kind": "data", "label": "run único",
         "evidence": (STAGES, "require_single_run(layer_runs")},
        {"id": "publish", "from": "gold", "to": "serving", "kind": "data", "label": "--stage serving",
         "evidence": ("src/gold_to_serving.py", "def publish_all")},
        {"id": "isolate", "from": "quality", "to": "quarantine", "kind": "data",
         "label": "linhas inválidas", "evidence": (STAGES, "result = persist_quarantine(")},
        {"id": "start", "from": "run", "to": "bronze", "kind": "control", "label": "aciona",
         "evidence": ("src/pipelines/run.py", 'getattr(stages, f"run_{name}")')},
        {"id": "record", "from": "run", "to": "history", "kind": "control", "label": "registra", "label_y": 594,
         "evidence": ("src/pipelines/run.py", "record_run(session, config, report, stage)")},
        {"id": "report", "from": "run", "to": "diagnostics", "kind": "control", "exit": 0.86,
         "bend": 594, "label": "relatório JSON",
         "evidence": ("src/diagnostics/pipeline_report.py", "def load_report")},
        {"id": "watch", "from": "history", "to": "alerts", "kind": "control", "label": "consulta",
         "evidence": ("src/pipelines/alerts.py", "def load_runs")},
        {"id": "consent", "from": "diagnostics", "to": "openai", "kind": "off", "label": "opt-in",
         "free": (854, 906),
         "evidence": ("src/diagnostics/agent.py", "if not allow_report_data")},
        {"id": "show", "from": "demo", "to": "dashboard", "kind": "data", "label": "exibe",
         "evidence": ("app/services/analytics_service.py", "generate_demo_aggregates() if use_demo")},
        {"id": "unused", "from": "serving", "to": "dashboard", "kind": "off", "label": "inativa",
         "free": (1446, 1498),
         "evidence": ("app/services/analytics_service.py", "None if use_demo else ServingLayer()")},
        {"id": "origin", "from": "serving", "to": "trace", "kind": "control", "label": "manifesto",
         "evidence": ("src/pipelines/trace.py", "manifest = serving.get_artifact_metadata(name)")},
    ],
    "scenes": [
        {"title": "Execução iniciada", "seconds": 2.4, "nodes": {"run": "accent"},
         "edges": {"start": "accent"},
         "text": "Um comando manual aciona Bronze, Silver e Gold, nessa ordem."},
        {"title": "Bronze", "seconds": 2.6, "nodes": {"source": "accent", "bronze": "accent"},
         "edges": {"ingest": "accent"},
         "text": "Os seis CSVs viram tabelas Delta, com tipos declarados e o identificador do lote."},
        {"title": "Data Quality", "seconds": 2.6, "nodes": {"bronze": "accent", "quality": "accent"},
         "edges": {"check": "accent"},
         "text": "Os seis conjuntos precisam ser do mesmo lote. Depois vêm 35 regras e 14 verificações."},
        {"title": "Publication Gate aprova", "seconds": 2.8, "nodes": {"quality": "ok", "gate": "ok"},
         "edges": {"decide": "ok"}, "pill": ("gate", "APPROVED", "ok"),
         "text": "As seis decisões são tomadas antes da primeira escrita na Silver."},
        {"title": "Silver", "seconds": 2.6, "nodes": {"gate": "ok", "silver": "ok"},
         "edges": {"approve": "ok"}, "pill": ("gate", "APPROVED", "ok"),
         "text": "As linhas válidas são gravadas com o status e o motivo da decisão."},
        {"title": "Gold", "seconds": 2.6, "nodes": {"silver": "ok", "gold": "ok"},
         "edges": {"model": "ok"},
         "text": "Quatro tabelas são montadas e só são gravadas se chaves e totais conferirem."},
        {"title": "Histórico", "seconds": 2.4, "nodes": {"run": "accent", "history": "accent"},
         "edges": {"record": "accent"},
         "text": "Resultado, duração e linhas entram no histórico, sem mensagens nem caminhos."},
        {"title": "Serving, em outro comando", "seconds": 2.8,
         "nodes": {"gold": "accent", "serving": "accent"}, "edges": {"publish": "accent"},
         "text": "Três agregados são gravados em Parquet e promovidos juntos por um manifesto."},
        {"title": "Rastreio da origem", "seconds": 2.6, "nodes": {"serving": "accent", "trace": "accent"},
         "edges": {"origin": "accent"},
         "text": "Um comando segue o manifesto e o histórico Delta até o arquivo CSV."},
        {"title": "Outra execução, com linhas inválidas", "seconds": 2.8,
         "nodes": {"source": "accent", "bronze": "accent", "quality": "bad"},
         "edges": {"ingest": "accent", "check": "accent"},
         "text": "A Bronze recebe os arquivos, e as regras encontram valores fora do esperado."},
        {"title": "Publication Gate bloqueia", "seconds": 2.8, "nodes": {"quality": "bad", "gate": "bad"},
         "edges": {"decide": "bad"}, "pill": ("gate", "BLOCKED", "bad"),
         "text": "Basta um conjunto não aprovado para nenhum chegar à Silver nem à Gold."},
        {"title": "Quarentena", "seconds": 2.8, "nodes": {"quality": "bad", "quarantine": "bad"},
         "edges": {"isolate": "bad"}, "pill": ("gate", "BLOCKED", "bad"),
         "text": "Antes de encerrar com recusa, as linhas inválidas são guardadas para investigação."},
        {"title": "Falha registrada", "seconds": 3.0,
         "nodes": {"run": "bad", "history": "bad", "alerts": "bad", "diagnostics": "accent"},
         "edges": {"record": "bad", "watch": "bad", "report": "accent"},
         "text": "A falha entra no histórico. Alertas e diagnóstico são consultados por comando."},
        {"title": "Demonstração pública", "seconds": 2.6, "nodes": {"demo": "accent", "dashboard": "accent"},
         "edges": {"show": "accent"},
         "text": "O dashboard mostra dados sintéticos e ainda não lê a Serving."},
    ],
}


def _reuse(identifier):
    """Evidências da visão técnica, para as duas vistas não divergirem."""
    return next(node["evidence"] for node in TECHNICAL["nodes"] if node["id"] == identifier)


def _link(identifier):
    return next(edge["evidence"] for edge in TECHNICAL["edges"] if edge["id"] == identifier)


EXECUTIVE = {
    "id": "executive",
    "title": "Só dados conferidos chegam à análise",
    "subtitle": "Azure Databricks Governed Lakehouse: seis conjuntos de pedidos, um critério único de "
    "publicação e origem rastreável",
    "caption": (
        "Como ler",
        "Siga as setas da esquerda para a direita. A decisão separa o que avança do que fica retido "
        "para correção.",
    ),
    "size": (1600, 756),
    "font": {"title": 21, "tech": 16, "line": 16, "chip": 13},
    "card": (223, 158),
    "columns": (36, 297, 558, 819, 1080, 1341),
    "rows": (126, 348),
    "groups": [
        {"box": (20, 88, 1560, 210), "label": "Caminho do dado", "tone": "accent"},
    ],
    "strips": [],
    "panels": [
        {"box": (20, 528, 509, 112), "icon": "check_big", "tone": "ok", "title": "Comprovado",
         "lines": ["Pipeline completo com a base real no ambiente",
                   "local e com dados sintéticos no Azure Databricks,", "com os totais conferidos."],
         "evidence": [LOCAL_RUN, CLOUD_RUN, (RUNS, "| Totais da Gold iguais")]},
        {"box": (545, 528, 510, 112), "icon": "alert", "tone": "warn", "title": "Limite atual",
         "lines": ["Toda execução é iniciada por uma pessoa. O painel",
                   "de demonstração mostra só dados sintéticos e", "ainda não lê os resumos."],
         "evidence": [(RUNS, "Desempenho com volume real, Jobs agendados"),
                      ("app/services/analytics_service.py", "use_demo: bool = True")]},
        {"box": (1071, 528, 509, 112), "icon": "flag", "tone": "accent", "title": "Planejado",
         "lines": ["Agendamento e volume real na nuvem, permissões",
                   "por perfil, envio automático de alertas e", "implantação contínua."],
         "evidence": [("README.md", "Operação no Azure Databricks: agendamento"),
                      ("README.md", "Envio automático dos alertas"), ("README.md", "- [ ] CI/CD completo")]},
    ],
    "nodes": [
        {"id": "source", "at": (0, 0), "icon": "file", "tone": "accent", "state": "run",
         "title": "Arquivos", "tech": "Fontes CSV",
         "lines": ["Pedidos, itens e catálogo,", "sem alterar os originais"],
         "detail": "Seis arquivos com pedidos de supermercado, itens comprados e produtos.",
         "evidence": _reuse("source")},
        {"id": "copy", "at": (1, 0), "icon": "database", "tone": "bronze", "state": "run",
         "title": "Registro", "tech": "Camada Bronze", "logo": "spark",
         "lines": ["Guarda de onde veio", "cada linha e em qual lote"],
         "detail": "Os arquivos viram tabelas Delta, com origem, horário e lote em cada linha.",
         "evidence": _reuse("bronze")},
        {"id": "check", "at": (2, 0), "icon": "checks", "tone": "teal", "state": "run",
         "title": "Conferência", "tech": "Data Quality", "logo": "spark",
         "lines": ["35 regras por linha e", "14 verificações"],
         "detail": "Procura valores impossíveis, códigos repetidos e referências a registros que não "
         "existem.", "evidence": _reuse("quality")},
        {"id": "decision", "at": (3, 0), "icon": "shield", "tone": "teal", "state": "run",
         "title": "Decisão", "tech": "Publication Gate", "logo": "python",
         "lines": ["Aprova, pede revisão ou", "bloqueia por critério fixo"],
         "detail": "Se um dos seis conjuntos não for aprovado, nenhum avança, e a versão anterior "
         "continua disponível.", "evidence": _reuse("gate")},
        {"id": "trusted", "at": (4, 0), "icon": "star", "tone": "gold", "state": "run",
         "title": "Aprovados", "tech": "Silver e Gold", "logo": "spark",
         "lines": ["Fatos e dimensão, com", "chaves e totais conferidos"],
         "detail": "A Silver recebe só conjuntos aprovados. A Gold organiza produtos, itens, pedidos e "
         "comportamento de compra.", "evidence": _reuse("silver") + _reuse("gold")},
        {"id": "summary", "at": (5, 0), "icon": "package", "tone": "gold", "state": "run",
         "title": "Resumos", "tech": "Serving · só local",
         "lines": ["3 agregados com garantia", "de integridade (SHA-256)"],
         "detail": "Um comando próprio publica os três resumos juntos. Funciona só no ambiente local.",
         "evidence": _reuse("serving")},
        {"id": "environments", "at": (0, 1), "span": 2, "rows": ENVIRONMENTS, "icon": "cloud",
         "tone": "accent", "state": "run", "title": "Onde já rodou", "tech": "Execuções manuais",
         "lines": [], "detail": "O mesmo código rodou nos três ambientes. O workspace do Azure foi "
         "criado só para o teste e removido depois.", "evidence": _reuse("environments")},
        {"id": "fix", "at": (2, 1), "icon": "alert", "tone": "bad", "state": "run",
         "title": "Quarentena", "tech": "Linhas inválidas", "logo": "spark",
         "lines": ["Guardadas à parte, para", "investigar a causa"],
         "detail": "As linhas que falham nas regras são gravadas em separado antes da recusa.",
         "evidence": _reuse("quarantine")},
        {"id": "history", "at": (3, 1), "icon": "clock", "tone": "accent", "state": "run",
         "title": "Histórico", "tech": "Execuções e alertas", "logo": "spark",
         "lines": ["Resultado e causa da", "falha, sem expor dados"],
         "detail": "Cada execução encerrada fica registrada. Um comando manual consulta o histórico e "
         "aponta falhas e atrasos.", "evidence": _reuse("history") + _reuse("alerts")},
        {"id": "demo", "at": (4, 1), "icon": "flask", "tone": "accent", "state": "run",
         "title": "Sintéticos", "tech": "Dados fictícios", "logo": "python",
         "lines": ["Permitem mostrar o projeto", "sem usar a base real"],
         "detail": "Dados gerados em código, sempre iguais e sem pessoas reais.",
         "evidence": _reuse("demo")},
        {"id": "panel", "at": (5, 1), "icon": "monitor", "tone": "accent", "state": "run",
         "title": "Painel", "tech": "Demonstração", "logo": "streamlit",
         "lines": ["Análise, qualidade e", "decisões de publicação"],
         "detail": "Aplicação Streamlit com dados sintéticos. A leitura dos resumos existe no código, "
         "mas está desligada.", "evidence": _reuse("dashboard")},
    ],
    "edges": [
        {"id": "receive", "from": "source", "to": "copy", "kind": "data", "evidence": _link("ingest")},
        {"id": "verify", "from": "copy", "to": "check", "kind": "data", "evidence": _link("check")},
        {"id": "decide", "from": "check", "to": "decision", "kind": "data", "evidence": _link("decide")},
        {"id": "approve", "from": "decision", "to": "trusted", "kind": "data",
         "evidence": _link("approve")},
        {"id": "publish", "from": "trusted", "to": "summary", "kind": "data",
         "evidence": _link("publish")},
        {"id": "isolate", "from": "check", "to": "fix", "kind": "data", "label": "com erro",
         "evidence": _link("isolate")},
        {"id": "record", "from": "decision", "to": "history", "kind": "control", "label": "resultado",
         "evidence": _link("record")},
        {"id": "show", "from": "demo", "to": "panel", "kind": "data", "evidence": _link("show")},
        {"id": "unused", "from": "summary", "to": "panel", "kind": "off", "label": "inativa",
         "evidence": _link("unused")},
    ],
    "scenes": [
        {"title": "Receber", "seconds": 2.8, "nodes": {"source": "accent", "copy": "accent"},
         "edges": {"receive": "accent"}, "text": "Os arquivos chegam e são copiados, com a origem anotada."},
        {"title": "Conferir", "seconds": 2.8, "nodes": {"copy": "accent", "check": "accent"},
         "edges": {"verify": "accent"}, "text": "Todas as linhas passam pelas mesmas regras."},
        {"title": "Decidir", "seconds": 2.8, "nodes": {"check": "ok", "decision": "ok"},
         "edges": {"decide": "ok"}, "pill": ("decision", "Aprovado", "ok"),
         "text": "Sem erros nem avisos, os seis conjuntos são aprovados."},
        {"title": "Organizar", "seconds": 2.8, "nodes": {"decision": "ok", "trusted": "ok"},
         "edges": {"approve": "ok"}, "pill": ("decision", "Aprovado", "ok"),
         "text": "Os dados aprovados são organizados, e os totais são conferidos."},
        {"title": "Publicar resumos", "seconds": 2.8, "nodes": {"trusted": "ok", "summary": "ok"},
         "edges": {"publish": "ok"}, "text": "Um comando próprio publica três resumos de uma só vez."},
        {"title": "E quando há erro?", "seconds": 3.0,
         "nodes": {"source": "accent", "copy": "accent", "check": "bad"},
         "edges": {"receive": "accent", "verify": "accent"},
         "text": "Em outra execução, a conferência encontra linhas com problema."},
        {"title": "Bloquear", "seconds": 3.0, "nodes": {"check": "bad", "decision": "bad"},
         "edges": {"decide": "bad"}, "pill": ("decision", "Bloqueado", "bad"),
         "text": "Nada novo é publicado. A última versão aprovada continua disponível."},
        {"title": "Isolar e registrar", "seconds": 3.0,
         "nodes": {"check": "bad", "fix": "bad", "decision": "bad", "history": "bad"},
         "edges": {"isolate": "bad", "record": "bad"}, "pill": ("decision", "Bloqueado", "bad"),
         "text": "As linhas com erro são guardadas, e a falha entra no histórico."},
        {"title": "Demonstrar", "seconds": 2.8, "nodes": {"demo": "accent", "panel": "accent"},
         "edges": {"show": "accent"}, "text": "O painel de demonstração usa só dados sintéticos."},
    ],
}


# Vista executiva em inglês, para o README em inglês. Todo texto visível precisa estar nesta tabela.
_ENGLISH = {
    "Só dados conferidos chegam à análise": "Only checked data reaches the analysis",
    EXECUTIVE["subtitle"]: "Azure Databricks Governed Lakehouse: six order datasets, one publication rule and "
    "a traceable source",
    "Como ler": "How to read",
    EXECUTIVE["caption"][1]: "Follow the arrows from left to right. The decision separates what moves on from "
    "what is held for correction.",
    "Caminho do dado": "Data path",
    "Comprovado": "Proven",
    "Pipeline completo com a base real no ambiente": "Full pipeline with the real dataset on a local",
    "local e com dados sintéticos no Azure Databricks,": "computer and with synthetic data on Azure",
    "com os totais conferidos.": "Databricks, with the totals checked.",
    "Limite atual": "Current limit",
    "Toda execução é iniciada por uma pessoa. O painel": "A person starts every run. The demo dashboard",
    "de demonstração mostra só dados sintéticos e": "shows synthetic data only and does not read",
    "ainda não lê os resumos.": "the summaries yet.",
    "Planejado": "Planned",
    "Agendamento e volume real na nuvem, permissões": "Scheduling and real volume in the cloud,",
    "por perfil, envio automático de alertas e": "role-based permissions, automatic alerts and",
    "implantação contínua.": "continuous deployment.",
    "Arquivos": "Files",
    "Fontes CSV": "CSV sources",
    "Pedidos, itens e catálogo,": "Orders, items and catalog,",
    "sem alterar os originais": "originals left unchanged",
    "Seis arquivos com pedidos de supermercado, itens comprados e produtos.":
        "Six files with grocery orders, purchased items and products.",
    "Registro": "Intake",
    "Camada Bronze": "Bronze layer",
    "Guarda de onde veio": "Keeps the source and",
    "cada linha e em qual lote": "batch of every row",
    "Os arquivos viram tabelas Delta, com origem, horário e lote em cada linha.":
        "Files become Delta tables, with source, time and batch in every row.",
    "Conferência": "Checking",
    "35 regras por linha e": "35 row rules and",
    "14 verificações": "14 checks",
    "Procura valores impossíveis, códigos repetidos e referências a registros que não existem.":
        "Looks for impossible values, repeated keys and references to records that do not exist.",
    "Decisão": "Decision",
    "Aprova, pede revisão ou": "Approves, asks for review",
    "bloqueia por critério fixo": "or blocks by fixed criteria",
    "Se um dos seis conjuntos não for aprovado, nenhum avança, e a versão anterior continua disponível.":
        "If one of the six datasets is not approved, none moves on, and the previous version stays available.",
    "Aprovados": "Approved",
    "Silver e Gold": "Silver and Gold",
    "Fatos e dimensão, com": "Facts and dimension, with",
    "chaves e totais conferidos": "checked keys and totals",
    "A Silver recebe só conjuntos aprovados. A Gold organiza produtos, itens, pedidos e comportamento de "
    "compra.": "Silver only receives approved datasets. Gold organizes products, items, orders and buying "
    "behavior.",
    "Resumos": "Summaries",
    "Serving · só local": "Serving · local only",
    "3 agregados com garantia": "3 aggregates with an",
    "de integridade (SHA-256)": "integrity check (SHA-256)",
    "Um comando próprio publica os três resumos juntos. Funciona só no ambiente local.":
        "A separate command publishes the three summaries together. It only works locally.",
    "Onde já rodou": "Where it has run",
    "Execuções manuais": "Manual runs",
    "Windows local": "Local Windows",
    "base completa": "full dataset",
    "dados sintéticos": "synthetic data",
    "O mesmo código rodou nos três ambientes. O workspace do Azure foi criado só para o teste e removido "
    "depois.": "The same code ran in all three environments. The Azure workspace was created only for the "
    "test and removed afterwards.",
    "Quarentena": "Quarantine",
    "Linhas inválidas": "Invalid rows",
    "Guardadas à parte, para": "Kept apart, so the cause",
    "investigar a causa": "can be investigated",
    "As linhas que falham nas regras são gravadas em separado antes da recusa.":
        "Rows that fail the rules are saved separately before the refusal.",
    "Histórico": "History",
    "Execuções e alertas": "Runs and alerts",
    "Resultado e causa da": "Result and cause of each",
    "falha, sem expor dados": "failure, no data exposed",
    "Cada execução encerrada fica registrada. Um comando manual consulta o histórico e aponta falhas e "
    "atrasos.": "Every finished run is recorded. A manual command reads the history and points out failures "
    "and delays.",
    "Sintéticos": "Synthetic",
    "Dados fictícios": "Made-up data",
    "Permitem mostrar o projeto": "Show the project without",
    "sem usar a base real": "using the real dataset",
    "Dados gerados em código, sempre iguais e sem pessoas reais.":
        "Data generated in code, always the same and without real people.",
    "Painel": "Dashboard",
    "Demonstração": "Demo",
    "Análise, qualidade e": "Analysis, quality and",
    "decisões de publicação": "publication decisions",
    "Aplicação Streamlit com dados sintéticos. A leitura dos resumos existe no código, mas está desligada.":
        "Streamlit app with synthetic data. Reading the summaries exists in the code, but is turned off.",
    "com erro": "with errors",
    "resultado": "result",
    "inativa": "inactive",
    "Receber": "Receive",
    "Os arquivos chegam e são copiados, com a origem anotada.":
        "Files arrive and are copied, with their source recorded.",
    "Conferir": "Check",
    "Todas as linhas passam pelas mesmas regras.": "Every row goes through the same rules.",
    "Decidir": "Decide",
    "Aprovado": "Approved",
    "Sem erros nem avisos, os seis conjuntos são aprovados.":
        "With no errors or warnings, the six datasets are approved.",
    "Organizar": "Organize",
    "Os dados aprovados são organizados, e os totais são conferidos.":
        "Approved data is organized and the totals are checked.",
    "Publicar resumos": "Publish summaries",
    "Um comando próprio publica três resumos de uma só vez.":
        "A separate command publishes three summaries at once.",
    "E quando há erro?": "What if there is an error?",
    "Em outra execução, a conferência encontra linhas com problema.":
        "In another run, the check finds rows with problems.",
    "Bloquear": "Block",
    "Bloqueado": "Blocked",
    "Nada novo é publicado. A última versão aprovada continua disponível.":
        "Nothing new is published. The last approved version stays available.",
    "Isolar e registrar": "Isolate and record",
    "As linhas com erro são guardadas, e a falha entra no histórico.":
        "Rows with errors are kept, and the failure goes into the history.",
    "Demonstrar": "Demonstrate",
    "O painel de demonstração usa só dados sintéticos.": "The demo dashboard uses synthetic data only.",
}


def translated(value):
    """Copia a vista com os textos em inglês; as evidências continuam apontando para os mesmos trechos."""
    if isinstance(value, str):
        return _ENGLISH.get(value, value)
    if isinstance(value, dict):
        return {key: item if key == "evidence" else translated(item) for key, item in value.items()}
    if isinstance(value, list | tuple):
        return type(value)(translated(item) for item in value)
    return value


EXECUTIVE_EN = translated(EXECUTIVE) | {"id": "executive-en", "lang": "en"}


class Text(NamedTuple):
    """Texto do dashboard nos dois idiomas."""

    pt: str
    en: str


def in_language(value, lang):
    """Copia a descrição com os textos de um só idioma."""
    if isinstance(value, Text):
        return getattr(value, lang)
    if isinstance(value, dict):
        return {key: in_language(item, lang) for key, item in value.items()}
    if isinstance(value, list | tuple):
        return type(value)(in_language(item, lang) for item in value)
    return value


STATES_EN = {
    "run": ("Validated in a run", "Actually executed, with a record in the repository"),
    "impl": ("Implemented and tested", "Exists in the code and has tests; no real run recorded"),
    "off": ("Off by default", "Exists in the code, but nothing turns it on today"),
    "plan": ("Planned", "Does not exist in the code"),
}
KINDS_EN = {
    "data": "Data",
    "control": "Command, record or query",
    "off": "Exists in the code, off by default",
}

_APPROVED = ("decision", Text("Aprovado", "Approved"), "ok")
_BLOCKED = ("decision", Text("Bloqueado", "Blocked"), "bad")

# Versão compacta da página Arquitetura: o fluxo da executiva em cinco colunas e dois idiomas.
_DASHBOARD = {
    "title": Text("Caminho do dado", "Data path"),
    "subtitle": Text("Fluxo animado de uma execução aprovada e outra recusada",
                     "Animated flow of an approved run and a refused one"),
    "caption": (Text("Como ler", "How to read"), Text("Siga as setas.", "Follow the arrows.")),
    "size": (1200, 456),
    "font": {"title": 19, "tech": 15, "line": 15, "chip": 13},
    "card": (200, 132),
    "columns": (20, 260, 500, 740, 980),
    "rows": (14, 202),
    "groups": [
        {"box": (8, 170, 464, 174), "label": Text("Este dashboard", "This dashboard"), "tone": "accent"},
    ],
    "strips": [],
    "nodes": [
        {"id": "source", "at": (0, 0), "icon": "file", "tone": "accent", "state": "run",
         "title": Text("Arquivos", "Files"), "tech": Text("Fontes CSV", "CSV sources"),
         "lines": [Text("Pedidos, itens", "Orders, items"), Text("e produtos", "and products")],
         "detail": Text("O pipeline só lê os arquivos de origem e nunca altera os originais.",
                        "The pipeline only reads the source files and never changes the originals."),
         "evidence": _reuse("source")},
        {"id": "copy", "at": (1, 0), "icon": "database", "tone": "bronze", "state": "run",
         "title": Text("Registro", "Intake"), "tech": Text("Camada Bronze", "Bronze layer"), "logo": "spark",
         "lines": [Text("Dado bruto, com", "Raw data with"), Text("origem e lote", "source and batch")],
         "detail": Text("Os arquivos viram tabelas Delta, com origem, horário e lote em cada linha.",
                        "Files become Delta tables, with source, time and batch in every row."),
         "evidence": _reuse("bronze")},
        {"id": "check", "at": (2, 0), "icon": "checks", "tone": "teal", "state": "run",
         "title": Text("Conferência", "Checking"), "tech": "Data Quality", "logo": "spark",
         "lines": [Text("35 regras por linha", "35 row rules"), Text("e 14 verificações", "and 14 checks")],
         "detail": Text("Procura valores impossíveis, chaves repetidas e referências a registros que não "
                        "existem.",
                        "Looks for impossible values, repeated keys and references to records that do "
                        "not exist."),
         "evidence": _reuse("quality")},
        {"id": "decision", "at": (3, 0), "icon": "shield", "tone": "teal", "state": "run",
         "title": Text("Decisão", "Decision"), "tech": "Publication Gate", "logo": "python",
         "lines": [Text("Aprova, pede revisão", "Approves, asks for"), Text("ou bloqueia", "review or blocks")],
         "detail": Text("Decide por critérios fixos. Se um dos seis conjuntos não for aprovado, nenhum "
                        "avança, e a versão anterior continua disponível.",
                        "Decides by fixed criteria. If one of the six datasets is not approved, none "
                        "moves on, and the previous version stays available."),
         "evidence": _reuse("gate")},
        {"id": "trusted", "at": (4, 0), "icon": "star", "tone": "gold", "state": "run",
         "title": Text("Aprovados", "Approved"), "tech": Text("Silver e Gold", "Silver and Gold"),
         "logo": "spark",
         "lines": [Text("Fatos e dimensão,", "Facts and dimension,"),
                   Text("com totais conferidos", "with checked totals")],
         "detail": Text("A Silver recebe só conjuntos aprovados. A Gold organiza fatos e dimensão e "
                        "confere chaves e totais.",
                        "Silver only receives approved datasets. Gold organizes facts and dimension and "
                        "checks keys and totals."),
         "evidence": _reuse("silver") + _reuse("gold")},
        {"id": "demo", "at": (0, 1), "icon": "flask", "tone": "accent", "state": "run",
         "title": Text("Sintéticos", "Synthetic"), "tech": Text("Dados fictícios", "Made-up data"),
         "logo": "python",
         "lines": [Text("Gerados em código,", "Generated in code,"), Text("sempre iguais", "always the same")],
         "detail": Text("Dados criados em código, sem pessoas reais e sem a base do Instacart.",
                        "Data created in code, without real people or the Instacart dataset."),
         "evidence": _reuse("demo")},
        {"id": "panel", "at": (1, 1), "icon": "monitor", "tone": "accent", "state": "run",
         "title": Text("Painel", "Dashboard"), "tech": Text("Demonstração", "Demo"), "logo": "streamlit",
         "lines": [Text("Mostra os dados", "Shows the"), Text("sintéticos", "synthetic data")],
         "detail": Text("Mostra só dados sintéticos. A leitura dos resumos existe no código, mas está "
                        "desligada.",
                        "Shows synthetic data only. Reading the summaries exists in the code, but is "
                        "turned off."),
         "evidence": _reuse("dashboard")},
        {"id": "fix", "at": (2, 1), "icon": "alert", "tone": "bad", "state": "run",
         "title": Text("Quarentena", "Quarantine"), "tech": Text("Linhas inválidas", "Invalid rows"),
         "logo": "spark",
         "lines": [Text("Guardadas à parte,", "Kept apart, to"), Text("para investigar", "be investigated")],
         "detail": Text("Se o Gate recusa, as linhas que falharam nas regras são gravadas em separado "
                        "antes do encerramento.",
                        "If the Gate refuses, the rows that failed the rules are saved separately before "
                        "the run ends."),
         "evidence": _reuse("quarantine")},
        {"id": "history", "at": (3, 1), "icon": "clock", "tone": "accent", "state": "run",
         "title": Text("Histórico", "History"), "tech": Text("Execuções", "Runs"), "logo": "spark",
         "lines": [Text("Resultado e causa", "Result and cause"), Text("de cada falha", "of each failure")],
         "detail": Text("Cada execução encerrada fica registrada. Um comando manual consulta o histórico "
                        "e aponta falhas e atrasos.",
                        "Every finished run is recorded. A manual command reads the history and points "
                        "out failures and delays."),
         "evidence": _reuse("history") + _reuse("alerts")},
        {"id": "summary", "at": (4, 1), "icon": "package", "tone": "gold", "state": "run",
         "title": Text("Resumos", "Summaries"), "tech": Text("Serving · só local", "Serving · local only"),
         "lines": [Text("3 agregados com", "3 aggregates with"), Text("SHA-256", "SHA-256")],
         "detail": Text("Um comando próprio publica os três resumos juntos. Este dashboard ainda não os lê.",
                        "A separate command publishes the three summaries together. This dashboard does "
                        "not read them yet."),
         "evidence": _reuse("serving")},
    ],
    "edges": [
        {**edge, **({"label": label} if (label := {
            "isolate": Text("com erro", "with errors"), "record": Text("resultado", "result"),
        }.get(edge["id"])) else {})}
        for edge in EXECUTIVE["edges"] if edge["id"] != "unused"
    ],
    "scenes": [
        {"title": Text("Receber", "Receive"), "seconds": 3, "nodes": {"source": "accent", "copy": "accent"},
         "edges": {"receive": "accent"},
         "text": Text("Os arquivos viram tabelas, com a origem e o lote anotados.",
                      "Files become tables, with source and batch recorded.")},
        {"title": Text("Conferir", "Check"), "seconds": 3, "nodes": {"copy": "accent", "check": "accent"},
         "edges": {"verify": "accent"},
         "text": Text("Todas as linhas passam pelas mesmas regras.",
                      "Every row goes through the same rules.")},
        {"title": Text("Decidir", "Decide"), "seconds": 3, "nodes": {"check": "ok", "decision": "ok"},
         "edges": {"decide": "ok"}, "pill": _APPROVED,
         "text": Text("Sem erros nem avisos, os seis conjuntos são aprovados.",
                      "With no errors or warnings, the six datasets are approved.")},
        {"title": Text("Organizar", "Organize"), "seconds": 3, "nodes": {"decision": "ok", "trusted": "ok"},
         "edges": {"approve": "ok"}, "pill": _APPROVED,
         "text": Text("Os dados aprovados são organizados, e os totais são conferidos.",
                      "Approved data is organized and the totals are checked.")},
        {"title": Text("Publicar resumos", "Publish summaries"), "seconds": 3,
         "nodes": {"trusted": "ok", "summary": "ok"}, "edges": {"publish": "ok"},
         "text": Text("Um comando próprio publica três resumos de uma só vez.",
                      "A separate command publishes three summaries at once.")},
        {"title": Text("E quando há erro?", "What if there is an error?"), "seconds": 3.2,
         "nodes": {"source": "accent", "copy": "accent", "check": "bad"},
         "edges": {"receive": "accent", "verify": "accent"},
         "text": Text("Em outra execução, a conferência encontra linhas com problema.",
                      "In another run, the check finds rows with problems.")},
        {"title": Text("Bloquear", "Block"), "seconds": 3.2, "nodes": {"check": "bad", "decision": "bad"},
         "edges": {"decide": "bad"}, "pill": _BLOCKED,
         "text": Text("Nada novo é publicado. A última versão aprovada continua disponível.",
                      "Nothing new is published. The last approved version stays available.")},
        {"title": Text("Isolar e registrar", "Isolate and record"), "seconds": 3.2,
         "nodes": {"check": "bad", "fix": "bad", "decision": "bad", "history": "bad"},
         "edges": {"isolate": "bad", "record": "bad"}, "pill": _BLOCKED,
         "text": Text("As linhas com erro são guardadas, e a falha entra no histórico.",
                      "Rows with errors are kept, and the failure goes into the history.")},
        {"title": Text("Demonstrar", "Demonstrate"), "seconds": 3, "nodes": {"demo": "accent", "panel": "accent"},
         "edges": {"show": "accent"},
         "text": Text("Este dashboard usa só dados sintéticos.", "This dashboard uses synthetic data only.")},
    ],
}

DIAGRAMS = (EXECUTIVE, TECHNICAL)
# Idioma do dashboard e a versão correspondente do diagrama.
DASHBOARD = {
    "pt_BR": in_language(_DASHBOARD, "pt") | {"id": "dashboard-pt", "lang": "pt", "embed": True},
    "en": in_language(_DASHBOARD, "en") | {"id": "dashboard-en", "lang": "en", "embed": True},
}
