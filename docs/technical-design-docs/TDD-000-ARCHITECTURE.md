# TDD-000 — Arquitetura da Plataforma INTEGRA Sono (MVP)

| Campo | Valor |
|---|---|
| Tech Lead | TBD (OQ-GOV-01) |
| Product Manager | TBD — Gestão INTEGRA |
| Time | Dev plataforma (backend/frontend/infra); Dev WhatsApp (bot, externo) |
| Épico/Ticket | TBD |
| Design | Protótipos `Doc/Rascunho/1_cadastro_empresa.html`, `2_diagnostico_inicial.html` |
| Status | IN_REVIEW |
| Versão | 0.1.0 |
| Criado / Atualizado | 2026-12-07 / 2026-12-07 |
| Gerado com | skill `technical-design-doc-creator` (ver `docs/audit/SKILLS_AND_TOOLING.md`) |

## 1. Contexto

O INTEGRA Sono é a primeira entrega digital do Programa INTEGRA: uma jornada de 30 dias, conduzida pela agente MIA no WhatsApp, de educação e autopercepção sobre sono, recuperação e funcionamento diurno (Sono, Energia, Cognição, Humor, Função), sem diagnóstico, sem escore global e sem inferência causal (PRD §1–2).

**Situação atual:** existem PRD, Escopo funcional, DER/SQL MySQL e dois protótipos HTML; nenhum código. A plataforma web (este TDD) é a fonte de verdade de regras, dados e consentimentos; o bot WhatsApp será construído por outro desenvolvedor e consumirá apenas a Integration API.

**Domínio:** saúde ocupacional/bem-estar com dados pessoais sensíveis (LGPD art. 5º II, art. 11), multi-tenant (empresas contratantes e ciclos de piloto).

**Stakeholders:** colaboradores participantes; empresa contratante (somente agregados); administradores INTEGRA; responsável científico; profissional assistencial autorizado; desenvolvedor do bot; DPO/jurídico.

## 2. Problema e motivação

- **P1 — Não há backend que garanta as regras.** Sem uma fonte de verdade, o bot replicaria regras de consentimento, elegibilidade, catálogo e jornada, gerando divergência e risco jurídico.
- **P2 — O modelo de dados proposto mistura identidade, consentimento e respostas de saúde** (SQL-C01..C03), inviabilizando uso com dados reais.
- **P3 — Os protótipos persistem CPF, telefone e respostas de saúde em localStorage** sem servidor (PROT-D-01), apenas para demonstração.
- **P4 — Dois desenvolvedores em paralelo** precisam de contrato estável, sandbox e testes de contrato para não bloquear um ao outro.

**Por que agora:** o piloto da primeira empresa (Etapa A) depende do backend e do contrato do bot.
**Se não resolver:** risco de incidente LGPD com dado de saúde, retrabalho do bot e impossibilidade de produzir indicadores corporativos protegidos.

## 3. Escopo

### Dentro (MVP — Etapa A)
- Identity & Access para usuários administrativos (5 perfis do PRD) com MFA.
- Cadastro de empresa (wizard do protótipo 1) com setores, contatos, configuração de piloto, logo, aceites contratuais.
- Campanhas/ciclos, matrícula e convites de participantes (sem expor dados de saúde).
- Consentimento versionado append-only, pausa, retomada, saída.
- Catálogo versionado de instrumentos (Scan T0/T1, Epworth após aprovação) e check-ins; respostas com estados explícitos.
- Conteúdos/estratégias aprovados, regras de personalização determinísticas com explicação.
- Experimentos de 7 dias.
- Safety: eventos de alerta e encaminhamentos com acesso restrito.
- Insights individuais (para o bot) e indicadores agregados protegidos (empresa).
- Integration API v1 + OpenAPI + sandbox/mock + contract tests.
- Auditoria, observabilidade sem PII, backup/restore.

