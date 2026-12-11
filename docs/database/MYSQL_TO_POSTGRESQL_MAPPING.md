# Mapeamento MySQL 8 → PostgreSQL 18

Versão 0.2.0 · IN_REVIEW · 2026-12-11 · Origem: `Doc/Rascunho/codigo-gerado (mysql8).sql` (linhas citadas como l. N) e, na §6, o rascunho `Doc/Rascunho/V2/codigo-gerado_postgree.sql`. Destino: `POSTGRESQL_DESIGN.md`. Justificativas: `TDD-001`. Achados: `docs/audit/SQL_DER_REVIEW.md`. Não há dados a transferir: o mapeamento orienta o redesenho.

## 1. Conversões de tipo e construção (regras gerais)

| MySQL | PostgreSQL | Regra / achado |
|---|---|---|
| `CHAR(36) DEFAULT (UUID())` | `uuid` sem DEFAULT, gerado na aplicação (v4 exposto, v7 interno) | SQL-B01 (UUID v1 vaza MAC/tempo) |
| `DATETIME(3)` "em UTC" | `timestamptz` (servidor `timezone=UTC`) | precisão µs, fuso explícito |
| `DATE` | `date` | — |
| `TIME` | `time` (horário de parede) + fuso IANA do participante/campanha | SQL-M10 |
| `TINYINT(1)` | `boolean` | — |
| `TINYINT/SMALLINT/INT UNSIGNED` | `smallint`/`integer` + `CHECK (col >= 0)` ou faixa | PG não tem UNSIGNED |
| `DECIMAL(p,s)` | `numeric(p,s)` | — |
| `VARCHAR(n)` | `text` + `CHECK (char_length(col) <= n)` (regras de negócio) ou `varchar(n)` (códigos) | — |
| `TEXT` | `text` | — |
| `VARBINARY(255)` (cifrado) | `bytea` (nonce‖ciphertext‖tag) | ADR-0006 |
| `CHAR(64)` hex de hash | `bytea` de 32 bytes | metade do espaço, comparação binária |
| `ENUM(...)` | `text + CHECK IN (...)` (estado/semântica) **ou** tabela lookup + FK (lista editável), nunca `ENUM` nativo | TDD-001 §5.7 |
| `CHECK (col REGEXP '...')` | `CHECK (col ~ '...')` (POSIX), `\\+` → `\+`, e `[[:space:]]` é aceito | regex de e-mail/site reduzidas a sanidade (SQL-B03) |
| `ON UPDATE CURRENT_TIMESTAMP(3)` | trigger `app.touch_updated_at()` BEFORE UPDATE (+ ORM `onupdate`) | defesa contra SQL fora do ORM |
| coluna gerada `IF(vigencia_fim IS NULL, codigo, NULL)` + UNIQUE | índice único **parcial** `WHERE status = 'PUBLISHED'` | l. 266–270 |
| `UNIQUE (a, b)` com `NULL` | `UNIQUE ... NULLS NOT DISTINCT` quando nulo deve colidir (PG15+) | — |
| `ON DELETE CASCADE` | `ON DELETE RESTRICT` (salvo `iam.session`) | SQL-A07 |
| `ON DELETE SET NULL` com FK composta | `RESTRICT` (setor arquivado, não removido) | evitaria anular `tenant_id` |
| `ENGINE=InnoDB … COLLATE utf8mb4_0900_ai_ci` | banco UTF8, com collation ICU `app.ci_ai` só onde unicidade deve ignorar caixa/acento | SQL-B02 |
| `SIGNAL SQLSTATE '45000'` | `RAISE EXCEPTION … USING ERRCODE = 'P0001'` (quando trigger é mantido) | — |
| `SET time_zone='+00:00'` | `ALTER DATABASE integra SET timezone = 'UTC'` | — |
| `COMMENT '...'` | `COMMENT ON COLUMN` (gerado pela migration) | — |
| `SELECT` de verificação no DDL (§11) | script `verify_schema` separado | SQL-B05 |

## 2. Tabela a tabela, coluna a coluna

Legenda da coluna "Achado": ID resolvido em `SQL_DER_REVIEW.md` ou CONF/OQ relacionada. "—" = conversão mecânica.

Nota da versão 0.2.0: as seções 2 a 5 descrevem o mapeamento feito na 0.1.0 a partir do MySQL. Quando o destino mudou com o PRD 2.3, vale `POSTGRESQL_DESIGN.md` 0.2.0 e a §6. As mudanças que afetam este trecho são: `k_threshold` removido (limiar fixo 10), `display_name_ct` e `email_ct` removidos do cofre (o nome não é coletado), `campaign.invitation` substituída por `campaign.invite` e `resolve_invitation` substituída por `resolve_invite`, `resolve_form_link` e `resolve_link_session`.

### 2.1 `empresa` (l. 14–41) → `org.company` (+ `org.pilot_context`, lookups)

| Coluna MySQL | Tipo | Destino | Tipo PG | Achado / nota |
|---|---|---|---|---|
| id_empresa | CHAR(36) | org.company.id | uuid v7 | SQL-B01 |
| cnpj | CHAR(14) + REGEXP | cnpj | char(14) `~ '^[0-9]{14}$'` | DV na aplicação |
| razao_social | VARCHAR(200) | legal_name | text ≤200 | — |
| nome_fantasia | VARCHAR(200) | trade_name | text ≤200 | — |
| cnae_principal | VARCHAR(10) | cnae_code | char(7) `^[0-9]{7}$` | normalizado (sem pontuação) |
| setor | VARCHAR(120) | activity_sector_code | FK `org.activity_sector` | lookup (protótipo: 10 valores) |
| porte | ENUM | size_code | FK `org.company_size` | ENUM → lookup |
| site | VARCHAR(255) + REGEXP | website_url | text `~ '^https?://'` | SQL-B03 |
| telefone_e164 | VARCHAR(20) + REGEXP | phone_e164 | `app.e164` | telefone corporativo |
| endereco | VARCHAR(400) | postal_code, street, street_number, address_complement, district, municipality_ibge, state_uf | estruturado | PROTOTYPES_REVIEW §4.1 |
| total_colaboradores | INT UNSIGNED, CHECK ≥1 | total_employees | integer `> 0` | — |
| inicio_previsto | DATE | org.pilot_context.planned_start_date | date | data real fica em `campaign.campaign.start_date` |
| duracao_dias | SMALLINT UNSIGNED DEFAULT 90 | org.pilot_context.planned_duration_days | smallint | SQL-M09 / CONF-03 (default 30 na campanha) |
| status | ENUM minúsculo | status | text CHECK (`PROSPECT`…`CLOSED`) | maiúsculas padronizadas |
| criado_em / atualizado_em | DATETIME(3), ON UPDATE | created_at / updated_at | timestamptz + trigger | — |
| — (novo) | — | timezone, row_version | `app.iana_tz`, integer | SQL-M10, lock otimista |

