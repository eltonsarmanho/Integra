# TDD-000: Arquitetura da Plataforma INTEGRA Sono (MVP)

| Campo | Valor |
|---|---|
| Tech Lead | TBD (OQ-GOV-01) |
| Product Manager | TBD (Gestão INTEGRA) |
| Time | Dev plataforma (backend, frontend e infra). Dev WhatsApp (bot, externo) |
| Épico/Ticket | TBD |
| Design | Protótipos V2 em `Doc/Rascunho/V2/`: `0_termo_consentimento.html`, `1_cadastro_empresa.html`, `2_diagnostico_inicial.html` |
| Status | IMPLEMENTING |
| Versão | 0.2.0 |
| Criado / Atualizado | 2026-12-07 / 2026-12-11 |
| Gerado com | skill `technical-design-doc-creator` (ver `docs/audit/SKILLS_AND_TOOLING.md`) |

## Histórico

| Versão | Data | Descrição |
|---|---|---|
| 0.1.0 | 2026-12-07 | Versão inicial a partir do PRD v1, com jornada conduzida no WhatsApp |
| 0.2.0 | 2026-12-11 | Atualização para o PRD 2.3 (`docs/audit/V2_DELTA_REVIEW.md`): canais híbridos (web e WhatsApp), empresa controladora, cinco superfícies HTTP, fluxo ponta a ponta com Termo de Compromisso, quatro perfis do Termo, n ≥ 10 fixo, TLS 1.3 e AES-256, riscos novos. ADR-0011 e ADR-0012 |

## 1. Contexto

O INTEGRA Sono é a primeira entrega digital do Programa INTEGRA: uma jornada de 30 dias de educação e autopercepção sobre sono, recuperação e funcionamento diurno nas cinco dimensões Sono, Energia, Cognição, Humor e Função, sem diagnóstico, sem pontuação global e sem inferência causal (PRD 2.3 §1 e §2).

**Canais híbridos (PRD 2.3 §3).** Os instrumentos longos são formulários web acessados por link individual, sem instalação de aplicativo: o cadastro da empresa (5 etapas), o Termo de Consentimento (8 etapas), o Diagnóstico Inicial T0 v9 (5 módulos, 25 itens e Epworth) e a reavaliação T1. O WhatsApp (Meta Cloud API), conduzido pela agente MIA, fica com interações curtas: check-ins, INTEGRA Edu, INTEGRA Care e experimentos de 7 dias.

**Papéis na LGPD (PRD 2.2).** A empresa contratante é a **controladora** e a Morpheus é a **operadora**. O DPO é o indicado pela empresa no cadastro. Como a controladora detém, em tese, direito de acesso aos dados que trata, a garantia de que o gestor não vê dados individuais passa a ser contratual e técnica: Termo de Compromisso de Vedação de Acesso Individual, n ≥ 10 fixo, RBAC e auditoria imutável (ADR-0012).

**Situação atual:** existem o PRD 2.3, o Escopo funcional, um rascunho de banco em PostgreSQL (SQL V2, auditado em `docs/audit/V2_DELTA_REVIEW.md` §4) e três protótipos HTML, mas nenhum código. A plataforma web descrita aqui é a fonte de verdade de regras, dados e consentimentos. O bot WhatsApp é construído por outro desenvolvedor e consome apenas a Integration API.

**Domínio:** saúde ocupacional e bem-estar, com dados pessoais sensíveis (LGPD art. 5º, II, e art. 11), multi-tenant (empresas contratantes e campanhas de piloto), com indicadores agregados que apoiam o PGR da NR-1.

**Stakeholders:** colaboradores participantes, empresa contratante (controladora, somente agregados), responsável do piloto na empresa, DPO da empresa, administradores INTEGRA e responsável científico, DPO ou admin técnico da operadora, desenvolvedor do bot. O profissional assistencial depende de decisão (CONF-27).

## 2. Problema e motivação

