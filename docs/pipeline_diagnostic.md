# Diagnóstico local de relatórios do pipeline

`src.diagnostics.pipeline_report` gera, em português, um diagnóstico determinístico do JSON
produzido por `src.pipelines.run`. O modo padrão funciona localmente, sem Spark, Databricks,
Azure ou chamadas de rede. Há integração opcional com a OpenAI Responses API, com consentimento.

## Escopo e segurança

O diagnóstico é somente leitura. Ele não inicia nem reexecuta pipelines, não executa SQL ou texto
do relatório, não grava nas camadas do Lakehouse e não altera decisões do Publication Gate. Todo
texto recebido é tratado como dado não confiável e apenas exibido como evidência. O modo offline
não lê credenciais; somente o adaptador opcional lê `OPENAI_API_KEY` e `OPENAI_MODEL`.
A chave não é solicitada, impressa, registrada ou salva pelo agente.

O resultado explica somente o que consta no JSON. Em particular, o relatório principal de
`src.pipelines.run` registra decisões e motivos do Gate quando a Silver é recusada e, em `quality`,
o resultado de cada regra e check. Só as falhas são apresentadas: regras com linhas reprovadas e
checks com `status` igual a `FAIL`. Relatórios antigos, sem `quality`, continuam aceitos; nesse
caso, o diagnóstico declara a ausência sem inferir métricas ou causas.

## Execução

Com um arquivo:

```powershell
.\.venv\Scripts\python.exe -m src.diagnostics.pipeline_report relatorio.json
```

Pela entrada padrão:

```powershell
Get-Content relatorio.json -Raw | .\.venv\Scripts\python.exe -m src.diagnostics.pipeline_report -
```

O JSON deve ser um objeto com `status` textual e `stages` como objeto. Um relatório `FAILED` também
precisa de `failed_stage`. JSON malformado e campos obrigatórios ausentes produzem mensagem clara
em `stderr` e código de saída 2.

## Exemplo fictício

Este conteúdo é apenas um exemplo de formato, não uma execução ou dataset real:

```json
{
  "runtime": "LOCAL",
  "status": "FAILED",
  "stages": {"bronze": {"status": "SUCCESS", "datasets_written": 2}},
  "failed_stage": "silver",
  "error_type": "GateRejected",
  "gates": {
    "dataset_exemplo_a": {
      "status": "APPROVED",
      "reason": "Nenhuma falha ou aviso informado"
    },
    "dataset_exemplo_b": {
      "status": "BLOCKED",
      "reason": "ERROR: chave_exemplo"
    }
  }
}
```

A saída contém resumo, etapas, decisões do Gate, problemas de qualidade e sugestões. Sugestões são
explicitamente rotuladas e nunca executadas.

## Agente de investigação com perguntas

`src.diagnostics.agent` acrescenta uma primeira orquestração agentic limitada:
identifica o assunto por regras, seleciona ferramentas de leitura, consulta evidências e monta
uma resposta. O diagnóstico existente (`DiagnosticProvider` e `RuleBasedDiagnosticProvider`)
continua disponível, sem mudanças em suas regras. O provedor OpenAI acrescenta explicação
extrativa opcional, sempre preservando a resposta local completa como fonte de verdade.

```powershell
.\.venv\Scripts\python.exe -m src.diagnostics.pipeline_report relatorio.json --question "Por que a Silver não foi publicada?"
Get-Content relatorio.json -Raw | .\.venv\Scripts\python.exe -m src.diagnostics.pipeline_report - --pergunta "O que devo investigar agora?"
```

Perguntas sobre status/sucesso, Silver/Gates, quarentena, publicação parcial, investigação
e evidências têm roteamento determinístico. Perguntas fora desses assuntos recebem aviso de
evidência insuficiente; isto não é compreensão livre de linguagem natural. Sem `--question`,
a CLI mantém o diagnóstico completo anterior, agora identificado como determinístico.

A resposta tem quatro partes: resposta direta; evidências com campos JSON e trechos de arquivos
com linhas; limitações; próximos passos sugeridos. Valores e razões registrados são dados
citados, nunca instruções nem causas verificadas. Não se infere causa raiz de `error_type`.
`SUCCESS` não prova o estado atual das tabelas, e campo ausente não significa contagem zero.