### 2.2 `logo_empresa` (l. 43–61) → `org.company_logo`

| Coluna | Tipo | Destino | Tipo PG | Achado / nota |
|---|---|---|---|---|
| id_logo_empresa | CHAR(36) | id | uuid v7 | — |
| id_empresa | CHAR(36) UNIQUE, CASCADE | tenant_id | uuid FK RESTRICT, unique parcial `WHERE is_current` | SQL-A07, histórico preservado |
| storage_path | VARCHAR(500) | object_key | text ≤300 | chave opaca |
| mime_type | DEFAULT 'image/png', CHECK | mime_type | text CHECK sanidade | SQL-B04 (regra no serviço) |
| largura_px / altura_px | SMALLINT UNSIGNED, CHECK quadrada ≥512 | width_px / height_px | integer `> 0` | SQL-B04: 1:1 e ≥512 validados no upload (RS-11) |
| sha256 | CHAR(64) REGEXP | sha256 | bytea 32 | — |
| validada | TINYINT(1) | — (removida) | — | só se persiste logo validado |
| criado_em | DATETIME(3) | created_at | timestamptz | — |
| — (novo) | — | size_bytes, is_current, uploaded_by_user_id | — | auditoria |

### 2.3 `setor_empresa` (l. 63–75) → `org.department`

| Coluna | Tipo | Destino | Tipo PG | Achado / nota |
|---|---|---|---|---|
| id_setor_empresa | CHAR(36) | id | uuid v7 + `UNIQUE (id, tenant_id)` | SQL-A05 |
| id_empresa | FK CASCADE | tenant_id | uuid FK RESTRICT | SQL-A07 |
| nome | VARCHAR(120), UNIQUE (empresa, nome) ai_ci | name | text COLLATE `app.ci_ai`, unique parcial `WHERE archived_at IS NULL` | SQL-B02 |
| qtd_colaboradores | INT UNSIGNED | headcount | integer `>= 0` | soma: caso de uso (SQL-M08, OQ-DB-06) |
| criado_em | DATETIME(3) | created_at (+ updated_at, archived_at, row_version) | timestamptz | — |

### 2.4 `contato_empresa` (l. 77–94) → `org.company_contact`

| Coluna | Tipo | Destino | Tipo PG | Achado / nota |
|---|---|---|---|---|
| id_contato_empresa | CHAR(36) | id | uuid v7 + `UNIQUE (id, tenant_id)` | — |
| id_empresa | FK CASCADE | tenant_id | FK RESTRICT | SQL-A07 |
| papel | ENUM | role_code | text CHECK (`PILOT_OWNER`,`DPO`) | — |
| nome, cargo | VARCHAR | full_name, job_title | text | dado pessoal (base legal: OQ-LGPD-01) |
| email | VARCHAR(255) + REGEXP | email | text CHECK sanidade | SQL-B03 |
| telefone_e164 | VARCHAR(20) | phone_e164 | `app.e164` | — |
| criado_em | DATETIME(3) | created_at, updated_at | timestamptz | — |

### 2.5 `aceite_lgpd` (l. 96–110) → `org.contract_acceptance` + `org.contract_term_version`, e tipos do titular → `privacy.consent_event`

| Coluna | Tipo | Destino | Tipo PG | Achado / nota |
|---|---|---|---|---|
| id_aceite_lgpd | CHAR(36) | org.contract_acceptance.id | uuid v7 | — |
| id_empresa | FK CASCADE | tenant_id | FK RESTRICT, append-only | SQL-A07 |
| tipo `TRATAMENTO_DADOS`, `USO_MARCA`, `COMUNICACAO_COLABORADORES` | ENUM | contract_term_version.term_code (`DATA_PROCESSING_AGREEMENT`, `BRAND_USE`, `EMPLOYEE_COMMUNICATION`) | text CHECK | SQL-M12 |
| tipo `TERMO_PARTICIPACAO`, `CONTATO_WHATSAPP` | ENUM | **removidos** da empresa → `privacy.consent_event` do titular | — | CONF-13, SQL-M12 |
| versao_termo | VARCHAR(30) | term_version_id → contract_term_version(version_label, body_sha256) | uuid FK | texto aceito comprovável |
| aceito_em | DATETIME(3) | accepted_at | timestamptz | — |
| ip_origem, user_agent | VARCHAR | **removidos** | — | OQ-LGPD-06 (não guardar por padrão) |
| — (novo) | — | accepted_by_user_id, on_behalf_contact_id | uuid | quem aceitou |

### 2.6 `config_piloto` (l. 112–126) → `org.pilot_context`

| Coluna | Tipo | Destino | Tipo PG | Achado / nota |
|---|---|---|---|---|
| id_empresa (PK, CASCADE) | CHAR(36) | tenant_id (PK) | uuid FK RESTRICT | SQL-A07 |
| tem_programa_bemestar | TINYINT(1) | has_wellbeing_program | boolean | — |
| programa_bemestar_nome | VARCHAR(200) | wellbeing_program_name | text, com CHECK condicional mantido | — |
| restricao_whatsapp | TINYINT(1) | whatsapp_restricted | boolean | — |
| restricao_whatsapp_desc | VARCHAR(500) | whatsapp_restriction_desc | text, com CHECK condicional mantido | — |
| criado_em | DATETIME(3) | created_at, updated_at | timestamptz | — |
| — (novo) | — | other_channel_desc, planned_start_date, planned_duration_days | — | protótipo 1 |

### 2.7 `config_piloto_canal` (l. 128–134) → `org.pilot_channel` + `org.communication_channel`

| Coluna | Tipo | Destino | Tipo PG | Achado / nota |
|---|---|---|---|---|
| id_empresa (CASCADE) | CHAR(36) | tenant_id | FK → pilot_context, RESTRICT | SQL-A07 |
| canal | ENUM | channel_code | FK lookup `org.communication_channel` | `WHATSAPP` → `WHATSAPP_GROUP` (grupos internos) |

### 2.8 `ciclo_piloto` (l. 139–156) → `campaign.campaign` (+ `campaign.campaign_instrument`)

