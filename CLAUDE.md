# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Estado do projeto
INTEGRA Sono (MVP): plataforma web (FastAPI + React/TS + PostgreSQL) para uma jornada de sono de 30 dias conduzida por um bot WhatsApp **externo** (outro desenvolvedor). Fase atual: **primeira entrega implementada e implantada** (Termo, cadastro da empresa, admin, T0, API do bot). Plano em `docs/DEVELOPMENT_PLAN.md`. Ainda sem CI. Artefatos originais do produto (somente leitura) em `Doc/Rascunho/`; especificação completa da missão em `Prompt.txt`.

## Regra central: documentação antes de código
1. Nenhuma feature sem requisito + TDD (`docs/technical-design-docs/`) com status `APPROVED` por humano. Status válidos: DRAFT, IN_REVIEW, APPROVED, IMPLEMENTING, VERIFIED, RELEASED, SUPERSEDED.
2. Mudança de comportamento/contrato/dados → atualizar requisito, TDD/ADR, `docs/api/openapi.yaml`, capítulo LaTeX e `docs/change-log/DOCUMENTATION_CHANGELOG.md` **antes** do código.
3. Após aprovação: Test-Driven Development (RED → GREEN → REFACTOR); testes derivam dos critérios de aceite (IDs `CA-x.y.z` em `docs/requirements/requirements-catalog.md`).
4. Ao concluir um planejamento, **perguntar ao usuário antes de implementar**.
5. Divergência entre fontes → `docs/decisions/CONFLICTS.md` / `OPEN_QUESTIONS.md`. Não decidir sozinho questões científicas (Epworth, catálogo), jurídicas (LGPD) ou de produto. Precedência: PRD > Escopo > SQL/DER > protótipos HTML.
6. "TDD" é ambíguo aqui: *Technical Design Document* (arquivos `TDD-00x`) vs *Test-Driven Development* (ciclo de testes).

## Redação (pt-BR, pedido do usuário)
Vale para relatório, Markdown, mensagens de interface e respostas.
- Não usar ponto e vírgula, travessão (`—`) nem `---` para separar frases ou orações. Usar ponto final, vírgula, dois-pontos, parênteses ou uma conjunção, reescrevendo a frase quando preciso. `—`/`---` só como marcador de célula vazia. Código, SQL e identificadores ficam como são.
- Escrever como redator profissional de pt-BR: concordância verbal e nominal, regência e crase corretas, frases completas (sujeito e verbo), sem estilo telegráfico em texto corrido.
- Tom didático e direto, de material de ensino superior, sem frases de efeito nem jargão de IA.
- Relatório: as seções geradas se corrigem no Markdown de origem, nunca em `docs/report/generated/`.

## Arquitetura (visão que exige vários arquivos — ADRs em `docs/architecture/decisions/`)
- **Monólito modular, Ports & Adapters** (ADR-0001): módulos Identity & Access, Organizations, Campaigns, Participants, Privacy & Consent, Assessments, Check-ins, Content, Experiments, Safety & Referrals, Insights, Integration API, Audit. Cada um com `domain/application/adapters`; comunicação **só via fachadas de aplicação** — nunca importar repositórios/tabelas de outro módulo. Um schema PostgreSQL por módulo.
- **Três superfícies HTTP**: `/api/v1/integrations/whatsapp/*` (bot, OAuth2 client credentials com scopes `wa.*`, ADR-0004), `/api/v1/admin/*` (painel, cookie HttpOnly + CSRF + MFA, ADR-0007), `/api/v1/company/*` (empresa: só indicadores pré-computados, ADR-0009).
- **Invariantes de dados**: consentimento é log append-only e gate de qualquer coleta → 403 `consent_required` (ADR-0010); identificadores diretos só no schema `identity`, cifrados (AES-GCM, chave fora do banco) e buscados por HMAC versionado (ADR-0006); bot vê apenas `participant_ref` opaco; FKs compostas `(id, id_empresa)` impedem cruzamento de tenant; `data_referencia` = noite avaliada no fuso do participante; respostas têm `answer_state` (ANSWERED/SKIPPED/NOT_APPLICABLE/DECLINED); catálogo de instrumentos versionado e imutável após uso; sem `ON DELETE CASCADE` em evidências.
- **Assíncrono sem fila** (ADR-0005): outbox transacional + polling por cursor; Redis/Celery só com justificativa.
- O SQL MySQL em `Doc/Rascunho/` é **rascunho auditado**, não fonte: ver `docs/audit/SQL_DER_REVIEW.md` (achados críticos SQL-C01..C04) antes de modelar.

