# Segurança

[English](SECURITY.en.md)

Projeto pessoal de portfólio. As correções são feitas só na versão atual da `main`.

## Como avisar sobre uma falha

Use o [aviso privado do GitHub](https://github.com/samuelmaia-analytics/azure-databricks-governed-lakehouse/security/advisories/new). Não abra uma issue pública.

Conte qual arquivo ou função é afetado, como repetir o problema e o que ele permite fazer. Não envie senhas, tokens nem dados pessoais reais. Não há prazo garantido de resposta nem recompensa.

## O que já protege o projeto

- **Mudanças na `main`:** só por pull request, com os testes e a verificação no navegador aprovados. Force push e exclusão da branch são bloqueados.
- **Dados do dashboard:** cada arquivo só é lido se o SHA-256 for igual ao registrado no manifesto ([`serving_layer.py`](src/serving_layer.py)).
- **Diagnóstico com a OpenAI:** é opcional e só envia dados com consentimento explícito. Chaves e caminhos reconhecidos são retirados da pergunta ([`openai_provider.py`](src/diagnostics/openai_provider.py)).
- **No GitHub:** CodeQL, busca de segredos com bloqueio no envio e alertas de bibliotecas vulneráveis estão ligados.

## Limites conhecidos

- O dashboard não tem login e mostra dados sintéticos. Antes de usar dados reais, é preciso incluir controle de acesso.
- O manifesto mostra que um arquivo mudou, mas não tem assinatura. Quem puder alterar o arquivo e o manifesto passa pela conferência.

Conferido em 02/01/2027.
