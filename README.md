# Azure Databricks Governed Lakehouse

Dados podem atravessar um pipeline sem critérios claros para chegar ao consumo, e joins ou métricas sem granularidade definida podem distorcer análises. Este projeto implementa um Lakehouse governado em PySpark e Delta Lake: qualidade e um Publication Gate controlam a Silver, enquanto um modelo dimensional Gold organiza produtos, itens, pedidos e comportamento por usuário. Na execução real local, seis datasets Silver e quatro tabelas Gold foram publicados e validados, com zero perdas ou multiplicações nas reconciliações Gold. Em 30/12/2026, **567 testes automatizados e 43 de navegador** passaram no CI.

## Arquitetura em movimento

<img src="docs/architecture/executive/architecture.gif" width="900" alt="Animação do fluxo: os arquivos são recebidos, registrados e conferidos; dados aprovados seguem para os resumos; em outra execução, o Gate bloqueia a publicação e as linhas com erro vão para a quarentena">

A animação mostra uma execução aprovada e outra recusada. Ela ilustra a ordem das etapas, não o tempo nem o volume.

- **Detalhes técnicos:** [diagrama com tecnologias, regras e limites atuais](docs/architecture/technical/architecture.png) e [versão animada, de 1,8 MB](docs/architecture/technical/architecture.gif).
- **Versão interativa:** baixe o [HTML executivo](docs/architecture/executive/architecture.html) ou o [técnico](docs/architecture/technical/architecture.html) e abra no navegador; funciona sem internet.
- **Edição e atualização:** [guia dos diagramas](docs/architecture/README.md), com [evidências no código](docs/architecture/EVIDENCE.md) e [validação](docs/architecture/VALIDATION.md).

## Resumo técnico e evidências

- **Engenharia de Dados e Engenharia Analítica:** PySpark, Apache Spark, Delta Lake, schemas explícitos, arquitetura Lakehouse e modelagem dimensional.
- **Qualidade e Governança de Dados:** regras de linha, integridade referencial, unicidade, Quarantine, Publication Gate e reconciliação por granularidade.
- **Validação histórica local:** 3.421.083 pedidos, 33.819.106 ocorrências de produtos em pedidos, seis datasets Silver e quatro tabelas Gold, sem perdas ou multiplicações nas reconciliações documentadas; 186 testes aprovados naquela etapa.
- **Testes atuais:** 567 testes com dados sintéticos e 43 de navegador aprovados no CI em 30/12/2026. Eles não processam a base completa do Instacart.
- **Cloud e CI/CD:** pipeline executado no Azure Databricks e no Databricks Free Edition com dados sintéticos, em execuções manuais; não há implantação contínua. GitHub Actions executa Ruff, pytest e os testes de navegador.

## O problema

Ingerir um arquivo não garante que seus dados sejam confiáveis. Um pedido pode referenciar um produto inexistente, uma chave pode estar duplicada ou um campo pode conter um valor fora do intervalo esperado. Se essas situações seguirem automaticamente para o consumo, análises e decisões podem partir de informações inconsistentes.

A publicação precisa de critérios objetivos: quais dados podem avançar, quais exigem revisão e quais devem ser bloqueados. No consumo, também é necessário distinguir pedidos de ocorrências de produtos e conteúdo desconhecido de cestas vazias. O projeto aplica esses contratos antes de disponibilizar as estruturas analíticas.

## A solução

O fluxo implementado preserva a origem, estrutura os dados em Delta Lake e avalia sua qualidade antes da publicação:

```text
Instacart CSV
    ↓
Raw
    ↓
Bronze — Delta Lake
    ↓
Data Quality
    ├── regras de linha
    ├── integridade referencial
    └── unicidade
    ↓
Publication Gate
    ├── APPROVED
    ├── NEEDS_REVIEW
    └── BLOCKED
    ↓ somente APPROVED
Silver — Delta Lake
    ↓
Gold — Delta Lake
    ├── gold_dim_product
    ├── gold_fact_order_items
    ├── gold_fact_orders
    └── gold_user_behavior

registros inválidos → Quarantine
```

