# Changelog da Documentação

Formato: data · versão · escopo · artefatos · motivo · status. Toda mudança de requisito, design, contrato, dados, permissão, segurança ou operação deve gerar uma entrada **antes** do código.

## 2026-12-07 · 0.1.1 · Revisão editorial e de layout do relatório
- **Motivo:** pedido do responsável (legibilidade, diagramas, tabelas e padrão de redação).
- **Redação:** capítulos reescritos em tom didático. Ponto e vírgula e travessão deixaram de separar frases nos capítulos, nos apêndices e nos dez Markdown que alimentam o relatório. Regra registrada em `CLAUDE.md`.
- **Layout:** seis diagramas em TikZ (`docs/report/figures/`), tabelas em estilo booktabs com largura calculada, páginas em paisagem para tabelas largas, sumário até o nível de seção e Apêndice D gerado de `ACCESS_CONTROL_MATRIX.md`.
- **Correção factual:** o capítulo de riscos passou a citar CONF-01 a CONF-21 (antes, até CONF-15).
- **Sem mudança** de requisito, decisão, contrato (`openapi.yaml`) ou modelo de dados.
- **Validação:** `make -C docs/report check` aprovado, 120 páginas, 2 estouros de célula abaixo de 2 pt e nenhum caractere ausente.
- **Status:** IN_REVIEW.

## 2026-12-07 · 0.1.0 · Baseline documental inicial (Etapa 0/0A)
- **Motivo:** início do projeto. Documentação antes da implementação (Prompt.txt).
- **Criados:** `CLAUDE.md`, `AGENTS.md`, `docs/README.md`; auditoria (`REPOSITORY_BASELINE`, `VM_INVENTORY`, `SQL_DER_REVIEW`, `PROTOTYPES_REVIEW`, `SKILLS_AND_TOOLING`); `OPEN_QUESTIONS`, `CONFLICTS`; catálogo de requisitos e matriz de rastreabilidade; ADR-0001 a ADR-0010; TDD-000 a TDD-003; OpenAPI 0.1.0 (DRAFT) e guias WhatsApp; documentos de privacidade e segurança; desenho do banco; relatório LaTeX 0.1.0.
- **Infra:** inspeção somente leitura da VM. Única alteração: chave SSH pública adicionada a `/root/.ssh/authorized_keys`. `AcessoVMIntegra.txt` eliminado do workspace a pedido do responsável.
- **Relatório:** 101 páginas; `make -C docs/report check` sem referências/citações indefinidas; apêndices B e capítulos derivados gerados de `openapi.yaml` e dos Markdown via `scripts/docs/`. Restam ~66 overfull boxes ≤ 24pt em tabelas geradas (cosmético).
- **Validação:** `redocly lint` do OpenAPI válido; mock Prism respondeu aos smoke tests.
- **Status:** IN_REVIEW. Nenhum código de produção. Nenhum commit/push.
