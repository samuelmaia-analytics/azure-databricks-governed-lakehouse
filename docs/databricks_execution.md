# Fase 4 — preparação para Azure Databricks

**Pipeline validado no Azure Databricks e no Databricks Free Edition com dados sintéticos.
Operação contínua e volume real ainda não validados.**

## Execuções no Databricks

Em 27/12/2026, o notebook [validacao_databricks.py](../notebooks/validacao_databricks.py)
executou o mesmo pipeline em dois ambientes:

| | Azure Databricks | Databricks Free Edition |
|---|---|---|
| Código | commit `32617bd` | commit `954c8b9` |
| Compute | Job em uma máquina `Standard_D4ds_v4` | Serverless |
| Versões | 16.4 LTS, Spark 3.5.2, Python 3.12.3 | Spark 4.2.0, Python 3.12.3 |
| Bronze, Silver e Gold completos | Aprovado | Aprovado |
| Segunda execução com as mesmas contagens na Gold | Aprovado | Aprovado |
| Totais da Gold iguais ao cálculo feito fora do Spark | Aprovado | Aprovado |
| Gate recusa item repetido, sem gravar Silver nem Gold | Aprovado | Aprovado |

Os totais foram iguais nos dois: 500 pedidos, 6.459 itens, 2.417 recompras, 100 produtos e
60 usuários, todos sintéticos. No Azure, o Job levou 10min15s, incluindo a partida da máquina;
esse tempo não serve como medida de desempenho. O workspace foi criado só para o teste.

### Execução com lineage

No mesmo dia, a versão do notebook no commit `83df5ed` rodou no Databricks Free Edition
(serverless, Spark 4.2.0). As quatro verificações da tabela foram aprovadas de novo, com os
mesmos totais, e mais duas:

- a origem de `gold_fact_orders` foi seguida até os três arquivos CSV;
- a Silver recusou tabelas Bronze de lotes diferentes, sem gravar nada.

Ainda no mesmo dia e ambiente, o notebook no commit `e06cfb9` foi aprovado em sete
verificações, com os mesmos totais. A nova confere que a Gold recusa tabelas Silver de
execuções diferentes, sem gravar nada.

No Azure Databricks, o commit `9349ec6` da `main` foi aprovado nas mesmas sete verificações,
com totais iguais. O Job usou uma máquina `Standard_D4ds_v4` com 16.4 LTS (Spark 3.5.2) e levou
13min12s, incluindo a partida; esse tempo não serve como medida de desempenho. O workspace foi
criado só para o teste. Consulte [Lineage entre as camadas](lineage.md).

### Como repetir

- **Free Edition:** crie uma pasta Git com este repositório na sua pasta de usuário, importe o
  notebook, conecte ao Serverless e use **Run all**.
- **Azure Databricks:** em um workspace com Unity Catalog, crie um Job com uma tarefa de
  notebook, origem **Git provider**, caminho `notebooks/validacao_databricks` e um cluster de
  Job **Single node**. O workspace e a máquina geram custo; remova o que não for usar.

O notebook cria o volume `lakehouse_validacao` no catálogo e schema atuais e grava só nele.

### O que ainda não foi comprovado

