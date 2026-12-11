# Design lógico PostgreSQL 18 — INTEGRA Sono (MVP)

Versão 0.2.0 · IN_REVIEW · 2026-12-11 · Decisões e justificativas: `docs/technical-design-docs/TDD-001-POSTGRESQL-MIGRATION.md` (citado como TDD-001 §x). Mapeamento a partir do MySQL e do rascunho PostgreSQL V2: `MYSQL_TO_POSTGRESQL_MAPPING.md`. Revisão V2: `docs/audit/V2_DELTA_REVIEW.md`. Nenhum exemplo contém dado real.

| Versão | Data | Mudança |
|---|---|---|
| 0.1.0 | 2026-12-07 | Modelo-alvo inicial (75 tabelas, 2 views) a partir do rascunho MySQL |
| 0.2.0 | 2026-12-11 | Cobertura da seção 9 do PRD 2.3 e das entidades da §7.5 da revisão V2: cadastro da empresa por convite com rascunho, Termo de Compromisso com estados, convites e links de formulário, sessões por link, Termo de Consentimento em 8 etapas com comprovante, sessão de preenchimento com expiração de 3 dias, regra de pontuação, evento de acesso, limiar fixo n ≥ 10, setor obrigatório do participante e catálogo T0 v9 (§18). Corrige SQL2-01 a SQL2-21 |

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
| R-TEC | sessões, idempotência, outbox consumida, cursores, convites e links vencidos | horas/dias (OQ-DB-07) |
| R-DRAFT | rascunhos não concluídos (cadastro da empresa e sessões de preenchimento expiradas ou reiniciadas) | eliminados pelo job de expurgo logo após o prazo (T0: 3 dias; cadastro: CONF-34, OQ-PROD-07), com registro em auditoria |

## 1. Schema `app` (utilitário, sem tabelas)

| Objeto | Definição |
|---|---|
| `app.current_tenant() → uuid` | `NULLIF(current_setting('app.tenant_id', true), '')::uuid`; `STABLE`, `PARALLEL SAFE` |
| `app.actor_scope() → text` | `COALESCE(NULLIF(current_setting('app.actor_scope', true), ''), 'tenant')` |
| `app.touch_updated_at()` | trigger BEFORE UPDATE: `NEW.updated_at := now()` |
| `app.forbid_mutation()` | trigger BEFORE UPDATE/DELETE: `RAISE EXCEPTION` SQLSTATE `P0001` |
| `app.forbid_mutation_if_published()` | trigger BEFORE INSERT/UPDATE/DELETE em filhos de catálogo: falha se a versão pai não está `DRAFT` |
| `app.iana_tz`, `app.e164` | domínios (§0) |
| `app.sha256` | domínio `bytea` com `CHECK (octet_length(VALUE) = 32)`, usado em hashes de token e de conteúdo |
| `app.k_min() → smallint` | `IMMUTABLE`, retorna `10`. Limiar fixo de agregação (PRD 2.3 US7.1, ADR-0009 revisado por ADR-0012). Não há coluna configurável de k |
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
| scopes | text[] | NN | '{}' | `CHECK (scopes <@ ARRAY['wa.participants.resolve','wa.participants.read','wa.preferences.write','wa.consents.write','wa.dsr.write','wa.forms.links','wa.checkins.write','wa.content.read','wa.experiments.write','wa.safety.write','wa.interactions.write'])`. Na 0.2.0 sai `wa.assessments.write` (o T0 e o T1 passam a ser web, ADR-0011) e entram `wa.forms.links` e `wa.dsr.write` (MEUS DADOS). `wa.consents.write` fica restrito a pausa, retomada e revogação |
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

Seeds (PRD 2.3 §6.2): `company_size` = MEI, ME, EPP, MEDIO, GRANDE. `communication_channel` = EMAIL, MURAL, INTRANET, WHATSAPP_GROUP, OTHER. `activity_sector` = TECNOLOGIA_INFORMACAO, SAUDE, EDUCACAO, INDUSTRIA, COMERCIO, SERVICOS_FINANCEIROS, SERVICOS, AGRONEGOCIO, PODER_PUBLICO, OUTRO.

### org.company
Empresa contratante e **raiz do tenant** (`tenant_id = id`). A linha é criada no envio do cadastro (`POST /onboarding/company/submit`), a partir do rascunho validado em `org.registration_draft`. Na 0.2.0, os campos obrigatórios do PRD 2.3 §6.2 passam a NOT NULL. Os demais atributos da entidade Empresa da seção 9 do PRD ficam em tabelas próprias: DPO e responsável em `org.company_contact`, canais internos em `org.pilot_channel`, programa de bem-estar e restrição de WhatsApp em `org.pilot_context`, logo em `org.company_logo`. Cl. NEG (telefone e site corporativos) · Ret. R-ORG · RLS sim/plat. (`id = app.current_tenant()`).

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| registration_invite_id | uuid | NN | — | FK → `org.registration_invite`, UNIQUE (um cadastro por convite) |
| cnpj | char(14) | NN | — | `CHECK (cnpj ~ '^[0-9]{14}$')`, UNIQUE, DV validado na aplicação |
| legal_name | text | NN | — | ≤ 200 |
| trade_name | text | N | — | ≤ 200 |
| cnae_code | char(7) | N | — | `^[0-9]{7}$` (preenchido pela consulta assistida, quando houver) |
| activity_sector_code | varchar(40) | NN | — | FK → `org.activity_sector` (obrigatório no PRD) |
| size_code | varchar(40) | NN | — | FK → `org.company_size` (obrigatório no PRD) |
| website_url | text | N | — | `CHECK (website_url ~ '^https://')`, ≤ 255 (PRD exige URL completa com https://) |
| phone_e164 | app.e164 | N | — | telefone institucional, `CHECK (phone_e164 ~ '^\+55[0-9]{10,11}$')` |
| postal_code | char(8) | N | — | `^[0-9]{8}$` |
| street | text | N | — | ≤ 200 |
| street_number | text | N | — | ≤ 20 |
| address_complement | text | N | — | ≤ 100 |
| district | text | N | — | ≤ 100 |
| municipality_ibge | char(7) | N | — | `^[0-9]{7}$` |
| state_uf | char(2) | N | — | `^[A-Z]{2}$` |
| total_employees | integer | NN | — | `> 0` |
| timezone | app.iana_tz | NN | 'America/Sao_Paulo' | — |
| status | text | NN | 'PENDING_REVIEW' | `CHECK IN ('PENDING_REVIEW','ACTIVE','REJECTED','SUSPENDED','CLOSED')` |
| approved_by_user_id | uuid | N | — | FK → `iam.user_account` (revisor do cadastro, OQ-PROD-09) |
| approved_at | timestamptz | N | — | `CHECK (status IN ('PENDING_REVIEW','REJECTED') OR approved_at IS NOT NULL)` |
| [rv] [ts] | | | | |

Índices: `uq_company_cnpj` (cadastro e duplicidade), `ix_company_status (status)` (fila de revisão da plataforma).
Regra Σ setores = total (PRD 2.3 §6.2, que responde à OQ-DB-06 e corrige SQL2-18): constraint trigger `org.check_department_sum()` `DEFERRABLE INITIALLY DEFERRED` em `org.department` (INSERT, UPDATE, arquivamento) e em `org.company.total_employees`. Ao fim da transação, a soma de `headcount` dos setores não arquivados precisa ser igual a `total_employees`. Durante o rascunho, a divergência existe apenas no JSON do `org.registration_draft` e bloqueia o avanço de etapa (evento `sector_sum_mismatch`).

### org.company_logo
Metadados do logo (arquivo em storage privado, validado e recodificado no serviço, RS-11, SQL-B04). O arquivo é enviado durante o rascunho e a linha é criada no envio do cadastro. Cl. NEG · Ret. R-ORG · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | FK → `org.company(id)` |
| object_key | text | NN | — | ≤ 300, chave opaca (sem nome original) |
| mime_type | text | NN | — | `CHECK IN ('image/png')` (sanidade, a regra real fica no serviço) |
| width_px, height_px | integer | NN | — | `CHECK (width_px = height_px AND width_px >= 512)` (PRD: PNG 1:1, mínimo 512×512) |
| size_bytes | integer | NN | — | `> 0` |
| sha256 | app.sha256 | NN | — | — |
| is_current | boolean | NN | true | — |
| uploaded_by_user_id | uuid | N | — | FK → `iam.user_account` (troca posterior pelo painel) |
| registration_invite_id | uuid | N | — | FK → `org.registration_invite` (envio no cadastro). `CHECK (num_nonnulls(uploaded_by_user_id, registration_invite_id) = 1)` |
| [c] | | | | |

Índices: `uq_company_logo_current (tenant_id) WHERE is_current` (um logo vigente).

### org.department
Setor da empresa (ex-`setor_empresa`). É a única dimensão organizacional de recorte por participante (PRD 2.3 §8). Cl. NEG · Ret. R-ORG · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | FK → `org.company(id)` |
| name | text COLLATE app.ci_ai | NN | — | 1–120 |
| headcount | integer | NN | — | `> 0`, sem default (PRD: quantidade maior que zero, corrige SQL2-18) |
| archived_at | timestamptz | N | — | — |
| [rv] [ts] | | | | |

Chaves: `uq_department_id_tenant (id, tenant_id)`, `uq_department_name (tenant_id, name) WHERE archived_at IS NULL` (nomes únicos sem caixa e sem acento). A unique cobre a listagem por tenant. A soma com o total da empresa é verificada pelo constraint trigger descrito em `org.company`.

### org.company_contact
Responsável pelo piloto e DPO indicado pela empresa controladora (PRD 2.3 §6.2, etapa 3). Ambos são obrigatórios no envio do cadastro. Cl. PESS · Ret. R-ORG · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | FK → `org.company(id)` |
| role_code | text | NN | — | `CHECK IN ('PILOT_OWNER','DPO')` |
| full_name | text | NN | — | ≤ 200 |
| job_title | text | N | — | ≤ 120 |
| email | text | NN | — | `CHECK (position('@' in email) > 1 AND char_length(email) <= 254)` |
| phone_e164 | app.e164 | N | — | `CHECK (phone_e164 IS NULL OR phone_e164 ~ '^\+55[0-9]{10,11}$')` |
| [ts] | | | | |

CHECK `ck_company_contact_pilot_owner`: `role_code <> 'PILOT_OWNER' OR (job_title IS NOT NULL AND phone_e164 IS NOT NULL)` (no PRD, os quatro campos do responsável são obrigatórios). Chaves: `uq_company_contact_role (tenant_id, role_code)`, `uq_company_contact_id_tenant (id, tenant_id)`. A presença das duas linhas (PILOT_OWNER e DPO) é verificada no caso de uso de envio, na mesma transação que cria a empresa.

### org.pilot_context
Contexto do piloto informado no cadastro (ex-`config_piloto`, PRD 2.3 §6.2, etapa 4). Cl. NEG · Ret. R-ORG · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| tenant_id | uuid | NN | — | PK, FK → `org.company(id)` |
| has_wellbeing_program | boolean | NN | — | sem default (Sim/Não obrigatório) |
| wellbeing_program_name | text | N | — | ≤ 200, `CHECK (has_wellbeing_program = (wellbeing_program_name IS NOT NULL))` |
| whatsapp_restricted | boolean | NN | — | sem default (Sim/Não obrigatório) |
| whatsapp_restriction_desc | text | N | — | ≤ 500, `CHECK (whatsapp_restricted = (whatsapp_restriction_desc IS NOT NULL))` |
| other_channel_desc | text | N | — | ≤ 200, obrigatório quando o canal `OTHER` é escolhido (caso de uso) |
| planned_start_date | date | NN | — | expectativa de início do piloto (obrigatória) |
| planned_duration_option | text | NN | — | `CHECK IN ('D30','D60','D90','OTHER')`. O formulário sugere 90 (PRD §6.2), e o conflito com o Termo segue em CONF-25 |
| planned_duration_days | smallint | NN | — | `> 0`, coerente com a opção: `CHECK (planned_duration_option = 'OTHER' OR planned_duration_days = substr(planned_duration_option, 2)::smallint)` |
| [ts] | | | | |

O valor informado aqui é uma expectativa da empresa. A duração aplicada é a de `campaign.campaign.duration_days`, definida na revisão do cadastro.

### org.pilot_channel
Canais de comunicação interna (ex-`config_piloto_canal`). Cl. NEG · Ret. R-ORG · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| tenant_id | uuid | NN | — | PK¹; FK → `org.pilot_context(tenant_id)` |
| channel_code | varchar(40) | NN | — | PK²; FK → `org.communication_channel` |

### org.contract_term_version
Termos contratuais da empresa, versionados e imutáveis depois de publicados. Inclui o **Termo de Compromisso de Vedação de Acesso Individual** (PRD 2.3 §6.4, ADR-0012). Não inclui termos do titular (CONF-13). Cl. NEG · Ret. R-CAT · RLS não.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| term_code | text | NN | — | `CHECK IN ('DATA_PROCESSING','BRAND_USE','EMPLOYEE_COMMUNICATION','INDIVIDUAL_ACCESS_COMMITMENT')` |
| version_label | varchar(30) | NN | — | — |
| title | text | NN | — | ≤ 200 |
| body_text | text | NN | — | para o compromisso, as 8 cláusulas do PRD §6.4 |
| body_sha256 | app.sha256 | NN | — | — |
| parameters | jsonb | NN | '{}' | parâmetros versionados com o texto (ex.: razão social e CNPJ da operadora, PROT-V2-09) |
| status | text | NN | 'DRAFT' | `CHECK IN ('DRAFT','PUBLISHED','RETIRED')` |
| approved_by_user_id | uuid | N | — | FK → `iam.user_account`, `CHECK (status = 'DRAFT' OR approved_by_user_id IS NOT NULL)` |
| published_at, retired_at | timestamptz | N | — | — |
| [c] | | | | |

Chaves: `uq_contract_term_version (term_code, version_label)`, `uq_contract_term_version_published (term_code) WHERE status = 'PUBLISHED'`, `uq_contract_term_version_id_code (id, term_code)` (alvo das FKs que fixam o tipo de termo). Imutável fora de DRAFT (trigger `app.forbid_mutation_if_published`, que só permite a transição de status e `retired_at`).

### org.contract_acceptance
Os três aceites contratuais da etapa 5 do cadastro (ex-`aceite_lgpd`, parte empresa): tratamento de dados com a empresa como controladora, uso do logo e do nome, e declaração de comunicação aos colaboradores. **Append-only.** Cl. NEG (+PESS: signatário) · Ret. R-CONS · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | FK → `org.company(id)` |
| term_version_id | uuid | NN | — | — |
| term_code | text | NN | — | `CHECK IN ('DATA_PROCESSING','BRAND_USE','EMPLOYEE_COMMUNICATION')`, FK `(term_version_id, term_code)` → `org.contract_term_version(id, term_code)` |
| signatory_contact_id | uuid | NN | — | FK `(signatory_contact_id, tenant_id)` → `org.company_contact(id, tenant_id)` (o responsável pelo piloto) |
| registration_invite_id | uuid | N | — | FK → `org.registration_invite` (aceite no cadastro) |
| accepted_by_user_id | uuid | N | — | FK → `iam.user_account` (reaceite pelo painel). `CHECK (num_nonnulls(registration_invite_id, accepted_by_user_id) = 1)` |
| accepted_at | timestamptz | NN | now() | — |

Chaves: `uq_contract_acceptance (tenant_id, term_version_id)`. Sem IP e user-agent (OQ-LGPD-06). A ausência de um dos três aceites impede a ativação da campanha (caso de uso).

### org.registration_invite
Link de cadastro emitido pelo admin INTEGRA para o responsável da empresa (§7.2 da revisão V2, ADR-0011). Existe antes do tenant, por isso não tem RLS e só é lido pelos casos de uso de onboarding e de administração. Cl. TEC · Ret. R-ORG (fica referenciado pela empresa criada) · RLS não.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v4) | NN | — | PK |
| token_sha256 | app.sha256 | NN | — | UNIQUE. O token (256 bits) nunca é gravado |
| prospect_label | text | NN | — | ≤ 120, identificação interna da empresa convidada (sem dado pessoal) |
| issued_by_user_id | uuid | NN | — | FK → `iam.user_account` |
| status | text | NN | 'ISSUED' | `CHECK IN ('ISSUED','IN_USE','SUBMITTED','EXPIRED','REVOKED')` |
| expires_at | timestamptz | NN | — | — |
| submitted_at | timestamptz | N | — | `CHECK ((status = 'SUBMITTED') = (submitted_at IS NOT NULL))` |
| revoked_at | timestamptz | N | — | — |
| [c] | | | | |