### Fora (V1)
- Diagnóstico, prescrição, ranking, monitoramento de produtividade (não-objetivos do PRD).
- Implementação do bot, NLU/LLM e templates WhatsApp (responsabilidade do 2º dev).
- Web do participante (OQ-PROD-01), wearables (RF-17), tendências avançadas (RF-16).
- Microserviços, Kubernetes, multi-região.

### Futuro
Webhooks assinados para o bot; OIDC gerenciado; banco gerenciado/host dedicado; acompanhamento assistencial ampliado (Etapa B).

## 4. Solução técnica

### 4.1 Visão geral (C4 — Contexto)

```mermaid
C4Context
  Person(colab, "Colaborador")
  Person(admin, "Admin INTEGRA / Científico / Assistencial")
  Person(gestor, "Gestor da empresa")
  System_Ext(wa, "WhatsApp Business Platform")
  System_Ext(bot, "Bot MIA (2º desenvolvedor)")
  System(integra, "Plataforma INTEGRA Sono", "API + painel web + PostgreSQL")
  Rel(colab, wa, "mensagens")
  Rel(wa, bot, "webhooks do provedor")
  Rel(bot, integra, "Integration API v1 (OAuth2 client credentials)")
  Rel(admin, integra, "painel web (HTTPS, MFA)")
  Rel(gestor, integra, "painel agregado")
```

### 4.2 Containers

```mermaid
flowchart LR
  subgraph VM[VM existente - Docker]
    T[Traefik existente\nTLS 80/443] --> W[integra-web\nReact estático]
    T --> A[integra-api\nFastAPI monólito modular]
    A --> D[(integra-db\nPostgreSQL 18\nsem porta pública)]
    J[integra-jobs\nagendador: expiração, agregação, outbox] --> D
  end
  BOT[Bot WhatsApp\nhospedagem do 2º dev] -->|HTTPS /api/v1/integrations/whatsapp| T
  A -.backup cifrado.-> S[(Armazenamento externo)]
```

### 4.3 Componentes (módulos do monólito)

| Módulo | Responsabilidade | Dados que possui | Pode depender de |
|---|---|---|---|
| Identity & Access | usuários admin, sessão, MFA, papéis, clients de serviço | `iam.*` | Audit |
| Organizations | empresa, setores, contatos, logo, aceites contratuais | `org.*` | Audit |
| Campaigns | ciclos, config. piloto, matrícula, convites | `campaign.*` | Organizations, Participants |
| Participants | `participant_id`, `participant_ref`, preferências, estado, cofre de identidade | `participant.*`, `identity.*` | Privacy |
| Privacy & Consent | avisos versionados, eventos de consentimento, DSR | `privacy.*` | Participants |
| Assessments | instrumentos versionados, avaliações T0/T1, respostas, Epworth | `assessment.*` | Privacy (gate), Campaigns |
| Check-ins | catálogo, agenda, check-ins, respostas, `data_referencia` | `checkin.*` | Privacy, Participants |
| Content | conteúdos aprovados, regras de personalização | `content.*` | — |
| Experiments | experimentos, registros, avaliação final | `experiment.*` | Content, Privacy |
| Safety & Referrals | regras aprovadas, eventos, encaminhamentos | `safety.*` (acesso restrito) | Privacy |
| Insights | panorama individual, indicadores agregados | `insights.*` | leitura via ports de Assessments/Check-ins |
| Integration API | router WA, idempotência, mapeamento `participant_ref` | `integration.*` | fachadas dos módulos |
| Audit & Observability | trilha append-only, eventos técnicos | `audit.*` | — |

Regra: comunicação apenas por fachadas de aplicação (ports); nenhum módulo lê tabela de outro. Schemas PostgreSQL por módulo, com grants específicos onde o isolamento é crítico (`identity`, `safety`).

### 4.4 Fluxo principal (ativação → scan)