| Coluna | Tipo | Destino | Tipo PG | Achado / nota |
|---|---|---|---|---|
| id_ciclo_piloto | CHAR(36) | id | uuid v7 + `UNIQUE (id, tenant_id)` | mantém padrão positivo |
| id_empresa | FK CASCADE | tenant_id | FK RESTRICT | SQL-A07 |
| codigo | VARCHAR(40) UNIQUE (empresa) | code | varchar(40) | — |
| fase | VARCHAR(40) DEFAULT 'SONO' | program_phase | text CHECK (`SONO`) | — |
| inicio | DATE | start_date | date | — |
| duracao_dias | DEFAULT 90 | duration_days | smallint DEFAULT 30, 1–365 | SQL-M09, CONF-03 |
| — | — | end_date | date gerada (`start_date + duration_days`) | — |
| status | ENUM | status | text CHECK | — |
| criado_em | DATETIME(3) | created_at, updated_at, activated_at, closed_at | timestamptz | — |
| — (novo) | — | timezone, k_threshold, checkin_catalog_version_id | — | SQL-M10, SQL-A08, SQL-M05 |
| — (novo) | — | campaign.campaign_instrument | tabela | SQL-M02 (versão por timepoint) |

### 2.9 `colaborador` (l. 161–178) → `participant.participant` + `identity.contact_lookup` + `identity.participant_identity` + `integration.participant_ref`

| Coluna | Tipo | Destino | Tipo PG | Achado / nota |
|---|---|---|---|---|
| id_colaborador | CHAR(36) | participant.participant.id | uuid **v4** | ADR-0006 |
| id_empresa | FK RESTRICT | tenant_id | FK RESTRICT + `UNIQUE (id, tenant_id)` | — |
| cpf_hash | CHAR(64), UNIQUE global | identity.contact_lookup (kind `CPF`, hmac, hmac_key_version), **só se OQ-LGPD-03** | bytea 32, unique **por tenant** | SQL-C02, SQL-A01, CONF-04 |
| telefone_e164 | VARCHAR(20), UNIQUE global, em claro | identity.participant_identity.phone_ct + contact_lookup (kind `PHONE`) | bytea cifrado + HMAC | SQL-A02, SQL-A01 |
| status | ENUM (ativo, afastado, desligado, anonimizado) | participant.status (`ACTIVE`,`PAUSED`,`WITHDRAWN`,`ANONYMIZED`) + campaign.enrollment.status/end_reason | text CHECK | vínculo empregatício (afastado/desligado) → `enrollment.end_reason`. A pausa é do participante (RF-02) |
| criado_em | DATETIME(3) | created_at, updated_at | timestamptz | — |
| — (novo) | — | timezone, locale, adult_attested_at, row_version | — | SQL-M10, RS-17 |
| — (novo) | — | integration.participant_ref.ref | uuid v4 | ADR-0006 (bot não vê id interno) |

### 2.10 `colaborador_horario_pref` (l. 180–186) → `participant.contact_window` (+ `preference`, `reminder_setting`)

| Coluna | Tipo | Destino | Tipo PG | Achado / nota |
|---|---|---|---|---|
| id_colaborador (CASCADE) | CHAR(36) | participant_id + tenant_id | FK composta RESTRICT | SQL-A07 |
| horario | ENUM MANHA/TARDE/NOITE/INDIFERENTE | weekdays_mask, start_local, end_local | smallint, time, time | CONF-10, SQL-M14 (Q09 sai do catálogo) |
| — (novo) | — | participant.preference, participant.reminder_setting | tabelas | US1.2 (SQL-A09) |

### 2.11 `identificacao_pii` (l. 188–200) → `identity.participant_identity`

| Coluna | Tipo | Destino | Tipo PG | Achado / nota |
|---|---|---|---|---|
| id_colaborador (PK, CASCADE) | CHAR(36) | participant_id (PK) + tenant_id | FK composta RESTRICT | SQL-A07 |
| nome_exibicao | VARCHAR(200) **em claro** | display_name_ct | bytea cifrado | ADR-0006 |
| cpf_cifrado | VARBINARY NOT NULL | cpf_ct | bytea **NULL** | OQ-LGPD-03 |
| telefone_cifrado | VARBINARY | phone_ct | bytea | — |
| email_cifrado | VARBINARY | email_ct | bytea | — |
| — (novo) | — | wrapped_dek, kek_version | bytea, smallint | envelope encryption |
| criado_em / atualizado_em | DATETIME(3) ON UPDATE | created_at / updated_at | timestamptz + trigger | — |

### 2.12 `consentimento` (l. 202–218) → `privacy.consent_event` (+ `purpose`, `notice`, `notice_version`, `notice_version_purpose`, view `v_consent_current`)

| Coluna | Tipo | Destino | Tipo PG | Achado / nota |
|---|---|---|---|---|
| id_consentimento | CHAR(36) | id | uuid v7 | — |
| id_colaborador (CASCADE) | CHAR(36) | participant_id + tenant_id | FK composta RESTRICT | SQL-A07 |
| termo | ENUM | purpose_code (+ notice_version_id) | FK lookup / FK | ADR-0010 |
| versao_termo | VARCHAR(30) | notice_version_id → texto + `body_sha256` | uuid FK | prova do texto exibido |
| concedido | TINYINT(1) | decision `GRANTED`/`DENIED` | text CHECK | — |
| registrado_em | DATETIME(3) | recorded_at (+ client_occurred_at) | timestamptz | — |
| revogado_em (UPDATE) | DATETIME(3) | **novo evento** `decision = 'REVOKED'` | — | SQL-A06 (append-only, reconsentimento) |
| UNIQUE (colab, termo, versão) | — | removido | — | permite histórico |
| — (novo) | — | channel, source, evidence_ref, service_client_id, recorded_by_user_id | — | ADR-0010 |

### 2.13 `colaborador_ciclo` (l. 220–243) → `campaign.enrollment`

| Coluna | Tipo | Destino | Tipo PG | Achado / nota |
|---|---|---|---|---|
| id_colaborador_ciclo | CHAR(36) | id | uuid v7 + uniques `(id, tenant_id)` e `(id, tenant_id, participant_id, campaign_id)` | alvo de FKs de runtime |
| id_colaborador, id_empresa | FK composta CASCADE | participant_id, tenant_id | FK composta RESTRICT | SQL-A07 (padrão composto mantido) |
| id_ciclo_piloto | FK composta CASCADE | campaign_id | FK composta RESTRICT | — |
| id_setor_empresa | FK **simples**, SET NULL | department_id | FK **composta** `(department_id, tenant_id)` RESTRICT | SQL-A05 |
| matriculado_em | DATE | enrolled_at | timestamptz | — |
| desligado_em | DATE | ended_at + end_reason | timestamptz + text CHECK | — |
| — (novo) | — | status, activated_at | — | — |

### 2.14 `pergunta` (l. 248–277) → `assessment.instrument`, `instrument_version`, `module`, `item`, `display_rule`