Índices: `uq_registration_invite_token` (troca do token por sessão), `ix_registration_invite_expiry (expires_at) WHERE status IN ('ISSUED','IN_USE')` (job de expiração).

### org.registration_session
Sessão do responsável durante o cadastro (cookie HttpOnly obtido pela troca do token, ADR-0011). Cl. TEC · Ret. R-TEC · RLS não.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v4) | NN | — | PK |
| registration_invite_id | uuid | NN | — | FK → `org.registration_invite` |
| token_sha256 | app.sha256 | NN | — | UNIQUE |
| idle_expires_at | timestamptz | NN | — | — |
| absolute_expires_at | timestamptz | NN | — | `CHECK (absolute_expires_at <= created_at + interval '2 hours')` |
| revoked_at | timestamptz | N | — | — |
| [c] | | | | |

Índices: `uq_registration_session_token`, `ix_registration_session_expiry (absolute_expires_at)` (expurgo).

### org.registration_draft
Rascunho do cadastro salvo no servidor, etapa por etapa (PRD 2.3 §6.2, nota de rascunho automático). Os dados das etapas 1 a 4 ficam em JSON porque estão incompletos e ainda não validados como conjunto. O envio normaliza o conteúdo nas tabelas de `org` e `campaign` numa única transação. Cl. PESS (nome, e-mail e telefone do responsável e do DPO) · Ret. R-DRAFT · RLS não.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| registration_invite_id | uuid | NN | — | FK → `org.registration_invite`, UNIQUE |
| current_step | smallint | NN | 1 | `BETWEEN 1 AND 5` |
| completed_steps | smallint[] | NN | '{}' | `CHECK (completed_steps <@ ARRAY[1,2,3,4]::smallint[])` |
| data | jsonb | NN | '{}' | objeto por etapa, validado por JSON Schema versionado na aplicação. Nunca contém dado de participante |
| schema_version | smallint | NN | — | `> 0` |
| logo_object_key | text | N | — | ≤ 300, arquivo já validado no storage privado |
| status | text | NN | 'OPEN' | `CHECK IN ('OPEN','SUBMITTED','EXPIRED','DISCARDED')` |
| expires_at | timestamptz | NN | — | prazo do rascunho do cadastro (proposta de 30 dias em CONF-34, decisão em OQ-PROD-07) |
| last_saved_at | timestamptz | NN | now() | — |
| submitted_at | timestamptz | N | — | `CHECK ((status = 'SUBMITTED') = (submitted_at IS NOT NULL))` |
| [rv] [ts] | | | | |

Índices: `ix_registration_draft_expiry (expires_at) WHERE status = 'OPEN'`. Depois do envio, o job de expurgo esvazia `data` (`'{}'`), porque o conteúdo já foi normalizado. Rascunhos expirados ou descartados são eliminados.

### org.commitment_signature_event
Eventos do Termo de Compromisso de Vedação de Acesso Individual por campanha (PRD 2.3 §6.4 e §9, ADR-0012). **Append-only.** O estado atual (vigente, suspenso, rescindido) é derivado do último evento. Cl. NEG (+PESS: signatário) · Ret. R-CONS (a obrigação vigora enquanto houver dados sob guarda, cláusula 8) · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| campaign_id | uuid | NN | — | FK `(campaign_id, tenant_id)` → `campaign.campaign` |
| term_version_id | uuid | NN | — | — |
| term_code | text | NN | 'INDIVIDUAL_ACCESS_COMMITMENT' | `CHECK (term_code = 'INDIVIDUAL_ACCESS_COMMITMENT')`, FK `(term_version_id, term_code)` → `org.contract_term_version(id, term_code)` |
| event_type | text | NN | — | `CHECK IN ('SIGNED','DECLINED','SUSPENDED','RESCINDED')` |
| signatory_contact_id | uuid | N | — | FK `(signatory_contact_id, tenant_id)` → `org.company_contact(id, tenant_id)` |
| registration_invite_id | uuid | N | — | FK → `org.registration_invite` (assinatura no cadastro) |
| actor_user_id | uuid | N | — | FK → `iam.user_account` (admin que suspende ou rescinde) |
| reason_code | varchar(60) | N | — | ex.: `INDIVIDUAL_ACCESS_ATTEMPT`, sem texto livre |
| body_sha256 | app.sha256 | NN | — | cópia do hash da versão assinada |
| occurred_at | timestamptz | NN | now() | — |

CHECKs: `event_type NOT IN ('SIGNED','DECLINED') OR signatory_contact_id IS NOT NULL`, `event_type NOT IN ('SUSPENDED','RESCINDED') OR (actor_user_id IS NOT NULL AND reason_code IS NOT NULL)`. Trigger `org.check_commitment_transition()` BEFORE INSERT, que lê apenas eventos da mesma campanha: sem evento ou após DECLINED, aceita SIGNED ou DECLINED. Após SIGNED, aceita SUSPENDED, RESCINDED ou SIGNED de versão nova. Após SUSPENDED, aceita RESCINDED ou uma nova assinatura (SIGNED), e a regra de retomada depois de suspensão aguarda Produto e Jurídico (OQ-LGPD-18). RESCINDED é terminal. Índices: `ix_commitment_event_campaign (campaign_id, occurred_at DESC, id DESC)`.
View `org.v_commitment_current` (`security_invoker`): `DISTINCT ON (campaign_id)` com `state` = `IN_FORCE` (SIGNED), `SUSPENDED`, `RESCINDED` ou `DECLINED`. É a base do gate `require_commitment` (403 `commitment_required`, evento `panel_access_blocked`) e da projeção `campaign.campaign.compliance_status`.