- **P1. Não há backend que garanta as regras.** Sem fonte de verdade, o bot e os formulários replicariam regras de consentimento, elegibilidade, catálogo e jornada, com divergência e risco jurídico.
- **P2. O rascunho de banco mistura identidade, consentimento e respostas de saúde** e não executa (SQL2-01 a SQL2-06), o que impede o uso com dados reais.
- **P3. Os protótipos persistem CPF, telefone e respostas de saúde no navegador** e simulam a submissão (PROT-D-01, PRD §7). O comprovante do Termo é gerado só no cliente.
- **P4. A empresa é controladora**, e a proteção contra acesso individual precisa de gate técnico, compromisso assinado e auditoria de tentativas.
- **P5. Dois desenvolvedores trabalham em paralelo** e precisam de contrato estável, sandbox e testes de contrato.

**Por que agora:** o piloto da primeira empresa (Etapa A) depende do backend, dos formulários web e do contrato do bot.
**Se não resolver:** risco de incidente LGPD com dado de saúde, retrabalho do bot e impossibilidade de produzir indicadores corporativos protegidos.

## 3. Escopo

### Dentro (MVP, Etapa A)
- Identity & Access para os perfis do painel (quatro perfis do Termo e perfis técnicos), com MFA para todos.
- Cadastro da empresa na web (RF-00): link de cadastro emitido pelo admin, rascunho no servidor, setores, contatos, DPO, contexto, logo, três aceites e assinatura do Termo de Compromisso.
- Campanhas com estados de revisão e ativação, convites individuais por setor e links de uso único.
- **Web do participante:** Termo de Consentimento em 8 etapas com comprovante, T0 com retomada em até 3 dias e T1.
- Consentimento versionado append-only, pausa, retomada, revogação (web e SAIR) e pedido de dados (MEUS DADOS).
- Catálogo versionado de instrumentos (T0 v9, Epworth após aprovação) e de check-ins, com respostas em estados explícitos.
- Conteúdos e estratégias aprovados e regras de personalização determinísticas com explicação.
- Experimentos de 7 dias.
- Safety: sinais de alerta, protocolo de autolesão (CVV 188 e SAMU 192) e encaminhamentos sem atendimento presumido.
- Insights individuais (para o bot) e indicadores agregados com n ≥ 10 fixo (empresa).
- Integration API 0.2.0, OpenAPI, sandbox e contract tests.
- Auditoria de acessos e de tentativas bloqueadas, eventos de analytics (PRD §10), observabilidade sem PII, backup e restore.

### Fora (V1)
- Diagnóstico, prescrição, ranking e monitoramento de produtividade (não objetivos do PRD).
- Implementação do bot, NLU, LLM e templates WhatsApp (responsabilidade do segundo desenvolvedor).
- Apetite, vontade de doces e atividade física (retirados pelo PRD 2.3). Entidades extras do SQL V2 (CONF-32).
- Wearables (RF-17) e tendências avançadas (RF-16).
- Microserviços, Kubernetes e multirregião.

### Futuro
Webhooks assinados para o bot, OIDC gerenciado, banco gerenciado ou host dedicado e acompanhamento assistencial ampliado (Etapa B).

## 4. Solução técnica

### 4.1 Visão geral (C4, Contexto)

```mermaid
C4Context
  Person(colab, "Colaborador")
  Person(resp, "Responsável do piloto (empresa)")
  Person(gestor, "Gestor da empresa (controladora)")
  Person(admin, "Admin INTEGRA / Científico / DPO técnico")
  System_Ext(wa, "WhatsApp Business Platform (Meta Cloud API)")
  System_Ext(bot, "Bot MIA (2º desenvolvedor)")
  System(integra, "Plataforma INTEGRA Sono", "API + web + PostgreSQL")
  Rel(colab, integra, "formulários web por link: Termo, T0, T1")
  Rel(colab, wa, "mensagens curtas")
  Rel(wa, bot, "webhooks do provedor")
  Rel(bot, integra, "Integration API (OAuth2 client credentials)")
  Rel(resp, integra, "cadastro web por link + Termo de Compromisso")
  Rel(gestor, integra, "painel agregado (MFA, n ≥ 10)")
  Rel(admin, integra, "painel administrativo (MFA)")
```