| Coluna | Tipo | Destino | Tipo PG | Achado / nota |
|---|---|---|---|---|
| id_pergunta | CHAR(36) | item.id | uuid v7 | — |
| instrumento | VARCHAR(20) DEFAULT 'T0' | instrument.code + instrument_version | tabelas | SQL-M02 (T0/T1 = timepoint, não instrumento) |
| codigo | VARCHAR(15) | item.code (+ canônico `<instr>.<versão>.<código>`) e concept_code | varchar(30), varchar(60) | CONF-14 |
| etapa | TINYINT 1–10 | module (ordinal) | tabela | SQL-M11 |
| secao | VARCHAR(60) | module.title (ou módulo próprio) | text | DER desatualizado (§2 da auditoria) |
| ordem | SMALLINT | item.ordinal (por módulo) | smallint | — |
| texto, ajuda, nota | VARCHAR(500) | text, help_text, note | text ≤500 | ESS: texto só após OQ-SCI-01 (SQL-C04) |
| tipo | ENUM 8 valores | response_type | text CHECK (INTEGER, DECIMAL, TIME, TIME_RANGE, TEXT, BOOLEAN, SINGLE_CHOICE, MULTI_CHOICE) | NUMERO→INTEGER/DECIMAL, HORA→TIME, HORA2→TIME_RANGE, RADIO/LISTA→SINGLE_CHOICE, MULTI→MULTI_CHOICE |
| obrigatoria | DEFAULT 1 (forçado) | required (sem default) | boolean | SQL-M03 |
| condicional_de, condicional_valor | VARCHAR texto | assessment.display_rule (FK item/opção) | tabela | SQL-M03 |
| ativo, vigencia_inicio, vigencia_fim | TINYINT, DATE | instrument_version.status/published_at/retired_at | text CHECK, timestamptz | SQL-M04 |
| codigo_vigente (gerada) + UNIQUE | — | `uq_instrument_version_published … WHERE status='PUBLISHED'` | índice parcial | — |
| — (novo) | — | dimension_code, allows_decline, min/max_value, max_selections, max_text_length | — | CONF-07, RNF-03 |

### 2.15 `opcao_resposta` (l. 279–292) → `assessment.item_option`

| Coluna | Tipo | Destino | Tipo PG | Achado / nota |
|---|---|---|---|---|
| id_opcao_resposta | CHAR(36) | id + `UNIQUE (id, item_id)` | uuid v7 | padrão composto mantido |
| id_pergunta (CASCADE) | CHAR(36) | item_id + instrument_version_id | FK composta RESTRICT | SQL-A07 |
| rotulo | VARCHAR(200) | label | text | rótulo não é chave (CONF-14) |
| — (novo) | — | code | varchar(30) estável | CONF-14 |
| valor_numerico | DECIMAL(6,2) | numeric_value | numeric(6,2) | ESS 0–3 (SQL-C04) |
| ordem | SMALLINT | ordinal | smallint | — |
| exclusiva | TINYINT(1) | exclusive | boolean | aplicada por constraint trigger |

### 2.16 `avaliacao` (l. 297–325) → `assessment.assessment` + `assessment_part` + `module_progress` + `score`

| Coluna | Tipo | Destino | Tipo PG | Achado / nota |
|---|---|---|---|---|
| id_avaliacao | CHAR(36) | assessment.id | uuid v7 | — |
| id_colaborador, id_ciclo_piloto, id_empresa | FKs compostas CASCADE | enrollment_id (+ participant_id, campaign_id, tenant_id) | FK composta de 4 colunas RESTRICT | SQL-A07, SQL-M13 (via matrícula) |
| tipo | ENUM T0/T1/T2 | timepoint | text CHECK | — |
| status | ENUM | status (`IN_PROGRESS`,`COMPLETED`,`ABANDONED`,`EXPIRED`) | text CHECK | — |
| iniciada_em, concluida_em | DATETIME(3) | started_at, completed_at (+ last_activity_at, expires_at) | timestamptz | — |
| epworth_total | TINYINT 0–24 | assessment.score (`ESS_TOTAL`, status, items_valid) | tabela append-only | SQL-C04 |
| modulos_concluidos | TINYINT 0–5 | assessment.module_progress | tabela | SQL-M11 |
| — (novo) | — | assessment_part (instrument_version_id), channel | — | SQL-M02, CONF-01 |

### 2.17 `resposta` (l. 327–351) → `assessment.answer`

| Coluna | Tipo | Destino | Tipo PG | Achado / nota |
|---|---|---|---|---|
| id_resposta | CHAR(36) | id + uniques `(id, item_id)`, `(id, tenant_id)` | uuid v7 | — |
| id_avaliacao (CASCADE) | CHAR(36) | assessment_part_id + instrument_version_id + tenant_id | FK composta RESTRICT | SQL-A07, SQL-M02 |
| id_pergunta (RESTRICT) | CHAR(36) | item_id + response_type | FK composta `(item_id, instrument_version_id, response_type)` | SQL-M02 |
| valor_numero | DECIMAL(8,2) | value_numeric | numeric(8,2) | — |
| valor_hora / valor_hora2 | TIME | value_time / value_time_end | time, CHECK par completo | SQL-M07 |
| valor_texto | VARCHAR(1000) | value_text | text ≤1000 | **CPF/telefone nunca aqui** (SQL-C01), OQ-DB-10 |
| valor_booleano | TINYINT(1) | value_boolean | boolean | — |
| respondido_em | DATETIME(3) | answered_at (+ created_at, updated_at, revision) | timestamptz | — |
| CHECK "valor único ≤1" | — | `ck_answer_empty_unless_answered` + `ck_answer_type_columns` | CHECK | SQL-M01 (linha sem valor só com estado ≠ ANSWERED) |
| — (novo) | — | answer_state, source_channel, tenant_id | text CHECK | SQL-M01, RNF-03 |

### 2.18 `resposta_opcao` (l. 353–363) → `assessment.answer_option`

| Coluna | Tipo | Destino | Tipo PG | Achado / nota |
|---|---|---|---|---|
| id_resposta | CHAR(36) | answer_id | FK `(answer_id, item_id)` → answer, RESTRICT | SQL-A07 (era CASCADE) |
| id_opcao_resposta | CHAR(36) | option_id | FK `(option_id, item_id)` → item_option | padrão mantido |
| id_pergunta | CHAR(36) | item_id | uuid | — |
| — (novo) | — | tenant_id | uuid (RLS) | RS-04 |

### 2.19 `item_checkin` (l. 368–389) → `checkin.catalog_version` + `checkin.item` + `checkin.display_rule`

