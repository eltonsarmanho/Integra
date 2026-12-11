-- INTEGRA 0.2.0: fundação. Fonte: docs/database/POSTGRESQL_DESIGN.md (subconjunto da primeira entrega).
CREATE EXTENSION IF NOT EXISTS pgcrypto;

DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='integra_app') THEN CREATE ROLE integra_app NOLOGIN; END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='integra_definer') THEN CREATE ROLE integra_definer NOLOGIN BYPASSRLS; END IF;
END $$;

-- ===== app (utilitários) =====
CREATE SCHEMA app;
CREATE COLLATION app.ci_ai (provider = icu, locale = 'und-u-ks-level1', deterministic = false);
CREATE DOMAIN app.iana_tz AS text CHECK (VALUE ~ '^([A-Za-z_]+/[A-Za-z_+\-0-9/]+|UTC)$');
CREATE DOMAIN app.e164 AS text CHECK (VALUE ~ '^\+[1-9][0-9]{10,14}$');
CREATE DOMAIN app.sha256 AS bytea CHECK (octet_length(VALUE) = 32);

CREATE FUNCTION app.current_tenant() RETURNS uuid LANGUAGE sql STABLE PARALLEL SAFE AS
$$ SELECT NULLIF(current_setting('app.tenant_id', true), '')::uuid $$;
CREATE FUNCTION app.actor_scope() RETURNS text LANGUAGE sql STABLE PARALLEL SAFE AS
$$ SELECT COALESCE(NULLIF(current_setting('app.actor_scope', true), ''), 'tenant') $$;
CREATE FUNCTION app.k_min() RETURNS smallint LANGUAGE sql IMMUTABLE AS $$ SELECT 10::smallint $$;
CREATE FUNCTION app.touch_updated_at() RETURNS trigger LANGUAGE plpgsql AS
$$ BEGIN NEW.updated_at := now(); RETURN NEW; END $$;
CREATE FUNCTION app.forbid_mutation() RETURNS trigger LANGUAGE plpgsql AS
$$ BEGIN RAISE EXCEPTION 'tabela append-only: % proibido em %.%', TG_OP, TG_TABLE_SCHEMA, TG_TABLE_NAME USING ERRCODE='P0001'; END $$;
GRANT USAGE ON SCHEMA app TO integra_app, integra_definer;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA app TO integra_app, integra_definer;

-- helper de RLS: aplica ENABLE + FORCE + política de tenant
CREATE FUNCTION app.enable_tenant_rls(rel regclass, tenant_col text DEFAULT 'tenant_id') RETURNS void LANGUAGE plpgsql AS $$
BEGIN
  EXECUTE format('ALTER TABLE %s ENABLE ROW LEVEL SECURITY', rel);
  EXECUTE format('ALTER TABLE %s FORCE ROW LEVEL SECURITY', rel);
  EXECUTE format('CREATE POLICY p_tenant ON %s USING (%I = app.current_tenant()) WITH CHECK (%I = app.current_tenant())', rel, tenant_col, tenant_col);
END $$;
CREATE FUNCTION app.allow_platform_read(rel regclass, tenant_col text DEFAULT 'tenant_id') RETURNS void LANGUAGE plpgsql AS $$
BEGIN
  EXECUTE format('CREATE POLICY p_platform_read ON %s FOR SELECT USING (app.actor_scope() = ''platform'')', rel);
END $$;
CREATE FUNCTION app.make_append_only(rel regclass) RETURNS void LANGUAGE plpgsql AS $$
BEGIN
  EXECUTE format('CREATE TRIGGER trg_append_only BEFORE UPDATE OR DELETE ON %s FOR EACH ROW EXECUTE FUNCTION app.forbid_mutation()', rel);
END $$;