---

## 4. Schema `campaign` (Campaigns)

### campaign.campaign
Campanha do programa (ex-`ciclo_piloto`). É criada no envio do cadastro em `PENDING_REVIEW` e só é ativada com cadastro aprovado, três aceites contratuais e compromisso vigente (ADR-0012). Cl. NEG · Ret. R-ORG · RLS sim/plat.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | FK → `org.company(id)` |
| code | varchar(40) | NN | — | — |
| theme_code | varchar(40) | NN | 'SONO' | `CHECK IN ('SONO')` (tema da campanha, corrige SQL2-21. Outros temas ficam fora do MVP) |
| title | text | NN | — | ≤ 120 |
| planned_start_date | date | NN | — | data prevista de início, copiada de `org.pilot_context` |
| start_date | date | N | — | definida na ativação |
| duration_days | smallint | NN | — | `BETWEEN 1 AND 90`, sem default. O PRD oferece 30, 60 ou 90 dias. Enquanto CONF-25 estiver aberto, o caso de uso limita a 84 dias (12 semanas do Termo), e a decisão final não exige migration |
| end_date | date | N | GENERATED ALWAYS AS (start_date + duration_days) STORED | nula até a ativação |
| timezone | app.iana_tz | NN | — | copiado da empresa pela aplicação |
| status | text | NN | 'PENDING_REVIEW' | `CHECK IN ('PENDING_REVIEW','READY','ACTIVE','CLOSED','CANCELLED')` |
| compliance_status | text | NN | 'PENDING' | `CHECK IN ('PENDING','IN_FORCE','SUSPENDED','RESCINDED','DECLINED')`. Projeção do último evento de `org.commitment_signature_event`, gravada na mesma transação do evento. O verificador pós-migration compara com `org.v_commitment_current` |
| checkin_catalog_version_id | uuid | N | — | FK → `checkin.catalog_version` |
| approved_by_user_id | uuid | N | — | FK → `iam.user_account` |
| approved_at, activated_at, closed_at | timestamptz | N | — | — |
| [rv] [ts] | | | | |

CHECKs: `ck_campaign_active_dates`: `status <> 'ACTIVE' OR (start_date IS NOT NULL AND activated_at IS NOT NULL AND approved_at IS NOT NULL)`. `ck_campaign_active_compliance`: `status <> 'ACTIVE' OR compliance_status IN ('IN_FORCE','SUSPENDED')` (a suspensão bloqueia o painel, não a jornada dos participantes). `ck_campaign_rescinded`: `compliance_status <> 'RESCINDED' OR status IN ('CLOSED','CANCELLED')`. Trigger `campaign.check_activation()` BEFORE UPDATE, que só lê a própria linha: a transição para ACTIVE exige `NEW.compliance_status = 'IN_FORCE'`. A coluna `k_threshold` foi removida: o limiar é fixo (`app.k_min()`, ADR-0012).
Chaves: `uq_campaign_id_tenant`, `uq_campaign_code (tenant_id, code)`. Índices: `ix_campaign_tenant_status (tenant_id, status)` (campanhas ativas do tenant), `ix_campaign_active_end (end_date) WHERE status = 'ACTIVE'` (job de encerramento).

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
Matrícula do participante na campanha (ex-`colaborador_ciclo`). Na 0.2.0 é criada junto com o participante, no registro do consentimento. Cl. PESS · Ret. R-PART · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| campaign_id | uuid | NN | — | FK `(campaign_id, tenant_id)` → campaign |
| participant_id | uuid | NN | — | FK `(participant_id, tenant_id)` → `participant.participant` |
| department_id | uuid | NN | — | FK `(department_id, tenant_id)` → `org.department`, ON DELETE RESTRICT (SQL-A05, corrige SQL2-09). Setor congelado na matrícula, usado pelos agregados (OQ-DB-08) |
| invite_id | uuid | NN | — | FK `(invite_id, tenant_id)` → `campaign.invite`. O setor da matrícula é o do convite (caso de uso) |
| status | text | NN | 'ACTIVE' | `CHECK IN ('INVITED','ACTIVE','ENDED')` (`INVITED` reservado para cadastro prévio, OQ-PROD-02) |
| end_reason | text | N | — | `CHECK IN ('WITHDRAWN','REMOVED_BY_COMPANY','CAMPAIGN_CLOSED','INELIGIBLE')`; `CHECK ((status = 'ENDED') = (end_reason IS NOT NULL))` |
| enrolled_at | timestamptz | NN | now() | — |
| activated_at | timestamptz | N | — | — |
| ended_at | timestamptz | N | — | `CHECK (ended_at IS NULL OR ended_at >= enrolled_at)` |
| [ts] | | | | |

Chaves: `uq_enrollment_id_tenant`; `uq_enrollment_full (id, tenant_id, participant_id, campaign_id)` (alvo de FKs que carregam participante/campanha); `uq_enrollment_campaign_participant (campaign_id, participant_id)`. Índices: `ix_enrollment_participant_active (participant_id) WHERE status = 'ACTIVE'` — resolução e jornada; `ix_enrollment_campaign_dept (campaign_id, department_id)` — agregação por setor.

### campaign.invite
Convite individual do colaborador, ligado a uma campanha e a um setor (substitui `campaign.invitation`, ADR-0011 item 3, §7.5 da revisão V2). O setor do participante vem do convite (CONF-28, OQ-PROD-06). Só é emitido com campanha ativa e compromisso vigente. Cl. TEC (+PESS depois do vínculo) · Ret. R-TEC (não usado) ou R-PART (vinculado) · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v4) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| campaign_id | uuid | NN | — | FK `(campaign_id, tenant_id)` → campaign |
| department_id | uuid | NN | — | FK `(department_id, tenant_id)` → `org.department` |
| token_sha256 | app.sha256 | NN | — | UNIQUE. O token (256 bits) nunca é gravado nem logado |
| channel | text | NN | — | `CHECK IN ('WEB_LINK','QR_CODE')`: forma de entrega pela empresa (OQ-PROD-06) |
| status | text | NN | 'ISSUED' | `CHECK IN ('ISSUED','DELIVERED','OPENED','CONSENTED','EXPIRED','REVOKED')` |
| max_uses | smallint | NN | 1 | `>= 1`. Valor maior que 1 só se OQ-PROD-06 adotar link por setor |
| use_count | smallint | NN | 0 | `CHECK (use_count BETWEEN 0 AND max_uses)` |
| participant_id | uuid | N | — | FK `(participant_id, tenant_id)` → participant, preenchido no consentimento. `CHECK (participant_id IS NULL OR max_uses = 1)` |
| issued_by_user_id | uuid | NN | — | FK → `iam.user_account` |
| issued_at | timestamptz | NN | now() | — |
| first_opened_at, consented_at | timestamptz | N | — | — |
| expires_at | timestamptz | NN | — | `> issued_at` |
| revoked_at | timestamptz | N | — | — |

Chaves: `uq_invite_id_tenant`, `uq_invite_token`. Índices: `ix_invite_campaign_dept_status (campaign_id, department_id, status)` (adesão por setor, exibida só como agregado), `ix_invite_expiry (expires_at) WHERE status IN ('ISSUED','DELIVERED','OPENED')` (job de expiração). Resolução sem tenant conhecido: `campaign.resolve_invite(token_sha256) → (tenant_id, invite_id, status, expires_at)`, `SECURITY DEFINER`, sem linhas para hash desconhecido.

### campaign.form_link
Link de uso único para a reavaliação T1 e para a retomada do T0, pedido pelo bot (`POST …/participants/{participant_ref}/form-links`, scope `wa.forms.links`, §7.4 da revisão V2). Cl. TEC · Ret. R-TEC · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v4) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| enrollment_id | uuid | NN | — | FK `(enrollment_id, tenant_id, participant_id, campaign_id)` → `campaign.enrollment` |
| participant_id, campaign_id | uuid | NN | — | — |
| purpose | text | NN | — | `CHECK IN ('T1','T0_RESUME')` |
| token_sha256 | app.sha256 | NN | — | UNIQUE |
| requested_by_service_client_id | uuid | N | — | FK → `iam.service_client` |
| created_at | timestamptz | NN | now() | — |
| expires_at | timestamptz | NN | — | `CHECK (expires_at > created_at AND expires_at <= created_at + interval '24 hours')` |
| used_at | timestamptz | N | — | `CHECK (used_at IS NULL OR used_at <= expires_at)` |
| revoked_at | timestamptz | N | — | — |

Chaves: `uq_form_link_token`, `uq_form_link_open (participant_id, purpose) WHERE used_at IS NULL AND revoked_at IS NULL` (emitir um link novo revoga o anterior na mesma transação). Resolução: `campaign.resolve_form_link(token_sha256)`, `SECURITY DEFINER`.

### campaign.link_session
Sessão web do colaborador (cookie `__Host-integra_part`), criada pela troca do token de um convite ou de um link de formulário (§7.1 da revisão V2). Cl. TEC (+PESS após o vínculo) · Ret. R-TEC · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v4) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| campaign_id | uuid | NN | — | FK `(campaign_id, tenant_id)` → campaign |
| invite_id | uuid | N | — | FK `(invite_id, tenant_id)` → `campaign.invite` |
| form_link_id | uuid | N | — | FK `(form_link_id, tenant_id)` → `campaign.form_link`. `CHECK (num_nonnulls(invite_id, form_link_id) = 1)` |
| participant_id | uuid | N | — | FK `(participant_id, tenant_id)` → participant, preenchido após consentimento ou confirmação de CPF |
| token_sha256 | app.sha256 | NN | — | UNIQUE |
| cpf_attempts | smallint | NN | 0 | `BETWEEN 0 AND 5` (limite de tentativas da confirmação de CPF, RS-12. O valor final é fixado no TDD-003) |
| idle_expires_at | timestamptz | NN | — | — |
| absolute_expires_at | timestamptz | NN | — | `CHECK (absolute_expires_at <= created_at + interval '2 hours')` |
| revoked_at | timestamptz | N | — | — |
| [c] | | | | |

Chaves: `uq_link_session_id_tenant`, `uq_link_session_token`. Índices: `ix_link_session_expiry (absolute_expires_at)` (expurgo). A resolução do cookie usa `campaign.resolve_link_session(token_sha256)`, `SECURITY DEFINER`.

---

## 5. Schema `participant` (Participants)

