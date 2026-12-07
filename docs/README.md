# Documentação — INTEGRA Sono (MVP)

| Pasta | Conteúdo | Fonte de verdade para |
|---|---|---|
| `audit/` | baseline do repositório, inventário da VM, auditoria SQL/DER e protótipos, skills | estado inicial |
| `decisions/` | questões em aberto e conflitos entre fontes | pendências humanas |
| `requirements/` | catálogo de requisitos e matriz de rastreabilidade | requisitos e critérios de aceite |
| `technical-design-docs/` | TDD-000 a TDD-003 (+ `features/`) | design técnico |
| `architecture/decisions/` | ADRs | decisões arquiteturais |
| `api/` | `openapi.yaml`, contrato e quickstart WhatsApp, exemplos | contrato externo |
| `database/` | desenho PostgreSQL, mapeamento MySQL→PG, dicionário | modelo de dados (até existirem migrations) |
| `privacy/`, `security/` | inventário, ROPA, RIPD, retenção, DSR, ameaças, incidentes, acessos | LGPD e segurança |
| `report/` | relatório LaTeX (`make -C docs/report check`) | visão integrada de handoff |
| `change-log/` | changelog da documentação | histórico |
