# AGENTS.md — INTEGRA Sono

As regras duráveis deste repositório estão em `CLAUDE.md` e valem para qualquer agente (Codex, Claude Code etc.). Resumo:

1. Documentação antes de código: nenhuma feature sem requisito + TDD aprovado; atualize TDD/ADR/OpenAPI/LaTeX/changelog antes de alterar comportamento.
2. Depois da aprovação: Test-Driven Development (RED → GREEN → REFACTOR); testes derivam dos critérios de aceite.
3. Segurança/LGPD: nada de segredos, PII ou dados de saúde em logs, docs, fixtures ou prompts; dados de teste sintéticos; isolamento de tenant em toda consulta; empresa só vê agregados.
4. Contrato externo = `docs/api/openapi.yaml`; o bot WhatsApp nunca acessa o banco.
5. Sem push, deploy, migração destrutiva ou instalação global sem autorização explícita.
6. Economia de contexto: leia por trechos, filtre saídas, responda de forma concisa e com resultados reais.