### participant.participant
Participante pseudônimo (ex-`colaborador`, sem CPF e sem telefone). É criado no registro do consentimento, a partir do convite. Guarda o contexto ocupacional do módulo 0 do T0 (faixa etária, turno, horário preferido), que o Termo, na etapa 3, declara como armazenado separado dos dados de saúde. Cl. PESS · Ret. R-PART · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (**v4**) | NN | — | PK |
| tenant_id | uuid | NN | — | FK → `org.company(id)` |
| department_id | uuid | NN | — | FK `(department_id, tenant_id)` → `org.department(id, tenant_id)`, ON DELETE RESTRICT. Setor atual, vindo do convite (corrige SQL2-09) |
| origin_invite_id | uuid | NN | — | FK `(origin_invite_id, tenant_id)` → `campaign.invite(id, tenant_id)` |
| status | text | NN | 'ACTIVE' | `CHECK IN ('ACTIVE','PAUSED','WITHDRAWN','ANONYMIZED')` |
| timezone | app.iana_tz | NN | — | copiado da campanha pela aplicação e ajustável pelo participante (corrige SQL2-20) |
| locale | varchar(10) | NN | 'pt-BR' | `CHECK IN ('pt-BR')` |
| age_band | text | N | — | T0 Q02. `CHECK IN ('AGE_18_24','AGE_25_34','AGE_35_44','AGE_45_54','AGE_55_64','AGE_65_PLUS')`. A faixa "Menos de 18 anos" nunca é gravada (CONF-26, OQ-LGPD-20) |
| work_shifts | text[] | N | — | T0 Q05. `CHECK (cardinality(work_shifts) >= 1 AND work_shifts <@ ARRAY['MORNING','AFTERNOON','NIGHT'])`. A lista pode crescer por migration conforme CONF-29 e OQ-SCI-07 |
| preferred_contact_periods | text[] | N | — | T0 Q06. `CHECK (cardinality(preferred_contact_periods) >= 1 AND preferred_contact_periods <@ ARRAY['MORNING','AFTERNOON','EVENING','ANY'] AND (NOT 'ANY' = ANY(preferred_contact_periods) OR cardinality(preferred_contact_periods) = 1))`. "Indiferente" é exclusivo (CONF-30) |
| context_collected_at | timestamptz | N | — | `CHECK ((context_collected_at IS NULL) = (age_band IS NULL) AND (age_band IS NULL) = (work_shifts IS NULL) AND (work_shifts IS NULL) = (preferred_contact_periods IS NULL))` |
| adult_attested_at | timestamptz | N | — | RS-17, preenchido quando `age_band` é gravado |
| paused_at, withdrawn_at, anonymized_at | timestamptz | N | — | coerência com status (CHECK) |
| [rv] [ts] | | | | |

Chaves: `uq_participant_id_tenant`. Índices: `ix_participant_tenant_status (tenant_id, status)` (jobs de lembrete), `ix_participant_department (tenant_id, department_id)`. As janelas finas de contato da US1.2 continuam em `participant.contact_window`. `preferred_contact_periods` é a preferência grossa do T0, usada como valor inicial.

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
Identificadores diretos cifrados (ex-`identificacao_pii`). Pelo PRD 2.3 (etapa 8 do Termo) e pelo ADR-0006 revisado, o cofre guarda **somente CPF e telefone**. O nome não é coletado (corrige SQL2-04) e o e-mail do participante não faz parte do MVP. Cl. IDENT · Ret. R-ID (OQ-LGPD-19) · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| participant_id | uuid | NN | — | PK, FK `(participant_id, tenant_id)` → participant, ON DELETE RESTRICT |
| tenant_id | uuid | NN | — | — |
| wrapped_dek | bytea | NN | — | DEK AES-256 cifrada pela KEK |
| kek_version | smallint | NN | — | `> 0` |
| cpf_ct | bytea | NN | — | nonce‖ct‖tag, AAD = participant_id‖'cpf'. Gravado no aceite do Termo |
| phone_ct | bytea | N | — | nonce‖ct‖tag, AAD = participant_id‖'phone'. Gravado no módulo 0 do T0 (CONF-23, CONF-36) |
| phone_collected_at | timestamptz | N | — | `CHECK ((phone_ct IS NULL) = (phone_collected_at IS NULL))` |
| [ts] | | | | |

Índices: `ix_participant_identity_kek (kek_version)` (re-cifragem lazy). As formas mascaradas (`***.999.999-**` e `**99-**99`) são produzidas depois da decifragem, no adaptador do cofre. A única cópia persistida de CPF mascarado é a do comprovante (`privacy.consent_receipt`).

### identity.contact_lookup
HMAC para busca e deduplicação por tenant (corrige SQL2-02 e SQL2-03). `hmac = HMAC-SHA-256(K_v, kind ‖ valor normalizado)`, com chave versionada fora do banco. Cl. IDENT (pseudônimo forte) · Ret. R-ID · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| participant_id | uuid | NN | — | FK composta → participant |
| kind | text | NN | — | `CHECK IN ('CPF','PHONE')` |
| hmac | app.sha256 | NN | — | 32 bytes |
| hmac_key_version | smallint | NN | — | `> 0` |
| retired_at | timestamptz | N | — | — |
| [c] | | | | |

Chaves: `uq_contact_lookup_tenant (tenant_id, kind, hmac_key_version, hmac) WHERE retired_at IS NULL` (unicidade **por tenant**, SQL-A01: o mesmo CPF pode existir em duas empresas, OQ-PROD-04). Índices: `ix_contact_lookup_resolve (kind, hmac_key_version, hmac) WHERE retired_at IS NULL`, usado só pelas funções `SECURITY DEFINER` `identity.resolve_contact()` (telefone, bot) e `identity.match_cpf(tenant_id, hmac, key_version)` (deduplicação no consentimento e confirmação de retomada, ADR-0011 item 4).

---

## 7. Schema `privacy` (Privacy & Consent)

### privacy.purpose
Finalidades de tratamento e aceites do Termo (PRD 2.3 §6.1, etapas 4 e 8). Cl. NEG · Ret. R-CAT · RLS não.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| code | varchar(40) | NN | — | PK. Seeds: `TERMS`, `VOLUNTARINESS`, `WHATSAPP_CONTACT` (os três aceites obrigatórios). O quarto aceite do protótipo (`INDIVIDUAL_ACCESS_AWARENESS`) só entra com `active = false` até CONF-22 e OQ-PROD-08 |
| label | text | NN | — | ≤ 120 |
| description | text | NN | — | — |
| legal_basis_ref | text | N | — | base legal por finalidade (art. 11, I, para avaliação e jornada), com validação jurídica recomendada (D8 da revisão V2) |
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
Texto do Termo de Consentimento versionado e imutável após publicação. A versão publicada é única por aviso e idioma (CONF-22 define qual texto vira a primeira versão). Cl. NEG · Ret. R-CAT · RLS não.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| notice_id | uuid | NN | — | FK → `privacy.notice` |
| version_label | varchar(30) | NN | — | — |
| language | varchar(10) | NN | 'pt-BR' | — |
| steps_count | smallint | NN | — | `BETWEEN 1 AND 20` (8 no PRD 2.3) |
| body_text | text | NN | — | texto canônico completo (concatenação das etapas) |
| body_sha256 | app.sha256 | NN | — | — |
| parameters | jsonb | NN | '{}' | dados versionados com o texto, como razão social e CNPJ da operadora e canal de privacidade (PROT-V2-09). Os dados da empresa controladora vêm do servidor pelo convite (PROT-V2-05) |
| status | text | NN | 'DRAFT' | `CHECK IN ('DRAFT','PUBLISHED','RETIRED')` |
| approved_by_user_id | uuid | N | — | FK → `iam.user_account`, NN se ≠ DRAFT (CHECK) |
| published_at, retired_at | timestamptz | N | — | — |
| [c] | | | | |

Chaves: `uq_notice_version (notice_id, version_label)`, `uq_notice_version_published (notice_id, language) WHERE status = 'PUBLISHED'`. A publicação exige `steps_count` linhas em `privacy.notice_step` (trigger de publicação).

### privacy.notice_step
Etapa do Termo (1 Voluntariedade … 8 Direitos, retenção e aceite). Imutável após a publicação da versão (`app.forbid_mutation_if_published`). Cl. NEG · Ret. R-CAT · RLS não.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| notice_version_id | uuid | NN | — | PK¹, FK → `privacy.notice_version` |
| step_number | smallint | NN | — | PK², `> 0`, `<= steps_count` da versão (trigger) |
| title | text | NN | — | ≤ 120 |
| body_text | text | NN | — | — |
| body_sha256 | app.sha256 | NN | — | — |

### privacy.notice_version_purpose
Aceites exigidos por uma versão do Termo. Cl. NEG · Ret. R-CAT · RLS não.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| notice_version_id | uuid | NN | — | PK¹, FK |
| purpose_code | varchar(40) | NN | — | PK², FK → `privacy.purpose` |
| required | boolean | NN | true | — |
| ordinal | smallint | NN | — | `> 0`, UNIQUE `(notice_version_id, ordinal)` (ordem de exibição dos aceites) |

### privacy.consent_event
Manifestação do titular por finalidade (ex-`consentimento`). **Append-only** (ADR-0010, corrige SQL2-05). O histórico de revogação do PRD é a sequência de eventos REVOKED. Cl. PESS (evidência, sem dado de saúde) · Ret. R-CONS · RLS sim.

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
| receipt_id | uuid | N | — | FK `(receipt_id, tenant_id)` → `privacy.consent_receipt` |
| link_session_id | uuid | N | — | id da sessão web (sem FK, porque a sessão é R-TEC e é expurgada antes da evidência) |
| evidence_ref | varchar(200) | N | — | id da mensagem do provedor (revogação por SAIR), sem conteúdo |
| service_client_id | uuid | N | — | FK → `iam.service_client` |
| recorded_by_user_id | uuid | N | — | FK → `iam.user_account` |
| client_occurred_at | timestamptz | N | — | hora informada pelo bot |
| recorded_at | timestamptz | NN | now() | — |

CHECKs: `ck_consent_event_grant_web`: `decision <> 'GRANTED' OR (source = 'web' AND channel = 'WEB' AND receipt_id IS NOT NULL)` (a concessão só acontece no formulário web e sempre gera comprovante, ADR-0010 revisado). `ck_consent_event_bot`: `source <> 'whatsapp_bot' OR (service_client_id IS NOT NULL AND decision = 'REVOKED')`. Índices: `ix_consent_event_current (tenant_id, participant_id, purpose_code, recorded_at DESC, id DESC)` (derivação do estado atual em cada escrita protegida por `require_consent`). View `privacy.v_consent_current` (`security_invoker`): `DISTINCT ON (participant_id, purpose_code)`. Pausa (PAUSAR) não é evento de consentimento e fica em `participant.status_history`.

