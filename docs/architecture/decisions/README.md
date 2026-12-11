# ADRs — INTEGRA Sono

Formato: Contexto · Decisão · Alternativas · Consequências. Status: PROPOSED até aprovação humana (OQ-GOV-01).

| ADR | Título | Status |
|---|---|---|
| [0001](ADR-0001-monolito-modular.md) | Monólito modular com Clean/Hexagonal Architecture | PROPOSED |
| [0002](ADR-0002-stack-backend.md) | Stack backend Python (FastAPI, Pydantic, SQLAlchemy 2, Alembic) | PROPOSED |
| [0003](ADR-0003-postgresql-e-infra-vm.md) | PostgreSQL próprio em container na VM existente, atrás do Traefik | PROPOSED |
| [0004](ADR-0004-integration-api-service-auth.md) | Integration API v1 com OAuth2 Client Credentials e scopes | PROPOSED |
| [0005](ADR-0005-sem-fila-no-mvp-outbox.md) | Sem Redis/fila no MVP; outbox transacional + polling | PROPOSED |
| [0006](ADR-0006-cofre-de-identidade.md) | Cofre de identidade separado: AEAD + HMAC com chaves externas | PROPOSED |
| [0007](ADR-0007-frontend-e-sessao.md) | Frontend React/TS/Vite com sessão em cookie HttpOnly | PROPOSED |
| [0008](ADR-0008-documentacao-como-codigo.md) | Documentação como código: OpenAPI e LaTeX versionados, gate documental | PROPOSED |
| [0009](ADR-0009-agregados-com-supressao.md) | Agregados só pré-computados com limiar k e supressão complementar | PROPOSED |
| [0010](ADR-0010-consentimento-append-only.md) | Consentimento como log append-only e gate de coleta | PROPOSED |
| [0011](ADR-0011-formularios-web-e-acesso-por-link.md) | Formulários web do participante e da empresa com acesso por link | PROPOSED |
| [0012](ADR-0012-termo-de-compromisso-e-gate-do-painel.md) | Termo de Compromisso como gate da campanha e do painel (k fixo em 10) | PROPOSED |
