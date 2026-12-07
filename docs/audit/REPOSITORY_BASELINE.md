# Baseline do Repositório e do Ambiente — INTEGRA Sono (MVP)

| Campo | Valor |
|---|---|
| Documento | `docs/audit/REPOSITORY_BASELINE.md` |
| Versão | 0.1.0 |
| Status | IN_REVIEW |
| Data de levantamento | 2026-12-07 |
| Autor | Agente de engenharia (Claude Code) |
| Revisor | TBD (responsável técnico do projeto) |

## 1. Repositório Git

| Item | Situação observada (comando real) |
|---|---|
| Remoto | `origin` → `https://github.com/eltonsarmanho/Integra.git` (fetch/push) |
| Branch local | `main`, sincronizada com `origin/main` |
| Branches remotas | apenas `origin/main` |
| Commits | 1 commit (`aaf0b7e`, 2026-12-07): adiciona os 6 artefatos de `Doc/Rascunho/` |
| Alterações preexistentes não versionadas | `.gitignore` (novo, ignora `AcessoVMIntegra.txt`) e `Prompt.txt` (não rastreado) |
| Código de aplicação | **Inexistente.** Não há backend, frontend, migrations, testes, CI, README, AGENTS.md ou CLAUDE.md |

Conclusão: o repositório remoto **não está vazio**, mas contém apenas artefatos de produto/rascunho. Nenhum código de produção existe; portanto não há suíte de testes, lint ou build para executar como baseline (registrado, não mascarado). Nenhum commit/push foi feito nesta etapa.

### 1.1 Artefatos de entrada (integridade)

| Arquivo | Linhas/páginas | SHA-256 |
|---|---|---|
| `Doc/Rascunho/PRD_INTEGRA_Sono_MVP_v1.docx.md` | 345 linhas | `acd6161d…0ba` |
| `Doc/Rascunho/Escopo App fase 1 SONO.pdf` | 19 páginas (Word 365, 2026-11-20) | `52ea5e02…584` |
| `Doc/Rascunho/DER.pdf` | 1 página (MySQL Workbench/cairo, 2026-12-05) | `8440796c…950ba` |
| `Doc/Rascunho/codigo-gerado (mysql8).sql` | 849 linhas | `060b5189…44b` |
| `Doc/Rascunho/1_cadastro_empresa.html` | 2.240 linhas | `ba6a00ed…844b` |
| `Doc/Rascunho/2_diagnostico_inicial.html` | 2.184 linhas | `fac2f0e7…f9e` |

Hashes completos podem ser regenerados com `sha256sum Doc/Rascunho/*`. Qualquer documento derivado deve citar a versão (hash) do artefato-fonte que analisou.

### 1.2 Arquivo com credenciais no workspace

`AcessoVMIntegra.txt` contém credenciais de acesso à VM. Está corretamente listado no `.gitignore` e **não foi lido para nenhum documento**. Recomendação (Crítico, operacional): remover o arquivo do workspace, guardar a credencial em cofre de senhas, trocar a senha e migrar o acesso SSH para chave pública com senha desabilitada. Ver `docs/decisions/OPEN_QUESTIONS.md` (OQ-INF-01).

## 2. Ambiente local de desenvolvimento (máquina do agente)

> Este é o notebook de desenvolvimento, **não a VM de destino**. A VM não foi inspecionada: o acesso exige autorização explícita do responsável (ver OQ-INF-02).

| Componente | Versão detectada | Observação |
|---|---|---|
| SO | Ubuntu 24.04.4 LTS, kernel 7.0.0-44, x86_64, 16 CPUs, 15 GiB RAM | |
| Python | 3.12.3 (sistema) | `uv` 0.11.28 disponível para ambientes isolados |
| Node / npm | 24.12.0 / 11.7.0 | |
| Docker / Compose | 29.8.0 / v5.5.1 | imagens locais `postgres:16`, `postgres:16-alpine`, `python:3.12-slim`, `node:24-alpine` |
| PostgreSQL (host) | 18.3, cluster `18/main` online na porta 5432 | serviço do host; **não será usado pelo projeto** (usar container dedicado para isolamento) |
| Redis (host) | 7.0.15, ativo | não é dependência do MVP (ver ADR-0005) |
| TeX | TeX Live 2023 (Debian): LuaHBTeX 1.17.0, latexmk 4.83, biber 2.19 | pacotes `babel-portuges`, `biblatex`, `fontspec`, `glossaries-extra`, `tikz`, `listings`, `longtable`, `tabularray`, `tcolorbox`, `csquotes`, `microtype` presentes |
| Pandoc | 3.9.0.2 | |
| Poppler | `pdftotext`, `pdftoppm`, `pdfinfo` presentes | usados para leitura dos PDFs |
| Ausentes | `mmdc` (Mermaid CLI), `plantuml`, `caddy`, `nginx`, `poetry` | diagramas do relatório serão TikZ nativos; fontes Mermaid mantidas em `docs/report/figures/sources/` |

## 3. Versões estáveis candidatas (consultadas em 2026-12-07 nos registros oficiais)

Consulta real via `pip index versions` (PyPI) e `npm view` (npm). Versões serão fixadas no lock do projeto na fase de fundação, após teste de compatibilidade.

| Pacote | Última versão publicada | Registro |
|---|---|---|
| FastAPI | 0.165.2 | https://pypi.org/project/fastapi/ |
| Pydantic | 2.14.4 | https://pypi.org/project/pydantic/ |
| SQLAlchemy | 2.1.10 | https://pypi.org/project/SQLAlchemy/ |
| Alembic | 1.20.1 | https://pypi.org/project/alembic/ |
| psycopg | 3.3.9 | https://pypi.org/project/psycopg/ |
| Uvicorn | 0.56.0 | https://pypi.org/project/uvicorn/ |
| pytest | 9.2.0 | https://pypi.org/project/pytest/ |
| Ruff / mypy | 0.17.6 / 2.4.1 | PyPI |
| argon2-cffi / cryptography | 25.1.0 / 51.0.1 | PyPI |
| Schemathesis | 4.35.2 | https://pypi.org/project/schemathesis/ |
| structlog | 26.1.0 | PyPI |
| React / Vite / TypeScript | 19.3.1 / 8.4.1 / 7.0.2 | https://www.npmjs.com/ |
| TanStack Query / React Router | 5.108.6 / 8.5.3 | npm |
| React Hook Form / Zod | 7.93.0 / 4.6.7 | npm |
| Prism (mock OpenAPI) / Redocly CLI | 5.16.0 / 2.87.0 | npm |
| openapi-typescript / Playwright | 7.13.0 / 1.65.2 | npm |

Versões de runtime propostas (a confirmar contra a VM): Python 3.12 (disponível localmente e em imagem `python:3.12-slim`), Node 24 LTS, PostgreSQL 16 ou 17 em container (ver ADR-0003 e OQ-INF-03).

## 4. Baseline de build/test/lint

| Comando | Resultado |
|---|---|
| testes existentes | Não há testes no repositório (nenhum arquivo de código). |
| lint/typing | Não aplicável. |
| build | Não aplicável. |
| compilação do relatório | `make -C docs/report` — ver resultado em `docs/change-log/DOCUMENTATION_CHANGELOG.md`. |

## 5. Próximos passos que dependem de autorização

1. Inspeção da VM (SO, Docker, PostgreSQL, proxy, firewall) — exige autorização e preferencialmente chave SSH.
2. Primeiro commit local da documentação em branch de trabalho (`docs/etapa-0`) — aguardando aprovação; nenhum push.
