import { afterEach, describe, expect, it, vi } from 'vitest';
import { ApiError, messageForCode, messageForError, messageForFieldCode } from './errors';
import { api, setCsrfToken } from './client';

afterEach(() => {
  vi.unstubAllGlobals();
  setCsrfToken(null);
});

function problem(status: number, code: string, extra: Record<string, unknown> = {}, headers: Record<string, string> = {}) {
  return new Response(JSON.stringify({ type: 'about:blank', title: 't', status, code, correlation_id: 'c', ...extra }), {
    status,
    headers: { 'Content-Type': 'application/problem+json', ...headers },
  });
}

describe('mapeamento de erros', () => {
  it('traduz códigos conhecidos para pt-BR', () => {
    expect(messageForCode('invalid_link')).toMatch(/link/i);
    expect(messageForCode('link_expired')).toMatch(/venceu/);
    expect(messageForCode('consent_required')).toMatch(/consentimento/i);
  });
  it('cai no status e depois no erro genérico', () => {
    expect(messageForCode('desconhecido', 404)).toBe(messageForCode('not_found'));
    expect(messageForCode('desconhecido')).toBe(messageForCode('internal_error'));
  });
  it('429 informa a espera', () => {
    const e = new ApiError({ status: 429, code: 'rate_limited', retryAfterSeconds: 120 });
    expect(messageForError(e)).toMatch(/2 minutos/);
  });
  it('mensagens por campo', () => {
    expect(messageForFieldCode('sector_total_mismatch')).toMatch(/soma/i);
  });
  it('nenhuma mensagem usa ponto e vírgula nem travessão', () => {
    for (const code of ['invalid_link', 'link_expired', 'draft_expired', 'invalid_logo', 'rate_limited', 'network_error']) {
      expect(messageForCode(code)).not.toMatch(/[;—]/);
    }
  });
});

describe('cliente HTTP', () => {
  it('converte application/problem+json em ApiError sem expor detail', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => problem(401, 'cpf_confirmation_required', { detail: 'valor sensivel 123' })));
    const err = await api.post('/participant/sessions', { token: 'x' }).catch((e: unknown) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect((err as ApiError).code).toBe('cpf_confirmation_required');
    expect((err as ApiError).status).toBe(401);
    expect(messageForError(err)).not.toContain('sensivel');
  });

  it('lê Retry-After e erros por campo', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => problem(429, 'rate_limited', { errors: [{ field: '/a', code: 'required' }] }, { 'Retry-After': '30' })),
    );
    const err = (await api.get('/x').catch((e: unknown) => e)) as ApiError;
    expect(err.retryAfterSeconds).toBe(30);
    expect(err.errors).toEqual([{ field: '/a', code: 'required' }]);
  });

  it('envia CSRF, chave de idempotência e credenciais só nas escritas', async () => {
    const fetchMock = vi.fn(async () => new Response(JSON.stringify({ ok: true }), { status: 200 }));
    vi.stubGlobal('fetch', fetchMock);
    setCsrfToken('csrf-teste');
    await api.get('/a');
    await api.put('/b', { x: 1 });
    const get = fetchMock.mock.calls[0] as unknown as [string, RequestInit];
    const put = fetchMock.mock.calls[1] as unknown as [string, RequestInit];
    expect((get[1].headers as Record<string, string>)['X-CSRF-Token']).toBeUndefined();
    const h = put[1].headers as Record<string, string>;
    expect(h['X-CSRF-Token']).toBe('csrf-teste');
    expect(h['Idempotency-Key']).toMatch(/^[0-9a-f-]{36}$/);
    expect(put[1].credentials).toBe('same-origin');
    expect(put[0]).toBe('/api/v1/b');
  });

  it('falha de rede vira network_error', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => { throw new TypeError('x'); }));
    const err = (await api.get('/a').catch((e: unknown) => e)) as ApiError;
    expect(err.code).toBe('network_error');
  });
});
