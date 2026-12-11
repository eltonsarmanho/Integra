import { api } from './client';
import type {
  CnpjLookupResult,
  CommitmentTerm,
  CompanyDraft,
  CompanySession,
  CompanySubmitResult,
  LogoResult,
} from './types';

const C = '/onboarding/company';

export const createCompanySession = (token: string) => api.post<CompanySession>(`${C}/sessions`, { token });
export const getDraft = () => api.get<CompanyDraft>(`${C}/draft`);
export const saveDraftStep = (step: number, body: unknown) => api.put<CompanyDraft>(`${C}/draft/steps/${step}`, body);
export const lookupCnpj = (cnpj: string) => api.get<CnpjLookupResult>(`${C}/cnpj-lookup/${cnpj}`);
export function uploadLogo(file: File) {
  const form = new FormData();
  form.append('file', file, 'logo.png');
  return api.postForm<LogoResult>(`${C}/logo`, form);
}
export const getCommitmentTerm = () => api.get<CommitmentTerm>(`${C}/commitment-term`);
export const submitCompany = (body: {
  acceptances: { data_processing: boolean; brand_use: boolean; employee_communication: boolean };
  commitment: { term_version_id: string; decision: 'SIGNED' | 'DECLINED' };
}) => api.post<CompanySubmitResult>(`${C}/submit`, body);