### 4.2 Containers

```mermaid
flowchart LR
  subgraph VM[VM existente - Docker]
    T[Traefik existente\nTLS 1.3 em 80/443] --> W[integra-web\nReact estático\nparticipante, cadastro, painel]
    T --> A[integra-api\nFastAPI monólito modular]
    A --> D[(integra-db\nPostgreSQL 18\nvolume cifrado AES-256\nsem porta pública)]
    J[integra-jobs\nexpiração de links e rascunhos,\nagregação, outbox] --> D
  end
  BOT[Bot WhatsApp\nhospedagem do 2º dev] -->|HTTPS /api/v1/integrations/whatsapp| T
  A -.backup cifrado.-> S[(Armazenamento externo)]
```

A cifragem do volume depende da solução escolhida para a VM compartilhada (OQ-INF-07, CONF-19).

### 4.3 Componentes (módulos do monólito)

| Módulo | Responsabilidade | Dados que possui | Pode depender de |
|---|---|---|---|
| Identity & Access | usuários do painel, sessão, MFA, papéis, clients de serviço | `iam.*` | Audit |
| Organizations | empresa, setores, contatos, DPO, logo, aceites contratuais, link e rascunho do cadastro, versões e assinaturas do Termo de Compromisso | `org.*` | Audit |
| Campaigns | campanhas, estados de revisão e ativação, convites por setor, links de uso único | `campaign.*` | Organizations, Participants |
| Participants | `participant_id`, `participant_ref`, setor, preferências, estado, cofre de identidade (CPF e telefone) | `participant.*`, `identity.*` | Privacy |
| Privacy & Consent | versões do Termo com etapas, etapas visualizadas, eventos de consentimento, comprovante, DSR | `privacy.*` | Participants |
| Assessments | instrumentos versionados (T0 v9), sessões de preenchimento com prazo, respostas, Epworth | `assessment.*` | Privacy (gate), Campaigns |
| Check-ins | catálogo, agenda, check-ins, respostas, `data_referencia` | `checkin.*` | Privacy, Participants |
| Content | conteúdos aprovados, regras de personalização | `content.*` | — |
| Experiments | experimentos, registros, avaliação final | `experiment.*` | Content, Privacy |
| Safety & Referrals | regras aprovadas, protocolo de autolesão, eventos, encaminhamentos | `safety.*` (acesso restrito) | Privacy |
| Insights | panorama individual, indicadores agregados com n ≥ 10 | `insights.*` | leitura via ports de Assessments e Check-ins |
| Integration API | router WA, idempotência, mapeamento `participant_ref`, emissão de `form-links` | `integration.*` | fachadas dos módulos |
| Audit & Observability | trilha append-only, eventos de acesso (permitidos e bloqueados), eventos de analytics | `audit.*` | — |

Regra: a comunicação passa apenas por fachadas de aplicação (ports), e nenhum módulo lê tabela de outro. Há um schema PostgreSQL por módulo, com grants específicos onde o isolamento é crítico (`identity`, `safety`).

### 4.4 Superfícies HTTP

| Superfície | Prefixo | Quem usa | Autenticação | Decisão |
|---|---|---|---|---|
| Integração | `/api/v1/integrations/whatsapp/*` | Bot | OAuth2 client credentials, scopes `wa.*` (inclui `wa.forms.links`) | ADR-0004 |
| Participante | `/api/v1/participant/*` | Colaborador (Termo, T0, T1) | Token do convite ou link trocado por cookie `__Host-integra_part`, CSRF, `Idempotency-Key`. CPF na retomada | ADR-0011 |
| Onboarding | `/api/v1/onboarding/company/*` | Responsável do piloto | Token de cadastro emitido pelo admin, trocado por sessão | ADR-0011 |
| Admin | `/api/v1/admin/*` | Admin INTEGRA, científico, DPO técnico | Cookie HttpOnly, CSRF e MFA | ADR-0007 |
| Empresa | `/api/v1/company/*` | Gestor da empresa | Cookie, CSRF e MFA. 403 `commitment_required` sem compromisso vigente | ADR-0009, ADR-0012 |

