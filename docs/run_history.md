# Histórico das execuções

Cada execução de `src.pipelines.run` acrescenta uma linha à tabela Delta
`history/pipeline_runs`, tanto em caso de sucesso quanto de falha. O pipeline nunca lê essa
tabela, e linhas anteriores não são alteradas.

| Coluna | Conteúdo |
|---|---|
| `run_id`, `batch_id` | Execução e lote, os mesmos do [lineage](lineage.md) |
| `runtime`, `requested_stage` | Ambiente e etapa pedida (`full`, `bronze`, `silver` ou `gold`) |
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
| `OUT_OF_MEMORY`, `DISK_FULL` | Falta de memória ou de espaço em disco |
| `PERMISSION_DENIED`, `CONNECTION_LOST` | Acesso negado ou conexão com o Spark perdida |
| `UNKNOWN` | Causa não reconhecida; consulte os logs |

A categoria vem do tipo do erro ou de textos conhecidos do Spark. Ela orienta a investigação,
mas não substitui os logs.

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

## No dashboard

A página **Execuções** mostra cinco execuções reais do pipeline com dados sintéticos, duas delas
recusadas de propósito. Ela lê `app/data/pipeline_runs.json`, exportado da tabela, e não abre o
Spark. Para gravar outra sequência, em cerca de dois minutos:

```powershell
.\.venv\Scripts\python.exe -m src.demo_runs
```

O comando usa uma pasta temporária e só altera esse arquivo.

## Limites

- Uma execução encerrada à força, por exemplo ao fechar o terminal, não deixa linha.
- A publicação da Serving não faz parte do histórico.
- Não há alertas nem limpeza automática das linhas antigas.