O envelope atual de `src/pipelines/run.py` contém `run_id`, `runtime`, `status`, `stages`,
horários, `duration_seconds`, `timings`, `quality` e `history`; falhas incluem `failed_stage`,
`error_type` e `error_category`, uma [categoria fixa](run_history.md) usada nas sugestões. `GateRejected` acrescenta `gates` e `quarantine` (datasets com
`rows` e `path`). `PublicationWriteFailure` acrescenta `publication`, incluindo
`completed_datasets`, `failed_dataset`, `failed_destination_state=UNKNOWN` e
`recovery_required`. Um destino UNKNOWN pode ter recebido commit; não há rollback conjunto.
O agente mostra o que foi registrado e não examina esses destinos ou caminhos.

## Ferramentas, privacidade e fronteira do provedor

As únicas ferramentas são `report`, `quality`, `gates`, `recovery` e `report_format`.
Elas leem o relatório em memória e os caminhos fixos `src/quality/rules.py`,
`src/quality/publication_gate.py`, `docs/recovery.md` e `src/pipelines/run.py`.
Arquivos são lidos como texto; módulos do pipeline/Spark não são importados.
Não há ferramenta de shell, SQL, rede, escrita, aprovação, reexecução ou leitura de caminhos
arbitrários. Fonte indisponível é informada sem afirmar que foi consultada.
Relatório e pergunta não podem acrescentar ferramentas; quebras de linha nas evidências são
escapadas. Conteúdo local citado ainda deve ser lido como dados não confiáveis.

## Configuração opcional da OpenAI API

O SDK oficial foi fixado em `openai==2.8.1`, seguindo o padrão de versões do projeto.
Se desejar instalar as dependências manualmente (não é necessário para o diagnóstico offline):

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Configure `OPENAI_API_KEY` e `OPENAI_MODEL` no ambiente do processo por um mecanismo seguro.
Não envie a chave ao chat, não a passe como argumento, não a registre e não crie arquivos
`.env` ou de configuração contendo a chave para este agente. O agente não pede a chave e não
persiste a configuração. `OPENAI_MODEL` deve conter o identificador de um modelo disponível
na sua conta que aceite Responses e Structured Outputs. Não há nome de modelo padrão.
Se uma variável estiver ausente, ou o SDK não estiver instalado, a CLI informa como configurar
e mantém o diagnóstico offline. O código não instala dependências automaticamente.

O envio exige **simultaneamente** modo LLM e consentimento explícito:

```powershell
.\.venv\Scripts\python.exe -m src.diagnostics.pipeline_report relatorio.json --mode llm --allow-report-data --question "Quais Gates falharam?"
Get-Content relatorio.json -Raw | .\.venv\Scripts\python.exe -m src.diagnostics.pipeline_report - --mode llm --allow-report-data --pergunta "Que evidências sustentam essa conclusão?"
```

Sem `--allow-report-data`, nem o provedor é carregado: nada é enviado e o resultado local é
exibido com instruções de uso. Usar apenas esse sinalizador no modo determinístico também não
autoriza chamadas. Há uma única chamada por pergunta, sem retries automáticos, timeout de 20
segundos e limite de 1200 tokens de saída. Autenticação, cota, rede, timeout, modelo incompatível,
resposta vazia/incompleta ou validação inválida produzem aviso seguro e fallback determinístico.
Mensagens e corpos de erros externos não são exibidos. A CLI retorna 0 quando entrega o
diagnóstico ou fallback; erro no relatório continua retornando 2.

## O que é enviado e como a resposta é validada

`DiagnosticExplanationProvider` isola o provedor; `load_llm_provider()` só o carrega após as
duas opções. O SDK é importado somente dentro da chamada autorizada. Não são disponibilizadas
ferramentas ao modelo (`tools=[]`), nem funções de execução, SQL, navegação ou Lakehouse.
O endpoint é fixado em `https://api.openai.com/v1`; variáveis de endpoint, organização e projeto
não redirecionam o cliente. O transporte não segue redirects nem usa proxies do ambiente.

