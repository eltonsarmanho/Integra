import { api } from './client';
import type { AdhesionRow, AdminCompany, InviteItem } from './types';

const A = '/admin';

export const login = (email: string, password: string, totp?: string) =>
  api.post<{ csrf_token: string; user?: { display_name?: string } }>(
    `${A}/auth/login`,
    totp ? { email, password, totp } : { email, password },
  );
export const logout = () => api.post<void>(`${A}/auth/logout`);
export const issueRegistrationInvite = (prospect_label: string, valid_days: number) =>
  api.post<{ id: string; url: string }>(`${A}/registration-invites`, { prospect_label, valid_days });
export const listCompanies = () => api.get<{ items: AdminCompany[] }>(`${A}/companies`);
export const approveCompany = (id: string) => api.post<{ status: string }>(`${A}/companies/${encodeURIComponent(id)}/approve`);
export const activateCampaign = (id: string) => api.post<{ status?: string }>(`${A}/campaigns/${encodeURIComponent(id)}/activate`);
export const issueInvites = (campaignId: string, department_id: string, count: number) =>
  api.post<{ items: InviteItem[] }>(`${A}/campaigns/${encodeURIComponent(campaignId)}/invites`, {
    department_id,
    count,
    channel: 'WEB_LINK',
  });
export const getAdhesion = (campaignId: string) =>
  api.get<{ items: AdhesionRow[] }>(`${A}/campaigns/${encodeURIComponent(campaignId)}/adhesion`);