### privacy.consent_step_view
Etapa do Termo visualizada (evento `consent_step_viewed`). Registra o percurso antes de existir participante, por isso se liga à sessão web. A prova durável das etapas vistas é a cópia em `privacy.consent_receipt.steps_viewed`. **Append-only.** Cl. TEC · Ret. R-TEC · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| link_session_id | uuid | NN | — | FK `(link_session_id, tenant_id)` → `campaign.link_session` |
| notice_version_id | uuid | NN | — | — |
| step_number | smallint | NN | — | FK `(notice_version_id, step_number)` → `privacy.notice_step` |
| viewed_at | timestamptz | NN | now() | — |

Chaves: `uq_consent_step_view (link_session_id, notice_version_id, step_number)`.

### privacy.consent_receipt
Comprovante do aceite emitido e arquivado no servidor (PRD 2.3 §6.1 etapa 8, §7, PROT-V2-02). Um comprovante por participante e versão do Termo. Reconsentimento em versão nova gera comprovante novo. **Append-only.** Cl. IDENT (CPF mascarado, 6 de 11 dígitos) + PESS · Ret. R-CONS · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v4) | NN | — | PK (exposto ao titular em `GET /participant/consent/receipt`) |
| tenant_id | uuid | NN | — | — |
| participant_id | uuid | NN | — | FK composta → participant |
| notice_version_id | uuid | NN | — | FK → `privacy.notice_version` |
| notice_body_sha256 | app.sha256 | NN | — | cópia do hash da versão aceita |
| cpf_masked | char(14) | NN | — | `CHECK (cpf_masked ~ '^\*\*\*\.[0-9]{3}\.[0-9]{3}-\*\*$')` (formato do PRD) |
| accepted_purposes | text[] | NN | — | `CHECK (cardinality(accepted_purposes) >= 3)`. O caso de uso confere contra os aceites `required` da versão |
| steps_viewed | smallint[] | NN | — | etapas vistas no momento do aceite. O caso de uso exige todas as etapas da versão |
| issued_at | timestamptz | NN | now() | data e hora do aceite exibidas no comprovante |
| content_sha256 | app.sha256 | NN | — | hash do comprovante canônico (versão, aceites, etapas, CPF mascarado, data e hora) |

Chaves: `uq_consent_receipt_id_tenant`, `uq_consent_receipt (participant_id, notice_version_id)`.

### privacy.data_subject_request
Pedidos do titular (LGPD art. 18), inclusive MEUS DADOS pelo WhatsApp (`data-requests` tipo `ACCESS`) e o histórico de acessos previsto na cláusula 6 do Termo de Compromisso. Cl. PESS · Ret. R-CONS · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| participant_id | uuid | NN | — | FK composta → participant |
| request_type | text | NN | — | `CHECK IN ('ACCESS','PORTABILITY','CORRECTION','DELETION','ANONYMIZATION','CONSENT_INFO','ACCESS_HISTORY')` |
| status | text | NN | 'RECEIVED' | `CHECK IN ('RECEIVED','IN_PROGRESS','COMPLETED','REJECTED')` |
| channel | text | NN | — | `CHECK IN ('WHATSAPP','WEB','EMAIL')` |
| received_at | timestamptz | NN | now() | — |
| due_at | timestamptz | NN | — | — |
| completed_at | timestamptz | N | — | — |
| handled_by_user_id | uuid | N | — | FK → `iam.user_account` |
| outcome_code | varchar(40) | N | — | — |
| [ts] | | | | |

Índices: `ix_dsr_open (due_at) WHERE status IN ('RECEIVED','IN_PROGRESS')` (fila de prazos).

---

## 8. Schema `assessment` (Assessments)

Catálogo global (RLS não, Cl. NEG, Ret. R-CAT, imutável após publicação). Runtime tenant (RLS sim).

### assessment.instrument
Instrumento com licença (PRD 2.3 §9: nome, licença). Corrige SQL2-12.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| code | varchar(30) | NN | — | UNIQUE, `^[A-Z0-9_]{2,30}$` (ex.: `SCAN_T0`, `SCAN_T1`, `ESS`) |
| name | text | NN | — | ≤ 120 |
| kind | text | NN | — | `CHECK IN ('SCAN','STANDARDIZED_SCALE')` |
| license_status | text | NN | 'PENDING' | `CHECK IN ('NOT_REQUIRED','PENDING','APPROVED','DENIED')` (OQ-SCI-01) |
| license_holder | text | N | — | ≤ 200, titular dos direitos, sem presunção |
| license_reference | text | N | — | referência documental da autorização |
| [c] | | | | |

### assessment.instrument_version
Versão imutável com responsável científico (PRD 2.3 §9: versão, responsável científico).

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| instrument_id | uuid | NN | — | FK |
| version_label | varchar(20) | NN | — | `^[0-9]+\.[0-9]+$` (T0 v9 = `9.0`) |
| language | varchar(10) | NN | 'pt-BR' | — |
| status | text | NN | 'DRAFT' | `CHECK IN ('DRAFT','APPROVED','PUBLISHED','RETIRED')` |
| scientific_owner_user_id | uuid | NN | — | FK → `iam.user_account` |
| content_sha256 | app.sha256 | N | — | NN se ≠ DRAFT |
| approved_by_user_id | uuid | N | — | FK → `iam.user_account`, NN se ≠ DRAFT, `<> scientific_owner_user_id` (separação de funções, CONF-35) |
| approved_at, published_at, retired_at | timestamptz | N | — | — |
| [c] | | | | |

Chaves: `uq_instrument_version (instrument_id, version_label)`, `uq_instrument_version_published (instrument_id, language) WHERE status = 'PUBLISHED'` (substitui `codigo_vigente`). Trigger: a publicação exige `instrument.license_status IN ('NOT_REQUIRED','APPROVED')`. A regra de pontuação saiu desta tabela e foi para `assessment.scoring_rule`.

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
Pergunta (ex-`pergunta`). Na 0.2.0, o item declara onde a resposta é gravada, porque o módulo 0 do T0 mistura identificação, contexto ocupacional e dados de saúde.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| instrument_version_id | uuid | NN | — | — |
| module_id | uuid | NN | — | FK `(module_id, instrument_version_id)` → module |
| code | varchar(30) | NN | — | `^[A-Z0-9_-]{1,30}$` (Q01 a Q25, ESS-01 a ESS-08, PROT-V2-06) |
| concept_code | varchar(60) | NN | — | liga itens entre versões e instrumentos |
| dimension_code | varchar(40) | N | — | dimensão do Scan |
| text | text | NN | — | ≤ 500 |
| help_text, note | text | N | — | ≤ 500 |
| response_type | text | NN | — | `CHECK IN ('INTEGER','DECIMAL','TIME','TIME_RANGE','TEXT','BOOLEAN','SINGLE_CHOICE','MULTI_CHOICE','CPF','PHONE')` (`CPF` e `PHONE` só com `storage_target = 'IDENTITY_VAULT'`) |
| storage_target | text | NN | 'ANSWER' | `CHECK IN ('ANSWER','PARTICIPANT_PROFILE','IDENTITY_VAULT')` |
| profile_field | varchar(40) | N | — | `CHECK ((storage_target = 'ANSWER') = (profile_field IS NULL))`. Valores: `age_band`, `work_shifts`, `preferred_contact_periods`, `cpf`, `phone` |
| required | boolean | NN | — | sem default (explícito, SQL-M03). No T0 v9, todos os itens são obrigatórios |
| allows_decline | boolean | NN | true | `false` em todo o T0 v9 |
| ordinal | smallint | NN | — | `> 0` |
| min_value, max_value | numeric(8,2) | N | — | `min_value <= max_value` |
| time_step_minutes | smallint | N | — | `CHECK IN (5,10,15,30,60)`, só `TIME` e `TIME_RANGE` (Q07: 30 minutos) |
| max_selections | smallint | N | — | só `MULTI_CHOICE` (CHECK) |
| max_text_length | smallint | N | — | só `TEXT`, ≤ 1000 |

Chaves: `uq_item_code (instrument_version_id, code)`, `uq_item_ordinal (module_id, ordinal)`, `uq_item_id_version (id, instrument_version_id)`, `uq_item_answer_target (id, instrument_version_id, response_type, storage_target)` (alvo da FK de `answer`). CHECK `ck_item_vault_types`: `(response_type IN ('CPF','PHONE')) = (storage_target = 'IDENTITY_VAULT')`.

### assessment.item_option
Opção de resposta (ex-`opcao_resposta`).

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| item_id | uuid | NN | — | — |
| instrument_version_id | uuid | NN | — | FK `(item_id, instrument_version_id)` → item |
| code | varchar(30) | NN | — | estável, independente do rótulo (CONF-14) |
| label | text | NN | — | ≤ 200 |
| numeric_value | numeric(6,2) | N | — | ex.: 0 a 3 na ESS |
| ordinal | smallint | NN | — | `> 0` |
| exclusive | boolean | NN | false | "Nenhuma das opções" (Q22) e "Indiferente" (Q06). Corrige SQL2-19 |
| requires_text | boolean | NN | false | "Outros (informar)" (Q22) |
| max_text_length | smallint | N | — | `CHECK (requires_text = (max_text_length IS NOT NULL) AND (max_text_length IS NULL OR max_text_length BETWEEN 1 AND 500))` (CONF-31, OQ-DB-10) |
| eligibility_effect | text | NN | 'NONE' | `CHECK IN ('NONE','INELIGIBLE')`. `INELIGIBLE` só para "Menos de 18 anos" se CONF-26 for aprovado |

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

### assessment.scoring_rule
Regra de pontuação versionada com o instrumento (PRD 2.3 §9, corrige SQL2-12 e SQL2-13). Imutável após a publicação da versão.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| instrument_version_id | uuid | NN | — | FK → instrument_version |
| code | varchar(40) | NN | — | ex.: `ESS_TOTAL` |
| version | smallint | NN | — | `> 0` |
| method | text | NN | — | `CHECK IN ('SUM_OPTION_VALUES')` |
| item_codes | text[] | NN | — | itens somados (ESS-01 a ESS-08), conferidos contra o catálogo na publicação |
| min_value, max_value | numeric(6,2) | NN | — | ESS: 0 e 24 |
| requires_all_items | boolean | NN | true | sem soma parcial (SQL-C04) |
| definition_sha256 | app.sha256 | NN | — | — |

Chaves: `uq_scoring_rule (instrument_version_id, code, version)`. Faixas interpretativas não são armazenadas (OQ-SCI-08).

### assessment.assessment
Scan de um timepoint (T0 ou T1) de uma matrícula (ex-`avaliacao`, entidade "Scan" do PRD §9). Guarda o estado final. O rascunho e a expiração ficam em `assessment.assessment_session`. Cl. SAUDE (contexto) · Ret. R-SAUDE · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| enrollment_id | uuid | NN | — | FK `(enrollment_id, tenant_id, participant_id, campaign_id)` → `campaign.enrollment` |
| participant_id | uuid | NN | — | — |
| campaign_id | uuid | NN | — | — |
| timepoint | text | NN | — | `CHECK IN ('T0','T1','T2')` |
| status | text | NN | 'IN_PROGRESS' | `CHECK IN ('IN_PROGRESS','COMPLETED','ABANDONED')`, `CHECK (status <> 'COMPLETED' OR completed_at IS NOT NULL)` |
| channel | text | NN | 'WEB' | `CHECK IN ('WEB')` (ADR-0011: T0 e T1 só na web) |
| started_at | timestamptz | NN | now() | — |
| completed_at | timestamptz | N | — | — |
| [ts] | | | | |