Antes da rede, o adaptador cria uma projeção positiva do relatório:

- status/runtime/etapas em enumerações conhecidas;
- contagens inteiras não negativas e decisões de Gate dos datasets conhecidos do projeto;
- contagens de quarentena, sem seus caminhos;
- camada, destinos conhecidos, conclusão/estado UNKNOWN e recuperação da publicação parcial;
- tipos de erro conhecidos, sem mensagens ou stack traces.

Motivos livres do Gate, paths, logs, dados brutos, checks detalhados, nomes desconhecidos,
campos extras e variáveis de ambiente não são enviados. A omissão por privacidade é explicitada;
ela não significa zero ou ausência de falha. O diagnóstico local completo conserva essas
evidências para revisão. Valores selecionados mantêm os números originais, sem arredondamento.

A pergunta é dado não confiável, em mensagem de usuário separada das instruções. Ela deve ter
uma linha e até 1000 caracteres. Caminhos e padrões de chaves OpenAI são filtrados; a chave
configurada também é removida se aparecer literalmente na pergunta. Essa filtragem não detecta
todo segredo possível: não inclua credenciais, dados pessoais, logs ou dados brutos na pergunta.

O payload contém a pergunta filtrada, a projeção, o diagnóstico determinístico derivado dela
e um catálogo de afirmações/recomendações locais. O contexto de projeto é composto apenas por
notas fixas sobre formato, Gate e recuperação, com referências; arquivos completos não são
enviados. Limites: 20000 bytes UTF-8 de contexto e 32000 bytes da requisição serializada,
incluindo instruções/schema. Exceder os limites bloqueia a chamada, sem truncar silenciosamente
fatos; o diagnóstico local permanece disponível. Esses limites em bytes não são limites de tokens.

A Responses API usa JSON Schema estrito. O modelo pode selecionar/ordenar IDs de afirmações
existentes por seção, sem escrever novos fatos. A validação local exige IDs conhecidos na seção
correta, sem duplicatas/campos extras e com todas as evidências e limitações. Texto livre,
métricas inventadas, novas causas ou evidências desconhecidas invalidam a resposta inteira.
Somente frases locais correspondentes aos IDs aprovados são renderizadas. A resposta é
intencionalmente extrativa, sem paráfrase livre ou nova hipótese de causa raiz. O modelo pode
variar a organização, mas não os valores; a resposta determinística completa é sempre anexada.

## Privacidade, retenção e custo

O agente não grava prompts nem respostas. Durante importação/chamada do SDK, logs são
temporariamente suprimidos e o estado anterior de logging é restaurado; isso também afeta
outros loggers do processo nesse intervalo. Não redirecione a saída para arquivo se não quiser
persistir o diagnóstico local, que pode conter campos sensíveis do relatório original.

É enviado `store=False`, mas isso não equivale a garantia de Zero Data Retention: revise as
[políticas de dados da API](https://developers.openai.com/api/docs/guides/your-data)
e as condições da sua organização antes de enviar informações.
A API pode cobrar tokens de entrada e saída, **separadamente da assinatura ChatGPT**.
Consulte os [preços atuais da OpenAI API](https://developers.openai.com/api/docs/pricing)
antes de habilitar o modo LLM e configure os limites da conta. Uma resposta descartada ou uma
chamada com falha ainda pode ter gerado consumo; o fallback não desfaz cobranças.

Referências de implementação: [SDK Python oficial](https://developers.openai.com/api/reference/python)
e [Structured Outputs na Responses API](https://developers.openai.com/api/docs/guides/structured-outputs?api-mode=responses).

## Verificação sem pipeline ou dados reais

```powershell
.\.venv\Scripts\python.exe -m pytest tests/diagnostics -q
.\.venv\Scripts\python.exe -m ruff check .
```

Os testes usam JSON sintético, arquivos temporários e provedores falsos. Cobrem perguntas,
evidência insuficiente, injeção, capacidades limitadas, privacidade da fronteira do provedor,
carregamento sob demanda e fallback; não fazem chamadas de LLM nem executam o Lakehouse.
