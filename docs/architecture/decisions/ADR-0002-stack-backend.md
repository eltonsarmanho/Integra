# ADR-0002 — Stack backend

Status: APPROVED (plano aprovado pelo responsável em 2026-12-11) · 2026-12-07

## Decisão
Python 3.12 · FastAPI (OpenAPI nativo) · Pydantic v2 (schemas estritos, `extra="forbid"` contra mass assignment) · SQLAlchemy 2.x (Core/ORM tipado) · Alembic (migrations revisadas, sem autogenerate cego) · psycopg 3 · Uvicorn · pytest + coverage · Ruff · mypy (strict progressivo) · pre-commit · structlog (JSON com redaction) · argon2-cffi · cryptography (AES-GCM) · Schemathesis (contract/fuzz contra OpenAPI). Versões consultadas em 2026-12-07 estão em `docs/audit/REPOSITORY_BASELINE.md` §3 e serão fixadas por lock (`uv`).

## Alternativas
Django/DRF (admin pronto, mas ORM/admin acoplados e menos aderente a API-first/hexagonal); Litestar (bom, comunidade menor). FastAPI vence pela geração de OpenAPI e ecossistema.

## Consequências
Contrato OpenAPI gerado é comparado ao `docs/api/openapi.yaml` aprovado no CI (contrato é fonte de verdade; divergência falha o build).
