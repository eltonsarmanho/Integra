# Skills e Ferramentas Utilizadas

| Campo | Valor |
|---|---|
| Versão | 0.1.0 |
| Status | IN_REVIEW |
| Data | 2026-12-07 |

## 1. Skill `technical-design-doc-creator`

| Item | Valor |
|---|---|
| Caminhos procurados | `.agents/skills/`, `.claude/skills/` (projeto: inexistentes); `~/.claude/skills/`, `~/.agents/skills/` (usuário: encontrados) |
| Instalação efetiva | `~/.claude/skills/technical-design-doc-creator` → symlink para `~/.agents/skills/technical-design-doc-creator/` |
| Arquivos | `SKILL.md` (1.484 linhas), `README.md` (411 linhas). Não há scripts executáveis. |
| Proveniência | README aponta para `https://github.com/tech-leads-club/agent-skills`. A skill **não** consta em `~/.agents/skills/skills-lock.json` (que lista apenas skills de outra origem), portanto não há commit/hash de origem registrado pelo instalador. |
| Hash local do `SKILL.md` | `6e628b009e85276f8e7a63d1f323cc7ec5f7a02e261344c7df7f94e9ecfdb47b` |
| Data de instalação (mtime) | 2026-09-01 |
| Data de leitura | 2026-12-07 (leitura integral do `SKILL.md`) |
| Invocação | Acionada via mecanismo nativo de skills do Claude Code (`Skill: technical-design-doc-creator`) em 2026-12-07 |
| Inspeção de segurança | Conteúdo apenas textual (templates e workflow). Nenhum comando, script ou ação destrutiva. Sem acesso a rede. |

### 1.1 Como a skill foi aplicada

- Estrutura adotada nos TDDs (`docs/technical-design-docs/`): cabeçalho/metadados; contexto; problema e motivação; escopo (dentro/fora/futuro); solução técnica; riscos (impacto × probabilidade × mitigação); plano de implementação; segurança; estratégia de testes; monitoramento; rollback; métricas de sucesso; glossário; alternativas; dependências; requisitos de desempenho; migração (quando aplicável); questões abertas; aprovações.
- Classificação de tamanho: **Grande (> 1 mês)** → todas as 20 seções.
- Classificação de tipo: integração externa + auth + dados pessoais sensíveis + migração → Segurança, Monitoramento e Rollback tratados como **obrigatórios**.
- Princípio "alto nível vs implementação": TDDs descrevem contratos, decisões e estruturas; comandos e código ficam no repositório, runbooks e OpenAPI.
- Idioma: português brasileiro (idioma do solicitante).
- Perguntas de descoberta da skill: respondidas a partir do PRD/Escopo/SQL/protótipos. O que não pôde ser inferido foi registrado em `docs/decisions/OPEN_QUESTIONS.md` com responsável e impacto, em vez de perguntado (regra 0A.1.6 do prompt). Campos de metadados sem informação (Tech Lead, revisores nominais, ticket/épico) ficam `TBD`.
- Etapa "publicar no Confluence": não aplicável (não há Confluence no projeto).

### 1.2 Validação contra o checklist da skill

Cada TDD contém uma seção final "Checklist de validação (skill)" com o resultado do checklist obrigatório/crítico.

## 2. Outras ferramentas

| Ferramenta | Uso | Observação |
|---|---|---|
| `pdftotext -layout`, `pdftoppm`, `pdfimages` | extração de texto e renderização do Escopo e DER | figuras do Escopo (p. 9–11) são fotografias ilustrativas, sem diagramas técnicos |
| `pip index versions`, `npm view` | consulta de versões atuais de dependências | resultado em `REPOSITORY_BASELINE.md` §3 |
| LuaLaTeX + latexmk + biber | compilação do relatório | `docs/report/Makefile` |
| Subagente de auditoria | leitura integral dos dois protótipos HTML | resultado em `PROTOTYPES_REVIEW.md` |