Desempenho com volume real, Jobs agendados, permissões por perfil e tabelas gerenciadas do
Unity Catalog. As tabelas foram gravadas por caminho em um volume apenas para o teste; para uso
contínuo, vale a decisão descrita em [Storage e Unity Catalog](#storage-e-unity-catalog).

### Quanto custaria manter agendado

Estimativa para uma execução por dia, com a mesma máquina e o mesmo tempo do teste (13min12s,
dados sintéticos). Preços públicos de East US em 27/12/2026, em dólar e sem impostos.

| Parte | Conta | Por mês (30 dias) |
|---|---|---|
| Máquina `Standard_D4ds_v4` e Databricks | 6,6 h × (US$ 0,226 + 0,75 DBU × US$ 0,30) | US$ 2,98 |
| Rede do workspace | 720 h × (US$ 0,045 do NAT Gateway + US$ 0,005 do IP público) | US$ 36,00 |
| **Total estimado** | | **US$ 38,98** |

A rede é cobrada por hora, mesmo sem nenhuma execução: um workspace criado com a rede padrão
recebe um NAT Gateway automaticamente
([documentação](https://learn.microsoft.com/en-us/azure/databricks/security/network/classic/secure-cluster-connectivity)).
Ficam fora da conta armazenamento, disco e tráfego. Um volume maior aumenta a parte da máquina.
Por causa do custo fixo, o ambiente foi removido depois do teste. Consulte os preços atuais na
[API de preços do Azure](https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices)
antes de decidir.

## Preparação para o Azure Databricks

As seções seguintes registram a fase de preparação, anterior a essas execuções.

Esta fase adapta configuração, paths, aquisição de SparkSession e orquestração.
Não provisiona recursos, configura credenciais, transfere dados ou executa Jobs
remotos. A validação usa testes sintéticos e mocks; a execução real comprovada
continua sendo a local em Windows das fases Bronze, Silver e Gold.

## Inspeção e ajustes

O código anterior resolvia todos os paths com pathlib, verificava arquivos CSV
no filesystem do driver e construía sessões com master local e Delta via pip.
Esses comportamentos não são adequados para URIs distribuídas ou uma sessão
Databricks já existente.

- `src/common/paths.py` normaliza paths locais e preserva dbfs:/, abfss:// e
  /Volumes/. URIs remotas não passam por Path.resolve().
- `src/common/runtime.py` centraliza runtime, defaults e overrides das camadas.
- `src/common/spark.py` mantém o builder local e reutiliza a sessão da plataforma
  em DATABRICKS. Sem sessão ativa/fornecida, falha explicitamente; não cria local[*].
- Bronze mantém verificação local antecipada e usa Spark para verificar acesso
  e cabeçalhos remotos antes da primeira escrita. Esse preflight não garante que
  todo o conteúdo posterior esteja válido; erros de leitura continuam propagados.
- Silver e Quarantine aceitam destinos Spark sem convertê-los para paths locais.
- Os módulos Gold de transformação continuam independentes de armazenamento.

Os executores `src.silver.run_local` e `src.gold.run_local` continuam sendo
ferramentas **exclusivamente locais de auditoria**, com paths do repositório,
baseline fixo, inventário de arquivos, relatórios e recursos locais específicos.
Eles recusam runtime DATABRICKS antes de acessar dados. Não são entrypoints de Jobs.
HADOOP_HOME, winutils e heap do driver pertencem ao ambiente local, não ao runtime
compartilhado. Não foi adicionada configuração Windows ao código compartilhado.

## Configuração

RuntimeConfig é uma dataclass imutável, sem acesso a storage ao ser construída.
Pode ser fornecida diretamente ou criada com RuntimeConfig.from_env().

| Variável | Comportamento |
|---|---|
| RUNTIME_ENV | LOCAL ou DATABRICKS, sem distinção de maiúsculas/minúsculas |
| DATA_BASE_PATH | Base genérica; no LOCAL, default é data/ do repositório |
| DATABRICKS_BASE_PATH | No DATABRICKS, tem precedência sobre DATA_BASE_PATH |
| RAW_PATH | Override do diretório Raw |
| BRONZE_PATH | Override do diretório Bronze |
| SILVER_PATH | Override do diretório Silver |
| GOLD_PATH | Override do diretório Gold |
| QUARANTINE_PATH | Override do diretório Quarantine |
| HISTORY_PATH | Local do [histórico das execuções](run_history.md); por padrão, `history/` na base |

Sem RUNTIME_ENV, DATABRICKS_RUNTIME_VERSION sinaliza DATABRICKS; fora da plataforma,
o default é LOCAL. Recomenda-se configuração explícita nos Jobs. Databricks exige
uma base ou todos os cinco overrides: nunca usa silenciosamente o disco do driver.
Cada override prevalece sobre sua base. Bases derivam raw/bronze/silver/gold/quarantine.
Paths iguais ou aninhados entre camadas são recusados; componentes relativos que
escapem do diretório de um dataset também são recusados. A checagem é lexical:
aliases externos, mounts e permissões precisam ser revisados no workspace real.

Exemplo **ilustrativo**, sem storage configurado:

```text
RUNTIME_ENV=DATABRICKS
DATABRICKS_BASE_PATH=abfss://<container>@<account>.dfs.core.windows.net/<project>
RAW_PATH=/Volumes/<catalog>/<schema>/<volume>/raw
```

Nenhum nome real, secret, chave ou token é definido pelo projeto. Não versionar
.env com credenciais. Permissões, identidades e eventuais secrets devem ser
administrados na plataforma; aceitar um formato de path não concede acesso.

## Storage e Unity Catalog

Unity Catalog Volumes é a opção preferencial para os **arquivos Raw**, quando
disponível. Volumes organizam arquivos não tabulares sob
`/Volumes/<catalog>/<schema>/<volume>/`. O suporte sintático a dbfs:/ serve à
compatibilidade, não representa adoção de DBFS root, cuja utilização não é a
recomendação atual. Referências: [Volumes](https://learn.microsoft.com/en-us/azure/databricks/volumes/)
e [DBFS](https://learn.microsoft.com/en-us/azure/databricks/dbfs/).

Para tabelas Delta, duas opções permanecem abertas:

1. **Managed tables em Unity Catalog:** nomes catalog.schema.table, localização
   e ciclo de vida gerenciados pela plataforma. Exigirá um adaptador de leitura e
   escrita por nome de tabela; saveAsTable ainda não está implementado.
2. **External Delta paths:** diretórios abfss:// autorizados por configuração e
   permissões do workspace. Os entrypoints atuais usam format("delta").load/save
   por path; registro como external table ainda será configurado.

Não usar o diretório Raw de um Volume como localização de tabelas UC. Separar
arquivos e tabelas e decidir armazenamento, permissões e registro com o workspace
real. O projeto está preparado para paths de Volumes, mas não declara catálogos,
schemas, volumes ou external locations e não cria tabelas managed automaticamente.

## Arquitetura e entrypoints

```text
RuntimeConfig → SparkSession fornecida/ativa ou builder local
    ↓
Raw → Bronze → Data Quality + checks → Publication Gate → Silver → Gold
                                         ↓ recusa
                                  falha explícita; Gold não executa
```

`src/pipelines/stages.py` orquestra as funções já existentes. Não duplica regras
de qualidade nem transformações Gold. `src/pipelines/run.py` oferece uma única
CLI e API por etapa, evitando quatro wrappers redundantes:

```powershell
# Na raiz do repositório, após configurar o ambiente e fontes.
# Estes comandos escrevem dados e NÃO foram executados sobre dados reais nesta fase.
.\.venv\Scripts\python.exe -m src.pipelines.run --stage bronze
.\.venv\Scripts\python.exe -m src.pipelines.run --stage silver
.\.venv\Scripts\python.exe -m src.pipelines.run --stage gold
.\.venv\Scripts\python.exe -m src.pipelines.run --stage full
```

Em uma futura task de Databricks Jobs, com o pacote src importável e a sessão da
plataforma disponível, a chamada equivalente é:

```python
from src.common.runtime import RuntimeConfig
from src.pipelines.run import run_pipeline

result = run_pipeline("full", config=RuntimeConfig.from_env(), spark=spark)
print(result)
```

A sessão fornecida ou pertencente ao Databricks nunca é encerrada pelo pipeline.
Uma sessão adquirida internamente no modo LOCAL é encerrada ao terminar, inclusive
em falhas. Não há criação de sessão durante imports. No modo remoto não são
aplicados master local, extensões Delta por pip ou limites de memória locais.

A disponibilização do código no Job (checkout Git e raiz no Python path, ou futuro
wheel) e o modo de compute ainda serão configurados. Não instalar cegamente o
requirements.txt local com versões fixas de pyspark/delta-spark no Databricks
Runtime: a plataforma fornece esses componentes e a compatibilidade será validada
no workspace. Um notebook pode servir como chamada fina, sem mover a lógica para
células; nenhum notebook ou Job remoto foi criado nesta etapa.

## Gates, falhas e limites da orquestração

A etapa Silver lê todos os datasets Bronze, executa regras de linha e os 14 checks
e avalia os seis Gates antes de qualquer escrita Silver. BLOCKED e NEEDS_REVIEW
interrompem toda a etapa. O pipeline completo não segue para Gold nem reutiliza
silenciosamente uma Silver anterior após recusa. As decisões acompanham a exceção.

Gold reutiliza os quatro builders existentes e valida chaves, contagens, cobertura
de produtos e reconciliações de itens/reorders/pedidos antes de escrever qualquer
saída. Não depende de contagens fixas do Instacart. O relatório final contém status
e contagens por etapa; falhas propagam PipelineFailure com o resumo parcial e a
exceção original como causa. A CLI imprime esse resumo e termina com erro.

Quarantine possui path configurável e função de persistência compatível. Sua escrita
continua explícita; o orquestrador não envia automaticamente datasets bloqueados
para Quarantine. Não foi alterada a semântica do Gate.

As escritas continuam em overwrite e as transações Delta são por tabela. Uma falha
de I/O pode deixar tabelas anteriores publicadas; não há rollback entre camadas ou
atomicidade de todo o pipeline. Etapas isoladas pressupõem entradas válidas da
camada anterior. O chamador deve impedir escritas concorrentes nas fontes durante
a execução. Retries, publicação coordenada
e releitura auditável remota permanecem evoluções futuras. Os executores locais
de auditoria têm verificações adicionais e não são chamados pelo fluxo portátil.

## Validação e o que ainda não foi executado

Testes cobrem runtime, precedência de configuração, paths locais/Windows e URIs,
sessão local e reutilização Databricks, dispatch e lifecycle, comportamento de
Gate APPROVED/BLOCKED/NEEDS_REVIEW e falhas antes da escrita. O fluxo sintético
exercita as transformações reais de qualidade e Gold com armazenamento simulado.
As interfaces remotas são mocks: os testes não acessam Azure ou URIs de rede.
Os testes locais existentes continuam usando CSVs sintéticos e Delta temporário.

Não houve provisionamento Azure, upload de dados, execução de notebook/Job remoto,
configuração de Unity Catalog, novo processamento dos dados reais ou publicação
Silver/Gold nesta fase. O README mantém a execução Azure como pendente.
