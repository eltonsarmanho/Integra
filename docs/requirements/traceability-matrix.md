# Matriz de Rastreabilidade

Versão 0.1.0 · IN_REVIEW · 2026-12-07. Status: `SPEC` (especificado), `DESIGN` (TDD/contrato proposto), `APPROVED`, `IMPL`, `VERIFIED`. Nenhum item está implementado. Endpoints da Integration API detalhados em `docs/api/openapi.yaml` (prefixo `/api/v1/integrations/whatsapp`, abreviado `…/wa`). Rotas admin: `/api/v1/admin`. Testes: IDs planejados (ver apêndice E do relatório).

| Req. | Domínio | Endpoint(s) | Tela (React) | Testes planejados | Status |
|---|---|---|---|---|---|
| RF-01 / RS-01 | Privacy & Consent | `POST …/wa/participants/resolve`, `GET …/consents/status`, `POST …/consents`, `POST …/withdraw` | Admin › Consentimentos (versões de termo) | CT-WA-001..006; API-CONS-NEG-01 (coleta sem consentimento → 403 `consent_required`) | DESIGN |
| RF-02 | Participants | `GET/PATCH …/preferences`, `POST …/pause`, `POST …/resume` | — (bot) | CT-WA-010..014; UNIT-PREF-01 (janela noturna atravessando meia-noite) | DESIGN |
| RF-03 | Assessments | `GET …/assessments/active`, `POST …/assessments`, `PUT …/answers/{question_code}`, `POST …/complete` | Admin › Catálogo de instrumentos | CT-WA-020..027; INT-ASM-RESUME-01 | DESIGN |
| RF-04 | Assessments | idem (itens ESS) | Admin › Catálogo (aprovação científica) | UNIT-ESS-01..05 (escore só com 8 itens 0–3) | SPEC (bloq. OQ-SCI-01) |
| RF-05/06/07 | Check-ins | `GET …/checkins/next`, `POST …/checkins`, `POST …/checkins/{ref}/skip` | Admin › Catálogo de check-in | CT-WA-030..036; UNIT-CHK-DATAREF-01 | DESIGN |
| RF-08 | Content | `GET …/content/{ref}`, `POST …/content/{ref}/viewed` | Admin › Conteúdos | CT-WA-040..042 | DESIGN |
| RF-10 | Content (regras) | `GET …/recommendations` (inclui `reason`) | Admin › Regras de personalização | UNIT-RULE-01..08 | DESIGN |
| RF-09 | Experiments | `GET …/experiments/available`, `POST …/experiments`, `POST …/experiments/{ref}/logs`, `POST …/finish` | — | CT-WA-050..055 | DESIGN |
| RF-11 | Insights | `GET …/wa/participants/{ref}/insights/weekly` | — | UNIT-INS-01..04 | DESIGN |
| RF-12 | Assessments/Insights | `POST …/assessments` (type=T1) | — | INT-T1-01 | DESIGN |
| RF-13 / RS-05 | Insights | `GET /api/v1/company/campaigns/{id}/indicators` | Empresa › Painel agregado | API-AGG-NEG-01..06 (k, supressão complementar, diferença) | DESIGN |
| RF-15 / RS-13 | Identity & Access, Audit | `/api/v1/admin/*`, `/api/v1/auth/*` | Login, MFA, Usuários, Auditoria | API-AUTHZ-MATRIX-*, API-BOLA-* | DESIGN |
| RF-14 | Safety & Referrals | `POST …/wa/safety-events` | Assistencial › Casos (restrito) | CT-WA-060..062; API-SAFE-NEG-01 | DESIGN |
| RF-14b | Integration | `POST …/wa/interactions` (registro mínimo) | — | CT-WA-070 | DESIGN |
| RF-ORG / RS-11 | Organizations | `/api/v1/admin/companies` (+ `/logo`) | Admin › Cadastro de empresa (wizard) | API-ORG-01..10; SEC-UPLOAD-01..05; E2E-ORG-01 | DESIGN |
| RNF-03 | Assessments/Check-ins | `answer_state` em payloads | — | UNIT-ANS-STATE-01 | DESIGN |
| RNF-07 | Audit & Observability | eventos de domínio (outbox); `GET …/wa/events` (polling por cursor) | — | INT-EVT-01; CT-WA-080 | DESIGN |
| RS-02 / DSR | Privacy & Consent | `POST …/wa/participants/{ref}/data-requests`; `/api/v1/admin/dsr/*` | Admin › Solicitações de titulares | CT-WA-090..092; API-DSR-NEG-01 | DESIGN |
| RS-04 | Todos | todos | todas | API-BOLA-01..n; INT-RLS-01 | DESIGN |
| RS-06/07/10 | Integration API | todos `…/wa/*` | — | CT-WA-AUTH-*, CT-WA-IDEMP-*, CT-WA-RATE-* | DESIGN |
