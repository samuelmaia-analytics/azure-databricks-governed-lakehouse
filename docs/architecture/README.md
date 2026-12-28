# Diagramas de arquitetura

Dois desenhos do mesmo projeto, feitos a partir do código da branch `main`.

| Versão | Para quem | O que mostra |
|---|---|---|
| [executive](executive/) | Quem decide ou apresenta o projeto | O problema, o caminho dos dados e o que acontece quando há erro |
| [technical](technical/) | Quem mantém ou revisa o código | Tecnologias, regras, registros, quarentena e limites atuais |

Cada pasta tem os mesmos arquivos:

| Arquivo | Uso |
|---|---|
| `architecture.html` | Versão interativa. Abra com dois cliques; funciona sem internet |
| `architecture.gif` | Animação contínua, em tema escuro |
| `architecture.svg` e `architecture.png` | Imagem parada, em tema claro |
| `architecture.drawio` | Edição no Draw.io |

O dashboard usa uma versão compacta, em português e inglês, gravada em `app/assets/diagrams/`. A
página **Arquitetura** aplica o idioma e o tema escolhidos no menu.

## Como ler

- **Linha contínua:** dados.
- **Linha pontilhada:** comando ou registro.
- **Linha tracejada:** existe no código, mas não está ativada. É o caso da leitura da Serving pelo
  dashboard, que hoje mostra só dados sintéticos.
- **Verde e vermelho:** aprovado, e erro ou recusa.

A animação ilustra a ordem das etapas. Ela não mede tempo nem volume, e o comando da Serving é
separado da execução principal.

## Como atualizar

1. Edite `scripts/architecture_spec.py`, que guarda textos, posições, ligações e cenas.
2. Gere os arquivos na raiz do projeto:

```powershell
.\.venv\Scripts\python.exe scripts/generate_architecture_diagrams.py --text-only
```

3. Para gerar também PNG e GIF, é preciso ter Pillow, Playwright e o Chromium do Playwright:

```powershell
.\.venv\Scripts\python.exe scripts/generate_architecture_diagrams.py
```

O teste `tests/test_architecture_diagrams.py` falha se HTML, SVG ou Draw.io, inclusive os do dashboard, ficarem diferentes do
gerador, ou se as quantidades e versões citadas divergirem do código. PNG e GIF precisam ser
gerados de novo junto com os demais.

Alterações feitas direto no Draw.io não voltam para o gerador. Para mantê-las, leve a mudança para
`architecture_spec.py`.

## Ícones e dados

Os símbolos são próprios, não logotipos oficiais. Os desenhos não contêm dados do Instacart,
credenciais nem identificadores de nuvem.