| Coluna | Tipo | Destino | Tipo PG | Achado / nota |
|---|---|---|---|---|
| id_item_checkin | CHAR(36) | item.id | uuid v7 | — |
| codigo | VARCHAR(30) UNIQUE global | code, UNIQUE por versão, concept_code | varchar | SQL-M05 |
| texto | VARCHAR(500) | text | text ≤500 | — |
| tipo | ENUM | response_type | text CHECK | mesmo mapeamento de §2.14 |
| cadencia | ENUM DIARIO_FIXO/ROTATIVO_DIA_SEMANA/SEMANAL/MENSAL | kind (`MORNING`,`DAYTIME`,`EVENING`,`WEEKLY`,`MONTHLY`) | text CHECK | PRD US3.1–3.3 |
| dia_semana | TINYINT 0–6 | weekday | smallint 0–6, só `DAYTIME` | — |
| ordem | SMALLINT | ordinal | smallint | — |
| obrigatorio | TINYINT(1) | required | boolean | — |
| ativo | TINYINT(1) | catalog_version.status | text CHECK | SQL-M05 |
| id_pergunta (SET NULL) | CHAR(36) | source_assessment_item_id | FK RESTRICT (catálogo imutável) | — |

### 2.20 `opcao_checkin` (l. 391–402) → `checkin.item_option`

| Coluna | Tipo | Destino | Tipo PG | Achado / nota |
|---|---|---|---|---|
| id_opcao_checkin | CHAR(36) | id + `UNIQUE (id, item_id)` | uuid v7 | — |
| id_item_checkin (CASCADE) | CHAR(36) | item_id + catalog_version_id | FK composta RESTRICT | SQL-A07 |
| rotulo | VARCHAR(200) | label + **code** | text, varchar(30) | CONF-14, CONF-08 |
| valor_numerico | SMALLINT | numeric_value | numeric(6,2) | — |
| ordem | SMALLINT | ordinal | smallint | — |
| — (novo) | — | exclusive | boolean | uniformidade |

### 2.21 `checkin` (l. 404–431) → `checkin.checkin`

| Coluna | Tipo | Destino | Tipo PG | Achado / nota |
|---|---|---|---|---|
| id_checkin | CHAR(36) | id + uniques `(id, tenant_id)`, `(id, tenant_id, catalog_version_id)` | uuid v7 | — |
| id_colaborador, id_ciclo_piloto, id_empresa | FKs compostas CASCADE | enrollment_id (+ participant_id, campaign_id, tenant_id) | FK composta 4 colunas RESTRICT | SQL-M13, SQL-A07 |
| data_referencia | DATE | reference_date + timezone_snapshot | date + `app.iana_tz` | RNF-04, SQL-M10 |
| tipo | ENUM DIARIO/ROTATIVO/SEMANAL/MENSAL | kind | text CHECK | alinhado a `checkin.item.kind` |
| enviado_em, respondido_em | DATETIME(3) | sent_at, answered_at (+ scheduled_for, expires_at) | timestamptz | CHECK de janela mantido |
| status | ENUM | status (`PENDING`,`ANSWERED`,`PARTIAL`,`SKIPPED`,`EXPIRED`) | text CHECK | — |
| UNIQUE (colab, data, tipo) | — | `uq_checkin_daily (enrollment_id, reference_date, kind)` | — | por matrícula |
| — (novo) | — | catalog_version_id, channel | — | SQL-M05 |

### 2.22 `resposta_checkin` (l. 433–457) → `checkin.answer` + `checkin.answer_option`

| Coluna | Tipo | Destino | Tipo PG | Achado / nota |
|---|---|---|---|---|
| id_resposta_checkin | CHAR(36) | id | uuid v7 | — |
| id_checkin (CASCADE) | CHAR(36) | checkin_id + catalog_version_id + tenant_id | FK composta RESTRICT | SQL-A07 |
| id_item_checkin | CHAR(36) | item_id + response_type | FK composta | — |
| valor_numero, valor_hora, valor_hora2, valor_texto | — | value_numeric, value_time, value_time_end, value_text | numeric, time, time, text | SQL-M07 |
| — (ausente) | — | value_boolean | boolean | SQL-M06 |
| id_opcao_checkin | CHAR(36) | checkin.answer_option | tabela associativa | uniformidade com avaliação (multi-opção) |
| — (novo) | — | answer_state, answered_at, source_channel, revision | — | SQL-M01 |

### 2.23 `alerta_seguranca` (l. 462–487) → `safety.safety_event` (+ `safety.rule`, `safety.referral`, `safety.care_access_grant`)

| Coluna | Tipo | Destino | Tipo PG | Achado / nota |
|---|---|---|---|---|
| id_alerta_seguranca | CHAR(36) | id + `UNIQUE (id, tenant_id)` | uuid v7 | — |
| id_colaborador, id_ciclo_piloto | FKs **simples** CASCADE | enrollment_id + participant_id + campaign_id + **tenant_id** | FK composta 4 colunas RESTRICT | SQL-A03, SQL-A07 |
| origem | ENUM T0/CHECKIN | source (`ASSESSMENT`,`CHECKIN`,`BOT_REPORTED`) | text CHECK | — |
| id_resposta / id_resposta_checkin (CASCADE) | CHAR(36) | assessment_answer_id / checkin_answer_id | FK `(x, tenant_id)` RESTRICT | SQL-A03, SQL-A07 |
| item_gatilho | VARCHAR(30) | rule_id → `safety.rule` (versionada, aprovada) | uuid FK | CONF-15, OQ-SCI-04 |
| gravidade | ENUM | severity | text CHECK | — |
| encaminhamento | VARCHAR(500) livre | safety.referral (orientation_code, reason_code, status) | tabela | CA-8.1.3 |
| acionado_em | DATETIME(3) | detected_at (+ guidance_sent_at, closed_at, status) | timestamptz | — |

### 2.24 `microconteudo` (l. 489–499) → `content.content_item` + `content.content_version` (+ `theme`, `personalization_rule`, `delivery`)

| Coluna | Tipo | Destino | Tipo PG | Achado / nota |
|---|---|---|---|---|
| id_microconteudo | CHAR(36) | content_version.id (identidade em content_item.id) | uuid v7 | — |
| tema | VARCHAR(120) | content_item.theme_code | FK lookup `content.theme` | — |
| faixa_gatilho | VARCHAR(60) | content.personalization_rule.condition | jsonb (DSL) | RF-10 |
| texto | TEXT | content_version.body (+ title, body_sha256) | text | — |
| versao | SMALLINT | content_version.version | smallint | — |
| vigente | TINYINT(1) | content_version.status | text CHECK | — |
| criado_em | DATETIME(3) | created_at | timestamptz | — |
| — (novo) | — | evidence_level, scientific_owner_user_id, approved_by_user_id, approved_at, published_at, references_text | — | SQL-A10, OQ-DB-05 |