Chaves: `uq_assessment_id_tenant`, `uq_assessment_enrollment_timepoint (enrollment_id, timepoint)`. Índices: `ix_assessment_campaign_tp (campaign_id, timepoint, status)` (agregação e perdas T0–T1).

### assessment.assessment_session
Sessão de preenchimento (PRD 2.3 §9: instrumento, participante, módulo atual, rascunho, expiração, estado). Cada tentativa é uma sessão. "Começar do zero" encerra a sessão como RESTARTED e abre outra. Corrige SQL2-17. Cl. SAUDE (metadado) · Ret. R-SAUDE (concluída) ou R-DRAFT (demais) · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| assessment_id | uuid | NN | — | FK `(assessment_id, tenant_id)` → assessment |
| attempt_no | smallint | NN | — | `> 0` |
| status | text | NN | 'OPEN' | `CHECK IN ('OPEN','COMPLETED','EXPIRED','RESTARTED','DISCARDED')` |
| current_module_code | varchar(30) | NN | 'M0' | módulo exato da retomada (PRD US2.1), conferido contra as partes da sessão |
| started_at | timestamptz | NN | now() | — |
| last_activity_at | timestamptz | NN | now() | — |
| expires_at | timestamptz | NN | — | `CHECK (expires_at > started_at AND expires_at <= started_at + interval '3 days')` (PRD §6.3: retomada em até 3 dias, contados do início da sessão, hipótese registrada no TDD-001 §5.6) |
| completed_at | timestamptz | N | — | `CHECK ((status = 'COMPLETED') = (completed_at IS NOT NULL))` |
| ended_at | timestamptz | N | — | preenchido em EXPIRED, RESTARTED e DISCARDED |
| [ts] | | | | |

Chaves: `uq_assessment_session_id_tenant`, `uq_assessment_session_attempt (assessment_id, attempt_no)`, `uq_assessment_session_open (assessment_id) WHERE status = 'OPEN'`, `uq_assessment_session_completed (assessment_id) WHERE status = 'COMPLETED'`. Índices: `ix_assessment_session_expiry (expires_at) WHERE status = 'OPEN'` (job que marca EXPIRED, responde 410 `draft_expired` e agenda o expurgo das respostas da sessão). As respostas de sessões não concluídas são eliminadas pelo job de expurgo (R-DRAFT), nunca por cascata.

### assessment.assessment_part
Uma versão de instrumento dentro de uma sessão (Scan T0 v9 e ESS). Cl. SAUDE · Ret. igual à da sessão · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| assessment_session_id | uuid | NN | — | FK `(assessment_session_id, tenant_id)` → assessment_session |
| instrument_version_id | uuid | NN | — | FK → instrument_version |
| ordinal | smallint | NN | — | `> 0` |
| status | text | NN | 'PENDING' | `CHECK IN ('PENDING','IN_PROGRESS','COMPLETED','DISABLED')` (DISABLED = feature flag, ex.: ESS sem licença) |
| current_module_id | uuid | N | — | FK `(current_module_id, instrument_version_id)` → module |
| started_at, completed_at | timestamptz | N | — | — |
| [ts] | | | | |

Chaves: `uq_assessment_part (assessment_session_id, instrument_version_id)`, `uq_assessment_part_ref (id, tenant_id, instrument_version_id)`. A pertinência da versão à campanha e ao timepoint (`campaign.campaign_instrument`) é verificada no caso de uso e em teste. Divergência de versão responde 409 `catalog_version_mismatch`.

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
Resposta de item (ex-`resposta`, PRD §9: sessão, item, valor, data e hora). Só existe para itens com `storage_target = 'ANSWER'`. Cl. **SAUDE** · Ret. R-SAUDE · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| assessment_part_id | uuid | NN | — | FK `(assessment_part_id, tenant_id, instrument_version_id)` → assessment_part |
| instrument_version_id | uuid | NN | — | — |
| item_id | uuid | NN | — | FK `(item_id, instrument_version_id, response_type, storage_target)` → item (SQL-M02) |
| response_type | text | NN | — | cópia do item, garantida pela FK |
| storage_target | text | NN | 'ANSWER' | `CHECK (storage_target = 'ANSWER')`. Com a FK, impede gravar CPF, telefone ou contexto ocupacional como resposta de saúde |
| answer_state | text | NN | — | `CHECK IN ('ANSWERED','SKIPPED','DECLINED','NOT_APPLICABLE','NOT_ASKED')` (corrige SQL2-16) |
| value_numeric | numeric(8,2) | N | — | — |
| value_boolean | boolean | N | — | — |
| value_time | time | N | — | em `TIME_RANGE`: horário de dormir |
| value_time_end | time | N | — | em `TIME_RANGE`: horário de acordar. `CHECK (value_time_end IS NULL OR value_time IS DISTINCT FROM value_time_end)` (cruzar a meia-noite é válido) |
| value_text | text | N | — | ≤ 1000 (OQ-DB-10) |
| answered_at | timestamptz | N | — | NN se ANSWERED |
| source_channel | text | NN | — | `CHECK IN ('WEB','WHATSAPP','SYSTEM')` (SYSTEM = materialização de NOT_ASKED e NOT_APPLICABLE) |
| revision | smallint | NN | 1 | incrementa em correção (PUT idempotente do módulo) |
| [ts] | | | | |

CHECKs: `ck_answer_empty_unless_answered` (se ≠ ANSWERED, todas as colunas `value_*` são nulas) e `ck_answer_type_columns` (por `response_type`, só a coluna correspondente pode ser não nula e, se ANSWERED, é obrigatória). INTEGER e DECIMAL usam `value_numeric`, BOOLEAN usa `value_boolean`, TIME usa `value_time`, TIME_RANGE usa `value_time` **e** `value_time_end` (Q07 e Q08, corrige SQL2-11), TEXT usa `value_text` e os tipos *_CHOICE não usam coluna (usam `answer_option`). Faixa min/max, passo de horário (`time_step_minutes`) e exclusividade ficam num constraint trigger diferido.
Chaves: `uq_answer_part_item (assessment_part_id, item_id)` (gravação idempotente), `uq_answer_id_item (id, item_id)` (alvo de `answer_option`), `uq_answer_id_tenant` (alvo de `safety`). Índices: a unique cobre a leitura por sessão, e `ix_answer_item (item_id) WHERE answer_state = 'ANSWERED'` atende ao job de agregação por item.

### assessment.answer_option
Opções escolhidas (ex-`resposta_opcao`). Cl. SAUDE · Ret. R-SAUDE · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| answer_id | uuid | NN | — | PK¹, FK `(answer_id, item_id)` → answer |
| option_id | uuid | NN | — | PK², FK `(option_id, item_id)` → item_option |
| item_id | uuid | NN | — | — |
| tenant_id | uuid | NN | — | — |
| free_text | text | N | — | ≤ 500. Texto de "Outros (informar)" em Q22. Nunca vai a agregados nem ao LLM (CONF-31, RS-15) |

Índices: `ix_answer_option_option (option_id)` (agregação por opção). Constraint trigger diferido `assessment.check_answer_options()`: `SINGLE_CHOICE` tem 1 linha, opção `exclusive` fica sozinha (SQL2-19), total ≤ `max_selections`, a resposta precisa estar ANSWERED e `free_text` é não nulo se e somente se `requires_text`, com tamanho ≤ `max_text_length` da opção.

### assessment.score
Escore calculado no caso de uso a partir dos itens (substitui `epworth_total`, corrige SQL2-13). **Append-only.** Cl. SAUDE · Ret. R-SAUDE · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| assessment_part_id | uuid | NN | — | FK `(assessment_part_id, tenant_id, instrument_version_id)` → assessment_part |
| instrument_version_id | uuid | NN | — | — |
| scoring_rule_id | uuid | NN | — | FK → `assessment.scoring_rule` (a regra precisa pertencer à mesma versão, verificado no caso de uso e em teste) |
| status | text | NN | — | `CHECK IN ('COMPUTED','INCOMPLETE')` |
| value | numeric(6,2) | N | — | `CHECK ((status = 'COMPUTED') = (value IS NOT NULL))`. ESS: 0 a 24 (validado contra `min_value` e `max_value` da regra) |
| items_valid | smallint | NN | — | — |
| items_expected | smallint | NN | — | `CHECK (status <> 'COMPUTED' OR items_valid = items_expected)` (SQL-C04) |
| computed_at | timestamptz | NN | now() | — |

Índices: `ix_score_part_latest (assessment_part_id, scoring_rule_id, computed_at DESC)` (escore vigente). O resumo de conclusão exibe "X de 24". A faixa interpretativa não é armazenada (OQ-SCI-08).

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
Ex-`resposta_checkin`. Cl. **SAUDE** · Ret. R-SAUDE · RLS sim. Colunas idênticas a `assessment.answer`, sem `storage_target` (check-ins não gravam identificação nem contexto ocupacional) e trocando: `checkin_id` (FK `(checkin_id, tenant_id, catalog_version_id)` → checkin) e `catalog_version_id` (FK `(item_id, catalog_version_id, response_type)` → `checkin.item`). Mesmos CHECKs. Chaves: `uq (checkin_id, item_id)`, `uq (id, item_id)`, `uq (id, tenant_id)`.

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
| source | text | NN | — | `CHECK IN ('ASSESSMENT','CHECKIN','BOT_REPORTED')`. Menção a autolesão relatada pelo bot entra como `BOT_REPORTED` e aciona o protocolo com CVV 188 e SAMU 192 (RS-20, OQ-SCI-09) |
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
| orientation_code | varchar(40) | NN | — | orientação aprovada (ex.: `CVV_188`, `SAMU_192`, `PROCURAR_SERVICO_SAUDE`). Os encaminhamentos apenas orientam o participante (CONF-27) |
| reason_code | varchar(40) | NN | — | motivo (código, sem texto livre) |
| status | text | NN | 'SUGGESTED' | `CHECK IN ('SUGGESTED','ACKNOWLEDGED','SCHEDULED','COMPLETED','DECLINED','CLOSED')` |
| assigned_professional_user_id | uuid | N | — | FK → `iam.user_account` |
| closed_at | timestamptz | N | — | — |
| [ts] | | | | |

Índices: `ix_referral_event (safety_event_id)`; `ix_referral_professional_open (assigned_professional_user_id) WHERE status NOT IN ('COMPLETED','DECLINED','CLOSED')`.