Rotas de apoio: `/api/v1/auth/*`, `/api/v1/oauth/token`, `/health/live` e `/health/ready`. Os nomes de operações, erros e entidades seguem a seção 7 de `docs/audit/V2_DELTA_REVIEW.md`. A Integration API 0.2.0 perde as rotas de consentimento (POST) e de assessments e ganha `POST …/participants/{participant_ref}/form-links`.

### 4.5 Fluxo ponta a ponta

```mermaid
flowchart TD
  A[Admin emite link de cadastro] --> B[Empresa preenche cadastro em 5 etapas\nrascunho no servidor]
  B --> C[Três aceites e assinatura do\nTermo de Compromisso]
  C --> D[Campanha PENDING_REVIEW\nadmin aprova]
  D --> E{Compromisso vigente?}
  E -- não --> X[Campanha não ativa\npainel bloqueado]
  E -- sim --> F[Campanha ativa\nconvites individuais por setor]
  F --> G[Colaborador abre o link\nTermo em 8 etapas, CPF e 3 aceites\ncomprovante]
  G --> H[T0 web em 5 módulos\nretomada em até 3 dias]
  H --> I[Evento participant.whatsapp_optin_ready\nbot envia template de opt-in]
  I --> J[Check-ins, Edu, Care e experimentos\nno WhatsApp]
  J --> K[participant.reassessment_due\nbot pede form-link T1]
  K --> L[T1 web]
  L --> M[Painel agregado da empresa\nn ≥ 10, recortes menores bloqueados e auditados]
```

1. **Cadastro.** O admin INTEGRA emite um link de cadastro. O responsável do piloto troca o token por sessão (`POST /onboarding/company/sessions`) e preenche as etapas 1 a 4 com rascunho no servidor (`PUT …/draft/steps/{step}`), consulta de CNPJ e envio da logo.
2. **Compromisso.** Na etapa 5, a empresa marca os três aceites e assina o Termo de Compromisso (`POST …/submit`). A campanha fica `PENDING_REVIEW`. A recusa gera `commitment_declined` e impede a ativação.
3. **Ativação e convites.** O admin aprova o cadastro e ativa a campanha, o que exige compromisso vigente. Os convites individuais são gerados por setor, e só o hash do token fica no banco. A forma de distribuição está pendente (OQ-PROD-06, CONF-28).
4. **Termo.** O colaborador abre o convite e o token vira sessão (`POST /participant/sessions`). O frontend apresenta as 8 etapas (`GET /participant/consent/notice`, com cada etapa registrada em `…/steps/{step}/viewed`). Na etapa 8, o colaborador informa o CPF e marca os três aceites (`POST /participant/consent`). O CPF vai cifrado para o cofre, e o servidor emite o comprovante com CPF mascarado (`GET /participant/consent/receipt`).
5. **T0.** `GET /participant/assessments/current` devolve a sessão de preenchimento, o módulo atual e o prazo. Cada módulo é gravado e validado por inteiro (`PUT …/modules/{module_code}`). A retomada abre o módulo exato, dentro de 3 dias. A conclusão (`POST …/complete`) devolve o resumo com Epworth "X de 24" e gera `t0_completed`.
6. **Opt-in.** Com telefone e aceite de contato, o backend publica `participant.whatsapp_optin_ready` na outbox. O bot lê o evento (`GET …/events`) e envia o template de opt-in dentro das regras da Meta (CONF-36, OQ-WA-18).
7. **Jornada no WhatsApp.** Check-ins, conteúdos, recomendações e experimentos usam a Integration API. As palavras-chave MEUS DADOS, PAUSAR e SAIR viram `data-requests` (ACCESS), `pause` e `withdraw`. A revogação é imediata e não notifica o gestor.
8. **T1.** O evento `participant.reassessment_due` leva o bot a pedir um link de uso único (`POST …/form-links` com `T1`), válido por 24 horas. O T1 usa as mesmas rotas do participante.
9. **Painel.** O gestor vê indicadores agregados com n ≥ 10. Sem compromisso vigente, toda rota responde 403 `commitment_required`. Um recorte menor que 10 responde 422 `aggregate_scope_blocked` e é auditado.

