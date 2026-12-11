// Mock local de /api/v1/admin/* para desenvolver o painel sem o backend. Dados sintéticos.
// Uso: npm run mock (porta 8001) e, em outro terminal, VITE_API_PROXY=http://localhost:8001 npm run dev
// Login de teste: admin@exemplo.invalid com a senha "senha-sintetica" e TOTP "123456".
import http from 'node:http';

const PORT = Number(process.env.MOCK_PORT ?? 8001);
const CSRF = 'csrf-sintetico-mock';
const companies = [
  {
    id: 'c0000000-0000-4000-8000-000000000001',
    legal_name: 'Empresa Sintética Ltda',
    cnpj: '11222333000181',
    status: 'PENDING_REVIEW',
    campaign: { id: 'a0000000-0000-4000-8000-000000000001', status: 'PENDING_REVIEW', compliance_status: 'SIGNED' },
    acceptances: [],
    departments: [
      { id: 'd0000000-0000-4000-8000-000000000001', name: 'Operações', headcount: 80 },
      { id: 'd0000000-0000-4000-8000-000000000002', name: 'Administrativo', headcount: 40 },
    ],
  },
];

function send(res, status, body, type = 'application/json') {
  res.writeHead(status, { 'Content-Type': type });
  res.end(body === undefined ? '' : JSON.stringify(body));
}
const problem = (res, status, code) => send(res, status, { type: 'about:blank', title: code, status, code, correlation_id: 'mock' }, 'application/problem+json');

http
  .createServer((req, res) => {
    let raw = '';
    req.on('data', (c) => (raw += c));
    req.on('end', () => {
      const url = new URL(req.url, 'http://x');
      const body = raw ? JSON.parse(raw) : {};
      const p = url.pathname;
      if (p === '/api/v1/admin/auth/login') {
        if (body.password !== 'senha-sintetica') return problem(res, 401, 'unauthorized');
        if (!body.totp) return problem(res, 401, 'mfa_required');
        if (body.totp !== '123456') return problem(res, 401, 'invalid_totp');
        res.setHeader('Set-Cookie', 'integra_admin=mock; HttpOnly; SameSite=Strict; Path=/api/v1/admin');
        return send(res, 200, { csrf_token: CSRF, user: { display_name: 'Admin Sintético' } });
      }
      if (!p.startsWith('/api/v1/admin/')) return problem(res, 404, 'not_found');
      if (!(req.headers.cookie ?? '').includes('integra_admin=')) return problem(res, 401, 'unauthorized');
      if (req.method !== 'GET' && req.headers['x-csrf-token'] !== CSRF) return problem(res, 403, 'csrf_failed');
      if (p.endsWith('/auth/logout')) return send(res, 204);
      if (p.endsWith('/registration-invites')) return send(res, 201, { id: 'ri_mock', url: `http://localhost:5173/cadastro#t=SINTETICO-${'x'.repeat(40)}` });
      if (p.endsWith('/companies') && req.method === 'GET') return send(res, 200, { items: companies });
      let m = /\/companies\/([^/]+)\/approve$/.exec(p);
      if (m) {
        const c = companies.find((x) => x.id === m[1]);
        if (!c) return problem(res, 404, 'not_found');
        c.status = 'ACTIVE';
        return send(res, 200, { status: 'ACTIVE' });
      }
      m = /\/campaigns\/([^/]+)\/activate$/.exec(p);
      if (m) {
        const c = companies.find((x) => x.campaign.id === m[1]);
        if (!c) return problem(res, 404, 'not_found');
        if (c.status !== 'ACTIVE') return problem(res, 409, 'company_not_approved');
        c.campaign.status = 'ACTIVE';
        return send(res, 200, { status: 'ACTIVE' });
      }
      m = /\/campaigns\/([^/]+)\/invites$/.exec(p);
      if (m) {
        const items = Array.from({ length: body.count ?? 1 }, (_, i) => ({
          invite_ref: `iv_mock_${i + 1}`,
          url: `http://localhost:5173/participante#t=SINTETICO-${String(i + 1).padStart(3, '0')}${'y'.repeat(36)}`,
          expires_at: new Date(Date.now() + 14 * 864e5).toISOString(),
        }));
        return send(res, 201, { items });
      }
      if (/\/adhesion$/.test(p)) {
        return send(res, 200, {
          items: [
            { department_id: companies[0].departments[0].id, name: 'Operações', headcount: 80, invited: 10, consented: 7, suppressed: false },
            { department_id: companies[0].departments[1].id, name: 'Administrativo', headcount: 40, invited: 3, consented: null, suppressed: true },
          ],
        });
      }
      return problem(res, 404, 'not_found');
    });
  })
  .listen(PORT, () => console.log(`Mock de /admin em http://localhost:${PORT}`));