### safety.care_access_grant
Acesso individual temporário e justificado (RS-16). Fica desativado por feature flag enquanto o perfil assistencial estiver pendente (CONF-27). Cl. PESS · Ret. R-AUD · RLS sim.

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
| k_applied | smallint | NN | 10 | `CHECK (k_applied = 10)`. Registro do limiar fixo usado (ADR-0012) |
| rules_version | varchar(20) | NN | — | versão das regras de supressão |
| status | text | NN | 'RUNNING' | `CHECK IN ('RUNNING','SUCCEEDED','FAILED')` |
| started_at | timestamptz | NN | now() | — |
| finished_at | timestamptz | N | — | — |

Chaves: `uq_computation_run_id_tenant`.

### insights.aggregate_indicator
Indicador pré-computado com supressão (ex-`indicador_agregado`, ADR-0009, PRD §9: campanha, período, população elegível, estatística permitida). A célula abaixo do limiar **é gravada como suprimida** e não rejeitada (corrige SQL2-10). Cl. NEG (agregado, `n_exact` e `eligible_n` restritos) · Ret. R-AGG · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| campaign_id | uuid | NN | — | FK `(campaign_id, tenant_id)` → campaign (SQL-A04, SQL2-15) |
| computation_run_id | uuid | NN | — | FK `(computation_run_id, tenant_id)` → computation_run |
| indicator_code | varchar(60) | NN | — | FK → indicator_definition (estatística permitida em `aggregation`) |
| period_type | text | NN | — | `CHECK IN ('WEEK','CYCLE')` |
| period_start, period_end | date | NN | — | — |
| segment_type | text | NN | 'ALL' | `CHECK IN ('ALL','DEPARTMENT')` |
| department_id | uuid | N | — | FK `(department_id, tenant_id)` → department, `CHECK ((segment_type = 'DEPARTMENT') = (department_id IS NOT NULL))` |
| value | numeric(12,4) | N | — | — |
| n_reported | integer | N | — | arredondado em base 5 |
| n_exact | integer | NN | — | **sem grant** para `integra_readonly_agg` (OQ-DB-09) |
| eligible_n | integer | NN | — | população elegível do recorte, `>= n_exact`, sem grant para `integra_readonly_agg` |
| suppression | text | NN | — | `CHECK IN ('NONE','PRIMARY','COMPLEMENTARY')` |
| suppression_reason | varchar(40) | N | — | `CHECK ((suppression = 'NONE') = (suppression_reason IS NULL))`. Ex.: `BELOW_K`, `DIFFERENCING`, `T0_T1_COHORT_BELOW_K` |
| k_applied | smallint | NN | 10 | `CHECK (k_applied = 10)` |
| computed_at | timestamptz | NN | now() | — |

CHECKs: `suppression = 'NONE'` ⇒ `n_exact >= k_applied AND value IS NOT NULL AND n_reported IS NOT NULL`. `suppression <> 'NONE'` ⇒ `value IS NULL AND n_reported IS NULL` (SQL-A08: a supressão complementar é calculada no job). Chaves: `uq_aggregate_indicator (campaign_id, indicator_code, period_type, period_start, segment_type, department_id) NULLS NOT DISTINCT`. A unique cobre a leitura do painel (`campaign_id` + período). Cada célula suprimida gera o evento de analytics `aggregate_suppressed`. A tentativa de recorte menor que 10 feita pela empresa é bloqueada e registrada em `audit.access_event` (`aggregate_scope_blocked`).
View `insights.v_company_indicator` (`security_invoker`, `security_barrier`): sem `n_exact` e `eligible_n`, apenas o último `computation_run` `SUCCEEDED`. É a única concessão de `integra_readonly_agg`. O acesso pela API ainda exige compromisso vigente (`org.v_commitment_current`).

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
Interação IA (PRD §9: tipo, contexto autorizado, regra acionada, resultado), registrada **sem conteúdo** (CA-8.2.3, RS-15). Cl. PESS · Ret. R-ANL · RLS sim.

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| tenant_id | uuid | NN | — | — |
| participant_id | uuid | NN | — | FK composta → participant |
| service_client_id | uuid | NN | — | FK → `iam.service_client` |
| interaction_type | varchar(40) | NN | — | código do OpenAPI, inclui `keyword_command` (MEUS DADOS, PAUSAR, SAIR) |
| context_code | varchar(40) | NN | — | contexto autorizado |
| rule_code | varchar(60) | N | — | regra ou proibição aplicada |
| outcome | text | NN | — | `CHECK IN ('APPROVED_CONTENT','REDIRECTED','REFUSED_OUT_OF_SCOPE','ESCALATED_SAFETY','FALLBACK','KEYWORD_HANDLED')` |
| correlation_id | uuid | N | — | — |
| occurred_at | timestamptz | NN | — | — |
| [c] | | | | |

Índices: `ix_ai_interaction_tenant_time (tenant_id, occurred_at)` (relatórios de conformidade).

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

### audit.access_event
Evento de acesso (PRD §9: perfil, campanha, recorte solicitado, resultado, data e hora, motivo). Registra acessos permitidos e bloqueados a painéis, agregados e dados individuais, inclusive tentativas de acesso individual pela empresa (Termo de Compromisso, cláusulas 4 a 6). **Append-only.** Corrige SQL2-08. Cl. PESS (ator, sem conteúdo) · Ret. R-AUD · RLS sim/plat. (INSERT com `tenant_id` nulo permitido em escopo plataforma).

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| occurred_at | timestamptz | NN | now() | — |
| tenant_id | uuid | N | — | — |
| campaign_id | uuid | N | — | sem FK (a trilha sobrevive ao expurgo do restante) |
| actor_type | text | NN | — | `CHECK IN ('USER','SERVICE_CLIENT','PARTICIPANT_WEB','SYSTEM')` |
| actor_id | uuid | N | — | — |
| actor_profile | text | NN | — | `CHECK IN ('PARTICIPANT','COMPANY','SCIENTIFIC_ADMIN','DPO_TECH_ADMIN','CARE')` (4 perfis do Termo. `CARE` fica atrás de feature flag, CONF-27) |
| resource_kind | text | NN | — | `CHECK IN ('COMPANY_PANEL','AGGREGATE','INDIVIDUAL_DATA','AUDIT_TRAIL','EXPORT')` |
| requested_scope | jsonb | NN | '{}' | recorte solicitado (período, tipo de segmento, `department_id`, indicador). Allowlist de chaves, sem dado pessoal |
| subject_participant_id | uuid | N | — | participante cujo dado foi acessado, quando houver. Permite atender ao histórico de acessos (DSR `ACCESS_HISTORY`) |
| result | text | NN | — | `CHECK IN ('ALLOWED','BLOCKED')` |
| reason_code | varchar(60) | N | — | `CHECK (result = 'ALLOWED' OR reason_code IS NOT NULL)`. Ex.: `commitment_required`, `aggregate_scope_blocked`, `individual_access_attempted` |
| correlation_id | uuid | N | — | — |

Índices: `ix_access_event_tenant_time (tenant_id, occurred_at)`, `ix_access_event_blocked (tenant_id, occurred_at) WHERE result = 'BLOCKED'` (relatório ao DPO da controladora), `ix_access_event_subject (subject_participant_id, occurred_at) WHERE subject_participant_id IS NOT NULL`.

### audit.analytics_event
Eventos de produto da seção 10 do PRD 2.3 (RNF-07). Cl. PESS (pseudônimo) · Ret. R-ANL · RLS sim/plat. (eventos do cadastro ocorrem antes do tenant).

| Coluna | Tipo | Null | Default | Restrição |
|---|---|---|---|---|
| id | uuid (v7) | NN | — | PK |
| source_event_id | uuid | NN | — | UNIQUE (id do outbox, dedupe) |
| tenant_id | uuid | N | — | nulo só nos eventos `company_registration_*` anteriores ao envio |
| campaign_id | uuid | N | — | FK `(campaign_id, tenant_id)` → campaign |
| participant_id | uuid | N | — | FK composta → participant |
| event_name | text | NN | — | `CHECK IN` com os 32 nomes da seção 10: 9 mantidos do v1 (`scan_started`, `scan_completed`, `checkin_completed`, `content_viewed`, `experiment_started`, `experiment_logged`, `experiment_finished`, `reminder_disabled`, `reassessment_completed`), 17 da versão 2.0 (`consent_started`, `consent_step_viewed`, `consent_completed`, `consent_revoked`, `company_registration_started`, `company_registration_step_completed`, `company_registration_draft_restored`, `company_registration_submitted`, `sector_sum_mismatch`, `t0_started`, `t0_module_completed`, `t0_resumed`, `t0_completed`, `ess_completed`, `keyword_command_received`, `safety_protocol_triggered`, `aggregate_suppressed`) e 6 da versão 2.2 (`commitment_signed`, `commitment_declined`, `panel_access_blocked`, `aggregate_scope_blocked`, `individual_access_attempted`, `individual_access_sanctioned`) |
| properties | jsonb | NN | '{}' | só códigos e ids, sem texto livre |
| occurred_at | timestamptz | NN | — | — |

CHECK `ck_analytics_subject`: os eventos do participante (`scan_*`, `checkin_*`, `content_viewed`, `experiment_*`, `reminder_disabled`, `reassessment_completed`, `consent_completed`, `consent_revoked`, `t0_*`, `ess_completed`, `keyword_command_received`, `safety_protocol_triggered`) exigem `participant_id` e `campaign_id`. `consent_started` e `consent_step_viewed` ocorrem antes do participante existir e levam só `campaign_id`. Os eventos `company_registration_*` e `sector_sum_mismatch` não têm participante. Índices: `ix_analytics_campaign_event (campaign_id, event_name, occurred_at)` (funil e adesão).

---


## 16. Matriz de grants (resumo)

| Objeto | integra_app | integra_identity | integra_safety | integra_readonly_agg |
|---|---|---|---|---|
| `iam.*`, `org.*`, `campaign.*`, `participant.*`, `privacy.*`, `assessment.*`, `checkin.*`, `content.*`, `experiment.*`, `insights.*` (tabelas), `integration.*`, `audit.*` | SELECT/INSERT/UPDATE (DELETE só onde há caso de uso explícito, nunca em append-only) | — | SELECT em `participant.participant`, `campaign.enrollment`, `iam.user_account` (id, display_name) | — |
| tabelas append-only (`privacy.consent_event`, `privacy.consent_step_view`, `privacy.consent_receipt`, `org.contract_acceptance`, `org.commitment_signature_event`, `participant.status_history`, `assessment.score`, `audit.*`) | SELECT/INSERT | — | — | — |
| catálogos globais | SELECT (escrita só pelos casos de uso de administração de catálogo) | — | SELECT `safety.rule` | — |
| `identity.*` | **nenhum** | SELECT/INSERT/UPDATE/DELETE | — | — |
| `safety.*` (runtime) | **nenhum** | — | SELECT/INSERT/UPDATE | — |
| `identity.resolve_contact()`, `identity.match_cpf()` | — | EXECUTE | — | — |
| `integration.resolve_participant_ref()`, `campaign.resolve_invite()`, `campaign.resolve_form_link()`, `campaign.resolve_link_session()` | EXECUTE | — | — | — |
| `insights.v_company_indicator` | SELECT | — | — | SELECT (única) |

