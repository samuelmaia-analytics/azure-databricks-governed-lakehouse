"""Conteúdo dos diagramas: único lugar a editar quando a arquitetura mudar.

Cada nó traz a posição (coluna, linha), os textos do desenho e os detalhes mostrados no HTML.
Tipos de ligação: "data" (dados), "control" (comando ou registro) e "inactive" (existe no
código, mas não está ativada).
"""

from typing import NamedTuple

TECHNICAL = {
    "id": "technical",
    "title": "Governed Lakehouse · visão técnica",
    "subtitle": "Do CSV aos agregados: o que cada etapa faz, o que ela recusa e o que fica registrado",
    "static_caption": (
        "Como ler",
        "Siga as setas a partir dos arquivos CSV. Só dados aprovados pelo Publication Gate passam da "
        "Bronze para a Silver.",
    ),
    "size": (1600, 1050),
    "node": {"w": 250, "h": 150, "title": 20, "tech": 16, "line": 16},
    "columns": (41, 358, 675, 992, 1309),
    "rows": (212, 420, 654),
    "groups": [
        {"label": "Pipeline · PySpark 3.5.7", "box": (336, 108, 1245, 482)},
        {"label": "Acompanhamento", "box": (19, 614, 929, 212)},
        {"label": "Demonstração pública", "box": (970, 614, 611, 212), "label_x": 1309},
    ],
    "bands": [
        {
            "box": (358, 150, 1201, 40),
            "title": "Lineage em cada escrita",
            "text": "execução, lote e versões lidas ficam no commit Delta e no manifesto da Serving",
        },
        {
            "box": (19, 844, 770, 62),
            "title": "Integração contínua · GitHub Actions",
            "text": "Ruff, pytest e testes de navegador a cada pull request",
        },
        {
            "box": (811, 844, 770, 62),
            "title": "Ainda não existe",
            "text": "Agendamento, envio automático de alertas e implantação contínua",
        },
    ],
    "nodes": [
        {
            "id": "source", "at": (0, 0), "icon": "file", "tone": "accent",
            "title": "Arquivos CSV", "tech": "Raw · só leitura",
            "lines": ["6 conjuntos de pedidos,", "itens e produtos"],
            "detail": "Pedidos, itens (prior e train), produtos, corredores e departamentos. "
            "O pipeline não altera os arquivos. A base do Instacart é usada só localmente; "
            "testes e nuvem usam dados sintéticos.",
            "code": "data/raw",
        },
        {
            "id": "bronze", "at": (1, 0), "icon": "table", "tone": "bronze",
            "title": "Bronze", "tech": "Delta Lake · 6 tabelas",
            "lines": ["Schema explícito, arquivo", "de origem e lote"],
            "detail": "Copia os CSVs para Delta com tipos definidos e acrescenta o horário de "
            "ingestão, o arquivo de origem e o identificador do lote.",
            "code": "src/bronze/ingest.py",
        },
        {
            "id": "quality", "at": (2, 0), "icon": "checks", "tone": "accent",
            "title": "Data Quality", "tech": "PySpark",
            "lines": ["Lote único, 35 regras de", "linha e 14 verificações"],
            "detail": "Recusa tabelas de lotes diferentes. Depois aplica 35 regras de linha, "
            "8 verificações de integridade referencial e 6 de unicidade.",
            "code": "src/quality/rules.py e src/quality/checks.py",
        },
        {
            "id": "gate", "at": (3, 0), "icon": "shield", "tone": "accent",
            "title": "Publication Gate", "tech": "Python, sem Spark",
            "lines": ["APPROVED, NEEDS_REVIEW", "ou BLOCKED"],
            "detail": "Decide por conjunto. Chave repetida, referência inexistente ou mais de 1% "
            "de linhas com erro bloqueiam. Erros até 1%, avisos ou conjunto vazio pedem revisão. "
            "Basta um conjunto não aprovado para nenhum ser gravado na Silver.",
            "code": "src/quality/publication_gate.py",
        },
        {
            "id": "silver", "at": (4, 0), "icon": "table", "tone": "silver",
            "title": "Silver", "tech": "Delta Lake · 6 tabelas",
            "lines": ["Só dados aprovados, com", "status e motivo"],
            "detail": "Grava as linhas válidas dos conjuntos aprovados e guarda a decisão do Gate. "
            "Quando há recusa, a versão anterior continua disponível.",
            "code": "src/silver/publish.py",
        },
        {
            "id": "gold", "at": (4, 1), "icon": "table", "tone": "gold",
            "title": "Gold", "tech": "Delta Lake · 4 tabelas",
            "lines": ["Modelo dimensional com", "chaves e totais conferidos"],
            "detail": "Produtos, itens de pedido, pedidos e comportamento por usuário. Exige que a "
            "Silver venha de uma única execução e confere chaves e totais antes de gravar.",
            "code": "src/gold",
        },
        {
            "id": "serving", "at": (3, 1), "icon": "package", "tone": "accent",
            "title": "Serving", "tech": "DuckDB · Parquet",
            "lines": ["3 agregados com SHA-256;", "comando separado, só local"],
            "detail": "Etapa pedida à parte. Publica três agregados juntos, com manifesto, e pode ser "
            "lida sem Spark. É recusada no Databricks, onde o disco local é temporário.",
            "code": "src/gold_to_serving.py e src/serving_layer.py",
        },
        {
            "id": "quarantine", "at": (2, 1), "icon": "alert", "tone": "bad",
            "title": "Quarantine", "tech": "Delta Lake",
            "lines": ["Linhas inválidas, separadas", "por tentativa"],
            "detail": "Guarda as linhas que falharam nas regras. Uma falha do conjunto inteiro, como "
            "chave repetida, não envia a tabela toda para cá.",
            "code": "src/quality/quarantine.py",
        },
        {
            "id": "run", "at": (1, 1), "icon": "play", "tone": "accent",
            "title": "Execução", "tech": "Python · linha de comando",
            "lines": ["Aciona as etapas e gera", "relatório e histórico"],
            "detail": "Executa Bronze, Silver e Gold em sequência, ou uma etapa por vez. "
            "Toda execução é iniciada manualmente.",
            "code": "python -m src.pipelines.run",
        },
        {
            "id": "runtime", "at": (0, 1), "icon": "cloud", "tone": "accent",
            "title": "Onde já rodou", "tech": "Execuções manuais",
            "lines": ["Windows: base completa.", "Azure Databricks e Free", "Edition: dados sintéticos"],
            "detail": "O mesmo código rodou nos três ambientes. O workspace do Azure foi criado só "
            "para o teste. Volume real na nuvem ainda não foi validado.",
            "code": "docs/databricks_execution.md",
        },
        {
            "id": "alerts", "at": (0, 2), "icon": "bell", "tone": "accent",
            "title": "Alertas", "tech": "Comando manual",
            "lines": ["Falha, Serving atrasada,", "lentidão e atraso"],
            "detail": "Lê o histórico e aponta falhas, Serving mais antiga que a Gold, lentidão e "
            "falta de execução. Mostra o resultado no terminal; não envia mensagens.",
            "code": "python -m src.pipelines.alerts",
        },
        {
            "id": "history", "at": (1, 2), "icon": "clock", "tone": "accent",
            "title": "Histórico", "tech": "Delta Lake · só acréscimos",
            "lines": ["Resultado, duração, linhas", "e categoria da falha"],
            "detail": "Uma linha por execução, com sucesso ou falha. Mensagens de erro e caminhos "
            "não são gravados, porque podem conter dados.",
            "code": "src/pipelines/history.py",
        },
        {
            "id": "diagnostics", "at": (2, 2), "icon": "search", "tone": "accent",
            "title": "Diagnóstico", "tech": "Regras · LLM opcional",
            "lines": ["Explica o relatório; o LLM", "exige autorização explícita"],
            "detail": "Responde perguntas sobre o relatório da execução usando regras. O envio a um "
            "modelo da OpenAI é opcional e só ocorre com configuração e autorização explícitas.",
            "code": "src/diagnostics",
        },
        {
            "id": "dashboard", "at": (3, 2), "icon": "monitor", "tone": "accent",
            "title": "Dashboard", "tech": "Streamlit · Plotly",
            "lines": ["Mostra só os dados", "sintéticos"],
            "detail": "Páginas de análise, qualidade, Gate, execuções e catálogo. Não abre Spark. A "
            "leitura da Serving existe no código, mas nenhuma página a utiliza hoje.",
            "code": "app/streamlit_app.py",
        },
        {
            "id": "demo", "at": (4, 2), "icon": "flask", "tone": "accent",
            "title": "Dados sintéticos", "tech": "Python · seed 42",
            "lines": ["Agregados de exemplo e", "registro de execuções"],
            "detail": "Agregados gerados em código e um registro de execuções reais do pipeline "
            "feitas com dados sintéticos.",
            "code": "src/demo_data.py e src/demo_runs.py",
        },
    ],
    "edges": [
        {"id": "ingest", "from": "source", "to": "bronze", "kind": "data"},
        {"id": "check", "from": "bronze", "to": "quality", "kind": "data"},
        {"id": "decide", "from": "quality", "to": "gate", "kind": "data"},
        {"id": "approve", "from": "gate", "to": "silver", "kind": "data"},
        {"id": "model", "from": "silver", "to": "gold", "kind": "data"},
        {"id": "publish", "from": "gold", "to": "serving", "kind": "data"},
        {"id": "isolate", "from": "quality", "to": "quarantine", "kind": "data"},
        {"id": "start", "from": "run", "to": "bronze", "kind": "control"},
        {"id": "record", "from": "run", "to": "history", "kind": "control"},
        {"id": "report", "from": "run", "to": "diagnostics", "kind": "control", "exit": 0.8,
         "bend": 602},
        {"id": "watch", "from": "history", "to": "alerts", "kind": "control"},
        {"id": "unused", "from": "serving", "to": "dashboard", "kind": "inactive"},
        {"id": "show", "from": "demo", "to": "dashboard", "kind": "data"},
    ],
    "scenes": [
        {"title": "Execução iniciada", "seconds": 2.4, "nodes": {"run": "accent"},
         "edges": {"start": "accent"},
         "text": "Um comando manual aciona Bronze, Silver e Gold em sequência."},
        {"title": "Bronze", "seconds": 3, "nodes": {"source": "accent", "bronze": "accent"},
         "edges": {"ingest": "accent"},
         "text": "Os seis CSVs viram tabelas Delta, com tipos definidos e identificador do lote."},
        {"title": "Data Quality", "seconds": 3, "nodes": {"bronze": "accent", "quality": "accent"},
         "edges": {"check": "accent"},
         "text": "Os dados precisam vir do mesmo lote e passam por 35 regras e 14 verificações."},
        {"title": "Publication Gate aprova", "seconds": 3, "nodes": {"gate": "ok"},
         "edges": {"decide": "ok"}, "pill": ("gate", "APPROVED", "ok"),
         "text": "Os seis conjuntos foram aprovados. Só assim a gravação da Silver é liberada."},
        {"title": "Silver", "seconds": 2.6, "nodes": {"silver": "ok"}, "edges": {"approve": "ok"},
         "pill": ("gate", "APPROVED", "ok"),
         "text": "As linhas válidas são gravadas com o status e o motivo da decisão."},
        {"title": "Gold", "seconds": 3, "nodes": {"silver": "ok", "gold": "ok"},
         "edges": {"model": "ok"},
         "text": "Quatro tabelas são montadas e só são gravadas se chaves e totais conferirem."},
        {"title": "Registro da execução", "seconds": 3,
         "nodes": {"run": "accent", "history": "accent"}, "edges": {"record": "accent"},
         "text": "O resultado, a duração e as linhas gravadas entram no histórico."},
        {"title": "Serving", "seconds": 3, "nodes": {"gold": "accent", "serving": "accent"},
         "edges": {"publish": "accent"},
         "text": "Em um comando separado, três agregados são publicados juntos em Parquet."},
        {"title": "Outra execução, agora com erros", "seconds": 3,
         "nodes": {"source": "accent", "bronze": "accent", "quality": "bad"},
         "edges": {"ingest": "accent", "check": "accent"},
         "text": "A Bronze recebe os arquivos, e a Data Quality encontra linhas inválidas."},
        {"title": "Quarantine", "seconds": 3, "nodes": {"quality": "bad", "quarantine": "bad"},
         "edges": {"isolate": "bad"},
         "text": "As linhas inválidas são guardadas à parte para investigação."},
        {"title": "Publication Gate recusa", "seconds": 3.2, "nodes": {"gate": "bad"},
         "edges": {"decide": "bad"}, "pill": ("gate", "BLOCKED", "bad"),
         "text": "Nada é gravado na Silver nem na Gold. A versão anterior continua disponível."},
        {"title": "Falha registrada", "seconds": 3.4,
         "nodes": {"run": "bad", "history": "bad", "alerts": "bad", "diagnostics": "accent"},
         "edges": {"record": "bad", "watch": "bad", "report": "accent"},
         "text": "A falha entra no histórico. Os comandos de alertas e diagnóstico ajudam a investigar."},
        {"title": "Demonstração", "seconds": 3, "nodes": {"demo": "accent", "dashboard": "accent"},
         "edges": {"show": "accent"},
         "text": "O dashboard mostra só dados sintéticos e ainda não lê a Serving."},
    ],
}

