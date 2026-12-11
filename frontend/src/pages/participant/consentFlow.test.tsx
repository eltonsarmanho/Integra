import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ParticipantApp } from './ParticipantApp';
import { setCsrfToken } from '../../api/client';

const TOKEN = 'SINTETICO-NAO-USAR-0000000000000000000000000';

const notice = {
  notice_version_id: 'nv_teste',
  version: '1.0-homologacao',
  text_sha256: '0'.repeat(64),
  published_at: '2026-12-11T00:00:00Z',
  approved: false,
  steps: Array.from({ length: 8 }, (_, i) => ({
    step: i + 1,
    title: `Título da etapa ${i + 1}`,
    summary: `Resumo sintético ${i + 1}.`,
    official_text: `[TEXTO SINTÉTICO] Etapa ${i + 1}.`,
  })),
  acceptances: [
    { purpose: 'terms', text: 'Aceite sintético dos termos', required: true },
    { purpose: 'voluntariness', text: 'Aceite sintético de voluntariedade', required: true },
    { purpose: 'whatsapp_contact', text: 'Aceite sintético de contato', required: true },
  ],
};

const receipt = {
  receipt_ref: 'rc_x',
  notice_version_id: 'nv_teste',
  version: '1.0-homologacao',
  cpf_masked: '***.982.247-**',
  accepted_at: '2026-12-11T09:30:00Z',
  purposes: ['terms', 'voluntariness', 'whatsapp_contact'],
  receipt_sha256: 'a'.repeat(64),
};

function session(consentState = 'NOT_GRANTED') {
  return {
    csrf_token: 'csrf-teste-123',
    expires_at: '2026-12-11T11:30:00Z',
    form: 'CONSENT_AND_T0',
    company: { display_name: 'Empresa Sintética Ltda', logo_url: null },
    campaign: { campaign_ref: 'cp_x', start_date: null, end_date: null },
    consent: { state: consentState, cpf_masked: null },
    assessments: { t0: 'NOT_STARTED', t1: 'NOT_AVAILABLE' },
  };
}

const json = (status: number, body: unknown, ct = 'application/json') =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': ct } });

type Call = { url: string; method: string; headers: Record<string, string>; body: unknown };
let calls: Call[];

function installFetch(handler: (c: Call) => Response) {
  calls = [];
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url: string, init: RequestInit = {}) => {
      const call: Call = {
        url,
        method: init.method ?? 'GET',
        headers: (init.headers ?? {}) as Record<string, string>,
        body: typeof init.body === 'string' ? JSON.parse(init.body) : undefined,
      };
      calls.push(call);
      return handler(call);
    }),
  );
}

beforeEach(() => {
  window.history.replaceState(null, '', `/participante#t=${TOKEN}`);
});

afterEach(() => {
  vi.unstubAllGlobals();
  setCsrfToken(null);
  window.history.replaceState(null, '', '/');
});