Colunas sem grant para nenhum papel de leitura da empresa: `insights.aggregate_indicator.n_exact` e `eligible_n`. Expurgo de R-TEC e R-DRAFT: job de manutenção como `integra_owner`, auditado.

## 17. Contagem

87 tabelas: iam 6 · org 15 · campaign 6 · participant 5 · identity 2 · privacy 9 · assessment 14 · checkin 7 · content 5 · experiment 3 · safety 4 · insights 3 · integration 5 · audit 3. Views: `privacy.v_consent_current`, `org.v_commitment_current`, `insights.v_company_indicator`.

Diferença para a 0.1.0 (75 tabelas, 2 views): entram `org.registration_invite`, `org.registration_session`, `org.registration_draft`, `org.commitment_signature_event`, `campaign.form_link`, `campaign.link_session`, `privacy.notice_step`, `privacy.consent_step_view`, `privacy.consent_receipt`, `assessment.scoring_rule`, `assessment.assessment_session` e `audit.access_event`. `campaign.invitation` é substituída por `campaign.invite`. Entra a view `org.v_commitment_current`.

## 18. Catálogo T0 v9 (seed proposto, bloqueado até aprovação científica)

Fonte: PRD 2.3 §6.3. Dois instrumentos compõem a sessão do T0: `SCAN_T0` versão `9.0` (módulos M0 a M3) e `ESS` versão `1.0` (módulo M4, licença `PENDING`, OQ-SCI-01). Todos os itens têm `required = true` e `allows_decline = false`. Os rótulos abaixo são os do PRD. Os códigos de opção são propostos e independentes do rótulo (CONF-14). O seed só é carregado depois da aprovação científica registrada (TDD-001 §17.2). Itens marcados como pendentes não entram na versão publicada até a decisão citada.

| Item | Mód. | Pergunta | Tipo · destino | Opções (`code` = rótulo) | Pendência |
|---|---|---|---|---|---|
| Q01 | M0 | Gênero | SINGLE_CHOICE · ANSWER | `FEMALE` = Feminino, `MALE` = Masculino, `NON_BINARY` = Não binário, `OTHER` = Outro, `PREFER_NOT_TO_SAY` = Prefiro não informar | Fora do seed até CONF-24, OQ-LGPD-20 e OQ-SCI-03 |
| Q02 | M0 | Faixa etária | SINGLE_CHOICE · PARTICIPANT_PROFILE (`age_band`) | `UNDER_18` = Menos de 18 anos, `AGE_18_24` = 18 a 24, `AGE_25_34` = 25 a 34, `AGE_35_44` = 35 a 44, `AGE_45_54` = 45 a 54, `AGE_55_64` = 55 a 64, `AGE_65_PLUS` = 65 anos ou mais | `UNDER_18` com `eligibility_effect` a definir (CONF-26, OQ-LGPD-20). Nunca é gravada em `participant` |
| Q03 | M0 | CPF do participante | CPF · IDENTITY_VAULT (`cpf`) | 11 dígitos com DV, exibido como `***.999.999-**` | CONF-23: o CPF vem do Termo e o T0 apenas o exibe mascarado |
| Q04 | M0 | Telefone celular (WhatsApp) | PHONE · IDENTITY_VAULT (`phone`) | 10 ou 11 dígitos, exibido como `**99-**99` | CONF-23, CONF-36 |
| Q05 | M0 | Turno de trabalho habitual | MULTI_CHOICE · PARTICIPANT_PROFILE (`work_shifts`) | `MORNING` = Manhã, `AFTERNOON` = Tarde, `NIGHT` = Noite | CONF-29, OQ-SCI-07 (madrugada, 12x36, turno variável) |
| Q06 | M0 | Horário preferido para responder mensagens | MULTI_CHOICE · PARTICIPANT_PROFILE (`preferred_contact_periods`) | `MORNING` = Manhã (6h–12h), `AFTERNOON` = Tarde (12h–18h), `EVENING` = Noite (18h–22h), `ANY` = Indiferente (`exclusive`) | CONF-30 resolvido: "Indiferente" é exclusivo |
| Q07 | M1 | Horário de dormir e acordar em dias úteis | TIME_RANGE · ANSWER, `time_step_minutes = 30` | `value_time` = dormir, `value_time_end` = acordar | — |
| Q08 | M1 | Horário de dormir e acordar no fim de semana | TIME_RANGE · ANSWER | `value_time` = dormir, `value_time_end` = acordar | O PRD não fixa o passo do seletor (o catálogo aprovado define) |
| Q09 | M1 | Tempo médio para adormecer | SINGLE_CHOICE · ANSWER | `LT_15_MIN` = Menos de 15 minutos, `MIN_15_30` = De 15 a 30 minutos, `MIN_30_60` = De 30 a 60 minutos, `GT_1_H` = Mais de 1 hora | — |
| Q10 | M1 | Frequência de despertares noturnos | SINGLE_CHOICE · ANSWER | `NEVER` = Nunca, `W_1_2` = 1 a 2 vezes por semana, `W_3_4` = 3 a 4 vezes por semana, `NEARLY_NIGHTLY` = Quase todas as noites | — |
| Q11 | M1 | Horário da última cafeína do dia | SINGLE_CHOICE · ANSWER | `NONE` = Não consumo, `BEFORE_12H` = Antes das 12h, `H12_18` = Entre 12h e 18h, `AFTER_18H` = Após 18h, `AFTER_20H` = Após 20h | CONF-33, OQ-SCI-07 (opções sobrepostas) |
| Q12 | M1 | Doses de cafeína por dia | SINGLE_CHOICE · ANSWER | `NONE` = Nenhuma, `D_1_2` = 1 a 2, `D_3_4` = 3 a 4, `D_5_PLUS` = 5 ou mais | — |
| Q13 | M1 | Tempo de telas antes de se preparar para dormir | SINGLE_CHOICE · ANSWER | `LT_30_MIN` = Menos de 30 minutos, `MIN_30_60` = De 30 a 60 minutos, `H_1_2` = De 1 a 2 horas, `GT_2_H` = Mais de 2 horas | — |
| Q14 | M2 | Avaliação da qualidade do sono | SINGLE_CHOICE · ANSWER | `GOOD` = Boa, `FAIR` = Razoável, `POOR` = Ruim | — |
| Q15 | M2 | Sensação ao acordar | SINGLE_CHOICE · ANSWER | `RESTED` = Descansado, `SLIGHTLY_TIRED` = Um pouco cansado, `VERY_TIRED` = Muito cansado | — |
| Q16 | M2 | Manhãs com sensação de descanso na última semana | SINGLE_CHOICE · ANSWER | `NONE` = Nenhuma, `M_1_2` = 1 a 2 manhãs, `M_3_4` = 3 a 4 manhãs, `M_5_PLUS` = 5 ou mais manhãs | — |
| Q17 | M2 | Estado de humor predominante | SINGLE_CHOICE · ANSWER | `WELL_DISPOSED` = Bem-disposto, `CALM` = Tranquilo, `IRRITABLE` = Irritado, `DISCOURAGED` = Desanimado | — |
| Q18 | M2 | Clareza mental e concentração no trabalho | SINGLE_CHOICE · ANSWER | `GOOD` = Boa, `FLUCTUATING` = Oscilando, `DIFFICULT` = Difícil | — |
| Q19 | M3 | Despertar precoce com dificuldade de voltar a dormir | SINGLE_CHOICE · ANSWER | `NEVER` = Nunca, `SOMETIMES` = Às vezes, `OFTEN` = Frequentemente, `ALWAYS` = Sempre | — |
| Q20 | M3 | Luminosidade do ambiente de dormir | SINGLE_CHOICE · ANSWER | `ADEQUATE` = Adequada, `SLIGHTLY_BRIGHT` = Um pouco clara, `VERY_BRIGHT` = Muito clara | — |
| Q21 | M3 | Ruído do ambiente de dormir | SINGLE_CHOICE · ANSWER | `QUIET` = Silencioso, `MODERATE_NOISE` = Ruído moderado, `VERY_NOISY` = Muito ruidoso | — |
| Q22 | M3 | Condições aplicáveis à rotina | MULTI_CHOICE · ANSWER | `SMALL_CHILDREN` = Filhos pequenos, `FAMILY_CARE` = Cuidado de familiares, `NIGHT_SHIFT_WORK` = Trabalho em turno noturno, `MULTIPLE_JOBS` = Duas ou mais jornadas, `MEDICATION_USE` = Faço uso de medicações, `OTHER` = Outros (informar) (`requires_text`, `max_text_length` ≤ 500), `NONE` = Nenhuma das opções (`exclusive`) | CONF-31 (texto livre e medicações no RIPD), OQ-DB-10 (limite do texto). Sobreposição com Q05 em CONF-29 |
| Q23 | M3 | Pensamentos recorrentes ou dificuldade de desconectar do trabalho antes de dormir | SINGLE_CHOICE · ANSWER | `NEVER` = Nunca, `SOMETIMES` = Às vezes, `OFTEN` = Frequentemente, `ALWAYS` = Sempre | — |
| Q24 | M3 | Relato de ronco intenso | SINGLE_CHOICE · ANSWER | `NO` = Não, `DONT_KNOW` = Não sei, `YES_OCCASIONALLY` = Sim ocasionalmente, `YES_FREQUENTLY` = Sim frequentemente | Gatilho de segurança em OQ-SCI-09 |
| Q25 | M3 | Pausas respiratórias observadas ou despertar com sufocamento ou engasgo | SINGLE_CHOICE · ANSWER | `NO` = Não, `DONT_KNOW` = Não sei, `YES` = Sim | Gatilho de segurança em OQ-SCI-09 |
| ESS-01 a ESS-08 | M4 | Sentado lendo · Assistindo televisão · Sentado, inativo, em local público · Como passageiro em veículo por uma hora, sem parar · Deitado para descansar à tarde, quando as circunstâncias permitem · Sentado conversando com alguém · Sentado tranquilamente após o almoço, sem álcool · Em veículo parado temporariamente no trânsito | SINGLE_CHOICE · ANSWER | `C0` = Nenhuma chance (0), `C1` = Pequena chance (1), `C2` = Chance moderada (2), `C3` = Grande chance (3) | Licença e texto validado em OQ-SCI-01. ESS-04 e ESS-08 como gatilhos em OQ-SCI-09. Faixas em OQ-SCI-08 |

Regra de pontuação `ESS_TOTAL` versão 1: `SUM_OPTION_VALUES` de ESS-01 a ESS-08, de 0 a 24, sem soma parcial. Os módulos M1 a M4 são validados e gravados inteiros (`PUT …/modules/{module_code}`). Os itens de M0 com destino `PARTICIPANT_PROFILE` e `IDENTITY_VAULT` são gravados pelos módulos Participants e Identity, nunca em `assessment.answer`.
