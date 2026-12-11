# Plano de desenvolvimento (revisão V2)

Versão 0.2.0 · IN_REVIEW · 2026-12-11. Este plano substitui a sequência F0 a F8 da versão 0.1.0 e incorpora o PRD 2.3 (`Doc/Rascunho/V2/Requisitos.md`). As decisões e os conflitos que o motivam estão em `docs/audit/V2_DELTA_REVIEW.md`.

## 1. O que mudou em relação ao plano anterior

- O participante passa a usar três formulários web (Termo de Consentimento, T0 e T1). Antes, o MVP não tinha área web do participante.
- O cadastro da empresa ganha o Termo de Compromisso, que bloqueia a ativação da campanha e o painel.
- A Integration API do bot encolhe: deixa de gravar consentimento e respostas do Scan e passa a receber eventos e links de uso único.
- Por isso, o frontend deixa de ser a última fase e entra cedo, junto com o domínio, em fatias verticais.

## 2. Fases

| Fase | Entrega | Depende de | Critério de saída |
|---|---|---|---|
| F0 Documentação V2 | Revisão V2 de requisitos, ADR-0011 e 0012, TDDs, OpenAPI 0.2.0, banco, privacidade, segurança e relatório | — | Este pacote em IN_REVIEW |
| F1 Aprovação | Aprovação humana de TDD-000 a 003 e ADR-0001 a 0012. Respostas às questões bloqueadoras (seção 4) | F0 | TDDs com status APPROVED |
| F2 Fundação | Repositório `backend/` (FastAPI, uv, pytest) e `frontend/` (React, Vite, Vitest, Playwright), CI com lint, tipos, testes, OpenAPI e LaTeX, Docker Compose, stack de staging na VM atrás do Traefik, hardening da VM e cifragem do volume do banco (OQ-INF-07) | F1 | CI verde e staging respondendo `/health` |
| F3 Dados | Schemas por módulo, migrations Alembic, RLS, FKs compostas, triggers de imutabilidade e append-only, testes de migração e seeds sintéticos | F2 | Testes de integridade, RLS e imutabilidade verdes |
| F4 Identidade, consentimento e acesso por link | Autenticação administrativa com MFA e RBAC, cofre de identidade (CPF e telefone), versões do Termo, convites e tokens de link, superfície `/participant` para o Termo (8 etapas, 3 aceites, comprovante), revogação, pausa e histórico de acessos | F3 | CA do E1 (US1.1) e testes negativos (link expirado, enumeração de CPF, coleta sem consentimento, cruzamento de tenant) verdes |
| F5 Empresa, campanha e T0/T1 | Superfície `/onboarding/company` (5 etapas, logo validada no servidor, Termo de Compromisso), aprovação e ativação da campanha, convites por setor, catálogo T0 v9, sessões de preenchimento com rascunho de 3 dias, Epworth derivado, devolutiva sem rótulo clínico, T1 | F4 | CA do E0, E1 (US1.2, US1.3) e E5 (T1) verdes. Gate de compromisso testado |
| F6 Integration API | Rotas do bot (0.2.0), eventos da outbox (`participant.whatsapp_optin_ready` e outros), `form-links`, palavras-chave, idempotência, rate limit, sandbox (Prism e staging) e contract tests compartilhados com o 2º dev | F4 (em paralelo com F5) | Handoff entregue e contract tests verdes nos dois lados |
| F7 Jornada, segurança e painéis | Check-ins, Edu, experimentos de 7 dias, Care (protocolo CVV 188 e SAMU 192), insights individuais, indicadores agregados com n ≥ 10 fixo, supressão complementar e bloqueio auditado, painel da empresa e painel administrativo | F5, F6 | CA do E2 a E8 e E2E verdes |
| F8 Hardening e piloto | Observabilidade sem PII, backup cifrado e teste de restauração, revisão de segurança (OWASP ASVS nível 2), runbook de incidente com prazo de 3 dias úteis, release do piloto | F7 | Checklist de produção assinado |

O frontend é construído dentro de F4, F5 e F7, na mesma fatia que o backend correspondente.

## 3. Primeira fatia vertical recomendada