NEEDS_REVIEW e BLOCKED impedem a escrita Silver. A persistência de inválidos de linha em Quarantine é explícita; um check de dataset com falha não envia automaticamente toda a tabela para esse destino.

As fases Bronze, Silver e Gold estão concluídas e validadas localmente em Windows. O mesmo pipeline foi [executado no Azure Databricks e no Databricks Free Edition](docs/databricks_execution.md#execuções-no-databricks) com dados sintéticos. A base completa do Instacart rodou só localmente.

## Resultado comprovado

A execução real e a validação do projeto comprovaram:

- **6 datasets reais processados e 6/6 aprovados** pelo Publication Gate.
- **0 registros inválidos** e **0 registros enviados para Quarantine**.
- **0 registros perdidos na publicação Silver**: Bronze Rows = Silver Rows nos seis datasets.
- **4 tabelas Gold publicadas em Delta**, com chaves únicas, schemas verificados e igualdade exata na releitura.
- **0 registros perdidos e 0 multiplicados** nas reconciliações Gold.
- **186 testes automatizados aprovados naquela etapa**, incluindo 31 testes Gold.
- **35 regras de qualidade de linha**, **8 checks de integridade referencial** e **6 checks de unicidade** implementados.

| Dataset | Registros Bronze | Registros Silver | Gate |
|---|---:|---:|---|
| orders | 3.421.083 | 3.421.083 | APPROVED |
| products | 49.688 | 49.688 | APPROVED |
| aisles | 134 | 134 | APPROVED |
| departments | 21 | 21 | APPROVED |
| order_products_prior | 32.434.489 | 32.434.489 | APPROVED |
| order_products_train | 1.384.617 | 1.384.617 | APPROVED |

Além das contagens, foram verificadas a leitura Delta, a presença de `_delta_log` e a preservação integral das colunas e valores Bronze/Data Quality na Silver. Raw e Bronze permaneceram intactos, conforme comparação de hashes antes e depois da publicação.

Esses resultados se referem à execução validada e aos critérios implementados. [Detalhes da publicação e da validação real](docs/silver_publication.md).

| Gold | Registros | Granularidade |
|---|---:|---|
| gold_dim_product | 49.688 | Produto |
| gold_fact_order_items | 33.819.106 | Produto em pedido |
| gold_fact_orders | 3.421.083 | Pedido |
| gold_user_behavior | 412.418 | Combinação user_id + eval_set |

Na execução Gold, Raw, Bronze, Silver e Quarantine permaneceram preservadas. Todas as validações precederam a escrita; contagens, chaves e reconciliações foram verificadas novamente após a leitura Delta. [Modelo e evidências da execução](docs/gold_model.md) · [Auditoria Gold](docs/gold_publication_audit.json).

## Como funciona

### Raw

Mantém os arquivos originais preservados. A ingestão utiliza esses arquivos somente como origem de leitura.

### Bronze

Lê os CSVs com PySpark e schemas explícitos, persiste em Delta Lake e acrescenta metadados de rastreabilidade:

- `_ingested_at`: instante de ingestão.
- `_source_file`: arquivo de origem.
- `_batch_id`: identificador do lote.

### Data Quality

Aplica 35 regras de linha e executa checks de integridade referencial e de unicidade. Exemplos do catálogo:

- IDs positivos.
- `order_dow` entre 0 e 6.
- `order_hour_of_day` entre 0 e 23.
- `reordered` apenas 0 ou 1.
- `product_id` dos itens de pedido deve existir em `products`.
- `aisle_id` de `products` deve existir em `aisles`.
- Chaves simples ou compostas devem ser únicas.

Uma falha de linha **ERROR** torna o registro inválido. **WARNING** registra um alerta e, isoladamente, mantém a linha em `valid_df`, mas pode exigir revisão do dataset no Gate. As 35 regras atuais e os 14 checks são ERROR; o suporte a WARNING está implementado e é testado com dados sintéticos.

O motor preserva as colunas existentes e adiciona `_dq_failed_rules`, `_dq_error_count`, `_dq_warning_count` e `_dq_checked_at`. A separação entre `valid_df` e `invalid_df` não descarta registros.

### Publication Gate

O Gate recebe o resumo de qualidade e os checks aplicáveis, registra o motivo da decisão e retorna um dos três estados:

| Estado | Decisão |
|---|---|
| APPROVED | Dataset pode seguir para Silver. |
| NEEDS_REVIEW | Dataset precisa de revisão antes da publicação. |
| BLOCKED | Falhas críticas impedem a publicação. |

Critérios implementados:

- Falha ERROR de integridade referencial → **BLOCKED**.
- Falha ERROR de unicidade → **BLOCKED**.
- `error_rate > 1%` → **BLOCKED**.
- `error_rate > 0` e `<= 1%` → **NEEDS_REVIEW**, na ausência de bloqueio.
- Warnings podem gerar **NEEDS_REVIEW**.
- Ausência de erros, warnings e checks com falha, em dataset não vazio → **APPROVED**.

`error_rate` corresponde a registros inválidos divididos pelo total. Dataset vazio exige revisão; BLOCKED prevalece sobre NEEDS_REVIEW. [Regras e política de publicação](docs/data_quality.md).

### Quarantine

Registros inválidos podem ser persistidos separadamente em Delta Lake para investigação, preservando dados de negócio e metadados Bronze/Data Quality. A persistência recebe explicitamente os registros selecionados pelo chamador.

**Na execução real atual, nenhum registro precisou ser enviado para Quarantine.** A função foi implementada e testada com dados sintéticos; sua persistência não foi chamada na publicação real.

### Silver

Publica somente datasets APPROVED, usando `valid_df` como entrada. Preserva todas as colunas de negócio e os metadados Bronze/Data Quality, acrescentando `_published_at`, `_publication_status` e `_publication_reason`.

A publicação em Delta Lake foi validada nos seis datasets reais. Entrada vazia, mesmo com APPROVED fornecido externamente, não escreve nem apaga uma tabela existente.

## Camada Gold

A Gold transforma a Silver governada em estruturas prontas para análise, com fatos em granularidades distintas e uma dimensão produto conformada. As funções recebem e retornam DataFrames; a publicação fica separada das transformações.

### gold_dim_product

**Uma linha por produto: 49.688 linhas.** Contém produto, aisle e departamento, preservando todo o catálogo e centralizando os atributos usados nas análises.

### gold_fact_order_items

**Uma linha por `(order_id, product_id)`: 33.819.106 linhas.** Une itens `prior` e `train`, preservando a identificação do conjunto. Sustenta frequência de produtos, reorder, análise por aisle/departamento e presença de produtos em pedidos.

### gold_fact_orders

**Uma linha por pedido: 3.421.083 linhas.** Sustenta pedidos por horário e código de dia da semana, tamanho de cesta e presença de itens recomprados. Os itens são agregados antes do join com pedidos.

Os **75.000 pedidos `test` permanecem no fato de pedidos**, mas não têm conteúdo de cesta disponível. `items_available = false` e as métricas de cesta permanecem **NULL**; esses pedidos não são interpretados como cestas vazias. A ausência inesperada de itens em pedidos `prior/train` provoca erro explícito.

### gold_user_behavior

**Uma linha por `(user_id, eval_set)`: 412.418 linhas.** Reúne quantidade de pedidos observados, itens observados, variedade de produtos, reorder rate, média de itens por pedido elegível e intervalo registrado entre pedidos.

O conjunto `eval_set` permanece explícito para distinguir coberturas. Em `test`, `orders_with_items = 0` registra a cobertura conhecida; totais de itens, produtos distintos e taxas de cesta continuam NULL. Divisões sem denominador retornam NULL.

## Resultados analíticos observados

| Indicador | Resultado real |
|---|---:|
| Pedidos observados | 3.421.083 |
| Ocorrências de itens | 33.819.106 |
| Usuários distintos | 206.209 |
| Produtos no catálogo | 49.688 |
| Ocorrências com reordered = 1 | 19.955.360 |
| Reorder rate global observada | 59,0062% |
| Média de itens por pedido com conteúdo disponível | 10,1071 |

**Item é uma ocorrência de produto em pedido, não quantidade física vendida.** Reorder rate é a proporção de ocorrências com `reordered = 1`: o usuário já havia comprado aquele produto. **Não representa probabilidade futura de recompra.** As métricas de itens usam `prior + train`; os totais de pedidos e usuários também consideram `test`.

### Produtos mais presentes em pedidos

| Produto | Pedidos distintos |
|---|---:|
| Banana | 491.291 |
| Bag of Organic Bananas | 394.930 |
| Organic Strawberries | 275.577 |
| Organic Baby Spinach | 251.705 |
| Organic Hass Avocado | 220.877 |

### Departamentos com mais ocorrências de itens

| Departamento | Ocorrências |
|---|---:|
| produce | 9.888.378 |
| dairy eggs | 5.631.067 |
| snacks | 3.006.412 |
| beverages | 2.804.175 |
| frozen | 2.336.858 |

Essas listas descrevem presença em pedidos e ocorrências na amostra, sem medir volume físico vendido ou atribuir causalidade.

## Limitações do dataset

As fontes não possuem preço, receita, custo, margem, ticket médio monetário, localização, dados demográficos, quantidade física por item ou datas completas de calendário. Portanto, não sustentam faturamento, margem, ticket médio monetário, crescimento mensal/anual, sazonalidade por calendário, retenção mensal ou métricas geográficas/demográficas.

Timestamps técnicos de ingestão e publicação **não são datas de compra**. `order_dow` permanece código de 0 a 6, sem atribuição não comprovada de nomes de dias. `days_since_prior_order` é limitado a 30 no dataset; sua média descreve o intervalo registrado, sem recuperar intervalos maiores. O intervalo ausente do primeiro pedido não é convertido em zero.

## Implementado x próximos passos

### Implementado

- [x] Raw
- [x] Bronze em Delta Lake
- [x] Schemas explícitos
- [x] Data Quality
- [x] Integridade referencial
- [x] Unicidade
- [x] Quarantine
- [x] Publication Gate
- [x] Silver em Delta Lake
- [x] Modelagem Gold
- [x] Gold em Delta Lake
- [x] Modelo dimensional
- [x] Testes automatizados
- [x] Execução real local
- [x] Execução no Azure Databricks e no Databricks Free Edition com dados sintéticos
- [x] [Lineage por tabela](docs/lineage.md), da Serving aos arquivos de origem, validado com dados sintéticos e, localmente, com o Instacart
- [x] [Histórico das execuções](docs/run_history.md) em Delta, com duração, linhas, resultado dos Gates e categoria da falha, e uma página no dashboard
- [x] [Alertas](docs/run_history.md#alertas) de falha, Serving atrasada, lentidão e falta de execução, por comando
- [x] Dashboard Streamlit com dados sintéticos, separado da execução real com o Instacart

A orquestração principal integra quarentena de erros de linha e relatórios de falhas parciais.
[Recuperação e limites de publicação](docs/recovery.md). O GitHub Actions executa Ruff e pytest
com Python 3.11 e Java 17; resultados históricos locais não substituem essa execução.

### Próximos passos

- [ ] Operação no Azure Databricks: agendamento, permissões por perfil, tabelas gerenciadas e volume real ([custo estimado](docs/databricks_execution.md#quanto-custaria-manter-agendado))
- [ ] CI/CD completo
- [ ] Envio automático dos alertas, que depende de agendamento
- [ ] Dashboard com os agregados aprovados da execução real

## Stack

- Python 3.11 — execução validada com 3.11.9.
- PySpark 3.5.7 e Apache Spark.
- Delta Lake / `delta-spark` 3.3.2.
- Java 17.
- pytest.
- Ruff.
- Git/GitHub.
- Azure Databricks 16.4 LTS (Spark 3.5.2) — validado com dados sintéticos.
- Databricks Free Edition (serverless, Spark 4.2.0) — validado com dados sintéticos.

## Dataset

O projeto usa dois conjuntos de dados:

- **Instacart Market Basket Analysis:** pedidos reais, publicados pela empresa sem identificar os clientes e disponíveis no [Kaggle](https://www.kaggle.com/c/instacart-market-basket-analysis). Foi usado apenas na execução local. Leia as [regras de uso](#regras-de-uso-da-base-do-instacart) antes de baixar ou compartilhar a base.
- **Dados sintéticos:** gerados por `src/demo_data.py` com seed fixa. São usados no dashboard e na validação no Databricks.

Arquivos do Instacart:

- `orders.csv`
- `products.csv`
- `aisles.csv`
- `departments.csv`
- `order_products__prior.csv`
- `order_products__train.csv`

Os datasets e as tabelas geradas não são versionados no GitHub. Os seis CSVs devem ser disponibilizados localmente em `data/raw/`.

### Regras de uso da base do Instacart

Resumo dos [termos de 15/05/2017](https://gist.github.com/jeremystan/582eba13d6ee27ed465c43dc78934700), lidos em 27/12/2026 em uma cópia no GitHub:

| Tema | O que os termos dizem | Como o projeto trata |
|---|---|---|
| Finalidade | Só uso não comercial | Projeto pessoal de estudo |
| Repasse | Proibido fornecer a base a terceiros | Os CSVs e as tabelas geradas ficam fora do GitHub e da nuvem |
| Identificação | Proibido tentar identificar pessoas | O projeto não faz isso |
| Publicar resultados | Não é mencionado | O dashboard usa dados sintéticos. O Início cita contagens, e este README traz também totais e rankings da execução local, publicados antes desta leitura |
| Prazo | Uso permitido enquanto a base estiver disponível no site do Instacart | Em aberto: a página oficial não abriu em 27/12/2026 (erro 404) |

Não foi possível comparar a cópia com a página oficial nem ler as regras da competição no Kaggle. Novos gráficos e resultados da base real só serão publicados com autorização do Instacart.

## Estrutura do projeto

```text
src/
├── bronze/
├── common/
├── quality/
├── silver/
└── gold/

tests/
├── bronze/
├── quality/
├── silver/
└── gold/

data/
├── raw/
├── bronze/
├── silver/
├── gold/
├── quarantine/
└── history/

docs/
```

O diretório `data/gold/` contém as quatro tabelas Delta locais; os dados reais são ignorados pelo Git.

## Testes

Em 30/12/2026, o CI aprovou **567 testes** com dados sintéticos e **43 testes de navegador**, em
Python 3.11 e Java 17. Outros 8 conferem os totais reais do Instacart e só rodam onde essa Gold
existe, porque ela não vai para o GitHub. O CI não processa a base completa nem roda no Databricks.

Na validação histórica com a base completa, eram 186 testes, incluindo 31 da Gold. Na revisão de
governança de 24/10/2026, eram 192.

Os testes protegem os comportamentos e as regras do pipeline: interpretação dos arquivos, preservação dos dados, classificação de falhas e recusa de publicação quando o Gate não aprova.

A cobertura inclui schemas, ingestão Bronze, parsing CSV, caminhos Windows com espaços, leitura/escrita Delta Lake, Data Quality, integridade referencial, unicidade, Quarantine, Publication Gate e publicação Silver.

Na Gold, cobre dimensão produto, fato de itens, fato de pedidos, comportamento por usuário, chaves, reconciliações sintéticas, prevenção de perdas/multiplicações, pedidos `test` com conteúdo desconhecido, taxas ponderadas e divisões sem denominador. As reconciliações completas e a releitura da Gold real são validações adicionais do executor local, documentadas na auditoria.

A suíte usa dados sintéticos e diretórios temporários, sem depender do dataset real. Uma fixture Spark compartilhada mantém uma única sessão durante os testes.

## Como executar

### Runtime local e Databricks

O projeto possui configuração explícita de runtime para execução local e no Azure Databricks. Em ambiente local, os caminhos das camadas são resolvidos a partir de `data/`. No Databricks, o pipeline aceita caminhos `dbfs:/`, `abfss://` e `/Volumes/`. A lógica de ingestão, qualidade, publicação e modelagem permanece a mesma entre os ambientes.

Requisitos: **Python 3.11** e **Java 17**, com `JAVA_HOME` configurado e Java disponível no `PATH`. As versões das dependências Python estão fixadas em `requirements.txt`.

Na raiz do projeto, em PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

A execução Windows validada utiliza os utilitários Hadoop em `C:\hadoop`, incluindo `bin\winutils.exe` e `bin\hadoop.dll`. Com esses componentes instalados, configure a sessão:

```powershell
$env:HADOOP_HOME = "C:\hadoop"
$env:PATH = "C:\hadoop\bin;$env:PATH"
```

Copie os seis CSVs diretamente para `data/raw/`, sem adicioná-los ao Git. Os testes não precisam desses arquivos.

Execute as verificações:

```powershell
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m pytest -q --ignore=tests/playwright
```

Para testar Spark sem consultar o Maven, defina `LAKEHOUSE_TEST_DELTA_JARS`
com os caminhos locais dos JARs Delta e suas dependências, separados por vírgula.
Sem essa variável, a fixture usa a resolução de dependências padrão do Delta.

O GitHub Actions executa o smoke test de Chromium em um job separado. Com
`pytest-playwright` e Chromium disponíveis, abra o dashboard na porta usada pelo teste, com
`python -m streamlit run app/streamlit_app.py --server.port=8504`. Em outro terminal, o mesmo teste pode ser executado com
`python -m pytest -q tests/playwright/test_pages_simple.py --browser chromium`.
O teste usa a demo sintética e grava capturas em diretórios temporários.

Para executar Bronze, a função existente `run_bronze_ingestion` lê Raw e substitui as tabelas Bronze:

```powershell
.\.venv\Scripts\python.exe -c "from src.bronze.ingest import run_bronze_ingestion; run_bronze_ingestion()"
```

Para rodar o pipeline completo com a base real, use 8 GiB de heap e 64 partições. Com a
configuração padrão, a etapa Silver falhou por falta de memória. O exemplo grava em uma pasta
separada e só lê os CSVs de `data/raw`; sem as duas variáveis de caminho, ele substitui as
tabelas de `data/`:

```powershell
$env:PYSPARK_SUBMIT_ARGS = "--driver-memory 8g pyspark-shell"
$env:DATA_BASE_PATH = "F:/lakehouse-instacart"
$env:RAW_PATH = "data/raw"
.\.venv\Scripts\python.exe -c "from src.common.spark import get_spark_session; from src.pipelines.run import run_pipeline; spark = get_spark_session('Instacart'); spark.conf.set('spark.sql.shuffle.partitions', '64'); print(run_pipeline('full', spark=spark)); spark.stop()"
```

O resultado está em [Lineage entre as camadas](docs/lineage.md#execução-local-com-o-instacart).

Com Bronze disponível e os testes aprovados, o módulo `src.silver.run_local` reavalia os seis Gates antes da primeira escrita Silver. A execução real usa 8 GiB de heap JVM e 64 partições de shuffle, configuradas apenas na sessão:

```powershell
$env:PYSPARK_SUBMIT_ARGS = "--driver-memory 8g pyspark-shell"
.\.venv\Scripts\python.exe -m src.silver.run_local
```

Esse comando substitui as tabelas Silver aprovadas, valida o resultado e gera uma auditoria local. Não altera permanentemente `src/common/spark.py`.

Com a Silver disponível, `src.gold.run_local` valida o baseline e as quatro Gold antes da primeira escrita. O comando abaixo **substitui as quatro tabelas Gold locais** e regenera a auditoria de dados:

```powershell
$env:PYSPARK_SUBMIT_ARGS = "--driver-memory 8g pyspark-shell"
.\.venv\Scripts\python.exe -m src.gold.run_local
```

A execução usa 64 partições de shuffle somente na sessão e verifica a releitura Delta. Os resultados de testes no relatório devem ser atualizados após executar novamente a suíte; o executor não inventa nem reaproveita resultados de testes.

## Decisões técnicas

- **Schemas explícitos, com `inferSchema=False`:** tornam os tipos esperados parte do contrato de ingestão.
- **FAILFAST e validação de cabeçalho:** fazem a leitura falhar diante de incompatibilidades detectadas, sem continuar silenciosamente com registros malformados.
- **Dialeto CSV do Instacart:** aspas delimitam campos e aspas duplicadas representam escape; esse comportamento é configurado e testado.
- **Paths compatíveis com Windows e espaços:** caminhos locais são resolvidos e normalizados antes do uso pelo Spark.
- **Overwrite nesta fase:** permite reexecução local sem acumular duplicações. A idempotência se refere aos registros de negócio; metadados de ingestão e publicação são renovados. Cada tabela tem sua própria transação Delta.
- **Fixture Spark única:** compartilha a sessão na suíte e mantém os destinos de teste em diretórios temporários.
- **Publication Gate antes da Silver:** exige decisão APPROVED antes da escrita; no fluxo real, todos os seis Gates são avaliados antes de publicar a primeira tabela.
- **Fatos em granularidades distintas e dimensão produto conformada:** separam contagem de pedidos de ocorrências de produtos e mantêm atributos de categoria consistentes.
- **Agregação antes dos joins quando apropriado:** evita multiplicar pedidos ao associar itens e medidas por usuário. Chaves inesperadamente duplicadas geram erro, sem deduplicação silenciosa.
- **Conteúdo desconhecido preservado:** pedidos test mantêm cesta NULL; divisões sem denominador também retornam NULL. Taxas combinadas usam a soma dos numeradores e denominadores.
- **Spark nativo, sem pandas ou UDF Python:** projeções antecipadas e intermediários reutilizáveis mantêm o processamento distribuído. As tabelas Gold não são particionadas por IDs de alta cardinalidade.
- **Publicação Gold após validação completa:** releitura com igualdade exata e reconciliações antes/depois da escrita. Cada tabela tem sua própria transação Delta; não há atomicidade conjunta das quatro tabelas. A execução histórica com o Instacart é anterior ao [registro de lineage](docs/lineage.md).

### Execução local no Windows

O encerramento do Spark pode registrar falha de limpeza de JAR temporário. Na execução Gold validada, o comando retornou código 1 após registrar `COMPLETE`: as quatro tabelas já haviam sido gravadas, relidas e reconciliadas. Não houve falha de publicação. Ruff e os testes posteriores passaram com código 0. [Detalhes técnicos](docs/gold_model.md).

### Orquestração e recuperação

```bash
python -m src.pipelines.run --stage full
# Ou uma etapa, com a camada anterior já disponível:
python -m src.pipelines.run --stage silver
python -m src.pipelines.run --stage gold
# Agregados da Serving, só no ambiente local; "full" termina na Gold:
python -m src.pipelines.run --stage serving
```

O executor principal preserva inválidos de linha em quarentena por tentativa
antes de recusar a publicação Silver. Na falha de escrita Silver/Gold, o relatório
identifica destinos concluídos e o destino com resultado desconhecido; a próxima
etapa não é executada. Isso oferece evidências para recuperação, sem criar
atomicidade entre tabelas. Consulte o [procedimento de recuperação](docs/recovery.md).

A publicação continua exigindo coordenação manual de consumo e escritores durante
uma recuperação. IAM corporativo, promoção atômica de releases e operação contínua
em Azure Databricks permanecem fora do escopo implementado nesta revisão.

## Autor

**Samuel de Andrade Maia — Data Engineer | Analytics Engineer**

Atuo na **Avanade** desde **20/10/2026**, como Analyst, Data Engineering (Engenheiro de Dados Pleno). Este é um **projeto pessoal de portfólio**; suas implementações, dados e resultados não representam entregas da Avanade ou de seus clientes.

[LinkedIn](https://www.linkedin.com/in/samuelmaia-analytics/) · [Portfólio](https://www.samuelmaia-analytics.com.br/) · [Currículo em PDF](https://samuelmaia-analytics.github.io/samuelmaia-analytics/assets/Samuel_Maia_Curriculo.pdf)