1. Admin cria campanha e importa convites (telefone) → Participants grava HMAC + cifrado no cofre, gera `participant_ref`.
2. Bot recebe mensagem → `POST /participants/resolve` (telefone E.164) → `participant_ref` + estado mínimo (resposta indistinguível para não elegível).
3. Bot apresenta aviso (texto versionado obtido da API) → `POST /consents` (GRANTED, versão, evidência).
4. Bot pede jornada → `GET /journey` → próximo passo permitido.
5. `POST /assessments` → `GET /assessments/active` → `PUT /answers/{code}` por pergunta (idempotente) → `POST /complete` → evento `scan_completed`.
6. Qualquer escrita sem consentimento válido → 403 `consent_required`; participante pausado → 409 `participant_paused`.

### 4.5 APIs
Contrato completo em `docs/api/openapi.yaml`; resumo em TDD-002 e no apêndice B do relatório. Rotas: `/api/v1/integrations/whatsapp/*` (bot), `/api/v1/admin/*` (painel), `/api/v1/company/*` (agregados), `/api/v1/auth/*`, `/api/v1/oauth/token`, `/health/live`, `/health/ready`.

### 4.6 Dados
Desenho em TDD-001 e `docs/database/POSTGRESQL_DESIGN.md`. Princípios: UUID gerado na aplicação (v4 para identificadores expostos/identidade; v7 para IDs internos — OQ-DB-03); `timestamptz` UTC; `date` para `data_referencia`; timezone IANA por campanha/participante; FKs compostas de tenant; catálogo imutável após uso; respostas com `answer_state`; sem cascade em evidências.

## 5. Riscos

| Risco | Impacto | Prob. | Mitigação |
|---|---|---|---|
| Decisões jurídicas (base legal, retenção, controlador) atrasam | Alto | Alta | Gate: sem dados reais até RIPD aprovado; desenvolvimento com dados sintéticos |
| Licença/versão da Epworth não aprovada | Alto | Média | Itens ESS desabilitados por feature flag até aprovação |
| Divergência bot × backend | Alto | Média | OpenAPI como fonte, contract tests compartilhados, mock Prism |
| Reidentificação nos agregados | Alto | Média | ADR-0009; testes de ataque por diferença |
| VM compartilhada e subdimensionada | Médio | Média | Limites de recursos, swap, hardening; plano de host dedicado |
| Vazamento por logs | Alto | Baixa | Redaction com testes; allowlist de campos logáveis |
| Escopo crescente (21 dimensões, Edu, quiz) | Médio | Alta | Fases e critérios de aceite por fase; mudança só via gate documental |

## 6. Plano de implementação

| Fase | Entregas | Depende de | Estimativa |
|---|---|---|---|
| F0 Documentação (atual) | auditoria, TDDs, ADRs, OpenAPI DRAFT, relatório LaTeX, handoff | — | em andamento |
| F1 Aprovação | revisão humana de TDDs/ADRs; respostas às OQ bloqueadoras | F0 | 1 semana (externo) |
| F2 Fundação | repo, CI (lint, types, testes, LaTeX, OpenAPI), Compose, stack VM, hardening | F1 | 1 semana |
| F3 Dados | schema PG + Alembic + migration tests + RLS + seeds sintéticos | F2 | 1–2 semanas |
| F4 IAM/Tenancy/Consent | auth admin + MFA, matriz de permissões, consentimento, cofre de identidade | F3 | 2 semanas |
| F5 Org/Campaigns/Participants/Assessments/Check-ins | casos de uso + admin API | F4 | 3 semanas |
| F6 Integration API | rotas WA, idempotência, rate limit, contract tests, sandbox → handoff | F4 (paralelo a F5) | 2 semanas |
| F7 Content/Experiments/Safety/Insights + Frontend | painel admin/empresa | F5 | 3–4 semanas |
| F8 Hardening | observabilidade, testes de segurança, backup/restore, release | F7 | 1–2 semanas |

## 7. Segurança (resumo; detalhe em TDD-003 e `docs/security/`)
Autenticação admin: Argon2id + TOTP; sessão cookie HttpOnly/SameSite=Strict + CSRF. Bot: OAuth2 client credentials com scopes (ADR-0004). Autorização: RBAC + verificação de objeto/tenant em toda consulta + RLS como defesa adicional. Cifragem: TLS 1.2+ (Traefik), AEAD para identificadores (ADR-0006), backups cifrados. Baseline OWASP ASVS 5.0 nível 2 e OWASP API Security Top 10 (2023).

