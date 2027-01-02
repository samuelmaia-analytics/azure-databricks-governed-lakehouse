# Evidências da arquitetura

Gerado por `scripts/generate_architecture_diagrams.py`. Cada linha foi localizada no código no momento da geração; se o
trecho deixar de existir, a geração falha.

| Estado | O que a evidência sustenta |
|---|---|
| Validado em execução | Executado de fato, com registro no repositório |
| Implementado e testado | Existe no código e tem teste; sem execução real registrada |
| Desligado por padrão | Existe no código, mas nada o ativa hoje |
| Planejado | Não existe no código |

Nenhum estado significa operação contínua em produção.

Os ambientes registrados são três, todos por execução manual: Windows local (base completa); Azure Databricks (dados sintéticos); Free Edition (dados sintéticos).

## Vista técnica

### Componentes

| ID | Componente | Estado | Evidência |
|---|---|---|---|
| C01 | Fontes CSV | Validado em execução | `src/bronze/ingest.py:32`<br>`src/bronze/ingest.py:1`<br>`docs/lineage.md:56` |
| C02 | Bronze | Validado em execução | `src/bronze/ingest.py:63`<br>`src/bronze/ingest.py:68`<br>`docs/lineage.md:56`<br>`docs/databricks_execution.md:16` |
| C03 | Data Quality | Validado em execução | `src/pipelines/stages.py:107`<br>`src/quality/rules.py:92`<br>`src/quality/checks.py:39`<br>`src/quality/checks.py:67`<br>`docs/databricks_execution.md:16` |
| C04 | Publication Gate | Validado em execução | `src/quality/publication_gate.py:46`<br>`src/quality/publication_gate.py:21`<br>`src/pipelines/stages.py:240`<br>`docs/databricks_execution.md:19` |
| C05 | Silver | Validado em execução | `src/silver/publish.py:27`<br>`src/pipelines/stages.py:71`<br>`docs/lineage.md:56`<br>`docs/databricks_execution.md:16` |
| C06 | Gold | Validado em execução | `src/pipelines/stages.py:264`<br>`src/pipelines/stages.py:267`<br>`src/pipelines/stages.py:308`<br>`docs/databricks_execution.md:18`<br>`docs/lineage.md:56` |
| C07 | Onde já rodou | Validado em execução | `docs/lineage.md:56`<br>`docs/databricks_execution.md:16`<br>`notebooks/validacao_databricks.py:47`<br>`docs/databricks_execution.md:74` |
| C08 | Orquestrador | Validado em execução | `src/pipelines/run.py:41`<br>`src/pipelines/run.py:15`<br>`docs/databricks_execution.md:16` |
| C09 | Quarentena | Validado em execução | `src/pipelines/stages.py:230`<br>`src/quality/quarantine.py:25`<br>`app/data/pipeline_runs.json:936` |
| C10 | Dados sintéticos | Validado em execução | `src/demo_data.py:209`<br>`src/demo_runs.py:61`<br>`app/services/runs.py:9` |
| C11 | Dashboard | Validado em execução | `app/services/analytics_service.py:17`<br>`app/services/analytics_service.py:24`<br>`.github/workflows/ci.yml:56` |
| C12 | Serving | Validado em execução | `src/pipelines/stages.py:324`<br>`src/serving_layer.py:89`<br>`src/gold_to_serving.py:86`<br>`docs/lineage.md:68` |
| C13 | Alertas | Validado em execução | `src/pipelines/alerts.py:139`<br>`app/data/pipeline_runs.json:971` |
| C14 | Histórico | Validado em execução | `src/pipelines/history.py:75`<br>`src/pipelines/history.py:96`<br>`src/pipelines/run.py:68` |
| C15 | Diagnóstico | Implementado e testado | `src/diagnostics/agent.py:56`<br>`src/diagnostics/pipeline_report.py:240`<br>`tests/diagnostics/test_openai_provider.py:72` |
| C16 | OpenAI API | Desligado por padrão | `src/diagnostics/agent.py:122`<br>`src/diagnostics/openai_provider.py:94`<br>`src/diagnostics/openai_provider.py:329`<br>`tests/diagnostics/test_openai_provider.py:81` |
| C17 | CI | Validado em execução | `.github/workflows/ci.yml:6`<br>`.github/workflows/ci.yml:33`<br>`README.md:9` |
| C18 | Rastreio | Validado em execução | `src/pipelines/trace.py:17`<br>`src/pipelines/trace.py:43`<br>`docs/lineage.md:68` |

### Ligações