EXECUTIVE = {
    "id": "executive",
    "title": "Dados conferidos antes de chegar à análise",
    "subtitle": "O projeto recebe arquivos de pedidos, confere cada um e só libera o que passou nas regras",
    "static_caption": (
        "Como ler",
        "Siga as setas da esquerda para a direita. A decisão de publicação separa o que avança do que "
        "volta para correção.",
    ),
    "size": (1600, 900),
    "node": {"w": 262, "h": 170, "title": 23, "tech": 0, "line": 19},
    "columns": (35, 352, 669, 986, 1303),
    "rows": (146, 396),
    "groups": [],
    "bands": [
        {
            "box": (35, 396, 579, 170),
            "title": "O problema",
            "text": "Um arquivo pode chegar com códigos repetidos,|produtos inexistentes ou valores "
            "impossíveis.|Sem conferência, eles podem levar a decisões erradas.",
        },
        {"box": (35, 616, 490, 100), "title": "Erros não avançam",
         "text": "O que falha nas regras não é publicado."},
        {"box": (555, 616, 490, 100), "title": "Origem conhecida",
         "text": "Cada resultado leva aos arquivos usados."},
        {"box": (1075, 616, 490, 100), "title": "Falhas visíveis",
         "text": "Toda execução deixa registro."},
    ],
    "nodes": [
        {
            "id": "source", "at": (0, 0), "icon": "file", "tone": "accent",
            "title": "Arquivos recebidos", "lines": ["Pedidos, itens", "e produtos"],
            "detail": "Seis arquivos com pedidos de supermercado, itens comprados e produtos. "
            "Os originais nunca são alterados.",
        },
        {
            "id": "copy", "at": (1, 0), "icon": "table", "tone": "accent",
            "title": "Cópia organizada", "lines": ["Guarda a origem", "de cada dado"],
            "detail": "Os arquivos viram tabelas, e cada linha guarda o arquivo de onde veio.",
        },
        {
            "id": "check", "at": (2, 0), "icon": "checks", "tone": "accent",
            "title": "Conferência", "lines": ["Regras aplicadas", "a todas as linhas"],
            "detail": "O sistema procura valores impossíveis, códigos repetidos e referências a "
            "produtos que não existem.",
        },
        {
            "id": "decision", "at": (3, 0), "icon": "shield", "tone": "accent",
            "title": "Decisão", "lines": ["Publicar, revisar", "ou bloquear"],
            "detail": "A decisão segue critérios fixos. Se um dos conjuntos não for aprovado, nenhum "
            "avança, e a versão anterior continua disponível.",
        },
        {
            "id": "trusted", "at": (4, 0), "icon": "table", "tone": "accent",
            "title": "Dados aprovados", "lines": ["Organizados para", "análise"],
            "detail": "Produtos, pedidos e comportamento de compra, com os totais conferidos.",
        },
        {
            "id": "summary", "at": (4, 1), "icon": "package", "tone": "accent",
            "title": "Resumos", "lines": ["Arquivos prontos", "para consulta"],
            "detail": "Totais e resumos gerados por um comando próprio. O painel público do projeto "
            "usa dados fictícios e ainda não lê estes resumos.",
        },
        {
            "id": "fix", "at": (2, 1), "icon": "alert", "tone": "bad",
            "title": "Separados", "lines": ["Linhas com erro,", "para investigar"],
            "detail": "As linhas com erro ficam guardadas à parte, para que a causa seja corrigida.",
        },
        {
            "id": "history", "at": (3, 1), "icon": "clock", "tone": "accent",
            "title": "Histórico", "lines": ["Resultado de cada", "execução e alertas"],
            "detail": "Cada execução fica registrada. Um comando consulta o histórico e aponta falhas "
            "e atrasos; ainda não há envio automático de avisos.",
        },
    ],
    "edges": [
        {"id": "receive", "from": "source", "to": "copy", "kind": "data"},
        {"id": "verify", "from": "copy", "to": "check", "kind": "data"},
        {"id": "decide", "from": "check", "to": "decision", "kind": "data"},
        {"id": "approve", "from": "decision", "to": "trusted", "kind": "data"},
        {"id": "publish", "from": "trusted", "to": "summary", "kind": "data"},
        {"id": "isolate", "from": "check", "to": "fix", "kind": "data"},
        {"id": "record", "from": "decision", "to": "history", "kind": "control"},
    ],
    "scenes": [
        {"title": "Receber", "seconds": 3, "nodes": {"source": "accent", "copy": "accent"},
         "edges": {"receive": "accent"},
         "text": "Os arquivos chegam e são copiados, com a origem anotada."},
        {"title": "Conferir", "seconds": 3, "nodes": {"copy": "accent", "check": "accent"},
         "edges": {"verify": "accent"}, "text": "Todas as linhas passam pelas mesmas regras."},
        {"title": "Decidir", "seconds": 3, "nodes": {"decision": "ok"}, "edges": {"decide": "ok"},
         "pill": ("decision", "Aprovado", "ok"),
         "text": "Sem erros, os dados são aprovados."},
        {"title": "Preparar", "seconds": 3, "nodes": {"trusted": "ok"}, "edges": {"approve": "ok"},
         "pill": ("decision", "Aprovado", "ok"),
         "text": "Os dados aprovados são organizados, e os totais são conferidos."},
        {"title": "Registrar", "seconds": 3, "nodes": {"history": "accent"},
         "edges": {"record": "accent"}, "text": "O resultado da execução entra no histórico."},
        {"title": "Publicar resumos", "seconds": 3, "nodes": {"trusted": "accent", "summary": "accent"},
         "edges": {"publish": "accent"},
         "text": "Um comando próprio gera os resumos prontos para consulta."},
        {"title": "E quando há erro?", "seconds": 3.2,
         "nodes": {"source": "accent", "copy": "accent", "check": "bad"},
         "edges": {"receive": "accent", "verify": "accent"},
         "text": "Em outra execução, a conferência encontra linhas com problema."},
        {"title": "Separar", "seconds": 3, "nodes": {"check": "bad", "fix": "bad"},
         "edges": {"isolate": "bad"}, "text": "As linhas com erro são guardadas para investigação."},
        {"title": "Bloquear", "seconds": 3.2, "nodes": {"decision": "bad"}, "edges": {"decide": "bad"},
         "pill": ("decision", "Bloqueado", "bad"),
         "text": "Nada novo é publicado. A última versão aprovada continua disponível."},
        {"title": "Acompanhar", "seconds": 3.2, "nodes": {"history": "bad"}, "edges": {"record": "bad"},
         "text": "A falha fica no histórico e aparece ao consultar os alertas."},
    ],
}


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


