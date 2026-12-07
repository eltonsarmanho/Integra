# Design lógico PostgreSQL 18 — INTEGRA Sono (MVP)

Versão 0.1.0 · IN_REVIEW · 2026-12-07 · Decisões e justificativas: `docs/technical-design-docs/TDD-001-POSTGRESQL-MIGRATION.md` (citado como TDD-001 §x). Mapeamento a partir do MySQL: `MYSQL_TO_POSTGRESQL_MAPPING.md`. Nenhum exemplo contém dado real.

## 0. Convenções

| Item | Regra |
|---|---|
| Nomes | `snake_case` inglês; PK `id`; FK `<entidade>_id`; tenant `tenant_id` (= `org.company.id`) |
| Constraints | `pk_<t>`, `fk_<t>_<col>`, `uq_<t>_<cols>`, `ck_<t>_<regra>`, `ix_<t>_<cols>` |
| UUID | gerado na aplicação; **v4** = exposto/identidade; **v7** = demais (TDD-001 §5.5). Sem DEFAULT no banco |
| `[ts]` | `created_at timestamptz NOT NULL DEFAULT now()` + `updated_at timestamptz NOT NULL DEFAULT now()` (trigger `app.touch_updated_at`) |
| `[c]` | apenas `created_at timestamptz NOT NULL DEFAULT now()` |
| `[rv]` | `row_version integer NOT NULL DEFAULT 1` (lock otimista; incrementado pela aplicação) |
| FK tenant | sempre composta `(x_id, tenant_id) → pai(id, tenant_id)`; pai declara `uq_<pai>_id_tenant (id, tenant_id)` |
| ON DELETE | `RESTRICT` em todas as FKs, salvo indicação |
| RLS | **sim** = `ENABLE` + `FORCE` + política `P_TENANT`; **sim/plat.** = `P_TENANT_OR_PLATFORM_READ`; **não** = global/plataforma (TDD-001 §5.4) |
| Append-only | `REVOKE UPDATE, DELETE` de `integra_app` + trigger `app.forbid_mutation()` |
| Catálogo imutável | trigger `app.forbid_mutation_if_published()` (filhos de versão não-DRAFT) |
| Domínios | `app.iana_tz` (`text`, CHECK de formato IANA/UTC); `app.e164` (`text`, CHECK `VALUE ~ '^\+[1-9][0-9]{10,14}$'`) |
| Collation | `app.ci_ai` = ICU `und-u-ks-level1`, `deterministic = false` (unicidade sem caixa/acento — SQL-B02) |
| Texto | `text` com `CHECK (char_length(col) <= n)` em vez de `varchar(n)` quando o limite é regra de negócio; `varchar(n)` aceito para códigos |

**Classificação (Cl.):** `IDENT` identificador direto · `PESS` dado pessoal (inclui pseudônimo) · `SAUDE` sensível de saúde · `NEG` negócio · `TEC` técnico.
**Retenção (Ret.)** — categorias; prazos em OQ-LGPD-04:

| Cat. | Conteúdo | Regra |
|---|---|---|
| R-CAT | catálogos, lookups, versões publicadas | permanente (necessárias para interpretar respostas históricas) |
| R-ORG | dados contratuais da empresa e contatos | vigência do contrato + prazo legal |
| R-IAM | contas administrativas | enquanto ativas + prazo de auditoria |
| R-ID | identificadores diretos (cofre) | eliminados na saída/anonimização ou fim do ciclo + prazo |
| R-PART | dados pseudônimos do participante (estado, preferências, matrícula) | fim do ciclo + prazo; depois anonimização |
| R-SAUDE | respostas, check-ins, escores, experimentos, safety | fim do ciclo + período de análise; depois anonimização/eliminação |
| R-CONS | evidência de consentimento e aceites | prazo prescricional (jurídico) |
| R-AUD | auditoria | prazo de auditoria (jurídico) |
| R-ANL | eventos de analytics | curto; agregação e expurgo |
| R-AGG | agregados com supressão | longa duração (não pessoal após supressão) |
| R-TEC | sessões, idempotência, outbox consumida, cursores | horas/dias (OQ-DB-07) |

## 1. Schema `app` (utilitário, sem tabelas)

| Objeto | Definição |
|---|---|
| `app.current_tenant() → uuid` | `NULLIF(current_setting('app.tenant_id', true), '')::uuid`; `STABLE`, `PARALLEL SAFE` |
| `app.actor_scope() → text` | `COALESCE(NULLIF(current_setting('app.actor_scope', true), ''), 'tenant')` |
| `app.touch_updated_at()` | trigger BEFORE UPDATE: `NEW.updated_at := now()` |
| `app.forbid_mutation()` | trigger BEFORE UPDATE/DELETE: `RAISE EXCEPTION` SQLSTATE `P0001` |
| `app.forbid_mutation_if_published()` | trigger BEFORE INSERT/UPDATE/DELETE em filhos de catálogo: falha se a versão pai não está `DRAFT` |
| `app.iana_tz`, `app.e164` | domínios (§0) |
| collation `app.ci_ai` | §0 |

---

## 2. Schema `iam` (Identity & Access) — RLS não (plataforma); grants restritos a `integra_app`

### iam.role
Papéis administrativos e técnicos (CONF-09; matriz em TDD-003). Cl. NEG · Ret. R-CAT · RLS não.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| code | varchar(40) | NN | — | PK; `CHECK (code ~ '^[A-Z][A-Z0-9_]+$')` |
| label | text | NN | — | ≤ 80 |
| scope | text | NN | — | `CHECK IN ('PLATFORM','TENANT')` |
| requires_mfa | boolean | NN | true | — |
| active | boolean | NN | true | — |

### iam.user_account
Usuário administrativo (INTEGRA, científico, assistencial, gestor da empresa). Cl. PESS (e-mail, nome) · Ret. R-IAM · RLS não.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| email | text | NN | — | `CHECK (email = lower(email) AND char_length(email) <= 254 AND position('@' in email) > 1)`; UNIQUE |
| display_name | text | NN | — | ≤ 120 |
| password_hash | text | N | — | Argon2id (PHC string); nulo enquanto `INVITED` |
| status | text | NN | 'INVITED' | `CHECK IN ('INVITED','ACTIVE','LOCKED','DISABLED')` |
| failed_login_count | smallint | NN | 0 | ≥ 0 |
| locked_until | timestamptz | N | — | — |
| last_login_at | timestamptz | N | — | — |
| password_changed_at | timestamptz | N | — | — |
| [ts] | | | | |

Índices: `uq_user_account_email (email)` — login.

### iam.mfa_totp
Segredo TOTP cifrado (RS-09). Cl. TEC (segredo) · Ret. R-IAM · RLS não.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| user_id | uuid | NN | — | PK; FK → `iam.user_account(id)` |
| secret_ct | bytea | NN | — | AES-256-GCM |
| kek_version | smallint | NN | — | > 0 |
| confirmed_at | timestamptz | N | — | — |
| last_used_step | bigint | N | — | anti-replay |
| [c] | | | | |

### iam.role_assignment
Atribuição de papel, global (`tenant_id` nulo) ou por empresa. Cl. NEG · Ret. R-IAM · RLS não.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| user_id | uuid | NN | — | FK → `iam.user_account` |
| role_code | varchar(40) | NN | — | FK → `iam.role` |
| tenant_id | uuid | N | — | FK → `org.company(id)` (criada em 0003) |
| granted_by_user_id | uuid | NN | — | FK → `iam.user_account` |
| granted_at | timestamptz | NN | now() | — |
| expires_at | timestamptz | N | — | `> granted_at` |
| revoked_at | timestamptz | N | — | — |

Índices: `uq_role_assignment_active (user_id, role_code, tenant_id) NULLS NOT DISTINCT WHERE revoked_at IS NULL` — impede duplicata; `ix_role_assignment_user (user_id) WHERE revoked_at IS NULL` — carga de permissões no login. Coerência `role.scope` × `tenant_id`: caso de uso.

### iam.session
Sessão server-side do cookie HttpOnly (ADR-0007). Cl. TEC · Ret. R-TEC · RLS não.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v4) | NN | — | PK |
| user_id | uuid | NN | — | FK → `iam.user_account` ON DELETE CASCADE (efêmero) |
| token_hash | bytea | NN | — | SHA-256 do token (token tem 256 bits aleatórios); UNIQUE |
| mfa_verified_at | timestamptz | N | — | — |
| last_seen_at | timestamptz | NN | now() | — |
| idle_expires_at | timestamptz | NN | — | — |
| absolute_expires_at | timestamptz | NN | — | — |
| revoked_at | timestamptz | N | — | — |
| [c] | | | | |

Índices: `uq_session_token_hash` — validação por requisição; `ix_session_user (user_id) WHERE revoked_at IS NULL` — revogar todas; `ix_session_expiry (absolute_expires_at)` — expurgo.

