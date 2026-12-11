# ADR-0007 — Frontend e sessão

Status: APPROVED (plano aprovado pelo responsável em 2026-12-11) · 2026-12-07 · Revisado em 2026-12-11 (ADR-0011)

## Decisão
React + TypeScript + Vite; TanStack Query; React Router; React Hook Form + Zod; cliente tipado gerado do OpenAPI (openapi-typescript); componentes acessíveis (WCAG 2.2 AA). Sessão administrativa em **cookie HttpOnly, Secure, SameSite=Strict**, servido no mesmo site da API; CSRF por token duplo em métodos não seguros. Nada sensível em localStorage/sessionStorage; rascunhos persistidos no servidor com TTL. Fontes e assets self-hosted (sem Google Fonts — PROT-C-06). CSP estrita.

## Revisão 2026-12-11
O frontend tem três áreas: o painel (sessão administrativa com MFA), o formulário da empresa e os formulários do participante. As duas últimas usam sessão em cookie obtida pela troca do token do link (ADR-0011), sem senha e sem MFA, com escopo restrito ao formulário. Os textos oficiais do Termo e dos instrumentos vêm do backend, versionados, e não ficam fixos no código do frontend.
