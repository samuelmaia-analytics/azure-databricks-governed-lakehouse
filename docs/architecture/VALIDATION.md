# Relatório de validação

Gerado por `scripts/validate_architecture_diagrams.py`. A revisão visual, que depende de uma pessoa ou agente, está no
[README](README.md#revisão-visual).

**40 de 40 verificações aprovadas.** Python 3.11.9, Pillow 13.0.0, Chromium 161.0.8219.4.

| Verificação | Resultado | Detalhe |
|---|---|---|
| Evidências no código | APROVADA | 148 referências localizadas |
| Coerência do modelo | APROVADA | toda ligação ativa aparece na animação; ligação desligada nunca anima |
| Quantidades e versões iguais às do código | APROVADA | 14 valores lidos de src/ e requirements.txt |
| Saídas iguais ao gerador | APROVADA | SVG, HTML, Draw.io, D2, dashboard e EVIDENCE.md |
| Estrutura de SVG e Draw.io | APROVADA | XML válido, IDs únicos, SVG sem scripts |
| Sem recurso externo | APROVADA | nenhuma URL carregável em SVG e HTML |
| Compilação do D2 | APROVADA | D2 v0.12.1, códigos de saída [0, 0] |
| Sem conteúdo restrito | APROVADA | 45 arquivos, com metadados e ícones incorporados; 7 categorias |
| Contraste de texto (mínimo 4,5:1) | APROVADA | menor valor 5.35:1 (light no dashboard: gold em destaque bad) |
| Contraste das linhas (mínimo 3:1) | APROVADA | menor valor 3.88:1 (light no dashboard: linha em inner) |
| PNG executive | APROVADA | 3840×2160 |
| GIF executive | APROVADA | 1600×900, 258 quadros de 100 ms (25.8 s), 257 mudanças entre quadros, ciclo infinito, 1.1 MB |
| GIF executive sem clarões e sem corte | APROVADA | maior variação média entre quadros 1.20 e, na volta do ciclo, 1.05, em 255 |
| PNG technical | APROVADA | 3840×2880 |
| GIF technical | APROVADA | 1600×1200, 374 quadros de 100 ms (37.4 s), 373 mudanças entre quadros, ciclo infinito, 1.8 MB |
| GIF technical sem clarões e sem corte | APROVADA | maior variação média entre quadros 0.86 e, na volta do ciclo, 0.72, em 255 |
| HTML executive: controles e teclado | APROVADA | pausa, reinício, etapas, seletor, velocidade, teclas, detalhes e foco, além de tema e destaque |
| HTML executive: textos dentro dos limites | APROVADA | 78 textos medidos em 9 cenas |
| HTML executive: ícones carregados | APROVADA | 5 logotipos distintos |
| HTML executive: larguras de tela | APROVADA | 1920, 1366, 768 e 390 px; em telas estreitas, só o diagrama rola na horizontal |
| HTML executive: movimento reduzido | APROVADA | segue a preferência do sistema: sem reprodução automática nem partículas |
| HTML executive: funciona offline | APROVADA | aberto do disco, sem rede; 0 tentativas de requisição e 0 erros de console |
| HTML technical: controles e teclado | APROVADA | pausa, reinício, etapas, seletor, velocidade, teclas, detalhes e foco, além de tema e destaque |
| HTML technical: textos dentro dos limites | APROVADA | 154 textos medidos em 14 cenas |
| HTML technical: ícones carregados | APROVADA | 7 logotipos distintos |
| HTML technical: larguras de tela | APROVADA | 1920, 1366, 768 e 390 px; em telas estreitas, só o diagrama rola na horizontal |
| HTML technical: movimento reduzido | APROVADA | segue a preferência do sistema: sem reprodução automática nem partículas |
| HTML technical: funciona offline | APROVADA | aberto do disco, sem rede; 0 tentativas de requisição e 0 erros de console |
| HTML dashboard-pt: controles e teclado | APROVADA | pausa, reinício, etapas, seletor, velocidade, teclas, detalhes e foco |
| HTML dashboard-pt: textos dentro dos limites | APROVADA | 45 textos medidos em 9 cenas |
| HTML dashboard-pt: ícones carregados | APROVADA | 3 logotipos distintos |
| HTML dashboard-pt: larguras de tela | APROVADA | 1920, 1366, 768 e 390 px; em telas estreitas, só o diagrama rola na horizontal |
| HTML dashboard-pt: movimento reduzido | APROVADA | segue a preferência do sistema: sem reprodução automática nem partículas |
| HTML dashboard-pt: funciona offline | APROVADA | aberto do disco, sem rede; 0 tentativas de requisição e 0 erros de console |
| HTML dashboard-en: controles e teclado | APROVADA | pausa, reinício, etapas, seletor, velocidade, teclas, detalhes e foco |
| HTML dashboard-en: textos dentro dos limites | APROVADA | 45 textos medidos em 9 cenas |
| HTML dashboard-en: ícones carregados | APROVADA | 3 logotipos distintos |
| HTML dashboard-en: larguras de tela | APROVADA | 1920, 1366, 768 e 390 px; em telas estreitas, só o diagrama rola na horizontal |
| HTML dashboard-en: movimento reduzido | APROVADA | segue a preferência do sistema: sem reprodução automática nem partículas |
| HTML dashboard-en: funciona offline | APROVADA | aberto do disco, sem rede; 0 tentativas de requisição e 0 erros de console |

## Integridade dos artefatos

O SHA-256 identifica o conteúdo validado, com quebra de linha LF nos textos, como no repositório.
Ele não autoriza publicação.

| Arquivo | SHA-256 |
|---|---|
| `executive/architecture.d2` | `863125212b1a8ce3ba8a3d1f694dd5ecaf6030df9bb910ff30268d5416476d7b` |
| `executive/architecture.drawio` | `9a6f9ce911a167fff94763df641cb47c57f0b58501ad056c5cfd0cdf93cba258` |
| `executive/architecture.gif` | `5fbd5192aaff65daa40b66d3e3ece1cd1f14f3109cdc088b81c0c4a095438aa0` |
| `executive/architecture.html` | `6dc731d8b0619190e0d6dfaf9ac54be65c6172b8f056356ff0152607425f1832` |
| `executive/architecture.png` | `ddaa3d59608fa08ec48dc64b86a42cf129e0731ab73ac13089c5abcda4aa76c3` |
| `executive/architecture.svg` | `281f1f3e82ec457121ee558f0dffcb2264a17bfe8191b38f38b6be342dc245f9` |
| `technical/architecture.d2` | `624ee9be4d85ecce2f66c6150aeb5faeb4935211cc14f988fc9af016babe69fd` |
| `technical/architecture.drawio` | `87e24abc1aa95c0d3754a06b8e35996a7f62b74dff8f4acc6ea9457d4aee266c` |
| `technical/architecture.gif` | `5a5fa937771499ffa483d601425c29a5e5f3eccc9a3920df45fd05d6e54ad6f6` |
| `technical/architecture.html` | `20fae7ce9ef286a74ffbf58ab97a41190a5da63d5f69501e17675a757383968f` |
| `technical/architecture.png` | `2e6507042380d3c65d830ba12870086cb5ea69e16efa3f72ee69fe0f06ae3815` |
| `technical/architecture.svg` | `1a6779b8bda0cdec608af7efedd0e568cd009ad9b30fb61f3d88fd9c52950ee6` |
| `app/assets/diagrams/architecture.pt_BR.html` | `814577622183b0e61bc874e413ced97d0c090a5ed08d667b1511fcecf2c18305` |
| `app/assets/diagrams/architecture.en.html` | `a819960e1e1f50883b525477574cbab936f549b89d83f67c67d2b1d08e7696d3` |