### iam.service_client
Client OAuth2 do bot (ADR-0004). Cl. TEC · Ret. R-IAM · RLS não.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| client_id | varchar(64) | NN | — | UNIQUE; identificador público |
| secret_hash | text | NN | — | Argon2id |
| secret_hash_previous | text | N | — | janela de rotação |
| previous_valid_until | timestamptz | N | — | — |
| name | text | NN | — | ≤ 80 |
| environment | text | NN | — | `CHECK IN ('DEV','SANDBOX','PRODUCTION')` |
| scopes | text[] | NN | '{}' | `CHECK (scopes <@ ARRAY['wa.participants.resolve','wa.participants.read','wa.preferences.write','wa.consents.write','wa.assessments.write','wa.checkins.write','wa.content.read','wa.experiments.write','wa.safety.write','wa.interactions.write'])` |
| ip_allowlist | cidr[] | N | — | opcional |
| status | text | NN | 'ACTIVE' | `CHECK IN ('ACTIVE','SUSPENDED','REVOKED')` |
| revoked_at | timestamptz | N | — | — |
| [ts] | | | | |

---

## 3. Schema `org` (Organizations)

### org.company_size · org.activity_sector · org.communication_channel (lookups)
Cl. NEG · Ret. R-CAT · RLS não. Colunas idênticas:

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| code | varchar(40) | NN | — | PK, `^[A-Z][A-Z0-9_]+$` |
| label | text | NN | — | ≤ 80 |
| ordinal | smallint | NN | — | UNIQUE |
| active | boolean | NN | true | — |

Seeds: `company_size` = MEI, ME, EPP, MEDIO, GRANDE; `communication_channel` = EMAIL, MURAL, INTRANET, WHATSAPP_GROUP, OTHER; `activity_sector` = 10 valores do protótipo 1 (rótulos a confirmar por Produto).

### org.company
Empresa contratante — **raiz do tenant** (`tenant_id = id`). Cl. NEG (telefone/site corporativos) · Ret. R-ORG · RLS sim/plat. (`id = app.current_tenant()`).

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| cnpj | char(14) | NN | — | `CHECK (cnpj ~ '^[0-9]{14}$')`; UNIQUE; DV na aplicação |
| legal_name | text | NN | — | ≤ 200 |
| trade_name | text | N | — | ≤ 200 |
| cnae_code | char(7) | N | — | `^[0-9]{7}$` |
| activity_sector_code | varchar(40) | N | — | FK → `org.activity_sector` |
| size_code | varchar(40) | N | — | FK → `org.company_size` |
| website_url | text | N | — | `CHECK (website_url ~ '^https?://')`, ≤ 255 |
| phone_e164 | app.e164 | N | — | — |
| postal_code | char(8) | N | — | `^[0-9]{8}$` |
| street | text | N | — | ≤ 200 |
| street_number | text | N | — | ≤ 20 |
| address_complement | text | N | — | ≤ 100 |
| district | text | N | — | ≤ 100 |
| municipality_ibge | char(7) | N | — | `^[0-9]{7}$` |
| state_uf | char(2) | N | — | `^[A-Z]{2}$` |
| total_employees | integer | NN | — | `> 0` |
| timezone | app.iana_tz | NN | 'America/Sao_Paulo' | — |
| status | text | NN | 'ONBOARDING' | `CHECK IN ('PROSPECT','ONBOARDING','ACTIVE','SUSPENDED','CLOSED')` |
| [rv] [ts] | | | | |

Índices: `uq_company_cnpj` — cadastro/duplicidade; `ix_company_status (status)` — listagem plataforma. Regra Σ setores ≤/= total: caso de uso com `SELECT … FOR UPDATE` nesta linha (OQ-DB-06).

### org.company_logo
Metadados do logo (arquivo em storage privado; validação no serviço — RS-11, SQL-B04). Cl. NEG · Ret. R-ORG · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | FK → `org.company(id)` |
| object_key | text | NN | — | ≤ 300; chave opaca (sem nome original) |
| mime_type | text | NN | — | `CHECK IN ('image/png')` (sanidade; regra real no serviço) |
| width_px, height_px | integer | NN | — | `> 0` |
| size_bytes | integer | NN | — | `> 0` |
| sha256 | bytea | NN | — | `octet_length = 32` |
| is_current | boolean | NN | true | — |
| uploaded_by_user_id | uuid | NN | — | FK → `iam.user_account` |
| [c] | | | | |

Índices: `uq_company_logo_current (tenant_id) WHERE is_current` — um logo vigente.

### org.department
Setor da empresa (ex-`setor_empresa`). Cl. NEG · Ret. R-ORG · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | FK → `org.company(id)` |
| name | text COLLATE app.ci_ai | NN | — | 1–120 |
| headcount | integer | NN | 0 | `>= 0` |
| archived_at | timestamptz | N | — | — |
| [rv] [ts] | | | | |

Chaves: `uq_department_id_tenant (id, tenant_id)`; `uq_department_name (tenant_id, name) WHERE archived_at IS NULL` — nomes únicos sem caixa/acento. Índices: a unique cobre listagem por tenant.

### org.company_contact
Responsável do piloto e DPO da empresa. Cl. PESS · Ret. R-ORG · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | FK → `org.company(id)` |
| role_code | text | NN | — | `CHECK IN ('PILOT_OWNER','DPO')` |
| full_name | text | NN | — | ≤ 200 |
| job_title | text | N | — | ≤ 120 |
| email | text | NN | — | `CHECK (position('@' in email) > 1 AND char_length(email) <= 254)` |
| phone_e164 | app.e164 | N | — | — |
| [ts] | | | | |

Chaves: `uq_company_contact_role (tenant_id, role_code)`; `uq_company_contact_id_tenant (id, tenant_id)`.

### org.pilot_context
Contexto do piloto informado no cadastro (ex-`config_piloto`). Cl. NEG · Ret. R-ORG · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| tenant_id | uuid | NN | — | PK; FK → `org.company(id)` |
| has_wellbeing_program | boolean | NN | false | — |
| wellbeing_program_name | text | N | — | ≤ 200; `CHECK (NOT has_wellbeing_program OR wellbeing_program_name IS NOT NULL)` |
| whatsapp_restricted | boolean | NN | false | — |
| whatsapp_restriction_desc | text | N | — | ≤ 500; `CHECK (NOT whatsapp_restricted OR whatsapp_restriction_desc IS NOT NULL)` |
| other_channel_desc | text | N | — | ≤ 200 |
| planned_start_date | date | N | — | ex-`empresa.inicio_previsto` |
| planned_duration_days | smallint | N | — | `> 0` (CONF-03) |
| [ts] | | | | |

### org.pilot_channel
Canais de comunicação interna (ex-`config_piloto_canal`). Cl. NEG · Ret. R-ORG · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| tenant_id | uuid | NN | — | PK¹; FK → `org.pilot_context(tenant_id)` |
| channel_code | varchar(40) | NN | — | PK²; FK → `org.communication_channel` |

### org.contract_term_version
Termos contratuais versionados da empresa (CONF-13: não inclui termos do titular). Cl. NEG · Ret. R-CAT · RLS não.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| term_code | text | NN | — | `CHECK IN ('DATA_PROCESSING_AGREEMENT','BRAND_USE','EMPLOYEE_COMMUNICATION')` |
| version_label | varchar(30) | NN | — | — |
| title | text | NN | — | ≤ 200 |
| body_text | text | NN | — | — |
| body_sha256 | bytea | NN | — | 32 bytes |
| published_at | timestamptz | N | — | — |
| retired_at | timestamptz | N | — | — |
| [c] | | | | |

Chaves: `uq_contract_term_version (term_code, version_label)`. Imutável após `published_at` (trigger).

### org.contract_acceptance
Aceite contratual da empresa (ex-`aceite_lgpd`, parte empresa). **Append-only.** Cl. NEG (+PESS: usuário que aceitou) · Ret. R-CONS · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | FK → `org.company(id)` |
| term_version_id | uuid | NN | — | FK → `org.contract_term_version` |
| accepted_by_user_id | uuid | NN | — | FK → `iam.user_account` |
| on_behalf_contact_id | uuid | N | — | FK `(on_behalf_contact_id, tenant_id)` → `org.company_contact(id, tenant_id)` (exige `uq_company_contact_id_tenant`) |
| accepted_at | timestamptz | NN | now() | — |

Chaves: `uq_contract_acceptance (tenant_id, term_version_id)`. Sem IP/UA (OQ-LGPD-06).

---

## 4. Schema `campaign` (Campaigns)