describe('fluxo do Termo de consentimento', () => {
  it('troca o token, apaga o fragmento, percorre as 8 etapas e mostra o comprovante do servidor', async () => {
    installFetch((c) => {
      if (c.url.endsWith('/participant/sessions')) return json(201, session());
      if (c.url.endsWith('/consent/notice')) return json(200, notice);
      if (c.url.includes('/consent/steps/')) return new Response(null, { status: 204 });
      if (c.url.endsWith('/participant/consent') && c.method === 'POST') return json(201, receipt);
      return json(404, { code: 'not_found', status: 404, title: 'x', type: 'x', correlation_id: 'c' }, 'application/problem+json');
    });
    const user = userEvent.setup();
    render(<ParticipantApp />);

    expect(await screen.findByRole('heading', { name: 'Título da etapa 1' })).toBeInTheDocument();
    // o token saiu da URL e foi enviado só no corpo da troca
    expect(window.location.hash).toBe('');
    expect(calls[0]?.body).toEqual({ token: TOKEN });
    expect(calls[0]?.url).toBe('/api/v1/participant/sessions');
    // faixa de homologação
    expect(screen.getByText('Versão de homologação, sem validade jurídica')).toBeInTheDocument();
    // texto oficial em seção expansível
    expect(screen.getByText('Texto oficial desta etapa')).toBeInTheDocument();

    for (let i = 1; i <= 7; i++) {
      await user.click(screen.getByRole('button', { name: 'Continuar' }));
      expect(await screen.findByRole('heading', { name: `Título da etapa ${i + 1}` })).toBeInTheDocument();
    }

    // CPF inválido e aceites ausentes são barrados no cliente
    await user.type(screen.getByLabelText(/^CPF/), '11111111111');
    await user.click(screen.getByRole('button', { name: 'Aceitar e registrar' }));
    expect(await screen.findByText(/CPF válido/)).toBeInTheDocument();
    expect(calls.some((c) => c.url.endsWith('/participant/consent'))).toBe(false);

    const cpf = screen.getByLabelText(/^CPF/);
    await user.clear(cpf);
    await user.type(cpf, '52998224725');
    expect(cpf).toHaveValue('529.982.247-25');
    await user.click(screen.getByRole('button', { name: 'Aceitar e registrar' }));
    expect(await screen.findAllByText('Este aceite é obrigatório.')).toHaveLength(3);

    for (const label of [/dos termos/, /voluntariedade/, /de contato/]) {
      await user.click(screen.getByLabelText(label));
    }
    await user.click(screen.getByRole('button', { name: 'Aceitar e registrar' }));

    expect(await screen.findByRole('heading', { name: 'Consentimento registrado' })).toBeInTheDocument();
    expect(screen.getByText('***.982.247-**')).toBeInTheDocument();
    expect(screen.getByText('a'.repeat(64))).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Imprimir comprovante' })).toBeInTheDocument();

    const viewed = calls.filter((c) => c.url.includes('/consent/steps/'));
    expect(viewed.map((c) => c.url.split('/').slice(-2)[0])).toEqual(['1', '2', '3', '4', '5', '6', '7', '8']);
    expect(viewed.every((c) => (c.body as { notice_version_id: string }).notice_version_id === 'nv_teste')).toBe(true);

    const grant = calls.find((c) => c.url.endsWith('/participant/consent'))!;
    expect(grant.headers['X-CSRF-Token']).toBe('csrf-teste-123');
    expect(grant.headers['Idempotency-Key']).toBeTruthy();
    expect(grant.body).toEqual({
      notice_version_id: 'nv_teste',
      cpf: '52998224725',
      acceptances: { terms: true, voluntariness: true, whatsapp_contact: true },
    });

    // nada de dado pessoal ou token em storage
    expect(window.localStorage.length).toBe(0);
    expect(window.sessionStorage.length).toBe(0);
  });

  it('pede o CPF quando o servidor exige confirmação e repete a troca', async () => {
    let n = 0;
    installFetch((c) => {
      if (c.url.endsWith('/participant/sessions')) {
        n += 1;
        return n === 1
          ? json(401, { type: 'x', title: 'x', status: 401, code: 'cpf_confirmation_required', correlation_id: 'c' }, 'application/problem+json')
          : json(201, session('GRANTED'));
      }
      if (c.url.endsWith('/consent/notice')) return json(200, { ...notice, approved: true });
      if (c.url.endsWith('/consent/receipt')) return json(200, receipt);
      return json(404, { code: 'not_found', status: 404 }, 'application/problem+json');
    });
    const user = userEvent.setup();
    render(<ParticipantApp />);

    const field = await screen.findByLabelText('CPF');
    expect(window.location.hash).toBe('');
    await user.type(field, '52998224725');
    await user.click(screen.getByRole('button', { name: 'Confirmar' }));

    // sessão já consentida abre no diagnóstico, e o Termo mostra o comprovante guardado
    await user.click(await screen.findByRole('button', { name: 'Termo de consentimento' }));
    expect(await screen.findByRole('heading', { name: 'Consentimento registrado' })).toBeInTheDocument();
    const sessions = calls.filter((c) => c.url.endsWith('/participant/sessions'));
    expect(sessions).toHaveLength(2);
    expect(sessions[1]?.body).toEqual({ token: TOKEN, cpf: '52998224725' });
    expect(screen.queryByText('Versão de homologação, sem validade jurídica')).not.toBeInTheDocument();
  });

  it.each([
    ['invalid_link', 401, /não é válido/],
    ['link_expired', 410, /venceu/],
  ])('mostra mensagem neutra para %s', async (code, status, re) => {
    installFetch(() => json(status, { type: 'x', title: 'x', status, code, correlation_id: 'c', detail: 'valor 999' }, 'application/problem+json'));
    render(<ParticipantApp />);
    expect(await screen.findByText(re)).toBeInTheDocument();
    expect(screen.queryByText(/999/)).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Tentar de novo' })).not.toBeInTheDocument();
  });

  it('429 mostra a espera e permite tentar de novo', async () => {
    installFetch(() => new Response(JSON.stringify({ code: 'rate_limited', status: 429 }), { status: 429, headers: { 'Content-Type': 'application/problem+json', 'Retry-After': '45' } }));
    render(<ParticipantApp />);
    expect(await screen.findByText(/45 segundos/)).toBeInTheDocument();
    await waitFor(() => expect(screen.getByRole('button', { name: 'Tentar de novo' })).toBeInTheDocument());
  });

  it('sem token no fragmento, orienta a abrir o link', async () => {
    window.history.replaceState(null, '', '/participante');
    installFetch(() => json(500, {}));
    render(<ParticipantApp />);
    expect(await screen.findByText('Abra o link do seu convite')).toBeInTheDocument();
    expect(calls).toHaveLength(0);
  });
});
