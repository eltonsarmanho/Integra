-- INTEGRA 0.2.0: avaliações (T0/T1). Catálogo como documento versionado e imutável (simplificação do MVP,
-- ver TDD-001: a normalização em item/opção fica para a etapa seguinte).
CREATE SCHEMA assessment;

CREATE TABLE assessment.catalog_version (
  id uuid PRIMARY KEY,
  code varchar(40) NOT NULL,
  version_label varchar(30) NOT NULL,
  content jsonb NOT NULL,
  content_sha256 app.sha256 NOT NULL,
  status text NOT NULL DEFAULT 'DRAFT' CHECK (status IN ('DRAFT','PUBLISHED','RETIRED')),
  approved boolean NOT NULL DEFAULT false,
  published_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (code, version_label)
);
CREATE UNIQUE INDEX uq_catalog_published ON assessment.catalog_version (code) WHERE status = 'PUBLISHED';
CREATE FUNCTION app.catalog_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF TG_OP = 'DELETE' THEN RAISE EXCEPTION 'catálogo não pode ser apagado' USING ERRCODE='P0001'; END IF;
  IF OLD.status <> 'DRAFT' AND (NEW.content, NEW.content_sha256, NEW.version_label, NEW.code) IS DISTINCT FROM
     (OLD.content, OLD.content_sha256, OLD.version_label, OLD.code) THEN
    RAISE EXCEPTION 'catálogo publicado é imutável' USING ERRCODE='P0001';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER trg_guard BEFORE UPDATE OR DELETE ON assessment.catalog_version FOR EACH ROW EXECUTE FUNCTION app.catalog_guard();

CREATE TABLE assessment.assessment_session (
  id uuid PRIMARY KEY,
  tenant_id uuid NOT NULL,
  participant_id uuid NOT NULL,
  campaign_id uuid NOT NULL,
  assessment_ref varchar(30) NOT NULL UNIQUE,
  kind text NOT NULL CHECK (kind IN ('T0','T1')),
  catalog_version_id uuid NOT NULL REFERENCES assessment.catalog_version(id),
  status text NOT NULL DEFAULT 'IN_PROGRESS' CHECK (status IN ('IN_PROGRESS','COMPLETED','EXPIRED','DISCARDED')),
  completed_modules text[] NOT NULL DEFAULT '{}',
  data_reference date,
  started_at timestamptz NOT NULL DEFAULT now(),
  expires_at timestamptz NOT NULL,
  completed_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (id, tenant_id),
  FOREIGN KEY (participant_id, tenant_id) REFERENCES participant.participant(id, tenant_id),
  FOREIGN KEY (campaign_id, tenant_id) REFERENCES campaign.campaign(id, tenant_id),
  CHECK ((status = 'COMPLETED') = (completed_at IS NOT NULL))
);
-- um rascunho aberto por participante e tipo
CREATE UNIQUE INDEX uq_assessment_open ON assessment.assessment_session (participant_id, kind) WHERE status = 'IN_PROGRESS';
CREATE UNIQUE INDEX uq_assessment_done ON assessment.assessment_session (participant_id, kind) WHERE status = 'COMPLETED';
CREATE TRIGGER trg_touch BEFORE UPDATE ON assessment.assessment_session FOR EACH ROW EXECUTE FUNCTION app.touch_updated_at();

CREATE TABLE assessment.answer (
  id uuid PRIMARY KEY,
  tenant_id uuid NOT NULL,
  session_id uuid NOT NULL,
  module_code varchar(4) NOT NULL,
  item_code varchar(10) NOT NULL,
  answer_state text NOT NULL CHECK (answer_state IN ('ANSWERED','SKIPPED','NOT_APPLICABLE','DECLINED')),
  value jsonb,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (session_id, item_code),
  FOREIGN KEY (session_id, tenant_id) REFERENCES assessment.assessment_session(id, tenant_id),
  CHECK ((answer_state = 'ANSWERED') = (value IS NOT NULL))
);
CREATE TRIGGER trg_touch BEFORE UPDATE ON assessment.answer FOR EACH ROW EXECUTE FUNCTION app.touch_updated_at();

CREATE TABLE assessment.score (
  id uuid PRIMARY KEY,
  tenant_id uuid NOT NULL,
  session_id uuid NOT NULL,
  score_code varchar(30) NOT NULL,
  value numeric NOT NULL,
  rule_version smallint NOT NULL,
  computed_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (session_id, score_code),
  FOREIGN KEY (session_id, tenant_id) REFERENCES assessment.assessment_session(id, tenant_id)
);
SELECT app.make_append_only('assessment.score');
SELECT app.enable_tenant_rls('assessment.assessment_session');
SELECT app.enable_tenant_rls('assessment.answer');
SELECT app.enable_tenant_rls('assessment.score');

DO $$ BEGIN
  GRANT USAGE ON SCHEMA assessment TO integra_app, integra_definer;
  GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA assessment TO integra_app;
  REVOKE UPDATE, DELETE ON assessment.score FROM integra_app;
  REVOKE DELETE ON assessment.catalog_version FROM integra_app;
END $$;