### campaign.campaign
Ciclo/campanha do programa (ex-`ciclo_piloto`). Cl. NEG · Ret. R-ORG · RLS sim/plat.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | FK → `org.company(id)` |
| code | varchar(40) | NN | — | — |
| program_phase | text | NN | 'SONO' | `CHECK IN ('SONO')` |
| title | text | NN | — | ≤ 120 |
| start_date | date | NN | — | — |
| duration_days | smallint | NN | 30 | `BETWEEN 1 AND 365` (CONF-03) |
| end_date | date | NN | GENERATED ALWAYS AS (start_date + duration_days) STORED | — |
| timezone | app.iana_tz | NN | — | default copiado da empresa pela aplicação |
| status | text | NN | 'PLANNED' | `CHECK IN ('PLANNED','ACTIVE','CLOSED','CANCELLED')` |
| k_threshold | smallint | NN | 10 | `>= 5` (ADR-0009, OQ-PRIV-01) |
| checkin_catalog_version_id | uuid | N | — | FK → `checkin.catalog_version` |
| activated_at, closed_at | timestamptz | N | — | — |
| [rv] [ts] | | | | |

Chaves: `uq_campaign_id_tenant`; `uq_campaign_code (tenant_id, code)`. Índices: `ix_campaign_tenant_status (tenant_id, status)` — campanhas ativas do tenant; `ix_campaign_active_end (end_date) WHERE status = 'ACTIVE'` — job de encerramento.

### campaign.campaign_instrument
Versões de instrumento aplicadas por timepoint (SQL-M02). Cl. NEG · Ret. R-ORG · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| campaign_id | uuid | NN | — | PK¹; FK `(campaign_id, tenant_id)` → campaign |
| tenant_id | uuid | NN | — | — |
| timepoint | text | NN | — | PK²; `CHECK IN ('T0','T1','T2')` |
| instrument_version_id | uuid | NN | — | PK³; FK → `assessment.instrument_version` |
| ordinal | smallint | NN | — | `> 0`; UNIQUE `(campaign_id, timepoint, ordinal)` |

Versão precisa estar `PUBLISHED` ao vincular (caso de uso).

### campaign.enrollment
Matrícula do participante na campanha (ex-`colaborador_ciclo`). Cl. PESS · Ret. R-PART · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| campaign_id | uuid | NN | — | FK `(campaign_id, tenant_id)` → campaign |
| participant_id | uuid | NN | — | FK `(participant_id, tenant_id)` → `participant.participant` |
| department_id | uuid | N | — | FK `(department_id, tenant_id)` → `org.department` (SQL-A05); congelado (OQ-DB-08) |
| status | text | NN | 'INVITED' | `CHECK IN ('INVITED','ACTIVE','ENDED')` |
| end_reason | text | N | — | `CHECK IN ('WITHDRAWN','REMOVED_BY_COMPANY','CAMPAIGN_CLOSED','INELIGIBLE')`; `CHECK ((status = 'ENDED') = (end_reason IS NOT NULL))` |
| enrolled_at | timestamptz | NN | now() | — |
| activated_at | timestamptz | N | — | — |
| ended_at | timestamptz | N | — | `CHECK (ended_at IS NULL OR ended_at >= enrolled_at)` |
| [ts] | | | | |

Chaves: `uq_enrollment_id_tenant`; `uq_enrollment_full (id, tenant_id, participant_id, campaign_id)` (alvo de FKs que carregam participante/campanha); `uq_enrollment_campaign_participant (campaign_id, participant_id)`. Índices: `ix_enrollment_participant_active (participant_id) WHERE status = 'ACTIVE'` — resolução e jornada; `ix_enrollment_campaign_dept (campaign_id, department_id)` — agregação por setor.

### campaign.invitation
Convite (link web/token) — uso depende de OQ-PROD-02. Cl. TEC · Ret. R-TEC · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v4) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| enrollment_id | uuid | NN | — | FK `(enrollment_id, tenant_id)` → enrollment |
| token_hmac | bytea | NN | — | HMAC-SHA-256 do token; UNIQUE |
| channel | text | NN | — | `CHECK IN ('WHATSAPP','WEB_LINK')` |
| status | text | NN | 'PENDING' | `CHECK IN ('PENDING','SENT','ACCEPTED','EXPIRED','REVOKED')` |
| sent_at, accepted_at | timestamptz | N | — | — |
| expires_at | timestamptz | NN | — | — |
| [c] | | | | |

Índices: `uq_invitation_token_hmac` — abertura do link (consulta via função `SECURITY DEFINER`, pois o tenant é desconhecido); `ix_invitation_expiry (expires_at) WHERE status IN ('PENDING','SENT')` — job de expiração.

---

## 5. Schema `participant` (Participants)

### participant.participant
Participante pseudônimo (ex-`colaborador`, sem CPF/telefone). Cl. PESS · Ret. R-PART · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (**v4**) | NN | — | PK |
| tenant_id | uuid | NN | — | FK → `org.company(id)` |
| status | text | NN | 'ACTIVE' | `CHECK IN ('ACTIVE','PAUSED','WITHDRAWN','ANONYMIZED')` |
| timezone | app.iana_tz | N | — | fallback: campanha → empresa |
| locale | varchar(10) | NN | 'pt-BR' | `CHECK IN ('pt-BR')` |
| adult_attested_at | timestamptz | N | — | RS-17 / OQ-LGPD-05 |
| paused_at, withdrawn_at, anonymized_at | timestamptz | N | — | coerência com status (CHECK) |
| [rv] [ts] | | | | |

Chaves: `uq_participant_id_tenant`. Índices: `ix_participant_tenant_status (tenant_id, status)` — jobs de lembrete.

### participant.preference
Preferências US1.2 (CONF-10). Cl. PESS · Ret. R-PART · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| participant_id | uuid | NN | — | PK; FK `(participant_id, tenant_id)` → participant |
| tenant_id | uuid | NN | — | — |
| sleep_window_start | time | N | — | — |
| sleep_window_end | time | N | — | `CHECK ((sleep_window_start IS NULL) = (sleep_window_end IS NULL) AND sleep_window_start IS DISTINCT FROM sleep_window_end)` (start > end = cruza meia-noite) |
| wind_down_time | time | N | — | — |
| frequency_code | varchar(30) | N | — | valores definidos no OpenAPI (TDD-002) |
| [rv] [ts] | | | | |

### participant.contact_window
Janelas em que aceita mensagens (ex-`colaborador_horario_pref`, SQL-M14). Cl. PESS · Ret. R-PART · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| participant_id | uuid | NN | — | FK composta → participant |
| weekdays_mask | smallint | NN | 127 | `BETWEEN 1 AND 127` (bit 0 = domingo) |
| start_local | time | NN | — | — |
| end_local | time | NN | — | `<> start_local` |
| [c] | | | | |

Índices: `ix_contact_window_participant (participant_id)` — agendamento.

### participant.reminder_setting
Lembretes ligáveis individualmente (CA-1.2.2). Cl. PESS · Ret. R-PART · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| participant_id | uuid | NN | — | PK¹; FK composta → participant |
| tenant_id | uuid | NN | — | — |
| reminder_type | text | NN | — | PK²; `CHECK IN ('MORNING_CHECKIN','DAYTIME_CHECKIN','EVENING_HABITS','WIND_DOWN','EXPERIMENT')` |
| enabled | boolean | NN | true | — |
| local_time | time | N | — | — |
| [ts] | | | | |

Índices: `ix_reminder_due (reminder_type, local_time) WHERE enabled` — job de lembretes.

### participant.status_history
Histórico de pausa/retomada/saída. **Append-only.** Cl. PESS · Ret. R-PART · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| participant_id | uuid | NN | — | FK composta → participant |
| from_status, to_status | text | NN | — | mesmos valores de `participant.status` |
| reason_code | varchar(40) | N | — | ex.: `USER_COMMAND_PAUSE` |
| actor_type | text | NN | — | `CHECK IN ('PARTICIPANT_VIA_BOT','USER','SYSTEM')` |
| occurred_at | timestamptz | NN | now() | — |

Índices: `ix_status_history_participant (participant_id, occurred_at)`.

---

## 6. Schema `identity` (cofre — ADR-0006) — acesso exclusivo de `integra_identity`

### identity.participant_identity
Identificadores diretos cifrados (ex-`identificacao_pii`). Cl. IDENT · Ret. R-ID · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| participant_id | uuid | NN | — | PK; FK `(participant_id, tenant_id)` → participant |
| tenant_id | uuid | NN | — | — |
| wrapped_dek | bytea | NN | — | DEK cifrada pela KEK |
| kek_version | smallint | NN | — | `> 0` |
| phone_ct | bytea | NN | — | nonce‖ct‖tag; AAD = participant_id‖'phone' |
| display_name_ct | bytea | N | — | — |
| email_ct | bytea | N | — | — |
| cpf_ct | bytea | N | — | só se OQ-LGPD-03 exigir; feature flag |
| [ts] | | | | |

Índices: `ix_participant_identity_kek (kek_version)` — re-cifragem lazy.

### identity.contact_lookup
HMAC para busca/deduplicação por tenant. Cl. IDENT (pseudônimo forte) · Ret. R-ID · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| participant_id | uuid | NN | — | FK composta → participant |
| kind | text | NN | — | `CHECK IN ('PHONE','EMAIL','CPF')` |
| hmac | bytea | NN | — | `octet_length = 32` |
| hmac_key_version | smallint | NN | — | `> 0` |
| retired_at | timestamptz | N | — | — |
| [c] | | | | |