-- ===== iam =====
CREATE SCHEMA iam;
CREATE TABLE iam.user_account (
  id uuid PRIMARY KEY,
  email text NOT NULL CHECK (char_length(email) <= 254),
  display_name text NOT NULL CHECK (char_length(display_name) <= 120),
  role_code text NOT NULL CHECK (role_code IN ('PLATFORM_ADMIN','SCIENTIFIC_LEAD','DPO_ADMIN')),
  password_hash text NOT NULL,
  mfa_secret_ct bytea,
  mfa_enrolled_at timestamptz,
  failed_logins smallint NOT NULL DEFAULT 0,
  locked_until timestamptz,
  active boolean NOT NULL DEFAULT true,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX uq_user_account_email ON iam.user_account (lower(email));
CREATE TRIGGER trg_touch BEFORE UPDATE ON iam.user_account FOR EACH ROW EXECUTE FUNCTION app.touch_updated_at();
CREATE TABLE iam.session (
  id uuid PRIMARY KEY,
  user_id uuid NOT NULL REFERENCES iam.user_account(id),
  token_sha256 app.sha256 NOT NULL UNIQUE,
  csrf_sha256 app.sha256 NOT NULL,
  mfa_verified boolean NOT NULL DEFAULT false,
  idle_expires_at timestamptz NOT NULL,
  absolute_expires_at timestamptz NOT NULL,
  revoked_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE iam.service_client (
  id uuid PRIMARY KEY,
  client_id varchar(60) NOT NULL UNIQUE,
  secret_hash text NOT NULL,
  scopes text[] NOT NULL,
  environment text NOT NULL CHECK (environment IN ('sandbox','staging','production')),
  active boolean NOT NULL DEFAULT true,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE iam.service_token (
  token_sha256 app.sha256 PRIMARY KEY,
  service_client_id uuid NOT NULL REFERENCES iam.service_client(id),
  scopes text[] NOT NULL,
  expires_at timestamptz NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);

-- ===== org =====
CREATE SCHEMA org;
CREATE TABLE org.company_size (code varchar(40) PRIMARY KEY, label text NOT NULL);
CREATE TABLE org.activity_sector (code varchar(40) PRIMARY KEY, label text NOT NULL);
INSERT INTO org.company_size VALUES ('MEI','MEI'),('ME','Microempresa'),('EPP','Empresa de pequeno porte'),('MEDIUM','Média'),('LARGE','Grande');
INSERT INTO org.activity_sector VALUES ('INFORMATION_TECHNOLOGY','Tecnologia da informação'),('HEALTH','Saúde'),('EDUCATION','Educação'),('INDUSTRY','Indústria'),('COMMERCE','Comércio'),('FINANCIAL_SERVICES','Serviços financeiros'),('SERVICES','Serviços'),('AGRIBUSINESS','Agronegócio'),('PUBLIC_SECTOR','Setor público'),('OTHER','Outros');

CREATE TABLE org.registration_invite (
  id uuid PRIMARY KEY,
  token_sha256 app.sha256 NOT NULL UNIQUE,
  prospect_label text NOT NULL CHECK (char_length(prospect_label) <= 120),
  issued_by_user_id uuid NOT NULL REFERENCES iam.user_account(id),
  status text NOT NULL DEFAULT 'ISSUED' CHECK (status IN ('ISSUED','IN_USE','SUBMITTED','EXPIRED','REVOKED')),
  expires_at timestamptz NOT NULL,
  submitted_at timestamptz,
  revoked_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  CHECK ((status = 'SUBMITTED') = (submitted_at IS NOT NULL))
);
CREATE TABLE org.registration_session (
  id uuid PRIMARY KEY,
  registration_invite_id uuid NOT NULL REFERENCES org.registration_invite(id),
  token_sha256 app.sha256 NOT NULL UNIQUE,
  idle_expires_at timestamptz NOT NULL,
  absolute_expires_at timestamptz NOT NULL,
  revoked_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE org.registration_draft (
  id uuid PRIMARY KEY,
  registration_invite_id uuid NOT NULL UNIQUE REFERENCES org.registration_invite(id),
  current_step smallint NOT NULL DEFAULT 1 CHECK (current_step BETWEEN 1 AND 5),
  completed_steps smallint[] NOT NULL DEFAULT '{}',
  data jsonb NOT NULL DEFAULT '{}',
  schema_version smallint NOT NULL CHECK (schema_version > 0),
  logo_png bytea,
  status text NOT NULL DEFAULT 'OPEN' CHECK (status IN ('OPEN','SUBMITTED','EXPIRED','DISCARDED')),
  expires_at timestamptz NOT NULL,
  last_saved_at timestamptz NOT NULL DEFAULT now(),
  submitted_at timestamptz,
  row_version integer NOT NULL DEFAULT 1,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  CHECK ((status = 'SUBMITTED') = (submitted_at IS NOT NULL))
);
CREATE TRIGGER trg_touch BEFORE UPDATE ON org.registration_draft FOR EACH ROW EXECUTE FUNCTION app.touch_updated_at();

CREATE TABLE org.contract_term_version (
  id uuid PRIMARY KEY,
  term_code text NOT NULL CHECK (term_code IN ('DATA_PROCESSING','BRAND_USE','EMPLOYEE_COMMUNICATION','INDIVIDUAL_ACCESS_COMMITMENT')),
  version_label varchar(30) NOT NULL,
  title text NOT NULL CHECK (char_length(title) <= 200),
  body_text text NOT NULL,
  body_sha256 app.sha256 NOT NULL,
  parameters jsonb NOT NULL DEFAULT '{}',
  status text NOT NULL DEFAULT 'DRAFT' CHECK (status IN ('DRAFT','PUBLISHED','RETIRED')),
  approved_by_user_id uuid REFERENCES iam.user_account(id),
  published_at timestamptz,
  retired_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (term_code, version_label),
  UNIQUE (id, term_code)
);
CREATE UNIQUE INDEX uq_contract_term_version_published ON org.contract_term_version (term_code) WHERE status = 'PUBLISHED';

CREATE TABLE org.company (
  id uuid PRIMARY KEY,
  registration_invite_id uuid NOT NULL UNIQUE REFERENCES org.registration_invite(id),
  cnpj char(14) NOT NULL UNIQUE CHECK (cnpj ~ '^[0-9]{14}$'),
  legal_name text NOT NULL CHECK (char_length(legal_name) <= 200),
  trade_name text CHECK (char_length(trade_name) <= 200),
  activity_sector_code varchar(40) NOT NULL REFERENCES org.activity_sector(code),
  size_code varchar(40) NOT NULL REFERENCES org.company_size(code),
  website_url text CHECK (website_url ~ '^https://' AND char_length(website_url) <= 255),
  phone_e164 app.e164,
  address jsonb,
  total_employees integer NOT NULL CHECK (total_employees > 0),
  timezone app.iana_tz NOT NULL DEFAULT 'America/Sao_Paulo',
  logo_png bytea,
  status text NOT NULL DEFAULT 'PENDING_REVIEW' CHECK (status IN ('PENDING_REVIEW','ACTIVE','REJECTED','SUSPENDED','CLOSED')),
  approved_by_user_id uuid REFERENCES iam.user_account(id),
  approved_at timestamptz,
  row_version integer NOT NULL DEFAULT 1,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  CHECK (status IN ('PENDING_REVIEW','REJECTED') OR approved_at IS NOT NULL)
);
CREATE TRIGGER trg_touch BEFORE UPDATE ON org.company FOR EACH ROW EXECUTE FUNCTION app.touch_updated_at();

CREATE TABLE org.department (
  id uuid PRIMARY KEY,
  tenant_id uuid NOT NULL REFERENCES org.company(id),
  name text COLLATE app.ci_ai NOT NULL CHECK (char_length(name) BETWEEN 1 AND 120),
  headcount integer NOT NULL CHECK (headcount > 0),
  archived_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (id, tenant_id)
);
CREATE UNIQUE INDEX uq_department_name ON org.department (tenant_id, name) WHERE archived_at IS NULL;

CREATE TABLE org.company_contact (
  id uuid PRIMARY KEY,
  tenant_id uuid NOT NULL REFERENCES org.company(id),
  contact_role text NOT NULL CHECK (contact_role IN ('PILOT_LEAD','DPO')),
  full_name text NOT NULL CHECK (char_length(full_name) <= 160),
  job_title text CHECK (char_length(job_title) <= 120),
  email text NOT NULL CHECK (char_length(email) <= 254),
  phone_e164 app.e164,
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (id, tenant_id),
  UNIQUE (tenant_id, contact_role)
);
CREATE TABLE org.pilot_context (
  tenant_id uuid PRIMARY KEY REFERENCES org.company(id),
  has_wellbeing_program boolean NOT NULL,
  wellbeing_program_description text CHECK (char_length(wellbeing_program_description) <= 500),
  whatsapp_restricted boolean NOT NULL,
  whatsapp_restriction_description text CHECK (char_length(whatsapp_restriction_description) <= 500),
  internal_channels text[] NOT NULL DEFAULT '{}',
  planned_start_date date NOT NULL,
  duration_days smallint NOT NULL CHECK (duration_days BETWEEN 1 AND 90)
);
CREATE TABLE org.contract_acceptance (
  id uuid PRIMARY KEY,
  tenant_id uuid NOT NULL REFERENCES org.company(id),
  term_version_id uuid NOT NULL,
  term_code text NOT NULL CHECK (term_code IN ('DATA_PROCESSING','BRAND_USE','EMPLOYEE_COMMUNICATION')),
  signatory_contact_id uuid NOT NULL,
  registration_invite_id uuid REFERENCES org.registration_invite(id),
  accepted_by_user_id uuid REFERENCES iam.user_account(id),
  accepted_at timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY (term_version_id, term_code) REFERENCES org.contract_term_version(id, term_code),
  FOREIGN KEY (signatory_contact_id, tenant_id) REFERENCES org.company_contact(id, tenant_id),
  CHECK (num_nonnulls(registration_invite_id, accepted_by_user_id) = 1),
  UNIQUE (tenant_id, term_version_id)
);

-- ===== campaign =====
CREATE SCHEMA campaign;
CREATE TABLE campaign.campaign (
  id uuid PRIMARY KEY,
  tenant_id uuid NOT NULL REFERENCES org.company(id),
  code varchar(40) NOT NULL,
  theme_code varchar(40) NOT NULL DEFAULT 'SONO' CHECK (theme_code IN ('SONO')),
  title text NOT NULL CHECK (char_length(title) <= 120),
  planned_start_date date NOT NULL,
  start_date date,
  duration_days smallint NOT NULL CHECK (duration_days BETWEEN 1 AND 90),
  end_date date GENERATED ALWAYS AS (start_date + duration_days) STORED,
  timezone app.iana_tz NOT NULL,
  status text NOT NULL DEFAULT 'PENDING_REVIEW' CHECK (status IN ('PENDING_REVIEW','READY','ACTIVE','CLOSED','CANCELLED')),
  compliance_status text NOT NULL DEFAULT 'PENDING' CHECK (compliance_status IN ('PENDING','IN_FORCE','SUSPENDED','RESCINDED','DECLINED')),
  approved_by_user_id uuid REFERENCES iam.user_account(id),
  approved_at timestamptz,
  activated_at timestamptz,
  closed_at timestamptz,
  row_version integer NOT NULL DEFAULT 1,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (id, tenant_id),
  UNIQUE (tenant_id, code),
  CHECK (status <> 'ACTIVE' OR (start_date IS NOT NULL AND activated_at IS NOT NULL AND approved_at IS NOT NULL)),
  CHECK (status <> 'ACTIVE' OR compliance_status = 'IN_FORCE')
);
CREATE TRIGGER trg_touch BEFORE UPDATE ON campaign.campaign FOR EACH ROW EXECUTE FUNCTION app.touch_updated_at();

CREATE TABLE org.commitment_signature_event (
  id uuid PRIMARY KEY,
  tenant_id uuid NOT NULL,
  campaign_id uuid NOT NULL,
  term_version_id uuid NOT NULL,
  term_code text NOT NULL DEFAULT 'INDIVIDUAL_ACCESS_COMMITMENT' CHECK (term_code = 'INDIVIDUAL_ACCESS_COMMITMENT'),
  event_type text NOT NULL CHECK (event_type IN ('SIGNED','DECLINED','SUSPENDED','RESCINDED')),
  signatory_contact_id uuid,
  registration_invite_id uuid REFERENCES org.registration_invite(id),
  actor_user_id uuid REFERENCES iam.user_account(id),
  reason_code varchar(60),
  body_sha256 app.sha256 NOT NULL,
  occurred_at timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY (campaign_id, tenant_id) REFERENCES campaign.campaign(id, tenant_id),
  FOREIGN KEY (term_version_id, term_code) REFERENCES org.contract_term_version(id, term_code),
  FOREIGN KEY (signatory_contact_id, tenant_id) REFERENCES org.company_contact(id, tenant_id),
  CHECK (event_type NOT IN ('SIGNED','DECLINED') OR signatory_contact_id IS NOT NULL),
  CHECK (event_type NOT IN ('SUSPENDED','RESCINDED') OR (actor_user_id IS NOT NULL AND reason_code IS NOT NULL))
);
CREATE VIEW org.v_commitment_current WITH (security_invoker = true) AS
  SELECT DISTINCT ON (campaign_id) campaign_id, tenant_id, term_version_id,
         CASE event_type WHEN 'SIGNED' THEN 'IN_FORCE' WHEN 'SUSPENDED' THEN 'SUSPENDED'
              WHEN 'RESCINDED' THEN 'RESCINDED' ELSE 'DECLINED' END AS state, occurred_at
  FROM org.commitment_signature_event ORDER BY campaign_id, occurred_at DESC, id DESC;

CREATE TABLE campaign.invite (
  id uuid PRIMARY KEY,
  tenant_id uuid NOT NULL,
  campaign_id uuid NOT NULL,
  department_id uuid NOT NULL,
  token_sha256 app.sha256 NOT NULL UNIQUE,
  channel text NOT NULL CHECK (channel IN ('WEB_LINK','QR_CODE')),
  status text NOT NULL DEFAULT 'ISSUED' CHECK (status IN ('ISSUED','DELIVERED','OPENED','CONSENTED','EXPIRED','REVOKED')),
  max_uses smallint NOT NULL DEFAULT 1 CHECK (max_uses >= 1),
  use_count smallint NOT NULL DEFAULT 0,
  participant_id uuid,
  issued_by_user_id uuid NOT NULL REFERENCES iam.user_account(id),
  issued_at timestamptz NOT NULL DEFAULT now(),
  first_opened_at timestamptz,
  consented_at timestamptz,
  expires_at timestamptz NOT NULL,
  revoked_at timestamptz,
  UNIQUE (id, tenant_id),
  FOREIGN KEY (campaign_id, tenant_id) REFERENCES campaign.campaign(id, tenant_id),
  FOREIGN KEY (department_id, tenant_id) REFERENCES org.department(id, tenant_id),
  CHECK (use_count BETWEEN 0 AND max_uses),
  CHECK (expires_at > issued_at),
  CHECK (participant_id IS NULL OR max_uses = 1)
);

-- ===== participant =====
CREATE SCHEMA participant;
CREATE TABLE participant.participant (
  id uuid PRIMARY KEY,
  tenant_id uuid NOT NULL REFERENCES org.company(id),
  participant_ref varchar(40) NOT NULL UNIQUE,
  department_id uuid NOT NULL,
  origin_invite_id uuid NOT NULL,
  status text NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE','PAUSED','WITHDRAWN','ANONYMIZED')),
  timezone app.iana_tz NOT NULL,
  locale varchar(10) NOT NULL DEFAULT 'pt-BR' CHECK (locale IN ('pt-BR')),
  age_band text CHECK (age_band IN ('AGE_18_24','AGE_25_34','AGE_35_44','AGE_45_54','AGE_55_64','AGE_65_PLUS')),
  work_shifts text[],
  preferred_contact_periods text[],
  context_collected_at timestamptz,
  adult_attested_at timestamptz,
  paused_at timestamptz,
  withdrawn_at timestamptz,
  anonymized_at timestamptz,
  row_version integer NOT NULL DEFAULT 1,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (id, tenant_id),
  FOREIGN KEY (department_id, tenant_id) REFERENCES org.department(id, tenant_id),
  FOREIGN KEY (origin_invite_id, tenant_id) REFERENCES campaign.invite(id, tenant_id),
  CHECK ((context_collected_at IS NULL) = (age_band IS NULL))
);
CREATE TRIGGER trg_touch BEFORE UPDATE ON participant.participant FOR EACH ROW EXECUTE FUNCTION app.touch_updated_at();
ALTER TABLE campaign.invite ADD FOREIGN KEY (participant_id, tenant_id) REFERENCES participant.participant(id, tenant_id);

CREATE TABLE campaign.enrollment (
  id uuid PRIMARY KEY,
  tenant_id uuid NOT NULL,
  campaign_id uuid NOT NULL,
  participant_id uuid NOT NULL,
  department_id uuid NOT NULL,
  invite_id uuid NOT NULL,
  status text NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('INVITED','ACTIVE','ENDED')),
  end_reason text CHECK (end_reason IN ('WITHDRAWN','REMOVED_BY_COMPANY','CAMPAIGN_CLOSED','INELIGIBLE')),
  enrolled_at timestamptz NOT NULL DEFAULT now(),
  activated_at timestamptz,
  ended_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (id, tenant_id),
  UNIQUE (id, tenant_id, participant_id, campaign_id),
  UNIQUE (campaign_id, participant_id),
  FOREIGN KEY (campaign_id, tenant_id) REFERENCES campaign.campaign(id, tenant_id),
  FOREIGN KEY (participant_id, tenant_id) REFERENCES participant.participant(id, tenant_id),
  FOREIGN KEY (department_id, tenant_id) REFERENCES org.department(id, tenant_id),
  FOREIGN KEY (invite_id, tenant_id) REFERENCES campaign.invite(id, tenant_id),
  CHECK ((status = 'ENDED') = (end_reason IS NOT NULL))
);
CREATE TRIGGER trg_touch BEFORE UPDATE ON campaign.enrollment FOR EACH ROW EXECUTE FUNCTION app.touch_updated_at();

CREATE TABLE campaign.form_link (
  id uuid PRIMARY KEY,
  tenant_id uuid NOT NULL,
  enrollment_id uuid NOT NULL,
  participant_id uuid NOT NULL,
  campaign_id uuid NOT NULL,
  purpose text NOT NULL CHECK (purpose IN ('T1','T0_RESUME')),
  token_sha256 app.sha256 NOT NULL UNIQUE,
  requested_by_service_client_id uuid REFERENCES iam.service_client(id),
  created_at timestamptz NOT NULL DEFAULT now(),
  expires_at timestamptz NOT NULL,
  used_at timestamptz,
  revoked_at timestamptz,
  UNIQUE (id, tenant_id),
  FOREIGN KEY (enrollment_id, tenant_id, participant_id, campaign_id) REFERENCES campaign.enrollment(id, tenant_id, participant_id, campaign_id),
  CHECK (expires_at > created_at AND expires_at <= created_at + interval '24 hours')
);
CREATE UNIQUE INDEX uq_form_link_open ON campaign.form_link (participant_id, purpose) WHERE used_at IS NULL AND revoked_at IS NULL;

CREATE TABLE campaign.link_session (
  id uuid PRIMARY KEY,
  tenant_id uuid NOT NULL,
  campaign_id uuid NOT NULL,
  invite_id uuid,
  form_link_id uuid,
  participant_id uuid,
  token_sha256 app.sha256 NOT NULL UNIQUE,
  cpf_attempts smallint NOT NULL DEFAULT 0 CHECK (cpf_attempts BETWEEN 0 AND 5),
  idle_expires_at timestamptz NOT NULL,
  absolute_expires_at timestamptz NOT NULL,
  revoked_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (id, tenant_id),
  FOREIGN KEY (campaign_id, tenant_id) REFERENCES campaign.campaign(id, tenant_id),
  FOREIGN KEY (invite_id, tenant_id) REFERENCES campaign.invite(id, tenant_id),
  FOREIGN KEY (form_link_id, tenant_id) REFERENCES campaign.form_link(id, tenant_id),
  FOREIGN KEY (participant_id, tenant_id) REFERENCES participant.participant(id, tenant_id),
  CHECK (num_nonnulls(invite_id, form_link_id) = 1)
);

-- ===== identity (cofre) =====
CREATE SCHEMA identity;
CREATE TABLE identity.participant_identity (
  participant_id uuid PRIMARY KEY,
  tenant_id uuid NOT NULL,
  wrapped_dek bytea NOT NULL,
  kek_version smallint NOT NULL CHECK (kek_version > 0),
  cpf_ct bytea NOT NULL,
  phone_ct bytea,
  phone_collected_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY (participant_id, tenant_id) REFERENCES participant.participant(id, tenant_id),
  CHECK ((phone_ct IS NULL) = (phone_collected_at IS NULL))
);
CREATE TABLE identity.contact_lookup (
  id uuid PRIMARY KEY,
  tenant_id uuid NOT NULL,
  participant_id uuid NOT NULL,
  kind text NOT NULL CHECK (kind IN ('CPF','PHONE')),
  hmac app.sha256 NOT NULL,
  hmac_key_version smallint NOT NULL CHECK (hmac_key_version > 0),
  retired_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY (participant_id, tenant_id) REFERENCES participant.participant(id, tenant_id)
);
CREATE UNIQUE INDEX uq_contact_lookup_tenant ON identity.contact_lookup (tenant_id, kind, hmac_key_version, hmac) WHERE retired_at IS NULL;

-- ===== privacy =====
CREATE SCHEMA privacy;
CREATE TABLE privacy.purpose (
  code varchar(40) PRIMARY KEY, label text NOT NULL, description text NOT NULL, legal_basis_ref text, active boolean NOT NULL DEFAULT false
);
CREATE TABLE privacy.notice (
  id uuid PRIMARY KEY, code varchar(40) NOT NULL UNIQUE, audience text NOT NULL DEFAULT 'PARTICIPANT' CHECK (audience = 'PARTICIPANT'),
  title text NOT NULL, created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE privacy.notice_version (
  id uuid PRIMARY KEY,
  notice_id uuid NOT NULL REFERENCES privacy.notice(id),
  version_label varchar(30) NOT NULL,
  language varchar(10) NOT NULL DEFAULT 'pt-BR',
  steps_count smallint NOT NULL CHECK (steps_count BETWEEN 1 AND 20),
  body_text text NOT NULL,
  body_sha256 app.sha256 NOT NULL,
  parameters jsonb NOT NULL DEFAULT '{}',
  status text NOT NULL DEFAULT 'DRAFT' CHECK (status IN ('DRAFT','PUBLISHED','RETIRED')),
  approved_by_user_id uuid REFERENCES iam.user_account(id),
  published_at timestamptz,
  retired_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (notice_id, version_label)
);
CREATE UNIQUE INDEX uq_notice_version_published ON privacy.notice_version (notice_id, language) WHERE status = 'PUBLISHED';
CREATE TABLE privacy.notice_step (
  notice_version_id uuid NOT NULL REFERENCES privacy.notice_version(id),
  step_number smallint NOT NULL CHECK (step_number > 0),
  title text NOT NULL CHECK (char_length(title) <= 120),
  summary text,
  body_text text NOT NULL,
  body_sha256 app.sha256 NOT NULL,
  PRIMARY KEY (notice_version_id, step_number)
);
CREATE TABLE privacy.notice_version_purpose (
  notice_version_id uuid NOT NULL REFERENCES privacy.notice_version(id),
  purpose_code varchar(40) NOT NULL REFERENCES privacy.purpose(code),
  required boolean NOT NULL DEFAULT true,
  ordinal smallint NOT NULL CHECK (ordinal > 0),
  PRIMARY KEY (notice_version_id, purpose_code),
  UNIQUE (notice_version_id, ordinal)
);
-- imutabilidade das versões publicadas
CREATE FUNCTION app.forbid_mutation_if_published() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE st text; vid uuid;
BEGIN
  vid := COALESCE(NEW.notice_version_id, OLD.notice_version_id);
  SELECT status INTO st FROM privacy.notice_version WHERE id = vid;
  IF st IS DISTINCT FROM 'DRAFT' THEN
    RAISE EXCEPTION 'versão publicada é imutável' USING ERRCODE = 'P0001';
  END IF;
  RETURN COALESCE(NEW, OLD);
END $$;
CREATE TRIGGER trg_immutable BEFORE INSERT OR UPDATE OR DELETE ON privacy.notice_step FOR EACH ROW EXECUTE FUNCTION app.forbid_mutation_if_published();
CREATE TRIGGER trg_immutable BEFORE INSERT OR UPDATE OR DELETE ON privacy.notice_version_purpose FOR EACH ROW EXECUTE FUNCTION app.forbid_mutation_if_published();
CREATE FUNCTION app.notice_version_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF TG_OP = 'DELETE' THEN
    IF OLD.status <> 'DRAFT' THEN RAISE EXCEPTION 'versão publicada é imutável' USING ERRCODE='P0001'; END IF;
    RETURN OLD;
  END IF;
  IF OLD.status <> 'DRAFT' AND (NEW.body_text, NEW.body_sha256, NEW.version_label, NEW.steps_count, NEW.parameters) IS DISTINCT FROM
     (OLD.body_text, OLD.body_sha256, OLD.version_label, OLD.steps_count, OLD.parameters) THEN
    RAISE EXCEPTION 'conteúdo de versão publicada é imutável' USING ERRCODE='P0001';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER trg_guard BEFORE UPDATE OR DELETE ON privacy.notice_version FOR EACH ROW EXECUTE FUNCTION app.notice_version_guard();
CREATE FUNCTION app.contract_term_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF TG_OP = 'DELETE' THEN RAISE EXCEPTION 'termo não pode ser apagado' USING ERRCODE='P0001'; END IF;
  IF OLD.status <> 'DRAFT' AND (NEW.body_text, NEW.body_sha256, NEW.version_label, NEW.term_code, NEW.parameters) IS DISTINCT FROM
     (OLD.body_text, OLD.body_sha256, OLD.version_label, OLD.term_code, OLD.parameters) THEN
    RAISE EXCEPTION 'conteúdo de termo publicado é imutável' USING ERRCODE='P0001';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER trg_guard BEFORE UPDATE OR DELETE ON org.contract_term_version FOR EACH ROW EXECUTE FUNCTION app.contract_term_guard();

CREATE TABLE privacy.consent_receipt (
  id uuid PRIMARY KEY,
  tenant_id uuid NOT NULL,
  participant_id uuid NOT NULL,
  notice_version_id uuid NOT NULL REFERENCES privacy.notice_version(id),
  notice_body_sha256 app.sha256 NOT NULL,
  cpf_masked char(14) NOT NULL CHECK (cpf_masked ~ '^\*\*\*\.[0-9]{3}\.[0-9]{3}-\*\*$'),
  accepted_purposes text[] NOT NULL CHECK (cardinality(accepted_purposes) >= 3),
  steps_viewed smallint[] NOT NULL,
  issued_at timestamptz NOT NULL DEFAULT now(),
  content_sha256 app.sha256 NOT NULL,
  UNIQUE (id, tenant_id),
  UNIQUE (participant_id, notice_version_id),
  FOREIGN KEY (participant_id, tenant_id) REFERENCES participant.participant(id, tenant_id)
);
CREATE TABLE privacy.consent_event (
  id uuid PRIMARY KEY,
  tenant_id uuid NOT NULL,
  participant_id uuid NOT NULL,
  notice_version_id uuid NOT NULL,
  purpose_code varchar(40) NOT NULL,
  decision text NOT NULL CHECK (decision IN ('GRANTED','DENIED','REVOKED')),
  channel text NOT NULL CHECK (channel IN ('WHATSAPP','WEB')),
  source text NOT NULL CHECK (source IN ('whatsapp_bot','web')),
  receipt_id uuid,
  link_session_id uuid,
  evidence_ref varchar(200),
  service_client_id uuid REFERENCES iam.service_client(id),
  client_occurred_at timestamptz,
  recorded_at timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY (participant_id, tenant_id) REFERENCES participant.participant(id, tenant_id),
  FOREIGN KEY (notice_version_id, purpose_code) REFERENCES privacy.notice_version_purpose(notice_version_id, purpose_code),
  FOREIGN KEY (receipt_id, tenant_id) REFERENCES privacy.consent_receipt(id, tenant_id),
  CHECK (decision <> 'GRANTED' OR (source = 'web' AND channel = 'WEB' AND receipt_id IS NOT NULL)),
  CHECK (decision <> 'REVOKED' OR source IN ('web','whatsapp_bot'))
);
CREATE INDEX ix_consent_event_participant ON privacy.consent_event (participant_id, purpose_code, recorded_at DESC);
CREATE TABLE privacy.consent_step_view (
  id uuid PRIMARY KEY,
  tenant_id uuid NOT NULL,
  link_session_id uuid NOT NULL,
  notice_version_id uuid NOT NULL,
  step_number smallint NOT NULL,
  viewed_at timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY (link_session_id, tenant_id) REFERENCES campaign.link_session(id, tenant_id),
  FOREIGN KEY (notice_version_id, step_number) REFERENCES privacy.notice_step(notice_version_id, step_number),
  UNIQUE (link_session_id, notice_version_id, step_number)
);
CREATE TABLE privacy.data_subject_request (
  id uuid PRIMARY KEY,
  tenant_id uuid NOT NULL,
  participant_id uuid NOT NULL,
  request_type text NOT NULL CHECK (request_type IN ('ACCESS','PORTABILITY','CORRECTION','DELETION','ANONYMIZATION','CONSENT_INFO','ACCESS_HISTORY')),
  status text NOT NULL DEFAULT 'RECEIVED' CHECK (status IN ('RECEIVED','IN_PROGRESS','COMPLETED','REJECTED')),
  channel text NOT NULL CHECK (channel IN ('WHATSAPP','WEB','EMAIL')),
  received_at timestamptz NOT NULL DEFAULT now(),
  due_at timestamptz NOT NULL,
  completed_at timestamptz,
  handled_by_user_id uuid REFERENCES iam.user_account(id),
  outcome_code varchar(40),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY (participant_id, tenant_id) REFERENCES participant.participant(id, tenant_id)
);

-- ===== audit e integração =====
CREATE SCHEMA audit;
CREATE TABLE audit.access_event (
  id uuid PRIMARY KEY,
  tenant_id uuid,
  occurred_at timestamptz NOT NULL DEFAULT now(),
  actor_kind text NOT NULL CHECK (actor_kind IN ('PARTICIPANT','COMPANY','ADMIN','SERVICE','SYSTEM')),
  actor_ref text,
  campaign_id uuid,
  participant_id uuid,
  action text NOT NULL CHECK (char_length(action) <= 80),
  resource text CHECK (char_length(resource) <= 120),
  scope_label text CHECK (char_length(scope_label) <= 200),
  outcome text NOT NULL CHECK (outcome IN ('ALLOWED','BLOCKED')),
  reason_code varchar(60),
  request_id text
);
CREATE INDEX ix_access_event_participant ON audit.access_event (participant_id, occurred_at DESC);
CREATE INDEX ix_access_event_tenant ON audit.access_event (tenant_id, occurred_at DESC);

CREATE SCHEMA integration;
CREATE TABLE integration.outbox_event (
  id bigserial PRIMARY KEY,
  event_id uuid NOT NULL UNIQUE,
  tenant_id uuid NOT NULL,
  event_type text NOT NULL,
  participant_ref varchar(40),
  payload jsonb NOT NULL DEFAULT '{}',
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE integration.idempotency_key (
  scope text NOT NULL,
  key text NOT NULL,
  request_sha256 app.sha256 NOT NULL,
  response_status smallint NOT NULL,
  response_body jsonb NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (scope, key)
);

-- ===== append-only =====
SELECT app.make_append_only('privacy.consent_event');
SELECT app.make_append_only('privacy.consent_receipt');
SELECT app.make_append_only('org.commitment_signature_event');
SELECT app.make_append_only('org.contract_acceptance');
SELECT app.make_append_only('audit.access_event');

-- ===== RLS =====
SELECT app.enable_tenant_rls('org.department');
SELECT app.enable_tenant_rls('org.company_contact');
SELECT app.enable_tenant_rls('org.contract_acceptance');
SELECT app.enable_tenant_rls('org.commitment_signature_event');
SELECT app.enable_tenant_rls('org.pilot_context');
SELECT app.enable_tenant_rls('campaign.campaign');
SELECT app.enable_tenant_rls('campaign.invite');
SELECT app.enable_tenant_rls('campaign.enrollment');
SELECT app.enable_tenant_rls('campaign.form_link');
SELECT app.enable_tenant_rls('campaign.link_session');
SELECT app.enable_tenant_rls('participant.participant');
SELECT app.enable_tenant_rls('identity.participant_identity');
SELECT app.enable_tenant_rls('identity.contact_lookup');
SELECT app.enable_tenant_rls('privacy.consent_receipt');
SELECT app.enable_tenant_rls('privacy.consent_event');
SELECT app.enable_tenant_rls('privacy.consent_step_view');
SELECT app.enable_tenant_rls('privacy.data_subject_request');
SELECT app.enable_tenant_rls('integration.outbox_event');
SELECT app.allow_platform_read('integration.outbox_event');
SELECT app.enable_tenant_rls('org.company', 'id');
SELECT app.allow_platform_read('org.company', 'id');
SELECT app.allow_platform_read('campaign.campaign');
SELECT app.allow_platform_read('org.department');
SELECT app.allow_platform_read('org.company_contact');
SELECT app.allow_platform_read('org.contract_acceptance');
SELECT app.allow_platform_read('org.commitment_signature_event');
SELECT app.allow_platform_read('campaign.invite');
SELECT app.allow_platform_read('org.pilot_context');
-- a auditoria não tem RLS por tenant (eventos pré-tenant), mas o app só insere e consulta por filtro explícito

-- ===== grants =====
DO $$ DECLARE s text; BEGIN
  FOREACH s IN ARRAY ARRAY['iam','org','campaign','participant','identity','privacy','audit','integration'] LOOP
    EXECUTE format('GRANT USAGE ON SCHEMA %I TO integra_app, integra_definer', s);
    EXECUTE format('GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA %I TO integra_app', s);
    EXECUTE format('GRANT SELECT ON ALL TABLES IN SCHEMA %I TO integra_definer', s);
    EXECUTE format('GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA %I TO integra_app', s);
  END LOOP;
END $$;
REVOKE UPDATE, DELETE ON privacy.consent_event, privacy.consent_receipt, org.commitment_signature_event,
  org.contract_acceptance, audit.access_event FROM integra_app;
REVOKE UPDATE, DELETE, TRUNCATE ON privacy.notice_step, privacy.notice_version_purpose FROM integra_app;
GRANT INSERT ON privacy.notice_step, privacy.notice_version_purpose TO integra_app;
-- sem DELETE em versões de aviso/termo
REVOKE DELETE ON privacy.notice_version, org.contract_term_version FROM integra_app;
-- cofre de identidade acessível só ao papel da aplicação via módulo identity (aplicação não loga o conteúdo)

-- ===== funções de resolução de token (sem tenant ainda) =====
CREATE FUNCTION campaign.resolve_invite(p_hash bytea)
RETURNS TABLE (invite_id uuid, tenant_id uuid, campaign_id uuid, department_id uuid, status text, expires_at timestamptz,
               use_count smallint, max_uses smallint, revoked_at timestamptz)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, campaign AS $$
  SELECT i.id, i.tenant_id, i.campaign_id, i.department_id, i.status, i.expires_at, i.use_count, i.max_uses, i.revoked_at
  FROM campaign.invite i WHERE i.token_sha256 = p_hash $$;
CREATE FUNCTION campaign.resolve_form_link(p_hash bytea)
RETURNS TABLE (form_link_id uuid, tenant_id uuid, campaign_id uuid, participant_id uuid, purpose text,
               expires_at timestamptz, used_at timestamptz, revoked_at timestamptz)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, campaign AS $$
  SELECT f.id, f.tenant_id, f.campaign_id, f.participant_id, f.purpose, f.expires_at, f.used_at, f.revoked_at
  FROM campaign.form_link f WHERE f.token_sha256 = p_hash $$;
CREATE FUNCTION campaign.resolve_link_session(p_hash bytea)
RETURNS TABLE (session_id uuid, tenant_id uuid, campaign_id uuid, invite_id uuid, form_link_id uuid, participant_id uuid,
               cpf_attempts smallint, idle_expires_at timestamptz, absolute_expires_at timestamptz, revoked_at timestamptz)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, campaign AS $$
  SELECT s.id, s.tenant_id, s.campaign_id, s.invite_id, s.form_link_id, s.participant_id, s.cpf_attempts,
         s.idle_expires_at, s.absolute_expires_at, s.revoked_at
  FROM campaign.link_session s WHERE s.token_sha256 = p_hash $$;
CREATE FUNCTION participant.resolve_ref(p_ref text)
RETURNS TABLE (participant_id uuid, tenant_id uuid)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, participant AS $$
  SELECT p.id, p.tenant_id FROM participant.participant p WHERE p.participant_ref = p_ref $$;
ALTER FUNCTION campaign.resolve_invite(bytea) OWNER TO integra_definer;
ALTER FUNCTION campaign.resolve_form_link(bytea) OWNER TO integra_definer;
ALTER FUNCTION campaign.resolve_link_session(bytea) OWNER TO integra_definer;
ALTER FUNCTION participant.resolve_ref(text) OWNER TO integra_definer;
GRANT EXECUTE ON FUNCTION campaign.resolve_invite(bytea), campaign.resolve_form_link(bytea),
  campaign.resolve_link_session(bytea), participant.resolve_ref(text) TO integra_app;
