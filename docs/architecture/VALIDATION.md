# Relatório de validação

Gerado por `scripts/validate_architecture_diagrams.py`. A revisão visual, que depende de uma pessoa ou agente, está no
[README](README.md#revisão-visual).

**48 de 48 verificações aprovadas.** Python 3.11.9, Pillow 13.0.0, Chromium 161.0.8219.4.

| Verificação | Resultado | Detalhe |
|---|---|---|
| Evidências no código | APROVADA | 148 referências localizadas |
| Coerência do modelo | APROVADA | toda ligação ativa aparece na animação; ligação desligada nunca anima |
| Quantidades e versões iguais às do código | APROVADA | 14 valores lidos de src/ e requirements.txt |
| Saídas iguais ao gerador | APROVADA | SVG, HTML, Draw.io, D2, dashboard e EVIDENCE.md |
| Estrutura de SVG e Draw.io | APROVADA | XML válido, IDs únicos, SVG sem scripts |
| Sem recurso externo | APROVADA | nenhuma URL carregável em SVG e HTML |
| Compilação do D2 | APROVADA | D2 v0.12.1, códigos de saída [0, 0] |
| Sem conteúdo restrito | APROVADA | 51 arquivos, com metadados e ícones incorporados; 7 categorias |
| Contraste de texto (mínimo 4,5:1) | APROVADA | menor valor 5.35:1 (light no dashboard: gold em destaque bad) |
| Contraste das linhas (mínimo 3:1) | APROVADA | menor valor 3.88:1 (light no dashboard: linha em inner) |
| PNG executive | APROVADA | 3200×1512 |
| PNG technical | APROVADA | 3520×2184 |
| GIF executive | APROVADA | 1600×756, 258 quadros de 100 ms (25.8 s), 257 mudanças entre quadros, ciclo infinito, 1.1 MB |
| GIF executive sem clarões e sem corte | APROVADA | maior variação média entre quadros 1.37 e, na volta do ciclo, 1.28, em 255 |
| GIF technical | APROVADA | 1600×993, 374 quadros de 100 ms (37.4 s), 373 mudanças entre quadros, ciclo infinito, 1.8 MB |
| GIF technical sem clarões e sem corte | APROVADA | maior variação média entre quadros 0.93 e, na volta do ciclo, 0.85, em 255 |
| GIF executive-en | APROVADA | 1600×756, 258 quadros de 100 ms (25.8 s), 257 mudanças entre quadros, ciclo infinito, 1.1 MB |
| GIF executive-en sem clarões e sem corte | APROVADA | maior variação média entre quadros 1.25 e, na volta do ciclo, 1.28, em 255 |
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
| HTML executive-en: controles e teclado | APROVADA | pausa, reinício, etapas, seletor, velocidade, teclas, detalhes e foco, além de tema e destaque |
| HTML executive-en: textos dentro dos limites | APROVADA | 78 textos medidos em 9 cenas |
| HTML executive-en: ícones carregados | APROVADA | 5 logotipos distintos |
| HTML executive-en: larguras de tela | APROVADA | 1920, 1366, 768 e 390 px; em telas estreitas, só o diagrama rola na horizontal |
| HTML executive-en: movimento reduzido | APROVADA | segue a preferência do sistema: sem reprodução automática nem partículas |
| HTML executive-en: funciona offline | APROVADA | aberto do disco, sem rede; 0 tentativas de requisição e 0 erros de console |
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
| `executive/architecture.drawio` | `f5d52269f261ab31d7b2f7a02ad5969c82c6ec39c0796549ed53174940876bc5` |
| `executive/architecture.en.gif` | `c2cd5aa7616da2a974efd538ebc4fb0ab4b798bfc09b1430a6216f9107fc2ace` |
| `executive/architecture.en.html` | `b38e3f9bd1f92436b82ff89214ef7920f89545c3c375b1a9257ec53caad77f0d` |
| `executive/architecture.gif` | `43d442217a2bc9e9069d3246653c8cb569f160a29672ca7ebb2be546a252e3da` |
| `executive/architecture.html` | `9e21a9bcccec4289d21d63044416d1e5cc6bc74189728914383b9a14de083224` |
| `executive/architecture.png` | `23118ead52629ca9897db536235718b03be6319bd557f15f85c96bf8517f7c92` |
| `executive/architecture.svg` | `d6d040d9b7f0536fd4a185d06875e9ddd7f94f29cc9f542f6b3ff76ae574f148` |
| `technical/architecture.d2` | `2034b9423236c0d733059d2746e832b4fa1ee300c78d68bf4dfcdba66349660c` |
| `technical/architecture.drawio` | `9b301fd06efdb819aa4c6362d0ed3d6a6db73199261d091c60adbf7de1df40d2` |
| `technical/architecture.gif` | `4fd23ebe455224ed6a4da0f97b4214c7c34f37faa847c8849d7c6331ac5ee83d` |
| `technical/architecture.html` | `e898f3b1a326cae28fc90dc38468df7ade51a5598ddc06752d382b1d494d9723` |
| `technical/architecture.png` | `66dae2b442b704ddd10f8af8724979c953433339a0bb69c59adc608b9c0f9249` |
| `technical/architecture.svg` | `bcf52e4a1b1088a3874868bcde3fc9167b3c379b2b405cd7d9c24137ce606217` |
| `app/assets/diagrams/architecture.pt_BR.html` | `3c6f19e0e90aa170f6e8ba7325baf895aceae24502e76b959e178475be55d2f2` |
| `app/assets/diagrams/architecture.en.html` | `1016c8d48e2ca8b83563076ece003fc2caed240e2a80a22ac1b64785ba9f4480` |