Chaves: `uq_contact_lookup_tenant (tenant_id, kind, hmac_key_version, hmac) WHERE retired_at IS NULL` (SQL-A01). Índices: `ix_contact_lookup_resolve (kind, hmac_key_version, hmac) WHERE retired_at IS NULL` — usado só por `identity.resolve_contact()` (SECURITY DEFINER).

---

## 7. Schema `privacy` (Privacy & Consent)

### privacy.purpose
Finalidades de tratamento (OQ-LGPD-02). Cl. NEG · Ret. R-CAT · RLS não.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| code | varchar(40) | NN | — | PK (ex. propostos: `PROGRAM_PARTICIPATION`, `HEALTH_DATA`, `WHATSAPP_CONTACT`) |
| label | text | NN | — | ≤ 120 |
| description | text | NN | — | — |
| legal_basis_ref | text | N | — | referência ao parecer jurídico |
| active | boolean | NN | false | ativa só após aprovação |

### privacy.notice
Aviso de privacidade (identidade estável). Cl. NEG · Ret. R-CAT · RLS não.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| code | varchar(40) | NN | — | UNIQUE |
| audience | text | NN | 'PARTICIPANT' | `CHECK IN ('PARTICIPANT')` |
| title | text | NN | — | ≤ 200 |
| [c] | | | | |

### privacy.notice_version
Texto versionado e imutável após publicação. Cl. NEG · Ret. R-CAT · RLS não.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| notice_id | uuid | NN | — | FK → `privacy.notice` |
| version_label | varchar(30) | NN | — | — |
| language | varchar(10) | NN | 'pt-BR' | — |
| body_text | text | NN | — | — |
| body_sha256 | bytea | NN | — | 32 bytes |
| status | text | NN | 'DRAFT' | `CHECK IN ('DRAFT','PUBLISHED','RETIRED')` |
| approved_by_user_id | uuid | N | — | FK → `iam.user_account`; NN se ≠ DRAFT (CHECK) |
| published_at, retired_at | timestamptz | N | — | — |
| [c] | | | | |

Chaves: `uq_notice_version (notice_id, version_label)`; `uq_notice_version_published (notice_id, language) WHERE status = 'PUBLISHED'`.

### privacy.notice_version_purpose
Finalidades cobertas por uma versão de aviso. Cl. NEG · Ret. R-CAT · RLS não.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| notice_version_id | uuid | NN | — | PK¹; FK |
| purpose_code | varchar(40) | NN | — | PK²; FK → `privacy.purpose` |

### privacy.consent_event
Manifestação do titular (ex-`consentimento` + Q07/Q08). **Append-only** (ADR-0010). Cl. PESS (evidência; não contém saúde) · Ret. R-CONS · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| participant_id | uuid | NN | — | FK composta → participant |
| notice_version_id | uuid | NN | — | FK `(notice_version_id, purpose_code)` → `notice_version_purpose` |
| purpose_code | varchar(40) | NN | — | — |
| decision | text | NN | — | `CHECK IN ('GRANTED','DENIED','REVOKED')` |
| channel | text | NN | — | `CHECK IN ('WHATSAPP','WEB')` |
| source | text | NN | — | `CHECK IN ('whatsapp_bot','web')` |
| evidence_ref | varchar(200) | N | — | id da mensagem do provedor; sem conteúdo |
| service_client_id | uuid | N | — | FK → `iam.service_client` |
| recorded_by_user_id | uuid | N | — | FK → `iam.user_account` |
| client_occurred_at | timestamptz | N | — | hora informada pelo bot |
| recorded_at | timestamptz | NN | now() | — |

Índices: `ix_consent_event_current (tenant_id, participant_id, purpose_code, recorded_at DESC, id DESC)` — derivação do estado atual a cada escrita protegida (`require_consent`). View `privacy.v_consent_current` (`security_invoker`): `DISTINCT ON (participant_id, purpose_code)`.

### privacy.data_subject_request
Pedidos do titular (LGPD art. 18). Cl. PESS · Ret. R-CONS · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| participant_id | uuid | NN | — | FK composta → participant |
| request_type | text | NN | — | `CHECK IN ('ACCESS','PORTABILITY','CORRECTION','DELETION','ANONYMIZATION','CONSENT_INFO')` |
| status | text | NN | 'RECEIVED' | `CHECK IN ('RECEIVED','IN_PROGRESS','COMPLETED','REJECTED')` |
| channel | text | NN | — | `CHECK IN ('WHATSAPP','WEB','EMAIL')` |
| received_at | timestamptz | NN | now() | — |
| due_at | timestamptz | NN | — | — |
| completed_at | timestamptz | N | — | — |
| handled_by_user_id | uuid | N | — | FK → `iam.user_account` |
| outcome_code | varchar(40) | N | — | — |
| [ts] | | | | |

Índices: `ix_dsr_open (due_at) WHERE status IN ('RECEIVED','IN_PROGRESS')` — fila de prazos.

---

## 8. Schema `assessment` (Assessments)

Catálogo global (RLS não, Cl. NEG, Ret. R-CAT, imutável após publicação). Runtime tenant (RLS sim).

### assessment.instrument

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| code | varchar(30) | NN | — | UNIQUE; `^[A-Z0-9_]{2,30}$` (ex.: `SCAN_T0`, `SCAN_T1`, `ESS`) |
| name | text | NN | — | ≤ 120 |
| kind | text | NN | — | `CHECK IN ('SCAN','STANDARDIZED_SCALE')` |
| license_status | text | NN | 'PENDING' | `CHECK IN ('NOT_REQUIRED','PENDING','APPROVED','DENIED')` (OQ-SCI-01) |
| license_reference | text | N | — | referência documental; sem presunção |
| [c] | | | | |

### assessment.instrument_version

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| instrument_id | uuid | NN | — | FK |
| version_label | varchar(20) | NN | — | `^[0-9]+\.[0-9]+$` |
| language | varchar(10) | NN | 'pt-BR' | — |
| status | text | NN | 'DRAFT' | `CHECK IN ('DRAFT','APPROVED','PUBLISHED','RETIRED')` |
| scoring_rule_code | varchar(40) | N | — | ex.: `ESS_TOTAL` |
| content_sha256 | bytea | N | — | NN se ≠ DRAFT |
| approved_by_user_id | uuid | N | — | FK → `iam.user_account`; NN se ≠ DRAFT |
| approved_at, published_at, retired_at | timestamptz | N | — | — |
| [c] | | | | |

Chaves: `uq_instrument_version (instrument_id, version_label)`; `uq_instrument_version_published (instrument_id, language) WHERE status = 'PUBLISHED'` (substitui `codigo_vigente`). Trigger: publicação exige `instrument.license_status IN ('NOT_REQUIRED','APPROVED')`.

### assessment.module
Bloco/etapa com retomada (ex-`etapa`/`secao`). 

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| instrument_version_id | uuid | NN | — | FK |
| code | varchar(30) | NN | — | — |
| title | text | NN | — | ≤ 120 |
| ordinal | smallint | NN | — | `> 0` |

Chaves: `uq_module_code (instrument_version_id, code)`, `uq_module_ordinal (instrument_version_id, ordinal)`, `uq_module_id_version (id, instrument_version_id)`.

### assessment.item
Pergunta (ex-`pergunta`). 

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| instrument_version_id | uuid | NN | — | — |
| module_id | uuid | NN | — | FK `(module_id, instrument_version_id)` → module |
| code | varchar(30) | NN | — | `^[A-Z0-9_-]{1,30}$` |
| concept_code | varchar(60) | NN | — | liga itens entre versões/instrumentos |
| dimension_code | varchar(40) | N | — | dimensão do Scan (CONF-07) |
| text | text | NN | — | ≤ 500 |
| help_text, note | text | N | — | ≤ 500 |
| response_type | text | NN | — | `CHECK IN ('INTEGER','DECIMAL','TIME','TIME_RANGE','TEXT','BOOLEAN','SINGLE_CHOICE','MULTI_CHOICE')` |
| required | boolean | NN | — | sem default (explícito — SQL-M03) |
| allows_decline | boolean | NN | true | — |
| ordinal | smallint | NN | — | `> 0` |
| min_value, max_value | numeric(8,2) | N | — | `min_value <= max_value` |
| max_selections | smallint | N | — | só `MULTI_CHOICE` (CHECK) |
| max_text_length | smallint | N | — | só `TEXT`; ≤ 1000 |

Chaves: `uq_item_code (instrument_version_id, code)`; `uq_item_ordinal (module_id, ordinal)`; `uq_item_id_version (id, instrument_version_id)`; `uq_item_id_version_type (id, instrument_version_id, response_type)` (alvo da FK de `answer`).