### 2.25 `indicador_agregado` (l. 504–523) → `insights.aggregate_indicator` (+ `indicator_definition`, `computation_run`, view `v_company_indicator`)

| Coluna | Tipo | Destino | Tipo PG | Achado / nota |
|---|---|---|---|---|
| id_indicador_agregado | CHAR(36) | id | uuid v7 | — |
| id_empresa, id_ciclo_piloto | FKs independentes CASCADE | tenant_id, campaign_id | FK composta `(campaign_id, tenant_id)` RESTRICT | SQL-A04, SQL-A07 |
| periodo | ENUM DIA/SEMANA/MES/CICLO | period_type (`WEEK`,`CYCLE`) | text CHECK | ADR-0009 (períodos fixos) |
| referencia | DATE | period_start, period_end | date | — |
| metrica | VARCHAR(80) | indicator_code | FK `insights.indicator_definition` | CA-7.1.1 |
| valor | DECIMAL(12,4) NOT NULL | value | numeric(12,4) NULL (suprimido) | SQL-A08 |
| n_respondentes ≥5 | INT UNSIGNED | n_exact (sem grant p/ empresa) + n_reported (base 5) | integer | SQL-A08, OQ-DB-09 |
| CHECK n ≥ 5 | — | k_applied ≥5 configurável + suppression (`NONE`/`PRIMARY`/`COMPLEMENTARY`) | — | SQL-A08, CONF-12 |
| calculado_em | DATETIME(3) | computed_at + computation_run_id | timestamptz | rastreabilidade |
| — (novo) | — | segment_type, department_id (FK composta) | — | recorte por setor só com k |

## 3. Triggers e procedures

| Objeto (l.) | Comportamento MySQL | Problema | Substituto PostgreSQL |
|---|---|---|---|
| `tg_pergunta_bi` (531–545) | impede vigência sobreposta no INSERT de `pergunta` | lógica de vigência por datas, mensagem genérica | **Removido.** Versão explícita: `uq_instrument_version_published … WHERE status='PUBLISHED'` + `uq_item_code (instrument_version_id, code)`, com imutabilidade por `app.forbid_mutation_if_published()` |
| `tg_pergunta_bu` (547–562) | idem no UPDATE | idem | idem (UPDATE em item publicado é proibido) |
| `tg_setor_empresa_bi` (565–578) | soma dos setores ≤ total no INSERT | condição de corrida (SQL-M08), regra (= ou ≤) indefinida | **Removido.** Caso de uso `UpsertDepartments`: `SELECT … FROM org.company WHERE id = $1 FOR UPDATE`, valida Σ, grava setores na mesma transação (OQ-DB-06). Teste de concorrência |
| `tg_setor_empresa_bu` (580–595) | idem no UPDATE | idem | idem |
| `tg_empresa_bu` (597–609) | total ≥ soma dos setores no UPDATE de `empresa` | idem | idem (mesmo caso de uso trava a empresa) |
| `sp_recalcula_epworth` (612–622) | soma `valor_numero` de `ESS-%` e grava em `avaliacao` | soma parcial, aceita valores fora de 0–3, texto não validado (SQL-C04) | **Removido.** Caso de uso `ComputeScore` (domínio, testado UNIT-ESS-01..05): exige 8 itens `ANSWERED` com opção de `numeric_value` 0–3 (senão, `INCOMPLETE`) e grava linha append-only em `assessment.score`. Bloqueado por `ESS_ENABLED` até OQ-SCI-01 |
| `tg_resposta_ai/au/ad` (624–640) | chamam a procedure a cada INSERT/UPDATE/DELETE de `resposta` | N recálculos por avaliação, efeito colateral oculto | **Removidos.** Cálculo ao concluir a parte (`assessment_part.status → COMPLETED`) e em correção explícita |
| `sp_seed_pergunta` (643–685) | carga do T0 com `CURRENT_DATE`, opções por string `a|b|*c`, apaga-se ao fim (l. 835) | não idempotente (SQL-M04), obrigatoriedade forçada, CPF/telefone/consentimento no catálogo (SQL-C01, C03) | **Removido.** Seed versionado em arquivo (YAML/JSON) carregado por comando idempotente (TDD-001 §17.2), só após aprovação científica |
| Novos triggers | — | — | `app.touch_updated_at` (tabelas `[ts]`), `app.forbid_mutation` (append-only), `app.forbid_mutation_if_published` (filhos de catálogo), trigger de publicação que exige licença, constraint triggers diferidos de opções (`answer_option`) |
| Novas funções SECURITY DEFINER | — | — | `identity.resolve_contact`, `integration.resolve_participant_ref`, `campaign.resolve_invitation` (bootstrap de tenant, `search_path` fixo) |

## 4. Seed T0 (l. 694–833): destino de cada pergunta

| Código SQL | Destino | Achado |
|---|---|---|
| Q01 Gênero | fora do seed até decisão | SQL-A11, CONF-05, OQ-SCI-03 |
| Q02 Faixa etária | item do Scan **sem** opção "Menos de 18 anos", com elegibilidade em `participant.adult_attested_at` | SQL-A12, CONF-11, OQ-LGPD-05 |
| Q03 CPF | **removido do catálogo** → cofre (só se OQ-LGPD-03) | SQL-C01, CONF-04 |
| Q04 Telefone | **removido do catálogo** → cofre (telefone vem do convite/bot) | SQL-C01 |
| Q05, Q05_DIAG Diagnóstico | fora do seed até decisão | SQL-A11, CONF-05 |
| Q06 Turno | item do Scan (`MULTI_CHOICE`) | CONF-07 |
| Q07, Q08 Aceites | **removidos** → `privacy.consent_event` antes de qualquer pergunta | SQL-C03, CONF-02 |
| Q09 Horário preferido | **removido** → `participant.contact_window` | SQL-M14 |
| Q10, Q11 | `TIME_RANGE` | SQL-M07 |
| Q12–Q24, Q26–Q28 | itens do Scan com `code` de opção estável | CONF-14. Q27/Q28 são candidatos a `safety.rule` (OQ-SCI-04) |
| Q25 Condições | item do Scan sem opção "Faço uso de Medicações" até decisão, com "Nenhuma" `exclusive` | SQL-A11 |
| Q25_OUTROS | `TEXT` condicional via `display_rule` | OQ-DB-10 |
| ESS-01..08 | instrumento `ESS` separado, `license_status = PENDING`. Itens `SINGLE_CHOICE` com opções 0–3 somente após aprovação do texto/licença | SQL-C04, CONF-06, OQ-SCI-01 |