Depois de F2 e F3, a primeira entrega útil é o **Termo de Consentimento ponta a ponta**: o admin emite convite, o colaborador abre o link, percorre as 8 etapas, informa o CPF, marca os três aceites e recebe o comprovante emitido pelo servidor. Essa fatia exercita o cofre, o log append-only, o token de link, a sessão em cookie e a auditoria. Todo o restante depende dela.

Ciclo de trabalho em cada fatia: testes derivados dos CA (RED), implementação mínima (GREEN), refatoração, atualização do OpenAPI e da rastreabilidade.

## 4. Decisões que bloqueiam fases

| Fase bloqueada | Decisão | Referência |
|---|---|---|
| F1 | Aprovação dos TDDs e ADRs | — |
| F2 | Autorização para hardening da VM e cifragem do volume do banco | OQ-INF-07, VM_INVENTORY |
| F4 | Texto e versão oficial do Termo e quarto aceite | CONF-22, OQ-PROD-08 |
| F4 | Retenção de CPF e telefone após o ciclo e após revogação | OQ-LGPD-19 |
| F5 | Distribuição dos convites e vínculo com o setor | CONF-28, OQ-PROD-06 |
| F5 | Duração do piloto (30 dias até 12 semanas ou 30/60/90) | CONF-25 |
| F5 | Gênero, faixa menor de 18 anos, opções de Q05 e Q11 | CONF-24, CONF-26, CONF-29, CONF-33 |
| F5 | Licença da Epworth e aprovação científica do catálogo T0 v9 | OQ-SCI-01, OQ-SCI-08 |
| F5 | Validade da assinatura eletrônica do Termo de Compromisso | OQ-LGPD-18 |
| F6 | Hospedagem do bot e templates da Meta | OQ-WA-01, OQ-WA-18 |
| F7 | Gatilhos de segurança e perfil assistencial | OQ-SCI-09, CONF-27 |

## 5. O que não será feito sem autorização explícita

Push, deploy, migração destrutiva, instalação global, alterações na VM e uso de dados reais de participantes.

## 6. Estado da implementação (2026-12-11)
**Entregue e implantado** (testes: 60 no backend e 32 no frontend, todos passando):
- Migrações 0001 e 0002: 40 tabelas de aplicação, RLS com FORCE, FKs compostas por tenant, tabelas append-only, catálogo T0 v9 imutável após publicação.
- Cofre de identidade (AES-GCM com DEK por registro, HMAC versionado por tenant), acesso por link com token no fragmento, sessão HttpOnly com CSRF, confirmação de CPF com limite de tentativas.
- Termo de Consentimento em 8 etapas, comprovante, revogação imediata e histórico de acessos.
- Cadastro da empresa em 5 etapas com rascunho no servidor, logo validada, Termo de Compromisso e fila de aprovação.
- Admin com login e TOTP obrigatório, aprovação, ativação de campanha com gate, convites por setor e adesão com supressão abaixo de 10.
- T0 (Q02 a Q25 e Epworth) com Epworth derivada no servidor, perfil e telefone fora da tabela de respostas, bloqueio de menores de 18 anos.
- API do bot: token OAuth2, resolve, status de consentimento, pausa, retomada, saída, links de formulário de uso único, eventos por cursor, pedidos de dados, endereço de entrega do opt-in.

**Não entregue:** painel da empresa (`/api/v1/company/*`, ausente do OpenAPI e sem mecanismo de login definido), T1 e reavaliação, check-ins, conteúdo, experimentos, eventos de segurança, insights e relatórios, consulta de CNPJ (responde 404 `lookup_unavailable`), CI e testes de contrato contra o OpenAPI, limitação de taxa por IP na criação de sessão.

**Divergências de contrato a corrigir no OpenAPI:** o aviso de consentimento devolve `summary`, `official_text` e `approved` (o contrato prevê `steps[].text`). A sessão do participante devolve `consent.state` (o contrato prevê `consent.status`). As rotas `/admin/*` não estão no OpenAPI. O servidor ignora `Idempotency-Key`. A resposta 410 `draft_expired` não traz `assessment_ref`.

**Pendências de decisão humana que mantêm o conteúdo em homologação:** texto jurídico do Termo (CONF-22), gênero, menores de 18 anos, Q05 e Q11 (CONF-24, 26, 29, 33), licença da Epworth (OQ-SCI-01), duração máxima do piloto (CONF-25).
