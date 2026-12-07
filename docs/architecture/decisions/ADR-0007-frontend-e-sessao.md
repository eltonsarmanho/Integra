# ADR-0007 — Frontend e sessão

Status: PROPOSED · 2026-12-07

## Decisão
React + TypeScript + Vite; TanStack Query; React Router; React Hook Form + Zod; cliente tipado gerado do OpenAPI (openapi-typescript); componentes acessíveis (WCAG 2.2 AA). Sessão administrativa em **cookie HttpOnly, Secure, SameSite=Strict**, servido no mesmo site da API; CSRF por token duplo em métodos não seguros. Nada sensível em localStorage/sessionStorage; rascunhos persistidos no servidor com TTL. Fontes e assets self-hosted (sem Google Fonts — PROT-C-06). CSP estrita.
