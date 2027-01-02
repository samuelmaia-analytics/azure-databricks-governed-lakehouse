# Arquitetura animada

Duas vistas do projeto, geradas de um único modelo e ligadas a trechos do código.

| Vista | Para quem | O que responde |
|---|---|---|
| [Executiva](executive/) | Liderança, apresentação e portfólio | O que o projeto protege, onde já rodou, o que falta |
| [Técnica](technical/) | Engenharia, revisão e segurança | Contratos, controles, registros e fronteiras de cada etapa |

| Arquivo | Uso |
|---|---|
| `architecture.html` | Versão interativa; abre com dois cliques, sem internet |
| `architecture.gif` | Animação contínua, em tema escuro |
| `architecture.en.html` e `architecture.en.gif` | Vista executiva em inglês, usada no `README.en.md` |
| `architecture.svg` e `architecture.png` | Imagem parada, em tema claro; alternativa acessível ao GIF |
| `architecture.drawio` | Edição visual, com o mesmo posicionamento |
| `architecture.d2` | Edição em texto; o D2 posiciona os componentes por conta própria |

O dashboard usa uma versão compacta, em português e inglês, gravada em `app/assets/diagrams/`. A
página **Arquitetura** aplica o idioma e o tema escolhidos no menu.

[Evidências](EVIDENCE.md) lista arquivo e linha de cada componente e ligação, além do roteiro das
cenas. [Validação](VALIDATION.md) traz as verificações automáticas e o SHA-256 dos artefatos.

## Estados

| Estado | Significado |
|---|---|
| Validado em execução | Executado de fato, com registro no repositório |
| Implementado e testado | Existe no código e tem teste; sem execução real registrada |
| Desligado por padrão | Existe no código, mas nada o ativa hoje |
| Planejado | Não existe no código |

"Validado em execução" não significa operação contínua. A base completa rodou só no Windows; o Azure
Databricks e o Free Edition rodaram com dados sintéticos, por acionamento manual.

A animação ilustra a ordem das etapas. Ela não é telemetria e não mede tempo nem volume.

## HTML interativo

Há botões para pausar, reiniciar e mudar de etapa, seletor de etapa, velocidade, destaque por estado,
tema, tela cheia e movimento reduzido. Fora dos controles, a barra de espaço pausa e as setas mudam
de etapa. Ao selecionar um componente, a página mostra o que ele faz e os arquivos que servem de evidência.

## Decisões

- **Quantidades vêm do código.** O desenho não traz volumes nem resultados da base do Instacart,
  porque o projeto condiciona novas publicações desses resultados à autorização da empresa.
- **O Gate aparece antes da quarentena.** É a ordem de `src/pipelines/stages.py`: as decisões são
  tomadas, as linhas inválidas são gravadas e só então a publicação é recusada.
- **Unity Catalog fica em "Planejado".** A validação na nuvem gravou por caminho em um volume.
  Tabelas gerenciadas e permissões por perfil ainda não existem.
- **A OpenAI fica em uma fronteira externa.** O envio exige consentimento explícito, e os testes
  simulam a API.

## Como atualizar

Edite `scripts/architecture_spec.py`, que guarda textos, posições, ligações, cenas e evidências das duas
vistas e do dashboard. Depois, na raiz do repositório, rode:

```powershell
$py = "$env:USERPROFILE\.architecture-tools\.venv\Scripts\python.exe"
& $py scripts/generate_architecture_diagrams.py
& $py scripts/validate_architecture_diagrams.py
```

Com `--text-only`, a geração dispensa Pillow e Playwright e roda no `.venv` do projeto, mas não atualiza
PNG nem GIF. O teste `tests/test_architecture_diagrams.py` roda no CI e falha se os arquivos de texto
ficarem diferentes do gerador.

A geração falha se um trecho citado como evidência sumir do código. A validação falha se uma
quantidade divergir, um arquivo ficar desatualizado ou aparecer conteúdo restrito. Mudanças feitas
direto no Draw.io ou no D2 não voltam para o modelo.

Usado nesta versão: Python 3.11.9, Pillow 13.0.0, Playwright 1.66.1, D2 0.12.1 e Draw.io 33.0.9.

## Revisão visual

Feita por um agente de IA (Claude Code) em 30/12/2026, por amostragem. **Nenhuma pessoa revisou os
artefatos ainda.**

| Item | O que foi aberto | Resultado |
|---|---|---|
| PNG | As duas vistas, inteiras | APROVADA |
| GIF | Um quadro de cada vista: aprovação na executiva e quarentena na técnica | APROVADA |
| HTML | Página técnica em tema claro a 1920×1080; da executiva, só o desenho, em tema escuro | APROVADA nesse recorte |
| Dashboard | Página Arquitetura no app: português escuro (1920 e 390 px) e inglês claro (1366 px) | APROVADA nessas telas |
| Draw.io | As duas vistas, exportadas pelo aplicativo | APROVADA |
| D2 | As duas vistas, compiladas; o desenho não foi reaberto depois da última mudança de layout | NÃO EXECUTADA |
| Animação assistida do início ao fim | | NÃO EXECUTADA |
| Botão de tela cheia | | NÃO EXECUTADA |
| Leitor de tela | | NÃO EXECUTADA |
| Firefox, Safari e Edge | | NÃO EXECUTADA |

A 390 px, a vista rola na horizontal: a leitura completa pede tela maior.

## Ícones e licenças

| Ícone | Origem local | Licença |
|---|---|---|
| Python, GitHub, Windows, OpenAI | Font Awesome Free 7.3.1, cores alteradas | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| Apache Spark | Pacote `pyspark` 3.5.7 | Apache-2.0 |
| Streamlit | Pacote `streamlit` | Apache-2.0 |
| Databricks | Biblioteca de formas do Draw.io 33.0.9 | Uso permitido em diagramas; confira os termos antes de outro uso |
| Demais símbolos | Desenhados para este projeto | Do próprio projeto |

As marcas pertencem aos seus titulares e só identificam a tecnologia usada; não indicam parceria nem
endosso. Delta Lake, DuckDB e Parquet aparecem por nome, porque não havia logotipo licenciado
disponível localmente.