Em qualquer superfície, uma escrita sem consentimento válido responde 403 `consent_required`, e um participante pausado recebe 409 `participant_paused`.

### 4.6 APIs
O contrato completo está em `docs/api/openapi.yaml`, com resumo no TDD-002 e no apêndice B do relatório. Se houver divergência, vale o OpenAPI, e os nomes-alvo estão na seção 7 do `V2_DELTA_REVIEW.md`.

### 4.7 Dados
O desenho está no TDD-001 e em `docs/database/POSTGRESQL_DESIGN.md`. Princípios: UUID gerado na aplicação (v4 para identificadores expostos e de identidade, v7 para IDs internos, OQ-DB-03), `timestamptz` em UTC, `date` para `data_referencia`, fuso IANA por campanha e participante, FKs compostas de tenant, catálogo imutável após uso, respostas com `answer_state` e nenhuma cascata em evidências. Entidades novas da versão 0.2.0: link e rascunho do cadastro, versão e assinatura do Termo de Compromisso, convite e link de uso único, etapas visualizadas e comprovante do consentimento, sessão de preenchimento com `expires_at`, catálogo T0 v9 e evento de acesso. O participante tem setor obrigatório (FK composta), e o cofre guarda CPF e telefone, sem nome.

### 4.8 Perfis de acesso

| Perfil (PRD 2.3, Termo etapa 5) | Superfície | Vê | Não vê |
|---|---|---|---|
| Colaborador | Participante e WhatsApp | Os próprios registros, o comprovante e as devolutivas | Dados de outros participantes |
| Empresa contratante | Empresa | Agregados com n ≥ 10, com compromisso vigente | Qualquer dado individual ou ranking |
| Responsável científico / admin INTEGRA | Admin | Catálogos, conteúdos, campanhas, dados sem identificação direta | CPF e telefone em claro |
| DPO / admin técnico | Admin | Trilhas de auditoria e operação | Conteúdo de saúde |
| Serviço WhatsApp (técnico) | Integração | `participant_ref` e o mínimo para a jornada | Identificadores diretos |
| Profissional assistencial | — | Desativado por feature flag até decisão (CONF-27) | — |

A separação interna entre aprovação científica e operação, dentro do perfil "responsável científico / admin INTEGRA", está proposta em CONF-35.

## 5. Riscos

| Risco | Impacto | Prob. | Mitigação |
|---|---|---|---|
| Decisões jurídicas pendentes (retenção, assinatura eletrônica, menores, gênero) atrasam | Alto | Alta | Gate: sem dados reais até o RIPD aprovado. Desenvolvimento com dados sintéticos (OQ-LGPD-04, OQ-LGPD-18, CONF-24, CONF-26) |
| Licença ou versão da Epworth não aprovada | Alto | Média | Itens ESS desabilitados por feature flag até aprovação (OQ-SCI-01) |
| Divergência entre bot e backend | Alto | Média | OpenAPI como fonte, contract tests compartilhados, mock Prism |
| Reidentificação nos agregados | Alto | Média | n ≥ 10 fixo, supressão complementar, bloqueio auditado (ADR-0009), testes de ataque por diferença |
| **Link encaminhado a terceiros** | Alto | Média | Token de 256 bits guardado só em hash, prazo curto, uso restrito à finalidade, link de uso único para T1, confirmação por CPF na retomada com limite de tentativas, auditoria (ADR-0011, RS-19) |
| **Controladora com direito de acesso aos dados que trata** | Alto | Média | Termo de Compromisso como gate, 403 `commitment_required`, ausência de rota individual para o perfil empresa, auditoria de tentativas e sanção tratada como incidente (ADR-0012, RS-18, RS-21) |
| Opt-in de WhatsApp depende do T0 e de templates aprovados | Médio | Média | Evento `participant.whatsapp_optin_ready`, templates aprovados por Produto e DPO (OQ-WA-18) |
| AES-256 em repouso na VM compartilhada | Alto | Média | Volume cifrado e backups com age (OQ-INF-07) |
| VM compartilhada e subdimensionada | Médio | Média | Limites de recursos, swap, hardening e plano de host dedicado |
| Vazamento por logs | Alto | Baixa | Redaction com testes, allowlist de campos logáveis, token de link nunca logado |
| Escopo crescente (Edu, quiz, entidades do SQL V2) | Médio | Alta | Fases com critérios de aceite. Mudança só pelo gate documental (CONF-20, CONF-32) |

