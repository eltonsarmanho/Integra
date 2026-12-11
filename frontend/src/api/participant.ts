import { api, newIdempotencyKey } from './client';
import type {
  AccessHistoryPage,
  AssessmentSession,
  AssessmentSummary,
  ConsentReceipt,
  FormAnswer,
  ModuleSaveResult,
  Notice,
  NoticeStep,
  ParticipantSession,
  RawNotice,
  WithdrawResult,
} from './types';

const P = '/participant';

export function createSession(token: string, cpf?: string) {
  return api.post<ParticipantSession>(`${P}/sessions`, cpf ? { token, cpf } : { token });
}

/** Aceita o formato do contrato (`text`) e o do backend atual (`summary` e `official_text`). */
export function normalizeNotice(raw: RawNotice): Notice {
  const steps: NoticeStep[] = [...raw.steps]
    .sort((a, b) => a.step - b.step)
    .map((s) => {
      const official = s.official_text ?? s.text ?? '';
      return { step: s.step, title: s.title, summary: s.summary ?? null, officialText: official };
    });
  return {
    noticeVersionId: raw.notice_version_id,
    version: raw.version,
    approved: typeof raw.approved === 'boolean' ? raw.approved : undefined,
    steps,
    acceptances: raw.acceptances,
  };
}

export async function getNotice(): Promise<Notice> {
  return normalizeNotice(await api.get<RawNotice>(`${P}/consent/notice`));
}

export function recordStepViewed(step: number, noticeVersionId: string) {
  return api.post<void>(`${P}/consent/steps/${step}/viewed`, { notice_version_id: noticeVersionId });
}

export function grantConsent(
  body: { notice_version_id: string; cpf: string; acceptances: Record<string, boolean> },
  idempotencyKey: string,
) {
  return api.post<ConsentReceipt>(`${P}/consent`, body, { idempotencyKey });
}

export const getReceipt = () => api.get<ConsentReceipt>(`${P}/consent/receipt`);
export const withdraw = () => api.post<WithdrawResult>(`${P}/consent/withdraw`, { confirmed: true });
export const getAccessHistory = (after?: string) =>
  api.get<AccessHistoryPage>(`${P}/access-history`, { query: { after, limit: 20 } });

export const getCurrentAssessment = () => api.get<AssessmentSession>(`${P}/assessments/current`);
export const saveModule = (ref: string, module: string, catalogVersion: string, answers: FormAnswer[], key?: string) =>
  api.put<ModuleSaveResult>(
    `${P}/assessments/${encodeURIComponent(ref)}/modules/${encodeURIComponent(module)}`,
    { catalog_version: catalogVersion, answers },
    { idempotencyKey: key ?? newIdempotencyKey() },
  );
export const restartAssessment = (ref: string) =>
  api.post<AssessmentSession>(`${P}/assessments/${encodeURIComponent(ref)}/restart`, { confirmed: true });
export const completeAssessment = (ref: string) =>
  api.post<AssessmentSummary>(`${P}/assessments/${encodeURIComponent(ref)}/complete`, { confirmed: true });
