# Matriz de Rastreabilidade

Versão 0.2.0 · IN_REVIEW · 2026-12-11. Status: `SPEC` (especificado), `DESIGN` (TDD ou contrato proposto), `APPROVED`, `IMPL`, `VERIFIED`. Nenhum item está implementado. Os caminhos seguem o contrato-alvo da seção 7 de `docs/audit/V2_DELTA_REVIEW.md`. Abreviações: `…/wa` = `/api/v1/integrations/whatsapp`, `…/part` = `/api/v1/participant`, `…/onb` = `/api/v1/onboarding/company`. Rotas do painel administrativo (`/api/v1/admin/*`) e da empresa (`/api/v1/company/*`) têm detalhamento previsto para a F7 (seção 7.3). Os testes usam IDs planejados (apêndice E do relatório). IDs novos da versão 0.2.0: `API-PART-*`, `API-ONB-*`, `API-COMMIT-*`, `SEC-LINK-*` e `E2E-*`.

## Histórico

| Versão | Data | Descrição |
|---|---|---|
| 0.1.0 | 2026-12-07 | Matriz inicial |
| 0.2.0 | 2026-12-11 | PRD 2.3: RF-00 no lugar de RF-ORG, superfícies do participante e de onboarding, saída das rotas de consentimento e de assessments da Integration API, `form-links`, RS-18 a RS-21 |

## 1. Requisitos funcionais

| Req. | Módulo | Endpoint(s) | Tela (React) | Testes planejados | Status |
|---|---|---|---|---|---|
| RF-00 (E0) / RS-11 | Organizations, Campaigns | `POST …/onb/sessions`, `GET …/onb/draft`, `PUT …/onb/draft/steps/{step}`, `GET …/onb/cnpj-lookup/{cnpj}`, `POST …/onb/logo`, `GET …/onb/commitment-term`, `POST …/onb/submit`. Admin: emitir link de cadastro e aprovar cadastro (`/api/v1/admin/*`, F7) | Empresa › Cadastro (5 etapas) | API-ONB-01..12 (CNPJ, soma dos setores, aceites, rascunho), SEC-UPLOAD-01..05, E2E-ONB-01 | DESIGN |
| RF-00 (§6.4) / RS-18 | Organizations | `GET …/onb/commitment-term`, `POST …/onb/submit` (assinatura). Admin: ativar campanha, suspender ou rescindir compromisso, publicar versão (`/api/v1/admin/*`, F7) | Empresa › Cadastro, etapa 5. Admin › Compromissos | API-COMMIT-01..06 (ativação sem compromisso bloqueada, recusa, suspensão) | DESIGN |
| RF-01 / RS-01 / RS-02 | Privacy & Consent, Participants | `POST …/part/sessions`, `GET …/part/consent/notice`, `POST …/part/consent/steps/{step}/viewed`, `POST …/part/consent`, `GET …/part/consent/receipt`, `POST …/part/consent/withdraw`. Bot: `GET …/wa/participants/{participant_ref}/consents/status`, `POST …/wa/participants/{participant_ref}/withdraw` (SAIR) | Participante › Termo (8 etapas) e comprovante. Admin › Versões do Termo | API-PART-CONS-01..10 (3 aceites, `invalid_cpf`, `already_consented`, comprovante mascarado), API-CONS-NEG-01 (403 `consent_required`), CT-WA-001..004, E2E-CONS-01 | DESIGN |
| RF-02 | Participants | `GET/PATCH …/wa/participants/{participant_ref}/preferences`, `POST …/wa/participants/{participant_ref}/pause` (PAUSAR), `POST …/wa/participants/{participant_ref}/resume`. Horário preferido no T0 (Q06) via `PUT …/part/assessments/{assessment_ref}/modules/{module_code}` | — (bot e módulo 0 do T0) | CT-WA-010..014, UNIT-PREF-01 (janela noturna que cruza a meia-noite), UNIT-PREF-02 (exclusividade de "Indiferente") | DESIGN |
| RF-03 | Assessments | `GET …/part/assessments/current`, `PUT …/part/assessments/{assessment_ref}/modules/{module_code}`, `POST …/part/assessments/{assessment_ref}/restart`, `POST …/part/assessments/{assessment_ref}/complete`. Bot: `POST …/wa/participants/{participant_ref}/form-links` (`T0_RESUME`) | Participante › Diagnóstico T0 (5 módulos). Admin › Catálogo de instrumentos | API-PART-ASM-01..12 (validação por módulo, `draft_expired`, `catalog_version_mismatch`, `incomplete_assessment`), INT-ASM-RESUME-01 (retomada no módulo exato, prazo de 3 dias), E2E-T0-01 | DESIGN |
| RF-04 | Assessments | Mesmas rotas do T0 (módulo 4, ESS-01 a ESS-08) | Admin › Catálogo (aprovação científica) | UNIT-ESS-01..05 (escore só com 8 itens de 0 a 3, "X de 24") | SPEC (bloqueado por OQ-SCI-01) |
| RF-05/06/07 | Check-ins | `GET …/wa/participants/{participant_ref}/checkins/next`, `POST …/wa/participants/{participant_ref}/checkins`, `POST …/wa/checkins/{checkin_ref}/skip` | Admin › Catálogo de check-in | CT-WA-030..036, UNIT-CHK-DATAREF-01 | DESIGN (catálogo em CONF-08) |
| RF-08 | Content | `GET …/wa/content/{content_ref}`, `POST …/wa/content/{content_ref}/viewed` | Admin › Conteúdos | CT-WA-040..042 | DESIGN |
| RF-09 | Experiments | `GET …/wa/participants/{participant_ref}/experiments/available`, `POST …/wa/participants/{participant_ref}/experiments`, `POST …/wa/experiments/{experiment_ref}/logs`, `POST …/wa/experiments/{experiment_ref}/finish` | — | CT-WA-050..055 | DESIGN |
| RF-10 | Content (regras) | `GET …/wa/participants/{participant_ref}/recommendations` (inclui `reason`) | Admin › Regras de personalização | UNIT-RULE-01..08 | DESIGN |
| RF-11 | Insights | `GET …/wa/participants/{participant_ref}/insights/weekly` | — | UNIT-INS-01..04 | DESIGN |
| RF-12 | Assessments, Insights | Bot: `POST …/wa/participants/{participant_ref}/form-links` (`T1`), evento `participant.reassessment_due`. Participante: mesmas rotas `…/part/assessments/*` | Participante › Reavaliação T1 | INT-T1-01, CT-WA-FORMLINK-01..04 (uso único, 24 horas) | DESIGN |
| RF-13 / RS-05 | Insights | `GET /api/v1/company/campaigns/{id}/indicators` (403 `commitment_required`, 422 `aggregate_scope_blocked`) | Empresa › Painel agregado | API-AGG-NEG-01..08 (n ≥ 10 fixo, supressão complementar, ataque por diferença, recorte bloqueado auditado) | DESIGN |
| RF-14 / RS-20 | Safety & Referrals | `POST …/wa/safety-events` | Admin › Encaminhamentos (sem conteúdo de saúde por padrão) | CT-WA-060..062, API-SAFE-NEG-01, UNIT-SAFE-PROTO-01 (CVV 188 e SAMU 192) | SPEC (regras em OQ-SCI-09) |
| RF-14b / RS-15 | Integration API | `POST …/wa/interactions` (registro mínimo, tipo `keyword_command`) | — | CT-WA-070..071 | DESIGN |
| RF-15 / RS-13 | Identity & Access, Audit | `/api/v1/admin/*`, `/api/v1/auth/*` (F7) | Login, MFA, Usuários, Auditoria | API-AUTHZ-MATRIX-* (4 perfis e perfis técnicos), API-BOLA-* | DESIGN |