### assessment.item_option
Opção de resposta (ex-`opcao_resposta`). 

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| item_id | uuid | NN | — | — |
| instrument_version_id | uuid | NN | — | FK `(item_id, instrument_version_id)` → item |
| code | varchar(30) | NN | — | estável, independente do rótulo (CONF-14) |
| label | text | NN | — | ≤ 200 |
| numeric_value | numeric(6,2) | N | — | ex.: 0–3 na ESS quando aprovada |
| ordinal | smallint | NN | — | `> 0` |
| exclusive | boolean | NN | false | — |

Chaves: `uq_item_option_code (item_id, code)`, `uq_item_option_ordinal (item_id, ordinal)`, `uq_item_option_id_item (id, item_id)`.

### assessment.display_rule
Exibição condicional (ex-`condicional_de/valor`, SQL-M03). 

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| instrument_version_id | uuid | NN | — | — |
| target_item_id | uuid | NN | — | FK `(target_item_id, instrument_version_id)` → item |
| source_item_id | uuid | NN | — | FK `(source_item_id, instrument_version_id)` → item; `<> target_item_id` |
| operator | text | NN | — | `CHECK IN ('OPTION_SELECTED','OPTION_NOT_SELECTED')` |
| source_option_id | uuid | NN | — | FK `(source_option_id, source_item_id)` → item_option |

Índices: `ix_display_rule_target (target_item_id)`.

### assessment.assessment
Avaliação T0/T1 de uma matrícula (ex-`avaliacao`). Cl. SAUDE (contexto) · Ret. R-SAUDE · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| enrollment_id | uuid | NN | — | FK `(enrollment_id, tenant_id, participant_id, campaign_id)` → `campaign.enrollment` |
| participant_id | uuid | NN | — | — |
| campaign_id | uuid | NN | — | — |
| timepoint | text | NN | — | `CHECK IN ('T0','T1','T2')` |
| status | text | NN | 'IN_PROGRESS' | `CHECK IN ('IN_PROGRESS','COMPLETED','ABANDONED','EXPIRED')`; `CHECK (status <> 'COMPLETED' OR completed_at IS NOT NULL)` |
| channel | text | NN | — | `CHECK IN ('WHATSAPP','WEB')` (CONF-01) |
| started_at | timestamptz | NN | now() | — |
| last_activity_at | timestamptz | NN | now() | — |
| completed_at | timestamptz | N | — | — |
| expires_at | timestamptz | N | — | — |
| [ts] | | | | |

Chaves: `uq_assessment_id_tenant`; `uq_assessment_enrollment_timepoint (enrollment_id, timepoint)`. Índices: `ix_assessment_participant_open (participant_id) WHERE status = 'IN_PROGRESS'` — `GET …/assessments/active`; `ix_assessment_campaign_tp (campaign_id, timepoint, status)` — agregação/perdas T0–T1.

### assessment.assessment_part
Uma versão de instrumento dentro da avaliação (Scan + ESS). Cl. SAUDE · Ret. R-SAUDE · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| assessment_id | uuid | NN | — | FK `(assessment_id, tenant_id)` → assessment |
| instrument_version_id | uuid | NN | — | FK → instrument_version |
| ordinal | smallint | NN | — | `> 0` |
| status | text | NN | 'PENDING' | `CHECK IN ('PENDING','IN_PROGRESS','COMPLETED','DISABLED')` (DISABLED = feature flag, ex. ESS) |
| current_module_id | uuid | N | — | FK `(current_module_id, instrument_version_id)` → module |
| started_at, completed_at | timestamptz | N | — | — |
| [ts] | | | | |

Chaves: `uq_assessment_part (assessment_id, instrument_version_id)`; `uq_assessment_part_ref (id, tenant_id, instrument_version_id)`. Pertinência da versão à campanha/timepoint: caso de uso + teste.

### assessment.module_progress
Retomada exata por módulo (CA-2.1.2, SQL-M11). Cl. SAUDE (metadado) · Ret. R-SAUDE · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| assessment_part_id | uuid | NN | — | PK¹; FK `(assessment_part_id, tenant_id, instrument_version_id)` → assessment_part |
| module_id | uuid | NN | — | PK²; FK `(module_id, instrument_version_id)` → module |
| tenant_id | uuid | NN | — | — |
| instrument_version_id | uuid | NN | — | — |
| status | text | NN | 'NOT_STARTED' | `CHECK IN ('NOT_STARTED','IN_PROGRESS','COMPLETED')` |
| completed_at | timestamptz | N | — | — |
| [ts] | | | | |

### assessment.answer
Resposta a um item (ex-`resposta`). Cl. **SAUDE** · Ret. R-SAUDE · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| assessment_part_id | uuid | NN | — | FK `(assessment_part_id, tenant_id, instrument_version_id)` → assessment_part |
| instrument_version_id | uuid | NN | — | — |
| item_id | uuid | NN | — | FK `(item_id, instrument_version_id, response_type)` → item (SQL-M02) |
| response_type | text | NN | — | cópia do item, garantida pela FK |
| answer_state | text | NN | — | `CHECK IN ('ANSWERED','SKIPPED','DECLINED','NOT_APPLICABLE','NOT_ASKED')` |
| value_numeric | numeric(8,2) | N | — | — |
| value_boolean | boolean | N | — | — |
| value_time | time | N | — | — |
| value_time_end | time | N | — | — |
| value_text | text | N | — | ≤ 1000 (OQ-DB-10) |
| answered_at | timestamptz | N | — | NN se ANSWERED |
| source_channel | text | NN | — | `CHECK IN ('WHATSAPP','WEB','SYSTEM')` (SYSTEM = materialização NOT_ASKED/NOT_APPLICABLE) |
| revision | smallint | NN | 1 | incrementa em correção (PUT idempotente) |
| [ts] | | | | |

CHECKs: `ck_answer_empty_unless_answered` — se ≠ ANSWERED, todas as colunas `value_*` nulas; `ck_answer_type_columns` — por `response_type` só a(s) coluna(s) correspondente(s) pode(m) ser não nula(s) e, se ANSWERED, é obrigatória: INTEGER/DECIMAL → `value_numeric` (INTEGER: `value_numeric = trunc(value_numeric)`); BOOLEAN → `value_boolean`; TIME → `value_time`; TIME_RANGE → `value_time` **e** `value_time_end` (SQL-M07); TEXT → `value_text`; *_CHOICE → nenhuma coluna (usa `answer_option`). Faixa min/max e exclusividade: constraint trigger diferido.
Chaves: `uq_answer_part_item (assessment_part_id, item_id)` — PUT idempotente por código; `uq_answer_id_item (id, item_id)` (alvo de `answer_option`); `uq_answer_id_tenant` (alvo de `safety`). Índices: a unique cobre leitura por avaliação; `ix_answer_item (item_id) WHERE answer_state = 'ANSWERED'` — job de agregação por item.

### assessment.answer_option
Opções escolhidas (ex-`resposta_opcao`). Cl. SAUDE · Ret. R-SAUDE · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| answer_id | uuid | NN | — | PK¹; FK `(answer_id, item_id)` → answer |
| option_id | uuid | NN | — | PK²; FK `(option_id, item_id)` → item_option |
| item_id | uuid | NN | — | — |
| tenant_id | uuid | NN | — | — |

Índices: `ix_answer_option_option (option_id)` — agregação por opção. Constraint trigger diferido: `SINGLE_CHOICE` = 1 linha; `exclusive` sozinha; ≤ `max_selections`; resposta precisa estar ANSWERED.

### assessment.score
Escore calculado no caso de uso (substitui `epworth_total` + `sp_recalcula_epworth`). **Append-only.** Cl. SAUDE · Ret. R-SAUDE · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| assessment_part_id | uuid | NN | — | FK `(assessment_part_id, tenant_id, instrument_version_id)` → assessment_part |
| instrument_version_id | uuid | NN | — | — |
| scoring_rule_code | varchar(40) | NN | — | ex.: `ESS_TOTAL` |
| scoring_rule_version | smallint | NN | — | — |
| status | text | NN | — | `CHECK IN ('COMPUTED','INCOMPLETE')` |
| value | numeric(6,2) | N | — | `CHECK ((status = 'COMPUTED') = (value IS NOT NULL))`; `CHECK (scoring_rule_code <> 'ESS_TOTAL' OR value BETWEEN 0 AND 24)` |
| items_valid | smallint | NN | — | — |
| items_expected | smallint | NN | — | `CHECK (status <> 'COMPUTED' OR items_valid = items_expected)` (SQL-C04) |
| computed_at | timestamptz | NN | now() | — |

Índices: `ix_score_part_latest (assessment_part_id, scoring_rule_code, computed_at DESC)` — escore vigente. Faixa interpretativa **não** armazenada (OQ-SCI-01).

---

## 9. Schema `checkin` (Check-ins)

Catálogo global (RLS não, Cl. NEG, Ret. R-CAT, imutável após publicação; SQL-M05).

### checkin.catalog_version

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| code | varchar(30) | NN | — | ex.: `CHECKIN_SONO` |
| version_label | varchar(20) | NN | — | — |
| status | text | NN | 'DRAFT' | `CHECK IN ('DRAFT','APPROVED','PUBLISHED','RETIRED')` |
| content_sha256 | bytea | N | — | NN se ≠ DRAFT |
| approved_by_user_id | uuid | N | — | FK; NN se ≠ DRAFT |
| approved_at, published_at, retired_at | timestamptz | N | — | — |
| [c] | | | | |