## Fontes de verdade
Requisitos: `docs/requirements/` · Decisões: ADRs + TDDs · Contrato externo: `docs/api/openapi.yaml` (relatório e guias não podem divergir) · Schema executável: migrations Alembic (quando existirem) · Handoff: `docs/report/`.

## Comandos
- Relatório LaTeX (LuaLaTeX + latexmk + biber): `make -C docs/report` · validação (falha com referência/citação indefinida ou estouro de margem acima de 10 pt): `make -C docs/report check` · PDF em `docs/report/output/main.pdf` (ignorado no Git).
- Lint do OpenAPI: `npx --yes @redocly/cli@2 lint docs/api/openapi.yaml`
- Mock da Integration API (sandbox do dev WhatsApp): `npx @stoplight/prism-cli mock docs/api/openapi.yaml`
- Backend (`backend/`, Python 3.12 + uv): `uv run pytest` (exige PostgreSQL 18 em `localhost:55432`, senha `test`: `docker run -d --name integra-testdb -p 55432:5432 -e POSTGRES_PASSWORD=test --tmpfs /var/lib/postgresql postgres:18`) · um teste: `uv run pytest tests/test_t0_assessment.py -k nome` · lint: `uv run ruff check src`. CLI: `python -m integra.cli {gen-keys,seed,create-admin,create-bot-client}`. Migrações: `alembic upgrade head` com `INTEGRA_MIGRATION_DATABASE_URL` (papel dono).
- Frontend (`frontend/`, Vite + React + TS): `npm test` · `npm run build` · `npm run dev`.
- Deploy: `deploy/integra-stack.yml` (Swarm, Traefik existente). Imagens construídas localmente e enviadas com `docker save | ssh integra-vm docker load`. Segredos só em Docker secrets e em `~/integra-secrets` na VM.

## Segurança e privacidade (específico deste projeto)
- Dados de saúde sensíveis (LGPD art. 11): nunca CPF, telefone, respostas ou texto livre de participante em logs, erros, docs, fixtures ou prompts de LLM; dados de teste sempre sintéticos.
- Empresa contratante: só agregados com limiar k + supressão complementar. Admin técnico não vê respostas sensíveis por padrão.
- Sem `localStorage`/`sessionStorage` para tokens ou dados pessoais (os protótipos HTML fazem isso — não copiar).
- Testes negativos obrigatórios: BOLA/IDOR entre tenants, coleta sem consentimento, pós-revogação/pausa, agregados, acesso assistencial.
- Sem push, deploy, migração destrutiva, instalação global ou remoção de volumes sem autorização explícita.

## VM de deploy
`ssh integra-vm` (chave; credencial nunca no repositório). Host **compartilhado** (Easypanel, Traefik 3.7 em 80/443, n8n com seu próprio PostgreSQL): reaproveitar Docker e Traefik; o PostgreSQL do INTEGRA é instância própria, sem porta pública, nunca o banco do n8n. Inventário: `docs/audit/VM_INVENTORY.md`.

## Economia de contexto (pedido do usuário)
Ler por trechos (`offset/limit`, `grep -n`); filtrar saídas (`| tail`, `-q`); não reler arquivo recém-editado; respostas curtas com resultados reais de comandos; subagentes só para trabalho independente e volumoso; nunca declarar pronto o que não foi executado.