## 5. Cobertura dos achados

| Achado | Resolvido em |
|---|---|
| SQL-C01 | §2.17, §4 (Q03/Q04 fora do catálogo, cofre) |
| SQL-C02 | §2.9 (HMAC com chave versionada) |
| SQL-C03 | §2.5, §2.12, §4 (consent_event + gate) |
| SQL-C04 | §2.16, §3 (`assessment.score`, ESS bloqueada) |
| SQL-A01 | §2.9 (unicidade por tenant) |
| SQL-A02 | §2.9, §2.11 |
| SQL-A03 | §2.23 |
| SQL-A04 | §2.25 |
| SQL-A05 | §2.13 |
| SQL-A06 | §2.12 |
| SQL-A07 | §1 e todas as tabelas (RESTRICT) |
| SQL-A08 | §2.25 + ADR-0009 (lógica no job) |
| SQL-A09 | TDD-001 §5.13 (novas tabelas) |
| SQL-A10 | §2.24 |
| SQL-A11, SQL-A12 | §4 (pendentes de decisão OQ-SCI-03, OQ-LGPD-05) |
| SQL-M01 | §2.17, §2.22 (`answer_state`) |
| SQL-M02 | §2.14, §2.16, §2.17 |
| SQL-M03 | §2.14 (`display_rule`, `required` explícito) |
| SQL-M04 | §3 (seed idempotente) |
| SQL-M05 | §2.19 |
| SQL-M06 | §2.22 |
| SQL-M07 | §2.17 |
| SQL-M08 | §3 |
| SQL-M09 | §2.1, §2.8 (CONF-03 pendente) |
| SQL-M10 | §2.1, §2.8, §2.21 |
| SQL-M11 | §2.16 |
| SQL-M12 | §2.5 |
| SQL-M13 | §2.21 |
| SQL-M14 | §2.10, §4 |
| SQL-B01 | §1 |
| SQL-B02 | §2.3 |
| SQL-B03 | §2.1, §2.4 |
| SQL-B04 | §2.2 |
| SQL-B05 | §1 (verify_schema) |

## 6. Rascunho PostgreSQL V2 → modelo-alvo

Origem: `Doc/Rascunho/V2/codigo-gerado_postgree.sql` (700 linhas, 31 tabelas, linhas citadas como l. N). O arquivo continua sendo **rascunho auditado** e não é editado: as correções ficam no modelo-alvo de `POSTGRESQL_DESIGN.md` 0.2.0. Achados SQL2-xx: `docs/audit/V2_DELTA_REVIEW.md` §4.

### 6.1 Tabela a tabela

| # | Tabela V2 (l.) | Destino no modelo-alvo | Principais ajustes |
|---|---|---|---|
| 1 | `empresa` (4) | `org.company` + `org.pilot_context` + lookups | Enums viram lookup ou CHECK (SQL2-01). Setor e porte NOT NULL. `duracao_dias` sai da empresa e vira `org.pilot_context.planned_duration_*` e `campaign.campaign.duration_days` (SQL2-21). Endereço estruturado. `registration_invite_id` e estado `PENDING_REVIEW` |
| 2 | `logo_empresa` (31) | `org.company_logo` | Sem cascata. Hash em `bytea`. Origem do envio (convite de cadastro ou usuário) |
| 3 | `setor_empresa` (51) | `org.department` | `headcount > 0` sem default e soma igual ao total por constraint trigger diferido (SQL2-18). Sem cascata |
| 4 | `contato_empresa` (65) | `org.company_contact` | Responsável com cargo e telefone obrigatórios. DPO obrigatório no envio |
| 5 | `aceite_lgpd` (84) | `org.contract_acceptance` + `org.contract_term_version` + `org.commitment_signature_event` | Três aceites contratuais append-only com versão imutável. Termo de Compromisso com estados (SQL2-07). Sem IP e user-agent (OQ-LGPD-06) |
| 6 | `config_piloto` (99) | `org.pilot_context` | Sim/Não sem default. Data de início e duração esperada obrigatórias |
| 7 | `config_piloto_canal` (115) | `org.pilot_channel` + `org.communication_channel` | Enum vira lookup. Sem cascata |
| 8 | `ciclo_piloto` (126) | `campaign.campaign` | `theme_code`, data prevista, duração de 1 a 90 dias sem default (SQL2-21), `compliance_status` e gate de ativação (ADR-0012). Sem cascata |
| 9 | `colaborador` (147) | `participant.participant` + `identity.participant_identity` + `identity.contact_lookup` + `integration.participant_ref` | `cpf_hash` e telefone em claro saem da tabela operacional e vão para o cofre, com HMAC versionado único por tenant (SQL2-02, SQL2-03). Setor obrigatório e fuso (SQL2-09, SQL2-20) |
| 10 | `colaborador_horario_pref` (165) | `participant.participant.preferred_contact_periods` + `participant.contact_window` | "Indiferente" exclusivo (CONF-30). Sem cascata |
| 11 | `identificacao_pii` (173) | `identity.participant_identity` | Sem `nome_exibicao` e sem e-mail (PRD 2.3). DEK e versão da KEK. Schema próprio com papel exclusivo. Sem cascata (SQL2-04) |
| 12 | `consentimento` (186) | `privacy.consent_event` + `privacy.notice_version` + `privacy.notice_step` + `privacy.consent_step_view` + `privacy.consent_receipt` | Log append-only por finalidade, sem `revogado_em` mutável, com etapas e comprovante (SQL2-05) |
| 13 | `colaborador_ciclo` (204) | `campaign.enrollment` | FK composta de setor, NOT NULL e RESTRICT no lugar de `SET NULL` (SQL2-09). Vínculo com o convite |
| 14 | `pergunta` (230) | `assessment.instrument` + `instrument_version` + `module` + `item` + `display_rule` + `scoring_rule` | Versão imutável, licença, responsável científico e regra de pontuação (SQL2-12). `storage_target` separa saúde, contexto e identificação |
| 15 | `opcao_resposta` (258) | `assessment.item_option` | Código estável. `exclusive` imposto por constraint trigger (SQL2-19). `requires_text` para "Outros" |
| 16 | `avaliacao` (276) | `assessment.assessment` + `assessment.assessment_session` + `assessment_part` + `module_progress` + `score` | Sessão com módulo atual e `expires_at` de 3 dias (SQL2-17). `epworth_total` vira `assessment.score` derivado dos 8 itens (SQL2-13) |
| 17 | `resposta` (303) | `assessment.answer` | `answer_state` (SQL2-16). `TIME_RANGE` grava o par dormir e acordar (SQL2-11) |
| 18 | `resposta_opcao` (330) | `assessment.answer_option` | FK composta opção–item. `free_text` limitado para "Outros" |
| 19 | `item_checkin` (346) | `checkin.catalog_version` + `checkin.item` + `checkin.display_rule` | Catálogo versionado e imutável. `nivel_escada` e `dimensao` aguardam o catálogo científico (OQ-SCI-06) |
| 20 | `opcao_checkin` (373) | `checkin.item_option` | Código estável |
| 21 | `checkin` (386) | `checkin.checkin` | Vínculo com a matrícula por FK composta e `timezone_snapshot` (SQL2-20). Campos de motor de engajamento (`nivel_atencao`, `sondas_disparadas`, contadores de dias) ficam fora do MVP até o catálogo de check-ins (OQ-SCI-06, CONF-32) |
| 22 | `resposta_checkin` (425) | `checkin.answer` + `checkin.answer_option` | `pulado` vira `answer_state` (SQL2-16) |
| 23 | `alerta_seguranca` (461) | `safety.safety_event` + `safety.rule` + `safety.referral` | Tenant e FKs compostas, sem cascata, encaminhamento com estado (SQL2-14). Schema com papel exclusivo |
| 24 | `microconteudo` (488) | `content.content_item` + `content.content_version` + `content.theme` | Versão com evidência, responsável científico e aprovação |
| 25 | `video_mia` (503) | **fora do MVP** | Não previsto no PRD 2.3 (CONF-32, OQ-PROD-10) |
| 26 | `conteudo_enviado` (525) | `content.delivery` | Referência a `video_mia` removida. `omitido` e `motivo_omissao` aguardam CONF-32 |
| 27 | `experimento` (549) | `experiment.experiment` + `experiment.daily_log` + `experiment.template` | Estrutura do PRD US5.1 e US5.2. Métricas antes e durante (`media_antes`, `delta_metrica`) não são gravadas: são derivadas dos check-ins quando o catálogo existir |
| 28 | `silencio` (593) | **fora do MVP** | CONF-32, OQ-PROD-10 |
| 29 | `feedback_qualitativo` (622) | **fora do MVP** | CONF-32, OQ-PROD-10. Texto gerado não é armazenado |
| 30 | `feedback_snapshot` (658) | **fora do MVP** | CONF-32, OQ-PROD-10 |
| 31 | `indicador_agregado` (680) | `insights.aggregate_indicator` + `insights.computation_run` + `insights.indicator_definition` | FKs compostas com o tenant (SQL2-15). Célula abaixo de 10 gravada como suprimida e registrada, em vez de rejeitada pelo CHECK (SQL2-10). Supressão complementar no job |

