# Recuperação de publicação parcial

Cada tabela Delta possui sua própria transação. A aprovação dos Gates e as
reconciliações antecedem a publicação, mas não há atomicidade entre tabelas.

O executor `src.pipelines.run` interrompe o fluxo ao falhar uma escrita Silver
ou Gold. Seu relatório FAILED contém `publication.completed_datasets`,
`failed_dataset` e `failed_destination_state=UNKNOWN`. Uma falha de comunicação
pode ocorrer depois do commit: não se presume que o destino com erro ficou intacto.

Procedimento para esta implementação de portfólio:

1. Suspender o consumo da camada e impedir execuções concorrentes.
2. Preservar o relatório e inspecionar o histórico Delta de todos os destinos.
3. Manter os arquivos de origem e a camada anterior estáveis durante a recuperação.
4. Corrigir a falha de infraestrutura e reexecutar a etapa inteira com
   `python -m src.pipelines.run --stage silver` ou `--stage gold`.
   A etapa sobrescreve todas as suas tabelas; não retomar só as tabelas restantes.
5. Confirmar SUCCESS, reconciliar/reler os destinos e então liberar o consumo.
   Se a Silver foi reprocessada, reexecutar e validar Gold antes de liberá-la.

A suspensão do consumo é manual. Não existe rollback automático, coordenação
entre escritores nem ponteiro atômico de release. Publicação por versões com
promoção de um manifesto é evolução necessária para consumidores concorrentes.
Não apresentar este fluxo como publicação atômica em produção.

Se a Bronze falhar no meio, as tabelas podem ficar com lotes diferentes. A etapa Silver
confere `_batch_id` nos seis conjuntos e recusa a mistura com `MixedBatches`, antes das
regras de qualidade e de qualquer escrita. O relatório mostra os lotes de cada conjunto em
`batches`. Para corrigir, reexecute a Bronze inteira.

Se a Silver falhar no meio, as tabelas podem ficar com execuções diferentes. A etapa Gold
confere a execução registrada no histórico das seis tabelas Silver e recusa a mistura com
`MixedRuns`, antes de qualquer escrita. O relatório mostra a execução de cada tabela em
`runs`; `null` indica origem não registrada, o que também impede a Gold. Para corrigir,
reexecute a Silver inteira e depois a Gold.

## Quarentena no executor principal

Antes de recusar a Silver, registros com erros de linha são gravados em
`quarantine/<dataset>/<attempt_id>` com identificador único de tentativa. As
execuções não sobrescrevem evidências de tentativas anteriores. Falhas apenas
de unicidade/integridade de dataset não enviam automaticamente toda a tabela
à quarentena. Falha ao persistir evidência também interrompe a publicação.
`GateRejected` inclui os caminhos e contagens de quarentena no relatório.
A política de retenção dessas evidências ainda exige operação/configuração.

## Consumo local da Serving

O dashboard usa dados sintéticos por padrão. No modo real, cada agregado é
publicado como `<nome>.<sha256>.parquet`, e os três são promovidos juntos pela
substituição de um único arquivo, `release.manifest.json`. O leitor exige `APPROVED`
e confere o SHA-256 dos bytes do Parquet antes de entregar os dados. Para impedir
alterações do manifesto por consumidores, mantenha permissões de escrita restritas
ao processo de publicação.

A publicação, feita por `python -m src.pipelines.run --stage serving`, termina com erro, e a versão anterior continua disponível, quando:

- falta uma tabela Gold ou uma delas está vazia;
- as quatro tabelas Gold vêm de execuções diferentes ou sem origem registrada
  (`MixedRuns`); reexecute a Gold para corrigir;
- a gravação de algum arquivo falha.

Se a versão anterior não puder mais ser usada, suspenda o consumo manualmente.

Os arquivos antigos `<nome>.json`, `<nome>.parquet` e `<nome>.manifest.json` são
preservados, mas não são mais lidos: republique pelo fluxo Gold → Serving para usar
o modo real. Quem lê os agregados um por um durante uma publicação ainda pode ver
versões diferentes; `gold_run_id`, no manifesto de cada agregado, permite conferir.
A retenção dos Parquet de versões anteriores deve considerar leitores ainda ativos.