Chaves: `uq_checkin_catalog_version (code, version_label)`; `uq_checkin_catalog_published (code) WHERE status = 'PUBLISHED'`.

### checkin.item
Item de check-in (ex-`item_checkin`).

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| catalog_version_id | uuid | NN | — | FK |
| code | varchar(30) | NN | — | — |
| concept_code | varchar(60) | NN | — | — |
| text | text | NN | — | ≤ 500 |
| response_type | text | NN | — | mesmos valores de `assessment.item` (inclui BOOLEAN — SQL-M06) |
| kind | text | NN | — | `CHECK IN ('MORNING','DAYTIME','EVENING','WEEKLY','MONTHLY')` |
| weekday | smallint | N | — | `0..6`; `CHECK ((kind = 'DAYTIME') OR weekday IS NULL)` (rotação CA-3.2.1) |
| ordinal | smallint | NN | — | `> 0` |
| required | boolean | NN | — | — |
| allows_decline | boolean | NN | true | — |
| min_value, max_value | numeric(8,2) | N | — | — |
| source_assessment_item_id | uuid | N | — | FK → `assessment.item` (rastreabilidade) |

Chaves: `uq_checkin_item_code (catalog_version_id, code)`; `uq_checkin_item_id_version (id, catalog_version_id)`; `uq_checkin_item_id_version_type (id, catalog_version_id, response_type)`. Índices: `ix_checkin_item_kind (catalog_version_id, kind, weekday, ordinal)` — montar o check-in do dia.

### checkin.item_option
Ex-`opcao_checkin`. Colunas como `assessment.item_option` com `catalog_version_id` no lugar de `instrument_version_id`; `numeric_value numeric(6,2)`. Chaves: `uq (item_id, code)`, `uq (item_id, ordinal)`, `uq (id, item_id)`.

### checkin.display_rule
Pergunta extra condicional (CA-3.1.3). Colunas como `assessment.display_rule` com `catalog_version_id`.

### checkin.checkin
Instância diária (ex-`checkin`). Cl. SAUDE (contexto) · Ret. R-SAUDE · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| enrollment_id | uuid | NN | — | FK `(enrollment_id, tenant_id, participant_id, campaign_id)` → enrollment (SQL-M13) |
| participant_id | uuid | NN | — | — |
| campaign_id | uuid | NN | — | — |
| catalog_version_id | uuid | NN | — | FK → `checkin.catalog_version` |
| kind | text | NN | — | `CHECK IN ('MORNING','DAYTIME','EVENING','WEEKLY','MONTHLY')` |
| reference_date | date | NN | — | data civil da noite avaliada (RNF-04) |
| timezone_snapshot | app.iana_tz | NN | — | fuso usado no cálculo |
| status | text | NN | 'PENDING' | `CHECK IN ('PENDING','ANSWERED','PARTIAL','SKIPPED','EXPIRED')`; `CHECK (status NOT IN ('ANSWERED','PARTIAL') OR answered_at IS NOT NULL)` |
| scheduled_for | timestamptz | N | — | — |
| sent_at | timestamptz | N | — | — |
| answered_at | timestamptz | N | — | `CHECK (answered_at IS NULL OR sent_at IS NULL OR answered_at >= sent_at)` |
| expires_at | timestamptz | NN | — | — |
| channel | text | NN | 'WHATSAPP' | `CHECK IN ('WHATSAPP','WEB')` |
| [ts] | | | | |

Chaves: `uq_checkin_id_tenant`; `uq_checkin_ref (id, tenant_id, catalog_version_id)`; `uq_checkin_daily (enrollment_id, reference_date, kind)`. Índices: `ix_checkin_participant_pending (participant_id, reference_date) WHERE status = 'PENDING'` — `GET …/checkins/next`; `ix_checkin_expiry (expires_at) WHERE status = 'PENDING'` — job de expiração; `ix_checkin_campaign_date (campaign_id, reference_date, status)` — adesão agregada.

### checkin.answer
Ex-`resposta_checkin`. Cl. **SAUDE** · Ret. R-SAUDE · RLS sim. Colunas idênticas a `assessment.answer`, trocando: `checkin_id` (FK `(checkin_id, tenant_id, catalog_version_id)` → checkin) e `catalog_version_id` (FK `(item_id, catalog_version_id, response_type)` → `checkin.item`). Mesmos CHECKs. Chaves: `uq (checkin_id, item_id)`, `uq (id, item_id)`, `uq (id, tenant_id)`.

### checkin.answer_option
Colunas e regras como `assessment.answer_option` (FKs para `checkin.answer` e `checkin.item_option`).

---

## 10. Schema `content` (Content)

### content.theme
Lookup de temas. Cl. NEG · Ret. R-CAT · RLS não. Colunas: `code varchar(40) PK`, `label text NN`, `ordinal smallint NN UNIQUE`, `active boolean NN DEFAULT true`.

### content.content_item
Identidade estável do conteúdo. Cl. NEG · Ret. R-CAT · RLS não.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| code | varchar(40) | NN | — | UNIQUE |
| kind | text | NN | — | `CHECK IN ('STRATEGY','MICROCONTENT','MYTH_FACT','EDUCATIONAL')` |
| theme_code | varchar(40) | NN | — | FK → `content.theme` |
| [c] | | | | |

### content.content_version
Texto versionado com evidência e aprovação (SQL-A10, CA-4.1.2). Cl. NEG · Ret. R-CAT · RLS não.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| content_item_id | uuid | NN | — | FK |
| version | smallint | NN | — | `> 0` |
| title | text | NN | — | ≤ 200 |
| body | text | NN | — | — |
| body_sha256 | bytea | NN | — | — |
| evidence_level | text | NN | — | `CHECK IN ('EVIDENCE','HYPOTHESIS','NOT_YET_KNOWN')` (OQ-DB-05) |
| references_text | text | N | — | referências bibliográficas |
| scientific_owner_user_id | uuid | NN | — | FK → `iam.user_account` |
| status | text | NN | 'DRAFT' | `CHECK IN ('DRAFT','IN_REVIEW','APPROVED','PUBLISHED','RETIRED')` |
| approved_by_user_id | uuid | N | — | NN se `APPROVED/PUBLISHED/RETIRED` |
| approved_at, published_at, retired_at | timestamptz | N | — | — |
| [c] | | | | |

Chaves: `uq_content_version (content_item_id, version)`; `uq_content_version_published (content_item_id) WHERE status = 'PUBLISHED'`. Imutável fora de DRAFT/IN_REVIEW.

### content.personalization_rule
Regras determinísticas com explicação (RF-10). Cl. NEG · Ret. R-CAT · RLS não.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| code | varchar(40) | NN | — | — |
| version | smallint | NN | — | — |
| description | text | NN | — | — |
| condition | jsonb | NN | — | DSL validada por JSON Schema na aplicação (sem código executável) |
| target_content_item_id | uuid | NN | — | FK → content_item |
| reason_text | text | NN | — | ≤ 300; "Por que estou recebendo isso?" |
| priority | smallint | NN | 100 | — |
| status | text | NN | 'DRAFT' | mesmos valores de content_version |
| approved_by_user_id | uuid | N | — | — |
| approved_at, published_at, retired_at | timestamptz | N | — | — |

Chaves: `uq_personalization_rule (code, version)`; `uq_personalization_rule_published (code) WHERE status = 'PUBLISHED'`.

### content.delivery
Conteúdo entregue/visualizado (CA-4.1.4, CA-4.2.2). Cl. PESS · Ret. R-PART · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| participant_id | uuid | NN | — | FK composta → participant |
| content_version_id | uuid | NN | — | FK → content_version |
| rule_id | uuid | N | — | FK → personalization_rule (explicação reproduzível) |
| channel | text | NN | 'WHATSAPP' | — |
| delivered_at | timestamptz | NN | now() | — |
| viewed_at | timestamptz | N | — | — |

Índices: `ix_delivery_participant (participant_id, delivered_at DESC)` — evitar repetição/recomendações.

---

## 11. Schema `experiment` (Experiments)

### experiment.template
Experimentos disponíveis (5 estratégias — CA-5.1.1). Cl. NEG · Ret. R-CAT · RLS não.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| code | varchar(40) | NN | — | — |
| version | smallint | NN | — | — |
| strategy_content_item_id | uuid | NN | — | FK → `content.content_item` (kind STRATEGY) |
| title | text | NN | — | ≤ 120 |
| plan_text | text | NN | — | plano exibido antes de confirmar (CA-5.1.4) |
| status | text | NN | 'DRAFT' | `CHECK IN ('DRAFT','APPROVED','PUBLISHED','RETIRED')` |
| approved_by_user_id | uuid | N | — | — |
| approved_at, published_at, retired_at | timestamptz | N | — | — |

