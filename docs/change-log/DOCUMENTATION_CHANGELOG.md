# Changelog da Documentação

Formato: data · versão · escopo · artefatos · motivo · status. Toda mudança de requisito, design, contrato, dados, permissão, segurança ou operação deve gerar uma entrada **antes** do código.

## 2026-12-11 · 0.2.1 · Desvio temporário: MFA do admin desligado em homologação
- **Decisão do responsável:** desligar o código do autenticador no login do admin enquanto durar a validação. Contraria ADR-0007 (MFA obrigatório), por isso é um desvio temporário.
- **Implementação:** variável `INTEGRA_ADMIN_MFA_REQUIRED` (padrão `true`). Só a stack da VM de homologação a define como `false`. Senha, bloqueio após 5 falhas e CSRF seguem ativos. Sessões criadas assim gravam `mfa_verified=false`.
- **Reverter:** reimplantar com `INTEGRA_ADMIN_MFA_REQUIRED=true` e trocar a senha de teste do admin antes de qualquer uso com dados reais.
- **Status:** ABERTO até a reversão.

## 2026-12-11 · 0.2.0 · Rascunho V2 (PRD 2.3), plano de desenvolvimento e primeira entrega implantada
- **Motivo:** novo rascunho em `Doc/Rascunho/V2` (requisitos, modelagem, dois formulários e Termo de Consentimento em HTML) e pedido do responsável para implementar e implantar na VM.
- **Decisões:** `docs/audit/V2_DELTA_REVIEW.md` (D1 a D15, achados PROT-V2 e SQL2). ADR-0011 (formulários web e acesso por link) e ADR-0012 (Termo de Compromisso e gate do painel). ADR-0004, 0006, 0007, 0009 e 0010 revisados. CONF-22 a CONF-36 e várias OQ novas.
- **Contrato e dados:** `openapi.yaml` 0.2.0 (45 operações), contrato e quickstart do bot, 87 tabelas e 3 views no desenho PostgreSQL, TDD-000 a 003, requisitos, rastreabilidade e documentos de privacidade e segurança atualizados.
- **Plano:** `docs/DEVELOPMENT_PLAN.md` (fases F0 a F8). O responsável aprovou o plano e a implementação em 2026-12-11. TDD-000 a 003 passam a IMPLEMENTING e as ADRs a APPROVED.
- **Código (primeira entrega):** backend (FastAPI, migrações 0001 e 0002, cofre, consentimento, onboarding da empresa, admin, T0, API do bot), frontend (`/participante`, `/cadastro`, `/admin`) e `deploy/integra-stack.yml`.
- **Implantação:** VM compartilhada, stack Swarm `integra` (PostgreSQL 18 próprio, API, web), HTTPS pelo Traefik existente. Detalhes em `docs/audit/VM_INVENTORY.md`.
- **Divergências conhecidas entre código e contrato:** ver `docs/DEVELOPMENT_PLAN.md`, seção de estado da implementação.
- **Status:** IMPLEMENTING.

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