| ID | De | Para | Tipo | Evidência |
|---|---|---|---|---|
| L01 | Fontes CSV | Bronze | Dados | `src/bronze/ingest.py:63` |
| L02 | Bronze | Data Quality | Dados | `src/pipelines/stages.py:210` |
| L03 | Data Quality | Publication Gate | Dados | `src/pipelines/stages.py:220` |
| L04 | Publication Gate | Silver | Dados | `src/pipelines/stages.py:254` |
| L05 | Silver | Gold | Dados | `src/pipelines/stages.py:267` |
| L06 | Gold | Serving | Dados | `src/gold_to_serving.py:114` |
| L07 | Data Quality | Quarentena | Dados | `src/pipelines/stages.py:232` |
| L08 | Orquestrador | Bronze | Comando, registro ou consulta | `src/pipelines/run.py:74` |
| L09 | Orquestrador | Histórico | Comando, registro ou consulta | `src/pipelines/run.py:104` |
| L10 | Orquestrador | Diagnóstico | Comando, registro ou consulta | `src/diagnostics/pipeline_report.py:26` |
| L11 | Histórico | Alertas | Comando, registro ou consulta | `src/pipelines/alerts.py:36` |
| L12 | Diagnóstico | OpenAI API | Existe no código, desligada por padrão | `src/diagnostics/agent.py:122` |
| L13 | Dados sintéticos | Dashboard | Dados | `app/services/analytics_service.py:26` |
| L14 | Serving | Dashboard | Existe no código, desligada por padrão | `app/services/analytics_service.py:24` |
| L15 | Serving | Rastreio | Comando, registro ou consulta | `src/pipelines/trace.py:44` |

### Controles

| Item | Evidência |
|---|---|
| CI só com leitura | `.github/workflows/ci.yml:9` |
| Histórico sem conteúdo | `src/pipelines/history.py:1` |
| Base real fora do Git | `.gitignore:14`<br>`.gitignore:32` |
| Camadas separadas | `src/common/runtime.py:44` |
| SHA-256 na leitura | `src/serving_layer.py:101` |

### Roteiro da animação

| Cena | Título | Duração | Ligações ativas | Texto |
|---|---|---|---|---|
| 1 | Execução iniciada | 2.4 s | start | Um comando manual aciona Bronze, Silver e Gold, nessa ordem. |
| 2 | Bronze | 2.6 s | ingest | Os seis CSVs viram tabelas Delta, com tipos declarados e o identificador do lote. |
| 3 | Data Quality | 2.6 s | check | Os seis conjuntos precisam ser do mesmo lote. Depois vêm 35 regras e 14 verificações. |
| 4 | Publication Gate aprova | 2.8 s | decide | As seis decisões são tomadas antes da primeira escrita na Silver. |
| 5 | Silver | 2.6 s | approve | As linhas válidas são gravadas com o status e o motivo da decisão. |
| 6 | Gold | 2.6 s | model | Quatro tabelas são montadas e só são gravadas se chaves e totais conferirem. |
| 7 | Histórico | 2.4 s | record | Resultado, duração e linhas entram no histórico, sem mensagens nem caminhos. |
| 8 | Serving, em outro comando | 2.8 s | publish | Três agregados são gravados em Parquet e promovidos juntos por um manifesto. |
| 9 | Rastreio da origem | 2.6 s | origin | Um comando segue o manifesto e o histórico Delta até o arquivo CSV. |
| 10 | Outra execução, com linhas inválidas | 2.8 s | ingest, check | A Bronze recebe os arquivos, e as regras encontram valores fora do esperado. |
| 11 | Publication Gate bloqueia | 2.8 s | decide | Basta um conjunto não aprovado para nenhum chegar à Silver nem à Gold. |
| 12 | Quarentena | 2.8 s | isolate | Antes de encerrar com recusa, as linhas inválidas são guardadas para investigação. |
| 13 | Falha registrada | 3 s | record, watch, report | A falha entra no histórico. Alertas e diagnóstico são consultados por comando. |
| 14 | Demonstração pública | 2.6 s | show | O dashboard mostra dados sintéticos e ainda não lê a Serving. |

## Vista executiva

### Componentes