## 6. Plano de implementação

| Fase | Entregas | Depende de | Estimativa |
|---|---|---|---|
| F0 Documentação (atual) | auditoria, revisão V2, TDDs, ADRs, OpenAPI DRAFT, relatório LaTeX, handoff | — | em andamento |
| F1 Aprovação | revisão humana de TDDs e ADRs, respostas às OQ bloqueadoras | F0 | 1 semana (externo) |
| F2 Fundação | repositório, CI (lint, tipos, testes, LaTeX, OpenAPI), Compose, stack na VM, hardening | F1 | 1 semana |
| F3 Dados | schema PostgreSQL, Alembic, testes de migration, RLS, seeds sintéticos | F2 | 1 a 2 semanas |
| F4 IAM, tenancy e consentimento | auth do painel com MFA, matriz de permissões, cofre, superfície do participante (Termo e comprovante) | F3 | 2 semanas |
| F5 Org, Campaigns, Participants, Assessments, Check-ins | onboarding da empresa, Termo de Compromisso, convites, T0 e T1 web, casos de uso do admin | F4 | 3 semanas |
| F6 Integration API | rotas WA 0.2.0, `form-links`, eventos, idempotência, rate limit, contract tests, sandbox e handoff | F4 (em paralelo a F5) | 2 semanas |
| F7 Content, Experiments, Safety, Insights e painéis | painel admin e painel da empresa com gate e n ≥ 10 | F5 | 3 a 4 semanas |
| F8 Hardening | observabilidade, testes de segurança, backup e restore, release | F7 | 1 a 2 semanas |

## 7. Segurança (resumo, com detalhe no TDD-003 e em `docs/security/`)
Autenticação do painel: Argon2id e TOTP para todos os perfis, sessão em cookie HttpOnly e SameSite=Strict, com CSRF. Participante e cadastro: token de link trocado por sessão de escopo restrito (ADR-0011). Bot: OAuth2 client credentials com scopes (ADR-0004). Autorização: RBAC, verificação de objeto e de tenant em toda consulta e RLS como defesa adicional. Gate contratual: Termo de Compromisso vigente para `/api/v1/company/*` (ADR-0012). Cifragem: TLS 1.3 em trânsito (Traefik), AES-256 em repouso (volume e backups) e AEAD para CPF e telefone no cofre (ADR-0006). Incidentes: comunicação à ANPD pela controladora, com apoio da operadora, em até 3 dias úteis. Baseline: OWASP ASVS 5.0 nível 2 e OWASP API Security Top 10 (2023).

## 8. Estratégia de testes
A pirâmide inclui testes unitários (domínio e políticas), integração com PostgreSQL real em container, API (autorização, BOLA, rate limit, gate de compromisso, links), contrato (Schemathesis contra `openapi.yaml`), E2E com Playwright (cadastro, Termo, T0 com retomada, painel bloqueado), segurança, migrations (banco vazio e incremental) e backup e restore. O ciclo de Test-Driven Development começa após a aprovação. Detalhe no capítulo 9 do relatório.

