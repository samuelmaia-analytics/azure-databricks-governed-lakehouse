<h1 align="center">Azure Databricks Governed Lakehouse</h1>

<p align="center"><strong>Um Lakehouse que confere as contagens antes de gravar.</strong></p>

<p align="center"><strong>Português</strong> · <a href="README.en.md">English</a> · <a href="https://www.samuelmaia-analytics.com.br/">Portfólio</a></p>

Um join sem granularidade definida multiplica linhas e distorce a análise sem gerar erro. Construí este Lakehouse em PySpark e Delta Lake para equipes de dados que precisam confiar nas contagens: cada camada confere os dados antes de gravar, e a publicação para quando algo não fecha.

[![CI](https://github.com/samuelmaia-analytics/azure-databricks-governed-lakehouse/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/samuelmaia-analytics/azure-databricks-governed-lakehouse/actions/workflows/ci.yml) Em 31/12/2026, **568 testes automatizados e 43 de navegador** passaram no CI, com dados sintéticos.

## Por que a contagem não infla

<picture>
  <source media="(prefers-color-scheme: light)" srcset="docs/architecture/grain/grain-pt-light.svg">
  <img src="docs/architecture/grain/grain-pt-dark.svg" alt="Três pedidos viram seis linhas no join direto. No projeto, os itens são agregados por pedido antes do join, o resultado continua com três linhas, e a Gold só é gravada depois das conferências." width="960">
</picture>

A animação usa pedidos fictícios e mostra dois exemplos, não uma execução. Uma chave repetida já é bloqueada no Publication Gate; a Gold confere de novo, porque um erro nesse ponto altera todas as contagens seguintes. O diagrama é gerado por [`generate_grain_diagram.py`](scripts/generate_grain_diagram.py).

## O que o pipeline garante, e como isso é testado

| Garantia | Como funciona | Teste |
|---|---|---|
| **Item repetido não infla o pedido** | A chave de pedido e produto é conferida antes de agregar. Repetição gera erro, sem deduplicação silenciosa. | [`test_duplicate_items_cannot_inflate_baskets`](tests/gold/test_fact_orders.py) |
| **Cesta desconhecida não vira zero** | Pedidos sem itens informados ficam com métricas nulas. | [`test_test_basket_metrics_unknown_and_coverage_zero`](tests/gold/test_user_behavior.py) |
| **Um dataset recusado impede todos** | O Gate avalia os seis antes da primeira escrita na Silver. | [`test_gate_refusal_prevents_all_silver_and_gold_writes`](tests/pipelines/test_execution.py) |
| **Linhas inválidas ficam guardadas** | Vão para a quarentena antes de a publicação ser recusada. | [`test_rejected_rows_quarantined_before_gate_refusal`](tests/pipelines/test_execution.py) |
| **A Gold não mistura execuções** | As tabelas da Silver precisam vir da mesma execução. | [`test_gold_refuses_mixed_silver_runs_before_writing`](tests/pipelines/test_gold_runs.py) |

**O que ainda não é garantido:** cada tabela tem a própria transação. Se a escrita falhar no meio, parte das tabelas pode ficar na versão nova, e a [recuperação](docs/recovery.md) é manual.

## Como funciona

<img src="docs/architecture/executive/architecture.gif" width="900" alt="Animação do fluxo: os arquivos são recebidos, registrados e conferidos; dados aprovados seguem para os resumos; em outra execução, o Gate bloqueia a publicação e as linhas com erro vão para a quarentena">

A animação mostra uma execução aprovada e outra recusada. Ela ilustra a ordem das etapas, não o tempo nem o volume. Veja também o [diagrama técnico](docs/architecture/technical/architecture.png) e as [evidências no código](docs/architecture/EVIDENCE.md).


| Camada | O que faz |
|---|---|
| Raw | Guarda os CSVs originais, só para leitura |
| Bronze | Lê com schema explícito e registra arquivo, lote e horário de ingestão |
| Data Quality | Aplica 35 regras de linha, 8 checks de integridade referencial e 6 de unicidade |
| Publication Gate | Aprova, pede revisão ou bloqueia cada dataset |
| Silver | Recebe somente datasets aprovados |
| Gold | Uma dimensão de produto, fatos de itens e de pedidos e um resumo por usuário |

Erro de integridade ou de unicidade bloqueia a publicação, assim como mais de 1% de linhas inválidas. Abaixo disso, o dataset fica em revisão. O executor principal guarda as linhas inválidas na quarentena antes de recusar a publicação. [Regras completas](docs/data_quality.md).

## Decisões técnicas

- **Pedidos e itens em fatos separados:** os itens são agregados por pedido antes do join, para não multiplicar pedidos. Chave duplicada gera erro, sem deduplicação silenciosa.
- **Conteúdo desconhecido não vira zero:** 75.000 pedidos da base não informam os itens. As métricas de cesta deles ficam nulas, e não como cestas vazias.
- **Schema explícito e leitura que falha:** sem inferência de tipos; um arquivo fora do formato interrompe a ingestão.
- **Gates avaliados antes da primeira escrita:** um dataset recusado impede a publicação dos demais. Cada tabela tem a própria transação, então não há atomicidade entre elas. Veja a [recuperação de falhas](docs/recovery.md).
- **Linhagem por tabela:** cada execução registra as versões lidas, e a origem pode ser seguida até os CSVs. [Como consultar](docs/lineage.md).

## O que foi validado

| Onde | Dados | Resultado |
|---|---|---|
| Computador local, 27/12/2026 | Base completa do Instacart | 3.421.083 pedidos e 33.819.106 ocorrências de produtos; totais iguais aos da execução de setembro, que não teve perdas nem multiplicações |
| Azure Databricks, 27/12/2026 | Sintéticos | Sete verificações aprovadas, entre elas a recusa do Gate, a repetição sem duplicar e os totais refeitos fora do Spark |
| Databricks Free Edition, 27/12/2026 | Sintéticos | As mesmas sete verificações aprovadas |
| GitHub Actions, 31/12/2026 | Sintéticos | 568 testes e 43 de navegador aprovados; outros 8 dependem da base real e não rodam no CI |

Uma ocorrência é um produto em um pedido, não a quantidade vendida. Detalhes: [Silver](docs/silver_publication.md), [Gold](docs/gold_model.md), [linhagem](docs/lineage.md#execução-local-com-o-instacart) e [Databricks](docs/databricks_execution.md#execuções-no-databricks).

## Limites

- As execuções no Databricks foram manuais e pequenas, em ambientes criados só para o teste.
- Manter uma execução diária custaria cerca de US$ 39 por mês, [segundo a estimativa de 27/12/2026](docs/databricks_execution.md#quanto-custaria-manter-agendado), quase tudo em rede.
- Os [alertas](docs/run_history.md#alertas) rodam por comando.
- O dashboard usa dados sintéticos, separados da execução com o Instacart.
- A base não tem preço, receita, localização nem datas completas. Por isso, não sustenta faturamento, crescimento ou sazonalidade.

### Próximos passos

- [ ] Operação no Azure Databricks: agendamento, permissões por perfil, tabelas gerenciadas e volume real
- [ ] CI/CD completo, com implantação contínua
- [ ] Envio automático dos alertas, que depende de agendamento
- [ ] Dashboard com os agregados aprovados da execução real, se o Instacart autorizar

## Como executar

Requisitos: Python 3.11 e Java 17, com `JAVA_HOME` configurado. Em PowerShell, na raiz do projeto:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

No Windows, o Spark também precisa dos utilitários Hadoop (`winutils.exe` e `hadoop.dll`), aqui em `C:\hadoop\bin`:

```powershell
$env:HADOOP_HOME = "C:\hadoop"
$env:PATH = "C:\hadoop\bin;$env:PATH"
```

Dashboard com dados sintéticos:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app/streamlit_app.py
```

Lint e testes, sem a base real:

```powershell
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m pytest -q --ignore=tests/playwright
```

Para testar sem consultar o Maven, informe em `LAKEHOUSE_TEST_DELTA_JARS` os caminhos dos JARs do Delta, separados por vírgula. Os testes de navegador precisam de `pytest-playwright`, do Chromium e do dashboard aberto na porta 8504:

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/playwright/test_pages_simple.py --browser chromium
```

Pipeline completo com a base real: copie os seis CSVs para `data/raw/` e use 8 GiB de memória, porque a configuração padrão falhou na Silver. Sem as duas variáveis de caminho, o comando substitui as tabelas de `data/`:

```powershell
$env:PYSPARK_SUBMIT_ARGS = "--driver-memory 8g pyspark-shell"
$env:DATA_BASE_PATH = "F:/lakehouse-instacart"
$env:RAW_PATH = "data/raw"
.\.venv\Scripts\python.exe -c "from src.common.spark import get_spark_session; from src.pipelines.run import run_pipeline; spark = get_spark_session('Instacart'); spark.conf.set('spark.sql.shuffle.partitions', '64'); print(run_pipeline('full', spark=spark)); spark.stop()"
```

Para repetir no Databricks, siga o [passo a passo](docs/databricks_execution.md#como-repetir).

## Dados

- **Instacart Market Basket Analysis:** pedidos reais, sem identificação dos clientes, disponíveis no [Kaggle](https://www.kaggle.com/c/instacart-market-basket-analysis). Usado só na execução local.
- **Dados sintéticos:** gerados por `src/demo_data.py`, usados nos testes, no dashboard e no Databricks.

### Regras de uso da base do Instacart

Resumo dos [termos de 15/05/2017](https://gist.github.com/jeremystan/582eba13d6ee27ed465c43dc78934700), lidos em 27/12/2026 em uma cópia no GitHub. A página oficial não abriu (erro 404), e as regras da competição no Kaggle não foram lidas.

| Tema | O que os termos dizem | Como o projeto trata |
|---|---|---|
| Finalidade | Só uso não comercial | Projeto pessoal de estudo |
| Repasse | Proibido fornecer a base a terceiros | CSVs e tabelas ficam fora do GitHub e da nuvem |
| Identificação | Proibido tentar identificar pessoas | O projeto não faz isso |
| Publicar resultados | Não é mencionado | Ficam só contagens e indicadores de validação já publicados; novos resultados dependem de autorização do Instacart |

## Autoria

Projeto pessoal de **Samuel de Andrade Maia**. Atuo na Avanade desde outubro de 2026, como Analyst, Data Engineering. O código, os dados e os resultados daqui não representam entregas da Avanade ou de seus clientes.

[LinkedIn](https://www.linkedin.com/in/samuelmaia-analytics/) · [Portfólio](https://www.samuelmaia-analytics.com.br/) · [Currículo em PDF](https://www.samuelmaia-analytics.com.br/assets/Samuel_Maia_Curriculo.pdf)