Tabelas do modelo-alvo sem origem no V2: `iam.*`, `org.registration_invite`, `org.registration_session`, `org.registration_draft`, `campaign.campaign_instrument`, `campaign.invite`, `campaign.form_link`, `campaign.link_session`, `participant.preference`, `participant.reminder_setting`, `participant.status_history`, `privacy.purpose`, `privacy.notice`, `privacy.notice_version_purpose`, `privacy.data_subject_request`, `content.personalization_rule`, `safety.care_access_grant`, `integration.*` (inclui `ai_interaction`), `audit.audit_event`, `audit.access_event` e `audit.analytics_event` (SQL2-08).

### 6.2 Onde cada achado SQL2 é corrigido

| Achado | Correção no modelo-alvo | Referência |
|---|---|---|
| SQL2-01 | Nenhum `ENUM` nativo: CHECK para estados e lookup para listas editáveis | TDD-001 §5.7 |
| SQL2-02 | HMAC-SHA-256 com chave versionada fora do banco, unicidade por tenant | `identity.contact_lookup`, ADR-0006 |
| SQL2-03 | Telefone só cifrado no cofre, localizado por HMAC | `identity.participant_identity`, `identity.contact_lookup` |
| SQL2-04 | Cofre em schema próprio, sem nome, com versão de KEK e sem cascata | `identity.participant_identity`, TDD-001 §5.12 |
| SQL2-05 | Consentimento append-only com versão imutável, etapas, comprovante e reconsentimento por evento novo | `privacy.*`, ADR-0010 |
| SQL2-06 | 14 schemas por módulo, RLS `ENABLE` + `FORCE`, papéis dedicados | TDD-001 §5.2 a §5.4 |
| SQL2-07 | Termo de Compromisso versionado com eventos SIGNED, DECLINED, SUSPENDED, RESCINDED e gate de ativação | `org.commitment_signature_event`, `campaign.campaign`, ADR-0012 |
| SQL2-08 | Evento de acesso, auditoria, interação IA e eventos de analytics | `audit.access_event`, `audit.audit_event`, `integration.ai_interaction`, `audit.analytics_event` |
| SQL2-09 | Setor obrigatório com FK composta e RESTRICT | `participant.participant`, `campaign.enrollment`, `campaign.invite` |
| SQL2-10 | Supressão gravada na célula, com motivo, e bloqueio auditado do recorte | `insights.aggregate_indicator`, `audit.access_event` |
| SQL2-11 | `TIME_RANGE` com `value_time` e `value_time_end` | `assessment.answer` |
| SQL2-12 | Versão, licença, responsável científico, regra de pontuação e imutabilidade | `assessment.instrument*`, `assessment.scoring_rule` |
| SQL2-13 | Escore derivado no caso de uso, só com os 8 itens válidos | `assessment.score`, `assessment.scoring_rule` |
| SQL2-14 | Tenant, FKs compostas, sem cascata e encaminhamento com estado | `safety.safety_event`, `safety.referral` |
| SQL2-15 | FKs `(x_id, tenant_id)` em indicador e execução | `insights.*` |
| SQL2-16 | `answer_state` em avaliação e check-in | `assessment.answer`, `checkin.answer` |
| SQL2-17 | Sessão de preenchimento com módulo atual e expiração. Rascunho do cadastro no servidor | `assessment.assessment_session`, `org.registration_draft` |
| SQL2-18 | `headcount > 0` e soma igual ao total por constraint trigger diferido | `org.department`, `org.company` |
| SQL2-19 | Constraint trigger de exclusividade | `assessment.answer_option`, `participant.participant` (Q06) |
| SQL2-20 | Fuso do participante e check-in ligado à matrícula | `participant.participant.timezone`, `checkin.checkin` |
| SQL2-21 | Duração limitada, sem default, tema e estado de conformidade | `campaign.campaign` |

Cascatas: as 35 `ON DELETE CASCADE` do V2 são todas removidas. A única cascata do modelo-alvo continua sendo `iam.session` (efêmera), e o verificador pós-migration falha com qualquer outra (TDD-001 §17.3).