## 9. Monitoramento e observabilidade
Logs JSON (structlog) com allowlist de campos e redaction. Métricas: latência p50 e p95 por rota, taxa de 4xx e 5xx, 401, 403 e 429 por client, tentativas inválidas de link e de CPF, conexões do banco, duração de jobs, backlog da outbox e idade do último backup. Alertas: 5xx acima de 2% por 5 minutos, falha de backup, pico de 403 (possível BOLA), pico de `aggregate_scope_blocked` ou `individual_access_attempted` e pico de `invalid_link`. Health: `/health/live` (processo) e `/health/ready` (banco), sem detalhes internos.

## 10. Rollback
Deploy por imagem versionada (tag por commit). O rollback é o redeploy da tag anterior. Migrations seguem expand e contract, nunca destrutivas no mesmo release, com snapshot `pg_dump` antes de cada migration em produção. Feature flags por módulo (por exemplo, `ESS_ENABLED`, `SAFETY_RULES_ENABLED`, `ASSIST_PROFILE_ENABLED`). Gatilhos: 5xx acima de 5% por 5 minutos, falha de migration e suspeita de exposição de dados (incidente).

## 10a. Métricas de sucesso
Contrato: nenhuma quebra não versionada e 100% das rotas WA com contract tests. Qualidade: cobertura ≥ 85% nos módulos Privacy, Integration e Insights. Desempenho: p95 < 300 ms. Produto: check-in em 30 a 60 segundos (teste de usabilidade com o bot) e eventos da seção 10 do PRD emitidos.

## 11. Glossário
MIA (agente), Scan (avaliação inicial T0), T1 (reavaliação), Check-in, Campanha, Termo de Consentimento (aceite do colaborador), Termo de Compromisso (vedação de acesso individual assinada pela empresa), controladora (empresa contratante), operadora (Morpheus), `participant_ref` (identificador opaco do participante para o bot), `data_referencia` (data civil da noite avaliada no fuso do participante), n ≥ 10 (limiar fixo de agregação), link de uso único (`form-links`), Outbox (tabela de eventos transacionais).

## 12. Alternativas
Ver ADR-0001 (matriz: monólito modular 4,90, camadas 3,95, event-driven 2,65, microserviços 2,20). Para o acesso do participante, ADR-0011 compara login com senha, OTP antes do Termo e fluxo no WhatsApp.

## 13. Dependências
Aprovações jurídicas e científicas (OQ-LGPD-*, OQ-SCI-*), domínio e DNS (OQ-INF-06), hospedagem do bot (OQ-WA-01), templates de opt-in (OQ-WA-18), provedor de consulta de CNPJ, cifragem em repouso na VM (OQ-INF-07) e VM com Docker e Traefik existentes.

## 14. Desempenho
Carga estimada do piloto: até 500 participantes e até 5 interações por dia, o que dá menos de 2 req/s em média e picos abaixo de 20 req/s (manhã). Os formulários web somam picos curtos no dia 0 e nos dias 1 a 3. Alvo de capacidade: 50 req/s com p95 < 300 ms na VM atual.

## 15. Migração
Não há dados em produção. A "migração" é a conversão do rascunho SQL V2 para o modelo-alvo (TDD-001 e `docs/database/POSTGRESQL_DESIGN.md`).

## 16. Questões em aberto
Ver `docs/decisions/OPEN_QUESTIONS.md` e `docs/decisions/CONFLICTS.md`. Bloqueiam este TDD: OQ-GOV-01 e OQ-INF-04. Afetam o desenho sem bloqueá-lo: CONF-22 (versão e aceites do Termo), CONF-23 (fonte única de CPF e telefone), CONF-25 (duração), CONF-27 (perfil assistencial), CONF-28 e OQ-PROD-06 (convites e setor), OQ-PROD-09 (revisão do cadastro), OQ-LGPD-18 (assinatura eletrônica) e OQ-INF-07 (AES-256 em repouso).

## 17. Roadmap
Ver §6. Marcos: M1 baseline documental 0.2.0 aprovado, M2 sandbox e handoff ao dev WhatsApp, M3 piloto com dados reais (após o RIPD).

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
