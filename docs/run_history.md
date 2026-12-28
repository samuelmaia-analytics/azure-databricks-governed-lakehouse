# Histórico das execuções

Cada execução de `src.pipelines.run` acrescenta uma linha à tabela Delta
`history/pipeline_runs`, tanto em caso de sucesso quanto de falha. O pipeline nunca lê essa
tabela, e linhas anteriores não são alteradas.

| Coluna | Conteúdo |
|---|---|
| `run_id`, `batch_id` | Execução e lote, os mesmos do [lineage](lineage.md) |
| `runtime`, `requested_stage` | Ambiente e etapa pedida (`full`, `bronze`, `silver`, `gold` ou `serving`) |
| `status` | `SUCCESS` ou `FAILED` |
| `started_at`, `finished_at`, `duration_seconds` | Horários e duração total |
| `failed_stage`, `error_type`, `error_category` | Etapa, tipo e categoria da falha |
| `details` | JSON com linhas, duração por etapa, Gates e resultado de cada regra e check |

A mensagem original do erro e os caminhos da quarentena não são gravados, porque podem conter
dados ou nomes de pastas. A quarentena aparece só com a quantidade de linhas.

## Categorias de falha

| Categoria | Situação |
|---|---|
| `GATE_REJECTED` | O Publication Gate recusou a Silver |
| `MIXED_BATCHES`, `MIXED_RUNS` | Tabelas de lotes ou execuções diferentes |
| `SOURCE_NOT_FOUND`, `INVALID_SOURCE` | Entrada ausente ou CSV fora do formato |
| `EMPTY_SOURCE` | Tabela Gold vazia na publicação da Serving |
| `OUT_OF_MEMORY`, `DISK_FULL` | Falta de memória ou de espaço em disco |
| `PERMISSION_DENIED`, `CONNECTION_LOST` | Acesso negado ou conexão com o Spark perdida |
| `UNKNOWN` | Causa não reconhecida; consulte os logs |

A categoria vem do tipo do erro ou de textos conhecidos do Spark. Ela orienta a investigação,
mas não substitui os logs.

## Publicação da Serving

```powershell
.\.venv\Scripts\python.exe -m src.pipelines.run --stage serving
```

A etapa publica os três agregados a partir da Gold atual e grava uma linha como as demais. Em
`details`, `gold_run_id` indica a execução da Gold usada; `batch_id` fica vazio, porque o lote
já está na linha dessa execução. O manifesto dos agregados guarda os dois identificadores.

`full` continua terminando na Gold. Os agregados vão para `serving/`, na pasta do projeto, mesmo
com outra base configurada. `SERVING_PATH` muda o local. A etapa é recusada no Databricks, onde esse disco é temporário.

## Onde fica

A tabela fica em `history/`, dentro da base configurada. `HISTORY_PATH` muda o local. Se só os
caminhos das camadas forem informados, sem uma base, o histórico depende dessa variável.

O campo `history` do relatório informa o que aconteceu com o registro:

| Valor | Significado |
|---|---|
| `RECORDED` | Linha gravada |
| `NOT_CONFIGURED` | Nenhum local definido |
| `FAILED` | A gravação falhou; o resultado do pipeline não muda |
| `UNAVAILABLE` | O Spark não abriu, então não havia como gravar |

## Consultar

```python
from src.common.runtime import RuntimeConfig
from src.common.spark import get_spark_session
from src.pipelines.history import history_path

spark = get_spark_session("Histórico")
runs = spark.read.format("delta").load(history_path(RuntimeConfig.from_env()))
runs.orderBy("started_at", ascending=False).drop("details").show(truncate=False)
```

## Alertas

```powershell
.\.venv\Scripts\python.exe -m src.pipelines.alerts
.\.venv\Scripts\python.exe -m src.pipelines.alerts --max-hours 24
```

O comando só lê o histórico e mostra o que precisa de atenção:

| Alerta | Quando aparece |
|---|---|
| `FALHA` | A última tentativa de uma etapa falhou. Some quando essa etapa volta a ter sucesso |
| `SERVING ATRASADA` | Uma Gold terminou depois da última publicação da Serving |
| `LENTIDÃO` | A última execução com sucesso levou mais que o dobro da mediana das 5 anteriores com o mesmo comando e ambiente |
| `SEM EXECUÇÃO` | Nada terminou dentro do prazo de `--max-hours`; sem a opção, não é verificado |

| Código de saída | Significado |
|---|---|
| 0 | Nenhum alerta |
| 1 | Há alertas, ou o comando parou por um erro inesperado |
| 2 | Não verificado: histórico não encontrado ou opção inválida |

Com menos de 5 execuções anteriores, a lentidão não é avaliada. Ela também não considera o
volume de dados: uma carga maior pode gerar o alerta. Se a Serving nunca foi publicada por
`--stage serving`, o atraso não é avaliado.

## No dashboard

A página **Execuções** mostra sete execuções reais do pipeline com dados sintéticos: três completas
concluídas, duas recusadas de propósito e duas publicações da Serving. Para cada uma, mostra os
alertas que o comando apontaria logo depois dela, calculados pelo mesmo código. A lentidão não
aparece, porque exige cinco execuções anteriores iguais, e o prazo sem execução não é avaliado.

A página lê `app/data/pipeline_runs.json`, exportado da tabela, e não abre o Spark. Para gravar
outra sequência, em cerca de três minutos:

```powershell
.\.venv\Scripts\python.exe -m src.demo_runs
```

O comando usa uma pasta temporária e só altera esse arquivo.

## Limites

- Uma execução encerrada à força, por exemplo ao fechar o terminal, não deixa linha.
- A publicação da Serving só é registrada quando feita por `--stage serving`.
- Os alertas só aparecem quando o comando é executado; nada é enviado por e-mail.
- Uma falha ao abrir o Spark ou ao gravar o histórico não deixa linha e, por isso, não gera alerta.
- Não há limpeza automática das linhas antigas.
