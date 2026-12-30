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
| PNG executive | APROVADA | 3200×1512 |
| GIF executive | APROVADA | 1600×756, 258 quadros de 100 ms (25.8 s), 257 mudanças entre quadros, ciclo infinito, 1.1 MB |
| GIF executive sem clarões e sem corte | APROVADA | maior variação média entre quadros 1.34 e, na volta do ciclo, 1.28, em 255 |
| PNG technical | APROVADA | 3520×2184 |
| GIF technical | APROVADA | 1600×993, 374 quadros de 100 ms (37.4 s), 373 mudanças entre quadros, ciclo infinito, 1.8 MB |
| GIF technical sem clarões e sem corte | APROVADA | maior variação média entre quadros 0.93 e, na volta do ciclo, 0.85, em 255 |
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
| `executive/architecture.drawio` | `5daee0c1c781d4d347af0ea77a0997c859add5fc59f43791c7b390e0e15dd6fc` |
| `executive/architecture.gif` | `b8985ad4f1d3a3fd490cf480e945e47cf4d323262d79aab5a83824f75b2e7319` |
| `executive/architecture.html` | `64f1055dc8238773cd0db0fadadbbc57111d60deca873f14e70c202f47cd81eb` |
| `executive/architecture.png` | `19e85203e112cfda98877d6cd87b6778b4313a1b456248e053bd36355ab9bc57` |
| `executive/architecture.svg` | `cca1861e804b4d496574d3bdcd2829a2c53943ef495222a20eeac802c3ab0a37` |
| `technical/architecture.d2` | `2034b9423236c0d733059d2746e832b4fa1ee300c78d68bf4dfcdba66349660c` |
| `technical/architecture.drawio` | `9b301fd06efdb819aa4c6362d0ed3d6a6db73199261d091c60adbf7de1df40d2` |
| `technical/architecture.gif` | `4fd23ebe455224ed6a4da0f97b4214c7c34f37faa847c8849d7c6331ac5ee83d` |
| `technical/architecture.html` | `e898f3b1a326cae28fc90dc38468df7ade51a5598ddc06752d382b1d494d9723` |
| `technical/architecture.png` | `66dae2b442b704ddd10f8af8724979c953433339a0bb69c59adc608b9c0f9249` |
| `technical/architecture.svg` | `bcf52e4a1b1088a3874868bcde3fc9167b3c379b2b405cd7d9c24137ce606217` |
| `app/assets/diagrams/architecture.pt_BR.html` | `3c6f19e0e90aa170f6e8ba7325baf895aceae24502e76b959e178475be55d2f2` |
| `app/assets/diagrams/architecture.en.html` | `1016c8d48e2ca8b83563076ece003fc2caed240e2a80a22ac1b64785ba9f4480` |