Chaves: `uq_experiment_template (code, version)`.

### experiment.experiment
Experimento de 7 dias do participante. Cl. SAUDE (comportamento de saúde) · Ret. R-SAUDE · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| enrollment_id | uuid | NN | — | FK `(enrollment_id, tenant_id, participant_id, campaign_id)` → enrollment |
| participant_id, campaign_id | uuid | NN | — | — |
| template_id | uuid | NN | — | FK → template |
| goal_days | smallint | NN | — | `CHECK IN (3,5,7)` (CA-5.1.2) |
| start_date | date | NN | — | — |
| end_date | date | NN | — | `CHECK (end_date = start_date + 6)` |
| reminders_enabled | boolean | NN | false | — |
| reminder_local_time | time | N | — | `CHECK (NOT reminders_enabled OR reminder_local_time IS NOT NULL)` |
| status | text | NN | 'PLANNED' | `CHECK IN ('PLANNED','ACTIVE','FINISHED','ABANDONED')` |
| plan_confirmed_at | timestamptz | N | — | NN se ≠ PLANNED |
| finished_at | timestamptz | N | — | — |
| final_decision | text | N | — | `CHECK IN ('KEEP','ADAPT','TRY_OTHER')` (CA-5.2.3) |
| [ts] | | | | |

Chaves: `uq_experiment_id_tenant`; `uq_experiment_open (enrollment_id) WHERE status IN ('PLANNED','ACTIVE')` — um por vez. Índices: `ix_experiment_active_end (end_date) WHERE status = 'ACTIVE'` — job de finalização.

### experiment.daily_log
Registro diário Sim/Parcialmente/Não (CA-5.2.1). Cl. SAUDE · Ret. R-SAUDE · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| experiment_id | uuid | NN | — | FK `(experiment_id, tenant_id)` → experiment |
| reference_date | date | NN | — | dentro da janela (caso de uso) |
| adherence | text | NN | — | `CHECK IN ('YES','PARTIAL','NO')` |
| comment | text | N | — | ≤ 500 (OQ-DB-10) |
| logged_at | timestamptz | NN | now() | — |

Chaves: `uq_daily_log (experiment_id, reference_date)`.

---

## 12. Schema `safety` (Safety & Referrals) — acesso exclusivo de `integra_safety`

### safety.rule
Regra aprovada (OQ-SCI-04). Cl. NEG · Ret. R-CAT · RLS não.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| code | varchar(40) | NN | — | — |
| version | smallint | NN | — | — |
| description | text | NN | — | — |
| trigger_definition | jsonb | NN | — | referências por `concept_code`/`option.code`/escore; validada por JSON Schema |
| severity | text | NN | — | `CHECK IN ('LOW','MEDIUM','HIGH')` |
| guidance_message | text | NN | — | mensagem aprovada; nunca emergência (CA-8.1.2) |
| status | text | NN | 'DRAFT' | `CHECK IN ('DRAFT','APPROVED','PUBLISHED','RETIRED')` |
| approved_by_user_id | uuid | N | — | — |
| approved_at, published_at, retired_at | timestamptz | N | — | — |

Chaves: `uq_safety_rule (code, version)`.

### safety.safety_event
Alerta disparado (ex-`alerta_seguranca`). Cl. **SAUDE** · Ret. R-SAUDE · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| enrollment_id | uuid | NN | — | FK `(enrollment_id, tenant_id, participant_id, campaign_id)` → enrollment (SQL-A03) |
| participant_id, campaign_id | uuid | NN | — | — |
| rule_id | uuid | N | — | FK → `safety.rule`; NN salvo `BOT_REPORTED` |
| source | text | NN | — | `CHECK IN ('ASSESSMENT','CHECKIN','BOT_REPORTED')` |
| assessment_answer_id | uuid | N | — | FK `(assessment_answer_id, tenant_id)` → `assessment.answer` |
| checkin_answer_id | uuid | N | — | FK `(checkin_answer_id, tenant_id)` → `checkin.answer` |
| severity | text | NN | — | cópia da regra |
| status | text | NN | 'OPEN' | `CHECK IN ('OPEN','GUIDANCE_SENT','REFERRED','CLOSED')` |
| detected_at | timestamptz | NN | now() | — |
| guidance_sent_at, closed_at | timestamptz | N | — | — |
| [ts] | | | | |

CHECK origem: `(source = 'ASSESSMENT') = (assessment_answer_id IS NOT NULL)` e `(source = 'CHECKIN') = (checkin_answer_id IS NOT NULL)`. Chaves: `uq_safety_event_id_tenant`. Índices: `ix_safety_event_open (tenant_id, severity, detected_at) WHERE status <> 'CLOSED'` — fila assistencial; `ix_safety_event_participant (participant_id)`.

### safety.referral
Encaminhamento com estado (CA-8.1.3). Cl. SAUDE · Ret. R-SAUDE · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| safety_event_id | uuid | NN | — | FK `(safety_event_id, tenant_id)` → safety_event |
| orientation_code | varchar(40) | NN | — | orientação aprovada |
| reason_code | varchar(40) | NN | — | motivo (código, sem texto livre) |
| status | text | NN | 'SUGGESTED' | `CHECK IN ('SUGGESTED','ACKNOWLEDGED','SCHEDULED','COMPLETED','DECLINED','CLOSED')` |
| assigned_professional_user_id | uuid | N | — | FK → `iam.user_account` |
| closed_at | timestamptz | N | — | — |
| [ts] | | | | |

Índices: `ix_referral_event (safety_event_id)`; `ix_referral_professional_open (assigned_professional_user_id) WHERE status NOT IN ('COMPLETED','DECLINED','CLOSED')`.

### safety.care_access_grant
Acesso individual temporário e justificado (RS-16). Cl. PESS · Ret. R-AUD · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| participant_id | uuid | NN | — | FK composta → participant |
| professional_user_id | uuid | NN | — | FK → `iam.user_account` |
| safety_event_id | uuid | N | — | FK `(safety_event_id, tenant_id)` → safety_event |
| justification | text | NN | — | ≤ 500; sem dado de saúde |
| granted_by_user_id | uuid | NN | — | FK; `<> professional_user_id` |
| granted_at | timestamptz | NN | now() | — |
| expires_at | timestamptz | NN | — | `> granted_at`; duração máxima configurável |
| revoked_at | timestamptz | N | — | — |

Índices: `ix_care_grant_active (professional_user_id, participant_id, expires_at) WHERE revoked_at IS NULL` — checagem a cada acesso.

---

## 13. Schema `insights` (Insights)

### insights.indicator_definition
10 grupos de indicadores (CA-7.1.1). Cl. NEG · Ret. R-CAT · RLS não.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| code | varchar(60) | NN | — | PK |
| group_code | varchar(40) | NN | — | — |
| label | text | NN | — | — |
| description | text | NN | — | — |
| unit | varchar(20) | NN | — | — |
| aggregation | text | NN | — | `CHECK IN ('MEAN','MEDIAN','PROPORTION','COUNT')` |
| source_concept_codes | text[] | NN | — | — |
| version | smallint | NN | 1 | — |
| active | boolean | NN | true | — |

### insights.computation_run
Execução do job de agregação. Cl. TEC · Ret. R-AGG · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| campaign_id | uuid | NN | — | FK `(campaign_id, tenant_id)` → campaign |
| period_type | text | NN | — | `CHECK IN ('WEEK','CYCLE')` |
| period_start, period_end | date | NN | — | `period_end >= period_start` |
| k_applied | smallint | NN | — | `>= 5` |
| rules_version | varchar(20) | NN | — | versão das regras de supressão |
| status | text | NN | 'RUNNING' | `CHECK IN ('RUNNING','SUCCEEDED','FAILED')` |
| started_at | timestamptz | NN | now() | — |
| finished_at | timestamptz | N | — | — |

Chaves: `uq_computation_run_id_tenant`.

### insights.aggregate_indicator
Indicador pré-computado com supressão (ex-`indicador_agregado`, ADR-0009). Cl. NEG (agregado; `n_exact` restrito) · Ret. R-AGG · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| campaign_id | uuid | NN | — | FK `(campaign_id, tenant_id)` → campaign (SQL-A04) |
| computation_run_id | uuid | NN | — | FK `(computation_run_id, tenant_id)` → computation_run |
| indicator_code | varchar(60) | NN | — | FK → indicator_definition |
| period_type | text | NN | — | `CHECK IN ('WEEK','CYCLE')` |
| period_start, period_end | date | NN | — | — |
| segment_type | text | NN | 'ALL' | `CHECK IN ('ALL','DEPARTMENT')` |
| department_id | uuid | N | — | FK `(department_id, tenant_id)` → department; `CHECK ((segment_type = 'DEPARTMENT') = (department_id IS NOT NULL))` |
| value | numeric(12,4) | N | — | — |
| n_reported | integer | N | — | arredondado base 5 |
| n_exact | integer | NN | — | **sem grant** para `integra_readonly_agg` (OQ-DB-09) |
| suppression | text | NN | — | `CHECK IN ('NONE','PRIMARY','COMPLEMENTARY')` |
| k_applied | smallint | NN | — | `>= 5` |
| computed_at | timestamptz | NN | now() | — |

