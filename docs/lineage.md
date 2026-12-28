# Lineage entre as camadas

Cada escrita Bronze, Silver e Gold do pipeline registra a própria origem no histórico da
tabela Delta (`userMetadata`). O registro faz parte do mesmo commit dos dados: ou os dois
existem, ou nenhum. Nenhuma coluna é adicionada às tabelas.

| Escrita | O que fica registrado |
|---|---|
| Bronze | Execução, lote e nome do arquivo de origem |
| Silver | Execução, lote e versão da tabela Bronze lida |
| Gold | Execução e versão de cada tabela Silver usada |
| Serving | Execução (`gold_run_id`) e versão de cada tabela Gold (`source_versions`), no manifesto |

As etapas Silver e Gold leem versões fixas da camada anterior. Assim, as verificações, a
escrita e o registro se referem aos mesmos dados. O relatório de execução informa `run_id` e
`batch_id`.

## Consultar a origem

```powershell
.\.venv\Scripts\python.exe -m src.pipelines.trace --table gold.gold_fact_orders
.\.venv\Scripts\python.exe -m src.pipelines.trace --table gold.gold_fact_orders --version 3
.\.venv\Scripts\python.exe -m src.pipelines.trace --aggregate gold_summary
```

O comando só lê. Tabelas gravadas antes deste registro, ou por outros meios, aparecem como
`origem não registrada`; a origem nunca é deduzida.

## Lotes e execuções misturados

A Silver só é gravada se os seis conjuntos Bronze vierem do mesmo lote. A Gold só é gravada se
as seis tabelas Silver vierem da mesma execução. Tabelas Silver sem origem registrada também
são recusadas; reexecute a Silver para registrá-la. A Serving aplica a mesma regra às quatro
tabelas Gold. Consulte
[Recuperação de publicação parcial](recovery.md).

Commits de manutenção do Delta (`OPTIMIZE` e `VACUUM`) não mudam os dados e, por isso, não
mudam a origem.

## `source_hash` da Serving

O valor identifica as tabelas Gold e as versões lidas. Qualquer novo commit na Gold o altera,
mesmo sem mudança no esquema ou na quantidade de linhas. Ele não substitui o `sha256`, que
protege o arquivo publicado.

## Validação

Os testes automatizados cobrem o caminho completo com arquivos sintéticos. O notebook de
validação também passou no Azure Databricks e no Databricks Free Edition, incluindo a recusa de
lotes e de execuções misturados; veja
[Execução com lineage](databricks_execution.md#execução-com-lineage). As tabelas locais
geradas antes deste registro aparecem sem origem.

### Execução local com o Instacart

Em 27/12/2026, o commit `1b1f14e` processou a base completa em Windows, em uma pasta separada
das tabelas anteriores. Os seis Gates aprovaram os dados, e os totais foram iguais aos da
[auditoria da Gold](gold_publication_audit.json):

| Total | Valor |
|---|---|
| Itens | 33.819.106 |
| Itens recomprados | 19.955.360 |
| Pedidos | 3.421.083 |
| Usuários | 206.209 |
| Produtos | 49.688 |

A origem das quatro tabelas Gold e dos três agregados da Serving foi seguida até os seis
arquivos CSV, todos da mesma execução. O pipeline levou 156 segundos com 8 GiB de heap e 64
partições; é uma medição única, sem valor de comparação. Uma tentativa anterior, com a memória
padrão, falhou na Silver antes de gravar essa camada.

Essa execução não rodou na nuvem, e o dashboard continua usando dados sintéticos.

## Limites

- O histórico do Delta expira, em 30 dias por padrão. Depois disso, a origem das versões
  antigas deixa de estar disponível.
- O registro é por tabela, não por linha ou coluna.
- A versão do código não é registrada.
- As leituras de `src.silver.run_local` e `src.gold.run_local`, usadas na auditoria local, não
  registram origem.