| ID | Componente | Estado | Evidência |
|---|---|---|---|
| C01 | Arquivos | Validado em execução | `src/bronze/ingest.py:32`<br>`src/bronze/ingest.py:1`<br>`docs/lineage.md:56` |
| C02 | Registro | Validado em execução | `src/bronze/ingest.py:63`<br>`src/bronze/ingest.py:68`<br>`docs/lineage.md:56`<br>`docs/databricks_execution.md:16` |
| C03 | Conferência | Validado em execução | `src/pipelines/stages.py:107`<br>`src/quality/rules.py:92`<br>`src/quality/checks.py:39`<br>`src/quality/checks.py:67`<br>`docs/databricks_execution.md:16` |
| C04 | Decisão | Validado em execução | `src/quality/publication_gate.py:46`<br>`src/quality/publication_gate.py:21`<br>`src/pipelines/stages.py:240`<br>`docs/databricks_execution.md:19` |
| C05 | Aprovados | Validado em execução | `src/silver/publish.py:27`<br>`src/pipelines/stages.py:71`<br>`docs/lineage.md:56`<br>`docs/databricks_execution.md:16`<br>`src/pipelines/stages.py:264`<br>`src/pipelines/stages.py:267`<br>`src/pipelines/stages.py:308`<br>`docs/databricks_execution.md:18` |
| C06 | Resumos | Validado em execução | `src/pipelines/stages.py:324`<br>`src/serving_layer.py:89`<br>`src/gold_to_serving.py:86`<br>`docs/lineage.md:68` |
| C07 | Onde já rodou | Validado em execução | `docs/lineage.md:56`<br>`docs/databricks_execution.md:16`<br>`notebooks/validacao_databricks.py:47`<br>`docs/databricks_execution.md:74` |
| C08 | Quarentena | Validado em execução | `src/pipelines/stages.py:230`<br>`src/quality/quarantine.py:25`<br>`app/data/pipeline_runs.json:936` |
| C09 | Histórico | Validado em execução | `src/pipelines/history.py:75`<br>`src/pipelines/history.py:96`<br>`src/pipelines/run.py:68`<br>`src/pipelines/alerts.py:139`<br>`app/data/pipeline_runs.json:971` |
| C10 | Sintéticos | Validado em execução | `src/demo_data.py:209`<br>`src/demo_runs.py:61`<br>`app/services/runs.py:9` |
| C11 | Painel | Validado em execução | `app/services/analytics_service.py:17`<br>`app/services/analytics_service.py:24`<br>`.github/workflows/ci.yml:56` |

### Ligações

| ID | De | Para | Tipo | Evidência |
|---|---|---|---|---|
| L01 | Arquivos | Registro | Dados | `src/bronze/ingest.py:63` |
| L02 | Registro | Conferência | Dados | `src/pipelines/stages.py:210` |
| L03 | Conferência | Decisão | Dados | `src/pipelines/stages.py:220` |
| L04 | Decisão | Aprovados | Dados | `src/pipelines/stages.py:254` |
| L05 | Aprovados | Resumos | Dados | `src/gold_to_serving.py:114` |
| L06 | Conferência | Quarentena | Dados | `src/pipelines/stages.py:232` |
| L07 | Decisão | Histórico | Comando, registro ou consulta | `src/pipelines/run.py:104` |
| L08 | Sintéticos | Painel | Dados | `app/services/analytics_service.py:26` |
| L09 | Resumos | Painel | Existe no código, desligada por padrão | `app/services/analytics_service.py:24` |

### Quadros

| Item | Evidência |
|---|---|
| Comprovado | `docs/lineage.md:56`<br>`docs/databricks_execution.md:16`<br>`docs/databricks_execution.md:18` |
| Limite atual | `docs/databricks_execution.md:55`<br>`app/services/analytics_service.py:17` |
| Planejado | `README.md:72`<br>`README.md:74`<br>`README.md:73` |

### Roteiro da animação

| Cena | Título | Duração | Ligações ativas | Texto |
|---|---|---|---|---|
| 1 | Receber | 2.8 s | receive | Os arquivos chegam e são copiados, com a origem anotada. |
| 2 | Conferir | 2.8 s | verify | Todas as linhas passam pelas mesmas regras. |
| 3 | Decidir | 2.8 s | decide | Sem erros nem avisos, os seis conjuntos são aprovados. |
| 4 | Organizar | 2.8 s | approve | Os dados aprovados são organizados, e os totais são conferidos. |
| 5 | Publicar resumos | 2.8 s | publish | Um comando próprio publica três resumos de uma só vez. |
| 6 | E quando há erro? | 3 s | receive, verify | Em outra execução, a conferência encontra linhas com problema. |
| 7 | Bloquear | 3 s | decide | Nada novo é publicado. A última versão aprovada continua disponível. |
| 8 | Isolar e registrar | 3 s | isolate, record | As linhas com erro são guardadas, e a falha entra no histórico. |
| 9 | Demonstrar | 2.8 s | show | O painel de demonstração usa só dados sintéticos. |
