# ADR-0008 — Documentação como código

Status: APPROVED (plano aprovado pelo responsável em 2026-12-11) · 2026-12-07

## Decisão
Fontes de verdade: catálogo de requisitos (Markdown), TDDs/ADRs, `docs/api/openapi.yaml`, migrations Alembic, relatório LaTeX (`docs/report`, LuaLaTeX + latexmk + biber, `make report`). CI compila o relatório (falha em erro/referência indefinida), valida OpenAPI (Redocly lint) e verifica que o OpenAPI gerado pelo código é compatível com o aprovado. PDF publicado como artefato de CI/release; `docs/report/output/` ignorado no Git, exceto PDFs de baseline marcados por tag. Diagramas: TikZ no PDF; fontes Mermaid em `figures/sources/`.
