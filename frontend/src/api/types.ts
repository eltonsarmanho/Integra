// Tipos derivados de docs/api/openapi.yaml (superfícies participant e onboarding/company).

export interface ParticipantSession {
  csrf_token: string;
  expires_at: string;
  form?: 'CONSENT_AND_T0' | 'T1' | 'T0_RESUME';
  company: { display_name: string; logo_url: string | null };
  campaign: { campaign_ref: string; start_date: string | null; end_date: string | null };
  /** O contrato usa `status`. O backend atual devolve `state`. Os dois são aceitos. */
  consent: { status?: string; state?: string; cpf_masked: string | null; notice_version_id?: string | null };
  assessments: { t0: string; t1: string };
}

export interface RawNoticeStep {
  step: number;
  code?: string;
  title: string;
  /** Contrato: `text`. Backend atual: `summary` e `official_text`. */
  text?: string;
  summary?: string | null;
  official_text?: string | null;
}

export interface NoticeStep {
  step: number;
  title: string;
  summary: string | null;
  officialText: string;
}

export interface AcceptanceText {
  purpose: 'terms' | 'voluntariness' | 'whatsapp_contact';
  text: string;
  required: boolean;
}

export interface RawNotice {
  notice_version_id: string;
  version: string;
  text_sha256: string;
  published_at: string;
  approved?: boolean;
  steps: RawNoticeStep[];
  acceptances: AcceptanceText[];
}

export interface Notice {
  noticeVersionId: string;
  version: string;
  approved: boolean | undefined;
  steps: NoticeStep[];
  acceptances: AcceptanceText[];
}

export interface ConsentReceipt {
  receipt_ref?: string;
  notice_version_id: string;
  version: string;
  cpf_masked: string;
  accepted_at: string;
  purposes?: string[];
  receipt_sha256: string;
}

export interface ApprovedMessage {
  message_ref?: string;
  kind?: string;
  version?: string;
  text: string;
}

export interface WithdrawResult {
  state: string;
  effective_at: string;
  message?: ApprovedMessage;
}

export type AnswerState = 'ANSWERED' | 'SKIPPED' | 'NOT_APPLICABLE' | 'DECLINED';

export interface AssessmentOption {
  code: string;
  label: string;
  exclusive?: boolean;
  opens_text?: boolean;
}

export interface Question {
  code: string;
  text: string;
  type: 'SINGLE_CHOICE' | 'MULTI_CHOICE' | 'NUMBER' | 'TIME' | 'TIME_PAIR' | 'PHONE' | 'DISPLAY_ONLY';
  required: boolean;
  options: AssessmentOption[];
  min: number | null;
  max: number | null;
  unit: string | null;
  allowed_states: AnswerState[];
}

export interface ModuleProgress {
  code: string;
  title: string;
  position: number;
  total: number;
  status: 'NOT_STARTED' | 'IN_PROGRESS' | 'COMPLETED';
}

export interface FormAnswer {
  item_code: string;
  answer_state: AnswerState;
  option_code?: string;
  option_codes?: string[];
  numeric_value?: number;
  time_value?: string;
  time_pair?: { start: string; end: string };
  phone_e164?: string;
  other_text?: string;
}

export interface AssessmentSession {
  assessment_ref: string;
  kind: 'T0' | 'T1';
  status: 'IN_PROGRESS' | 'COMPLETED' | 'EXPIRED';
  catalog_version: string;
  started_at: string;
  expires_at: string;
  current_module: ModuleProgress | null;
  modules: ModuleProgress[];
  items: Question[];
  saved_answers: FormAnswer[];
}

export interface ModuleSaveResult {
  assessment_ref: string;
  module_code: string;
  module_status: string;
  next_module: ModuleProgress | null;
  expires_at: string;
  messages: ApprovedMessage[];
}

export interface AssessmentSummary {
  assessment_ref: string;
  kind: string;
  completed_at: string;
  modules_completed: string[];
  epworth: { score: number; max: number; display: string } | null;
  messages: ApprovedMessage[];
}

export interface AccessHistoryItem {
  occurred_at: string;
  accessor_profile: string;
  purpose: string;
  result: 'ALLOWED' | 'BLOCKED';
}

export interface AccessHistoryPage {
  items: AccessHistoryItem[];
  next_cursor: string | null;
  has_more: boolean;
}

// Empresa

export interface CompanySession {
  csrf_token: string;
  expires_at: string;
  draft_expires_at: string;
}

export interface CompanyAddress {
  street?: string;
  number?: string;
  district?: string;
  city?: string;
  state?: string;
}

export interface CompanyIdentification {
  cnpj: string;
  legal_name: string;
  trade_name?: string;
  sector: string;
  size: string;
  website?: string;
  phone?: string;
  address?: CompanyAddress;
  logo_ref: string;
}

export interface CompanyStructure {
  total_employees: number;
  sectors: { name: string; headcount: number }[];
}

export interface CompanyPerson {
  name: string;
  role?: string;
  email: string;
  phone?: string;
}

export interface CompanyContacts {
  pilot_lead: CompanyPerson;
  dpo: CompanyPerson;
}

export interface CompanyContext {
  wellbeing_program: { exists: boolean; name?: string };
  whatsapp_restriction: { exists: boolean };
  internal_channels: string[];
  expected_start_date: string;
  pilot_duration_days: number;
}

export interface CompanyDraft {
  draft_ref: string;
  current_step: number;
  completed_steps: number[];
  expires_at: string;
  identification: CompanyIdentification | null;
  structure: CompanyStructure | null;
  contacts: CompanyContacts | null;
  context: CompanyContext | null;
}

export interface CnpjLookupResult {
  cnpj: string;
  legal_name: string;
  trade_name: string | null;
  address: CompanyAddress | null;
  source: string;
}

export interface LogoResult {
  logo_ref: string;
  width_px: number;
  height_px: number;
}

export interface CommitmentTerm {
  term_version_id: string;
  version: string;
  text_sha256: string;
  published_at: string;
  clauses: { number: number; title: string; text: string }[];
}

export interface CompanySubmitResult {
  submission_ref: string;
  campaign_ref: string;
  campaign_status: string;
  commitment_status: string;
  submitted_at: string;
  message: ApprovedMessage;
}

// Admin

export interface AdminCompany {
  id: string;
  legal_name: string;
  cnpj?: string;
  status: string;
  campaign: {
    id: string;
    status: string;
    compliance_status?: string;
    duration_days?: number;
    planned_start_date?: string;
  } | null;
  acceptances?: unknown;
  departments: { id: string; name: string; headcount: number }[];
}

export interface AdhesionRow {
  department_id: string;
  name: string;
  headcount: number;
  invited: number;
  consented: number | null;
  suppressed: boolean;
}

export interface InviteItem {
  invite_ref: string;
  url: string;
  expires_at: string;
}