## 8. Estratégia de testes
Pirâmide: unitários (domínio/políticas), integração com PostgreSQL real em container, API (authz/BOLA/rate limit), contract (Schemathesis contra `openapi.yaml`), E2E (Playwright) dos fluxos prioritários, segurança, migrations (vazio + incremental), backup/restore. Ciclo Test-Driven Development após aprovação. Detalhe: capítulo 9 do relatório.

## 9. Monitoramento e observabilidade
Logs JSON (structlog) com allowlist de campos e redaction; métricas: latência p50/p95 por rota, taxa de 4xx/5xx, 401/403/429 por client, conexões DB, duração de jobs, backlog da outbox, idade do último backup. Alertas: 5xx > 2% por 5 min; falha de backup; pico de 403 (possível BOLA); acesso assistencial fora do horário. Health: `/health/live` (processo) e `/health/ready` (DB) sem detalhes internos.

## 10. Rollback
Deploy por imagem versionada (tag por commit); rollback = redeploy da tag anterior. Migrations expand/contract (nunca destrutivas no mesmo release); snapshot `pg_dump` antes de cada migration em produção. Feature flags por módulo (ex.: `ESS_ENABLED`, `SAFETY_RULES_ENABLED`). Gatilhos: 5xx > 5% 5 min, falha de migration, suspeita de exposição de dados (→ incidente).

## 10a. Métricas de sucesso
Contrato: 0 quebras não versionadas; 100% das rotas WA com contract tests. Qualidade: cobertura ≥ 85% em módulos Privacy/Integration/Insights. Desempenho: p95 < 300 ms. Produto: check-in 30–60 s (teste de usabilidade com o bot).

## 11. Glossário
MIA (agente), Scan (avaliação inicial T0), T1 (reavaliação), Check-in, Ciclo/Campanha, `participant_ref` (identificador opaco do participante para o bot), `data_referencia` (data civil da noite avaliada no fuso do participante), k (limiar mínimo de agregação), Outbox (tabela de eventos transacionais).

## 12. Alternativas
Ver ADR-0001 (matriz: monólito modular 4,90; camadas 3,95; event-driven 2,65; microserviços 2,20).

## 13. Dependências
Aprovações jurídicas/científicas (OQ-LGPD-*, OQ-SCI-*); domínio e DNS (OQ-INF-06); hospedagem do bot (OQ-WA-01); VM (Docker/Traefik existentes).

## 14. Desempenho
Carga do piloto estimada: ≤ 500 participantes, ≤ 5 interações/dia → < 2 req/s média, picos < 20 req/s (manhã). Alvo de capacidade: 50 req/s p95 < 300 ms na VM atual.

## 15. Migração
Não há dados em produção; "migração" é a conversão do desenho MySQL para PostgreSQL (TDD-001).

## 16. Questões em aberto
`docs/decisions/OPEN_QUESTIONS.md` (bloqueadoras para este TDD: OQ-GOV-01, OQ-LGPD-01/02, OQ-INF-04).

## 17. Roadmap
Ver §6. Marcos: M1 baseline documental aprovado; M2 sandbox + handoff ao dev WhatsApp; M3 piloto com dados reais (após RIPD).

## 18. Aprovações

| Papel | Nome | Status | Data |
|---|---|---|---|
| Tech Lead | TBD | Pendente | — |
| Gestão INTEGRA (produto) | TBD | Pendente | — |
| DPO/Jurídico | TBD | Pendente | — |
| Responsável científico | TBD | Pendente | — |
| Dev WhatsApp (contrato) | TBD | Pendente | — |

## Checklist de validação (skill)
Obrigatórias 7/7 ✔ · Críticas: Segurança ✔, Testes ✔, Monitoramento ✔, Rollback ✔ · Sugeridas: todas presentes · Pendências: metadados nominais (TBD).