## 2. Requisitos não funcionais

| Req. | Módulo | Endpoint(s) | Testes planejados | Status |
|---|---|---|---|---|
| RNF-03 | Assessments, Check-ins | `answer_state` nos payloads | UNIT-ANS-STATE-01 | DESIGN |
| RNF-07 | Audit & Observability | Eventos de domínio na outbox. Bot: `GET …/wa/events` (polling por cursor, com `participant.whatsapp_optin_ready`, `participant.t0_completed`, `participant.reassessment_due`, `participant.consent_revoked`) | INT-EVT-01, CT-WA-080..082, UNIT-ANALYTICS-01 (32 eventos sem PII) | DESIGN |
| RNF-11 | Organizations, Audit | Gate em `/api/v1/company/*` | API-COMMIT-01..06 | DESIGN |
| RNF-12 / RS-03 | Participants (cofre `identity`), Privacy | `POST …/part/consent`, `GET …/part/consent/receipt` | INT-VAULT-01..04 (cifra, HMAC versionado, máscara) | DESIGN |
| RNF-13 / RS-14 | Infra | — | Runbook de restore, verificação de cifragem de volume (OQ-INF-07) | SPEC |

## 3. Requisitos de segurança e privacidade

| Req. | Módulo | Endpoint(s) | Testes planejados | Status |
|---|---|---|---|---|
| RS-02 / DSR | Privacy & Consent | `POST …/wa/participants/{participant_ref}/data-requests` (`ACCESS` para MEUS DADOS), `POST …/part/consent/withdraw`. Admin: `/api/v1/admin/*` (F7) | CT-WA-090..092, API-DSR-NEG-01 | DESIGN |
| RS-04 | Todos | Todos | API-BOLA-01..n, INT-RLS-01 | DESIGN |
| RS-06/07/10 | Integration API | Todos `…/wa/*` (scope `wa.forms.links` em `form-links`) | CT-WA-AUTH-*, CT-WA-IDEMP-*, CT-WA-RATE-* | DESIGN |
| RS-07/10 | Participant, Onboarding | Escritas de `…/part/*` e `…/onb/*` (`Idempotency-Key`, CSRF, 429) | API-PART-IDEMP-*, API-ONB-CSRF-* | DESIGN |
| RS-12 / RS-19 | Campaigns, Participants | `POST …/part/sessions` (401 `invalid_link`, 410 `link_expired`, 429), `POST …/onb/sessions`, `POST …/wa/participants/{participant_ref}/form-links` | SEC-LINK-01..08 (token só em hash, expiração, uso único, finalidade restrita, limite de tentativas de CPF, resposta indistinguível) | DESIGN |
| RS-16 | Safety & Referrals | Acesso assistencial atrás de feature flag | API-ASSIST-NEG-01 (perfil desativado responde 403) | SPEC (CONF-27) |
| RS-17 | Assessments | `PUT …/part/assessments/{assessment_ref}/modules/{module_code}` (Q02) | UNIT-ELIG-01 | SPEC (CONF-26) |
| RS-18 | Organizations, Insights | `/api/v1/company/*` (403 `commitment_required`). Admin: ativação de campanha (F7) | API-COMMIT-01..06, API-AGG-NEG-07 (`panel_access_blocked` auditado) | DESIGN |
| RS-20 | Safety & Referrals | `POST …/wa/safety-events` | UNIT-SAFE-PROTO-01..03 (acolhimento imediato, sem promessa de emergência, encaminhamento sem atendimento presumido) | SPEC (OQ-SCI-09) |
| RS-21 | Insights, Audit | `/api/v1/company/*` (sem ordenação por pessoa), registro de `individual_access_attempted` | API-AGG-NEG-08 (ranking indisponível), revisão de produto | DESIGN |