CHECKs: `suppression = 'NONE'` ⇒ `n_exact >= k_applied AND value IS NOT NULL AND n_reported IS NOT NULL`; `suppression <> 'NONE'` ⇒ `value IS NULL AND n_reported IS NULL` (SQL-A08: supressão complementar calculada no job). Chaves: `uq_aggregate_indicator (campaign_id, indicator_code, period_type, period_start, segment_type, department_id) NULLS NOT DISTINCT`. Índices: a unique cobre o painel (`campaign_id` + período).
View `insights.v_company_indicator` (`security_invoker`, `security_barrier`): colunas sem `n_exact`, apenas último `computation_run` `SUCCEEDED`; única concessão de `integra_readonly_agg`.

---

## 14. Schema `integration` (Integration API)

### integration.participant_ref
Identificador opaco do participante para o bot (ADR-0006). Cl. PESS (pseudônimo) · Ret. R-ID · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| ref | uuid (**v4**) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| participant_id | uuid | NN | — | FK composta → participant |
| revoked_at | timestamptz | N | — | — |
| [c] | | | | |

Chaves: `uq_participant_ref_active (participant_id) WHERE revoked_at IS NULL`. Resolução `ref → (tenant, participant)` via `integration.resolve_participant_ref()` (SECURITY DEFINER).

### integration.idempotency_key
Chave de idempotência (ADR-0004, RS-07). Cl. TEC (+PESS: resposta pode conter `participant_ref`) · Ret. R-TEC (24 h) · RLS **não** (criada antes de se conhecer o tenant; acesso só pelo middleware).

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| principal_type | text | NN | — | PK¹; `CHECK IN ('SERVICE_CLIENT','USER')` |
| principal_id | uuid | NN | — | PK² |
| key | uuid | NN | — | PK³ |
| request_method | varchar(10) | NN | — | — |
| request_path | text | NN | — | rota normalizada (sem query) |
| request_hash | bytea | NN | — | SHA-256 do corpo canônico; divergente → 409 |
| status | text | NN | 'IN_PROGRESS' | `CHECK IN ('IN_PROGRESS','COMPLETED')` |
| response_status | smallint | N | — | — |
| response_body | jsonb | N | — | sem dados de saúde (só ids/códigos); senão, apenas status |
| tenant_id | uuid | N | — | — |
| created_at | timestamptz | NN | now() | — |
| expires_at | timestamptz | NN | — | `created_at + 24h` |

Índices: `ix_idempotency_expiry (expires_at)` — expurgo.

### integration.outbox_event
Eventos de domínio e analytics (ADR-0005). Cl. PESS (pseudônimo) · Ret. R-TEC · RLS sim/plat.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK; `event_id` para consumidores idempotentes |
| seq | bigint | NN | GENERATED ALWAYS AS IDENTITY | UNIQUE; cursor |
| txid | xid8 | NN | pg_current_xact_id() | visibilidade (TDD-001 §5.14) |
| tenant_id | uuid | N | — | — |
| event_type | varchar(60) | NN | — | `^[a-z]+(\.[a-z_]+)+$` (ex.: `participant.activated`) |
| schema_version | smallint | NN | 1 | — |
| audience | text | NN | — | `CHECK IN ('BOT','INTERNAL','BOTH')` |
| aggregate_type | varchar(40) | NN | — | — |
| aggregate_id | uuid | NN | — | — |
| participant_ref | uuid | N | — | nunca `participant_id` para o bot |
| payload | jsonb | NN | '{}' | allowlist por `event_type`/versão |
| occurred_at | timestamptz | NN | now() | — |

Índices: `ix_outbox_bot_feed (seq) WHERE audience IN ('BOT','BOTH')` — `GET …/events?after=`; `ix_outbox_occurred (occurred_at)` — expurgo.

### integration.consumer_cursor
Posição de consumidores internos e do bot (observabilidade de backlog). Cl. TEC · Ret. R-TEC · RLS não.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| consumer_code | varchar(80) | NN | — | PK (ex.: `jobs.analytics`, `bot:<client_id>`) |
| last_seq | bigint | NN | 0 | — |
| updated_at | timestamptz | NN | now() | — |

### integration.ai_interaction
Registro mínimo de interação do bot/IA (CA-8.2.3): tipo, contexto, regra, resultado — **sem conteúdo**. Cl. PESS · Ret. R-ANL · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| participant_id | uuid | NN | — | FK composta → participant |
| service_client_id | uuid | NN | — | FK → `iam.service_client` |
| interaction_type | varchar(40) | NN | — | código do OpenAPI |
| context_code | varchar(40) | NN | — | — |
| rule_code | varchar(60) | N | — | regra/proibição aplicada |
| outcome | text | NN | — | `CHECK IN ('APPROVED_CONTENT','REDIRECTED','REFUSED_OUT_OF_SCOPE','ESCALATED_SAFETY','FALLBACK')` |
| correlation_id | uuid | N | — | — |
| occurred_at | timestamptz | NN | — | — |
| [c] | | | | |

Índices: `ix_ai_interaction_tenant_time (tenant_id, occurred_at)` — relatórios de conformidade.

---

## 15. Schema `audit` (Audit & Observability) — append-only

### audit.audit_event
Trilha de auditoria (RS-13). Cl. PESS (ator/recurso; sem conteúdo) · Ret. R-AUD · RLS sim/plat. (INSERT com `tenant_id` nulo permitido em escopo plataforma).

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| occurred_at | timestamptz | NN | now() | — |
| tenant_id | uuid | N | — | — |
| actor_type | text | NN | — | `CHECK IN ('USER','SERVICE_CLIENT','SYSTEM','PARTICIPANT_VIA_BOT')` |
| actor_id | uuid | N | — | — |
| action | varchar(80) | NN | — | ex.: `consent.recorded`, `care_access.read` |
| resource_type | varchar(60) | NN | — | — |
| resource_id | uuid | N | — | — |
| outcome | text | NN | — | `CHECK IN ('SUCCESS','DENIED','ERROR')` |
| reason_code | varchar(60) | N | — | — |
| correlation_id | uuid | N | — | — |
| metadata | jsonb | NN | '{}' | allowlist de chaves |

Índices: `ix_audit_tenant_time (tenant_id, occurred_at)`; `ix_audit_actor (actor_type, actor_id, occurred_at)`; `ix_audit_resource (resource_type, resource_id)`. Encadeamento por hash: opcional (futuro).

### audit.analytics_event
Eventos de produto (RNF-07). Cl. PESS (pseudônimo) · Ret. R-ANL · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| source_event_id | uuid | NN | — | UNIQUE (id do outbox — dedupe) |
| tenant_id | uuid | NN | — | — |
| campaign_id | uuid | NN | — | FK `(campaign_id, tenant_id)` → campaign |
| participant_id | uuid | NN | — | FK composta → participant |
| event_name | text | NN | — | `CHECK IN ('scan_started','scan_completed','checkin_completed','content_viewed','experiment_started','experiment_logged','experiment_finished','reminder_disabled','reassessment_completed')` |
| properties | jsonb | NN | '{}' | só códigos/ids; sem texto livre |
| occurred_at | timestamptz | NN | — | — |

Índices: `ix_analytics_campaign_event (campaign_id, event_name, occurred_at)` — funil/adesão.

---

## 16. Matriz de grants (resumo)

| Objeto | integra_app | integra_identity | integra_safety | integra_readonly_agg |
|---|---|---|---|---|
| `iam.*`, `org.*`, `campaign.*`, `participant.*`, `privacy.*`, `assessment.*`, `checkin.*`, `content.*`, `experiment.*`, `insights.*` (tabelas), `integration.*`, `audit.*` | SELECT/INSERT/UPDATE (DELETE só onde há caso de uso explícito; nunca em append-only) | — | SELECT em `participant.participant`, `campaign.enrollment`, `iam.user_account` (id, display_name) | — |
| catálogos globais | SELECT (escrita só pelos casos de uso de administração de catálogo) | — | SELECT `safety.rule` | — |
| `identity.*` | **nenhum** | SELECT/INSERT/UPDATE/DELETE | — | — |
| `safety.*` (runtime) | **nenhum** | — | SELECT/INSERT/UPDATE | — |
| `identity.resolve_contact()` | — | EXECUTE | — | — |
| `integration.resolve_participant_ref()` | EXECUTE | — | — | — |
| `insights.v_company_indicator` | SELECT | — | — | SELECT (única) |

## 17. Contagem

75 tabelas: iam 6 · org 11 · campaign 4 · participant 5 · identity 2 · privacy 6 · assessment 12 · checkin 7 · content 5 · experiment 3 · safety 4 · insights 3 · integration 5 · audit 2. Views: `privacy.v_consent_current`, `insights.v_company_indicator`.