_APPROVED = ("decision", Text("Aprovado", "Approved"), "ok")
_BLOCKED = ("decision", Text("Bloqueado", "Blocked"), "bad")

# Versão compacta da página Arquitetura: mesmos fluxos da executiva, com o nome de cada camada.
_DASHBOARD = {
    "title": Text("Caminho do dado", "Data path"),
    "subtitle": Text(
        "Fluxo animado de uma execução aprovada e outra recusada",
        "Animated flow of an approved run and a refused one",
    ),
    "static_caption": (Text("Como ler", "How to read"), Text("Siga as setas.", "Follow the arrows.")),
    "size": (1200, 488),
    "node": {"w": 204, "h": 138, "title": 19, "tech": 16, "line": 16},
    "columns": (10, 254, 498, 742, 986),
    "rows": (18, 206),
    "groups": [],
    "bands": [
        {
            "box": (10, 206, 448, 138),
            "title": Text("Por que conferir?", "Why check?"),
            "text": Text(
                "Códigos repetidos, produtos inexistentes|e valores impossíveis podem levar a|"
                "decisões erradas.",
                "Repeated codes, missing products and|impossible values can lead to|wrong decisions.",
            ),
        },
    ],
    "nodes": [
        {
            "id": "source", "at": (0, 0), "icon": "file", "tone": "accent",
            "title": Text("Arquivos", "Files"), "tech": "CSV",
            "lines": [Text("Pedidos, itens", "Orders, items"), Text("e produtos", "and products")],
            "detail": Text(
                "Arquivos de origem. O pipeline só lê e nunca altera os originais.",
                "Source files. The pipeline only reads them and never changes the originals.",
            ),
            "code": "data/raw",
        },
        {
            "id": "copy", "at": (1, 0), "icon": "table", "tone": "bronze",
            "title": Text("Cópia", "Copy"), "tech": "Bronze",
            "lines": [Text("Dado bruto, com", "Raw data with"), Text("origem e lote", "source and batch")],
            "detail": Text(
                "PySpark e Delta. Guarda o dado bruto com tipos definidos, arquivo de origem e lote.",
                "PySpark and Delta. Keeps raw data with defined types, source file and batch.",
            ),
            "code": "src/bronze",
        },
        {
            "id": "check", "at": (2, 0), "icon": "checks", "tone": "accent",
            "title": Text("Conferência", "Checking"), "tech": "Data Quality",
            "lines": [Text("Regras de linha", "Row rules and"), Text("e de conjunto", "dataset checks")],
            "detail": Text(
                "Procura valores impossíveis, chaves repetidas e referências a registros que não existem.",
                "Looks for impossible values, repeated keys and references to records that do not exist.",
            ),
            "code": "src/quality",
        },
        {
            "id": "decision", "at": (3, 0), "icon": "shield", "tone": "accent",
            "title": Text("Decisão", "Decision"), "tech": "Publication Gate",
            "lines": [Text("Aprova, pede revisão", "Approves, asks for"), Text("ou bloqueia", "review or blocks")],
            "detail": Text(
                "Decide por critérios fixos. Se um conjunto não for aprovado, nenhum avança, e a "
                "versão anterior continua disponível.",
                "Decides by fixed criteria. If one dataset is not approved, none moves on, and the "
                "previous version stays available.",
            ),
            "code": "src/quality/publication_gate.py",
        },
        {
            "id": "trusted", "at": (4, 0), "icon": "table", "tone": "gold",
            "title": Text("Aprovados", "Approved"), "tech": Text("Silver e Gold", "Silver and Gold"),
            "lines": [Text("Fatos e dimensões", "Facts and dimensions"),
                      Text("com chave única", "with unique keys")],
            "detail": Text(
                "Delta. A Silver recebe só conjuntos aprovados. A Gold organiza fatos e dimensões e "
                "confere chaves e totais antes de gravar.",
                "Delta. Silver only receives approved datasets. Gold organizes facts and dimensions "
                "and checks keys and totals before writing.",
            ),
            "code": "src/silver, src/gold",
        },
        {
            "id": "summary", "at": (4, 1), "icon": "package", "tone": "accent",
            "title": Text("Resumos", "Summaries"), "tech": "Serving",
            "lines": [Text("Agregados com", "Aggregates with"), Text("SHA-256", "SHA-256")],
            "detail": Text(
                "Parquet e DuckDB. Um comando separado publica os agregados, que podem ser lidos sem "
                "Spark. Este dashboard ainda não os lê.",
                "Parquet and DuckDB. A separate command publishes the aggregates, which can be read "
                "without Spark. This dashboard does not read them yet.",
            ),
            "code": "src/gold_to_serving.py",
        },
        {
            "id": "fix", "at": (2, 1), "icon": "alert", "tone": "bad",
            "title": Text("Separados", "Set aside"), "tech": "Quarantine",
            "lines": [Text("Linhas com erro,", "Rows with errors,"), Text("para investigar", "to investigate")],
            "detail": Text(
                "Guarda as linhas que falharam nas regras, separadas por tentativa.",
                "Keeps the rows that failed the rules, separated by attempt.",
            ),
            "code": "src/quality/quarantine.py",
        },
        {
            "id": "history", "at": (3, 1), "icon": "clock", "tone": "accent",
            "title": Text("Histórico", "History"), "tech": Text("Execuções", "Runs"),
            "lines": [Text("Resultado e alertas", "Result and alerts"),
                      Text("de cada execução", "of each run")],
            "detail": Text(
                "Cada execução deixa um registro. Um comando manual consulta o histórico e aponta "
                "falhas e atrasos.",
                "Each run leaves a record. A manual command reads the history and points out failures "
                "and delays.",
            ),
            "code": "src/pipelines/history.py",
        },
    ],
    "edges": EXECUTIVE["edges"],
    "scenes": [
        {"title": Text("Copiar", "Copy"), "seconds": 3, "nodes": {"source": "accent", "copy": "accent"},
         "edges": {"receive": "accent"},
         "text": Text("Os arquivos viram tabelas, com a origem e o lote anotados.",
                      "Files become tables, with source and batch recorded.")},
        {"title": Text("Conferir", "Check"), "seconds": 3, "nodes": {"copy": "accent", "check": "accent"},
         "edges": {"verify": "accent"},
         "text": Text("Todas as linhas passam pelas mesmas regras.", "Every row goes through the same rules.")},
        {"title": Text("Decidir", "Decide"), "seconds": 3, "nodes": {"decision": "ok"},
         "edges": {"decide": "ok"}, "pill": _APPROVED,
         "text": Text("Sem erros, os conjuntos são aprovados.", "With no errors, the datasets are approved.")},
        {"title": Text("Preparar", "Prepare"), "seconds": 3, "nodes": {"trusted": "ok"},
         "edges": {"approve": "ok"}, "pill": _APPROVED,
         "text": Text("Os dados aprovados são organizados, e os totais são conferidos.",
                      "Approved data is organized and the totals are checked.")},
        {"title": Text("Registrar", "Record"), "seconds": 3, "nodes": {"history": "accent"},
         "edges": {"record": "accent"},
         "text": Text("O resultado da execução entra no histórico.", "The run result goes into the history.")},
        {"title": Text("Publicar resumos", "Publish summaries"), "seconds": 3,
         "nodes": {"trusted": "accent", "summary": "accent"}, "edges": {"publish": "accent"},
         "text": Text("Um comando separado gera os resumos prontos para consulta.",
                      "A separate command creates the summaries ready for use.")},
        {"title": Text("E quando há erro?", "What if there is an error?"), "seconds": 3.2,
         "nodes": {"source": "accent", "copy": "accent", "check": "bad"},
         "edges": {"receive": "accent", "verify": "accent"},
         "text": Text("Em outra execução, a conferência encontra linhas com problema.",
                      "In another run, the check finds rows with problems.")},
        {"title": Text("Separar", "Set aside"), "seconds": 3, "nodes": {"check": "bad", "fix": "bad"},
         "edges": {"isolate": "bad"},
         "text": Text("As linhas com erro são guardadas para investigação.",
                      "Rows with errors are kept for investigation.")},
        {"title": Text("Bloquear", "Block"), "seconds": 3.2, "nodes": {"decision": "bad"},
         "edges": {"decide": "bad"}, "pill": _BLOCKED,
         "text": Text("Nada novo é publicado. A última versão aprovada continua disponível.",
                      "Nothing new is published. The last approved version stays available.")},
        {"title": Text("Acompanhar", "Follow up"), "seconds": 3.2, "nodes": {"history": "bad"},
         "edges": {"record": "bad"},
         "text": Text("A falha fica no histórico e aparece ao consultar os alertas.",
                      "The failure stays in the history and shows up when alerts are checked.")},
    ],
}

DIAGRAMS = (EXECUTIVE, TECHNICAL)
# Idioma do dashboard e a versão correspondente do diagrama.
DASHBOARD = {
    "pt_BR": in_language(_DASHBOARD, "pt") | {"id": "dashboard-pt", "lang": "pt", "embed": True},
    "en": in_language(_DASHBOARD, "en") | {"id": "dashboard-en", "lang": "en", "embed": True},
}
