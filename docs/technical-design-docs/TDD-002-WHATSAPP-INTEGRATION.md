# TDD-002 — Integração WhatsApp (Integration API v1)

| Campo | Valor |
|---|---|
| Tech Lead | TBD (OQ-GOV-01) |
| Product Manager | TBD — Gestão INTEGRA |
| Time | Dev plataforma (backend); Dev WhatsApp (bot, externo) |
| Épico/Ticket | TBD |
| Design | PRD v1 §3–5; TDD-000 §4.4 |
| Status | IN_REVIEW |
| Versão | 0.1.0 |
| Criado / Atualizado | 2026-12-07 / 2026-12-07 |
| Contrato | `docs/api/openapi.yaml` (0.1.0, `x-status: DRAFT`) · `docs/api/WHATSAPP_INTEGRATION_CONTRACT.md` · `docs/api/WHATSAPP_INTEGRATION_QUICKSTART.md` |
| Gerado com | skill `technical-design-doc-creator` |

## 1. Contexto

A jornada de 30 dias do INTEGRA Sono acontece no WhatsApp, conduzida pela agente MIA (PRD §1, §3). O bot é construído e hospedado por um segundo desenvolvedor; a plataforma INTEGRA (TDD-000) é a fonte de verdade de regras, dados e consentimentos. Este TDD define a fronteira entre os dois: a **Integration API v1** (`/api/v1/integrations/whatsapp/*`), sua autenticação serviço-a-serviço (ADR-0004), notificações por outbox (ADR-0005), identificador opaco `participant_ref` (ADR-0006) e gate de consentimento (ADR-0010).

**Situação atual:** nenhuma linha de backend; existe apenas o contrato OpenAPI DRAFT e um mock (Prism) gerado dele. **Domínio:** saúde ocupacional com dados sensíveis (LGPD art. 11). **Stakeholders:** participantes, dev WhatsApp, dev plataforma, DPO/jurídico, responsável científico.

## 2. Problema e motivação

- **P1 — Regras duplicadas.** Sem contrato orientado a casos de uso, o bot replicaria elegibilidade, consentimento, catálogo e cálculo de `data_referencia`, gerando divergência e risco jurídico (CA-1.1.3, RNF-04).
- **P2 — Exposição de identificadores.** Um bot com acesso a tabelas ou a IDs internos ampliaria a superfície de vazamento de telefone e dados de saúde (RS-03, RS-12).
- **P3 — Trabalho em paralelo bloqueado.** O 2º dev precisa de contrato estável, sandbox e testes de contrato antes do backend existir (TDD-000 P4).
- **P4 — Limites da IA não auditáveis.** CA-8.2.3 exige registro de tipo/contexto/regra/resultado de cada interação, sem conteúdo.

**Por que agora:** marco M2 (sandbox + handoff) do TDD-000. **Se não resolver:** retrabalho do bot, incidentes LGPD e impossibilidade de testar o piloto.

## 3. Escopo

### Dentro (V1)
- 28 operações de caso de uso sob `/api/v1/integrations/whatsapp` (inclui requisições de titular) + `POST /api/v1/oauth/token` + `/health/live|ready` (31 no total).
- Requisição de titular (LGPD art. 18) iniciada no WhatsApp: `POST …/data-requests` (scope `wa.dsr.write`; ver `docs/privacy/DATA_SUBJECT_REQUESTS.md`).
- OAuth2 client credentials com 10 scopes do ADR-0004 + `wa.dsr.write` (proposto pela revisão LGPD/TDD-003); Idempotency-Key; X-Correlation-ID; RFC 9457 com `code` estável; rate limit; paginação por cursor.
- Polling de eventos da outbox (`GET …/events`).
- Registro mínimo de interações da IA e eventos de segurança minimizados.
- Mock Prism, exemplos curl/Python, guias normativo e quickstart, lint Redocly.

### Fora (V1)
- Implementação do bot, NLU/LLM, templates WhatsApp, escolha de BSP (OQ-WA-01).
- Webhook assinado backend→bot (OQ-WA-02; fase seguinte).
- Rotas admin/empresa (`/api/v1/admin`, `/api/v1/company`), inclusive acesso assistencial e tratamento de DSR pelo DPO — outros TDDs (TDD-003).
- Canal web do participante (OQ-PROD-01); quiz/palestra INTEGRA Edu.

### Futuro
Webhooks HMAC + timestamp com DLQ; scope `wa.events.read` (OQ-WA-11); client TypeScript gerado e coleção Bruno; mTLS.

## 4. Solução técnica

### 4.1 Matriz de responsabilidades

| Responsabilidade | Backend INTEGRA | Bot WhatsApp |
|---|---|---|
| Regras de negócio, jornada, próximo passo | **Dono** (`journey`, `next_step`) | Consulta e executa |
| Elegibilidade e resolução de identidade | **Dono** (HMAC no cofre, resposta indistinguível) | Envia telefone recebido; não guarda tabela |
| Consentimento (texto, versão, evidência, gate) | **Dono** (append-only, 403 `consent_required`) | Exibe texto literal; coleta manifestação |
| Catálogo de instrumentos/check-ins, validação de respostas | **Dono** (versão congelada, `answer_state`) | Renderiza perguntas recebidas |
| `data_referencia`, janelas, fusos, agendamento | **Dono** | Ecoa valores |
| Personalização e explicação ("por quê") | **Dono** (regras aprovadas, `reason`) | Exibe |
| Regras de segurança e encaminhamento | **Dono** (OQ-SCI-04) | Exibe mensagem aprovada; reporta sinal de menu |
| Autorização, tenant, rate limit, auditoria | **Dono** | Respeita |
| UX conversacional, tom, fluxos de fallback | — | **Dono** (CA-8.2.2) |
| Transporte WhatsApp (webhooks do provedor, templates, janela 24 h, entrega) | — | **Dono** |
| Interpretação de comandos ("pausar", "sair") | Efeito do comando | **Dono** da interpretação (OQ-WA-03) |
| Sessão conversacional transitória | — | **Dono** (≤ 24 h, sem respostas) |

O bot **não** replica regras nem consulta tabelas; qualquer decisão de domínio é uma chamada de API.

### 4.2 Arquitetura

```mermaid
flowchart LR
  U[Participante] -- mensagens --> WAP[WhatsApp Business Platform]
  WAP -- webhook provedor --> BOT[Bot MIA - 2º dev]
  BOT -- "HTTPS + Bearer (client credentials)" --> TR[Traefik TLS]
  TR --> API[integra-api: router Integration v1]
  API --> F[Fachadas: Participants, Privacy, Assessments, Check-ins, Content, Experiments, Safety, Insights]
  F --> DB[(PostgreSQL)]
  F -- mesma transação --> OB[(outbox_event)]
  BOT -- "GET /events?after=" --> API
```

Componentes do router de integração: autenticação JWT + checagem de scope; resolução `participant_ref → participant_id` com verificação de tenant; middleware de idempotência (tabela `integration.idempotency_key`: client, rota, chave, hash do corpo, resposta, expiração 24 h); rate limiter em memória (ADR-0005); mapeador de erros → Problem; `require_consent(purpose)` e `require_state(ACTIVE)` por caso de uso.

### 4.3 APIs

| Método | Caminho (prefixo `/api/v1/integrations/whatsapp` salvo indicado) | Scope |
|---|---|---|
| POST | `/api/v1/oauth/token` | — |
| POST | `/participants/resolve` | wa.participants.resolve |
| GET | `/participants/{participant_ref}/journey` | wa.participants.read |
| GET / PATCH | `/participants/{participant_ref}/preferences` | wa.participants.read / wa.preferences.write |
| GET | `/participants/{participant_ref}/consents/status` | wa.participants.read |
| POST | `/participants/{participant_ref}/consents` · `/pause` · `/resume` · `/withdraw` | wa.consents.write |
| POST | `/participants/{participant_ref}/data-requests` | wa.dsr.write |
| GET | `/participants/{participant_ref}/assessments/active` | wa.participants.read |
| POST | `/participants/{participant_ref}/assessments` | wa.assessments.write |
| PUT | `/assessments/{assessment_ref}/answers/{question_code}` | wa.assessments.write |
| POST | `/assessments/{assessment_ref}/complete` | wa.assessments.write |
| GET | `/participants/{participant_ref}/checkins/next` | wa.participants.read |
| POST | `/participants/{participant_ref}/checkins` · `/checkins/{checkin_ref}/skip` | wa.checkins.write |
| GET | `/participants/{participant_ref}/recommendations` | wa.participants.read |
| GET | `/content/{content_ref}` | wa.content.read |
| POST | `/content/{content_ref}/viewed` | wa.interactions.write |
| GET | `/participants/{participant_ref}/experiments/available` | wa.participants.read |
| POST | `/participants/{participant_ref}/experiments` · `/experiments/{experiment_ref}/logs` · `/experiments/{experiment_ref}/finish` | wa.experiments.write |
| POST | `/safety-events` | wa.safety.write |
| POST | `/interactions` | wa.interactions.write |
| GET | `/participants/{participant_ref}/insights/weekly` | wa.participants.read |
| GET | `/events?after=&limit=` | wa.participants.read |
| GET | `/health/live`, `/health/ready` (raiz) | — |

Schemas, exemplos e códigos por operação: `openapi.yaml`. Convenções: refs opacas com prefixo (`pr_`, `as_`, `ck_`, `ex_`, `ct_`); `answer_state ∈ {ANSWERED, SKIPPED, NOT_APPLICABLE, DECLINED}` (RNF-03); `question_code` estável `<instrumento>.<versão>.<item>` (CONF-14); textos aprovados como `ApprovedMessage`.

### 4.4 Sequências

**Ativação + consentimento (US1.1)**
```mermaid
sequenceDiagram
  participant P as Participante
  participant B as Bot
  participant A as API INTEGRA
  B->>A: POST /oauth/token (client credentials)
  A-->>B: access_token (10 min)
  P->>B: "Oi" (convite)
  B->>A: POST /participants/resolve {phone_e164} + Idempotency-Key
  A-->>B: 200 RESOLVED, pr_…, next_step=CONSENT
  B->>A: GET /participants/{pr}/consents/status
  A-->>B: current_notice (texto, versão, hash)
  B->>P: apresentação MIA + aviso literal
  P->>B: "Aceito"
  B->>A: POST /participants/{pr}/consents {GRANTED, notice_version_id, evidence}
  A->>A: consent_event + outbox consent.updated, participant.activated (1 transação)
  A-->>B: 201
  B->>A: GET /participants/{pr}/journey
  A-->>B: next_step=PREFERENCES
  Note over B,A: NOT_RESOLVED → mensagem genérica; nenhuma coleta
```

**Scan com retomada (US2.1)**
```mermaid
sequenceDiagram
  participant P as Participante
  participant B as Bot
  participant A as API INTEGRA
  B->>A: POST /participants/{pr}/assessments {SCAN_T0}
  A-->>B: 201 as_…, módulo 1, perguntas, next_question_code
  loop por pergunta
    B->>P: pergunta (texto do catálogo)
    P->>B: resposta / "pular"
    B->>A: PUT /assessments/{as}/answers/{code} {catalog_version, answer_state, valor}
    A-->>B: 200 next_question_code (+ messages SAFETY se regra disparar)
  end
  Note over P,B: participante some por 1 dia
  B->>A: GET /participants/{pr}/assessments/active
  A-->>B: 200 current_module, next_question_code (retomada exata)
  B->>A: POST /assessments/{as}/complete {ASSESSMENT}
  A->>A: scan_completed (outbox)
  A-->>B: 200 COMPLETED
```

**Check-in matinal com data_referencia (US3.1)**
```mermaid
sequenceDiagram
  participant B as Bot
  participant A as API INTEGRA
  participant P as Participante
  B->>A: GET /events?after=cursor
  A-->>B: checkin.due {ck_…, MORNING, due_at}
  B->>P: lembrete (template aprovado, fora da janela de sono)
  P->>B: responde no dia seguinte às 14h
  B->>A: GET /participants/{pr}/checkins/next
  A-->>B: ck_…, data_referencia=2026-12-07 (noite avaliada), timezone, window_end, itens
  B->>A: POST /participants/{pr}/checkins {checkin_ref, data_referencia ecoada, answers}
  A-->>B: 201 COMPLETED + follow_up_items (sono ruim, opcional)
  Note over A: data_referencia calculada pelo backend no fuso IANA do participante; janela expirada → 409 invalid_state
```

**Pausa e saída (US1.2, CA-1.1.4)**
```mermaid
sequenceDiagram
  participant P as Participante
  participant B as Bot
  participant A as API INTEGRA
  P->>B: "pausar"
  B->>A: POST /participants/{pr}/pause {USER_COMMAND}
  A->>A: estado PAUSED, cancela agendamentos, outbox participant.paused
  A-->>B: 200 PAUSED
  B->>A: GET /participants/{pr}/checkins/next
  A-->>B: 409 participant_paused
  P->>B: "sair"
  B->>P: confirmação explícita
  P->>B: "sim"
  B->>A: POST /participants/{pr}/withdraw {confirmed:true}
  A->>A: consent_event REVOKED, WITHDRAWN, outbox participant.withdrawn
  A-->>B: 200 WITHDRAWN + mensagem aprovada
  B->>B: apaga sessão local do participante
```

**Evento de segurança (US8.1)**
```mermaid
sequenceDiagram
  participant P as Participante
  participant B as Bot
  participant A as API INTEGRA
  participant S as Safety (acesso restrito)
  alt sinal em resposta de Scan/check-in
    B->>A: PUT /answers/{code} (ex.: sonolência ao dirigir)
    A->>S: regra aprovada dispara evento
    A-->>B: 200 + messages[SAFETY]
  else sinal escolhido em menu da conversa
    B->>A: POST /safety-events {pr, signal_code, source=CONVERSATION_MENU}
    A->>S: registra evento + encaminhamento (estado REGISTERED)
    A-->>B: 201 message SAFETY
  end
  B->>P: mensagem aprovada literal (não é emergência)
  B->>A: POST /interactions {SAFETY_MESSAGE_SHOWN, SAFETY, rule_id, SUCCESS}
```

### 4.5 Notificações (outbox)
Eventos: `participant.activated`, `consent.updated`, `assessment.available`, `checkin.due`, `participant.paused`, `participant.resumed`, `participant.withdrawn`. Gravados na mesma transação do caso de uso; servidos por `GET /events` em ordem de commit, at-least-once, deduplicação por `event_id`. Eventos analíticos do PRD (`scan_completed`, `checkin_completed`…) ficam na outbox para consumidores internos e não são expostos ao bot. Webhook assinado fica para quando a latência de polling não bastar (OQ-WA-02).

### 4.6 Comportamento após pausa / saída / sem consentimento

| Operação | Sem consentimento | Pausado | Retirado |
|---|---|---|---|
| resolve | RESOLVED, `next_step=CONSENT` | RESOLVED, `state=PAUSED` | 200 `NOT_RESOLVED` |
| journey | 200 (`CONSENT`) | 200 (`NONE`) | 409 withdrawn |
| preferences GET | 403 | 200 | 409 |
| preferences PATCH | 403 | 200 | 409 |
| consents/status | 200 | 200 | 409 |
| consents POST | 201 | 201 | 409 |
| pause | 200 | 200 (idempotente) | 409 |
| resume | 403 | 200 | 409 |
| withdraw | 200 | 200 | 200 (idempotente) |
| data-requests | 201 | 201 | 201 (direitos persistem; limite 3 ACCESS/PORTABILITY por dia) |
| assessments/active, assessments POST, answers PUT, complete | 403 | 409 paused | 409 |
| checkins/next, checkins POST | 403 | 409 paused | 409 |
| checkins/{ref}/skip | 403 | 200 | 409 |
| recommendations | 403 | 409 paused | 409 |
| content GET | 200 (sem participante) | 200 | 200 |
| content viewed | 403 | 204 | 409 |
| experiments/available, experiments POST, logs | 403 | 409 paused | 409 |
| experiments finish | 403 | 200 | 409 |
| safety-events | 403 (OQ-WA-13) | 201 | 409 |
| interactions | 201 (OQ-WA-12) | 201 | 409 |
| insights/weekly | 403 | 409 paused | 409 |
| events | n/a (global) | eventos visíveis | `participant.withdrawn` e nada depois |

Ordem de avaliação: autenticação → scope → existência/tenant (404) → retirado (409, exceto withdraw e data-requests) → consentimento (403) → pausa (409) → idempotência → validação (422) → estado do recurso (409/412).

### 4.7 Dados
Novos schemas do módulo Integration: `integration.client` (client_id, hash Argon2id do segredo, scopes, tenant, status, segredo anterior com expiração), `integration.idempotency_key`, `integration.interaction_log` (tipo, contexto, regra, resultado, `llm_used`, timestamp — sem conteúdo), `integration.participant_ref_map` (ref opaca aleatória ↔ `participant_id`). Outbox: `outbox_event` (ADR-0005). Detalhe físico em TDD-001.

## 5. Riscos

| Risco | Impacto | Prob. | Mitigação |
|---|---|---|---|
| Bot reescreve textos aprovados por LLM | Alto | Média | Regra contratual §13; `ApprovedMessage` com versão; revisão de interações (`llm_used`) |
| Vazamento de telefone/respostas em logs do bot | Alto | Média | Regras de privacidade; revisão de código conjunta; nada de conteúdo no `interactions` |
| Enumeração de telefones via resolve | Alto | Baixa | Resposta e tempo indistinguíveis; rate limit; alerta de taxa de `NOT_RESOLVED` |
| Mudança unilateral do contrato | Alto | Média | Processo de change request; contract tests nos dois lados |
| Regras de segurança não aprovadas (OQ-SCI-04) | Alto | Alta | Feature flag `SAFETY_RULES_ENABLED`; sandbox com textos sintéticos marcados |
| Polling perde eventos / duplica envios | Médio | Média | at-least-once + dedupe por `event_id`; cursor salvo após processamento |
| Divergência de fuso / `data_referencia` | Médio | Média | Cálculo só no backend; testes UNIT-CHK-DATAREF |
| Mock diverge do comportamento real | Médio | Alta | Mock gerado do mesmo arquivo; Schemathesis no backend; documentação das diferenças (quickstart §2) |

## 6. Plano de implementação

| Fase | Tarefa | Responsável | Status | Estimativa |
|---|---|---|---|---|
| F0 | Contrato DRAFT, guias, mock, exemplos | Plataforma | Feito (este TDD) | — |
| F1 | Revisão conjunta do contrato + respostas OQ-WA-* | Tech Lead + Dev WA | TODO | 3 d |
| F6.1 | Clients de serviço, token JWT EdDSA, scopes | Plataforma | TODO | 2 d |
| F6.2 | Middleware idempotência, correlação, Problem, rate limit | Plataforma | TODO | 2 d |
| F6.3 | Casos de uso participants/consents/pause/withdraw | Plataforma | TODO | 2 d |
| F6.4 | Assessments, check-ins, content, experiments, safety, interactions, insights | Plataforma | TODO | 5 d |
| F6.5 | Outbox + `/events` | Plataforma | TODO | 1 d |
| F6.6 | Contract tests (Schemathesis) + negativos; sandbox hospedado | Plataforma | TODO | 2 d |
| Bot | Fluxos conversacionais contra mock → sandbox | Dev WA | Em paralelo | externo |

### 6.1 Pronto / simulado / pendente para o 2º dev

| Item | Situação |
|---|---|
| Contrato OpenAPI 3.1 (31 operações), lint 0 erros | **Pronto (DRAFT)** |
| Guia normativo, quickstart, exemplos curl/Python, `.env.example` | **Pronto** |
| Sandbox mock local (Prism) com exemplos sintéticos | **Simulado** — sem estado, sem regras |
| Erros forçáveis no mock (`Prefer: code=…`) | **Simulado** |
| Credencial `sandbox` real e sandbox hospedado | **Pendente** (backend F6, domínio OQ-INF-06) |
| Textos aprovados (aviso, segurança, conteúdos, explicações) | **Pendente** — placeholders `[SINTÉTICO]` (OQ-LGPD-02, OQ-SCI-04) |
| Catálogo Scan/check-in definitivo | **Pendente** (OQ-SCI-01/02/06) |
| Webhook | **Pendente/Futuro** (OQ-WA-02) |
| Contract tests Schemathesis | **Planejado** |

## 7. Segurança
- **AuthN:** OAuth2 client credentials; segredo Argon2id; JWT EdDSA 10 min, `aud`, `kid`; rotação de segredo com sobreposição 24 h; revogação imediata por client.
- **AuthZ:** scope por operação; `participant_ref` mapeado e filtrado por tenant do client (BOLA → 404); estado/consentimento verificados no caso de uso, não no bot.
- **Minimização:** bot nunca recebe identificadores diretos; resolve sem enumeração (RS-12); safety-events e interactions sem texto livre; `comment` de experimento é o único texto livre (≤ 280) e é tratado como sensível.
- **Transporte:** TLS 1.2+ (Traefik); opcional mTLS/allowlist IP em produção.
- **Entrada:** schemas estritos (`additionalProperties: false`), limites de tamanho, padrões de refs; corpo máx. 64 KiB.
- **LGPD:** consentimento append-only com evidência sem conteúdo; saída imediata; tratamento posterior pendente OQ-LGPD-07; LLM proibido para dados de saúde até OQ-LGPD-08.
- **Referências:** OWASP API Security Top 10 (2023) API1 (BOLA), API2, API4 (rate), API6 (fluxos sensíveis), API8; ASVS 5.0 L2.

## 8. Estratégia de testes

| Tipo | Escopo | IDs |
|---|---|---|
| Lint de contrato | `openapi.yaml` em CI | — |
| Contract (backend) | Schemathesis em todas as rotas `…/wa/*` | CT-WA-001..070 |
| Negativos authz | sem token, scope errado, ref de outro tenant | CT-WA-AUTH-*, API-BOLA-* |
| Idempotência | replay, corpo diferente, concorrência | CT-WA-IDEMP-* |
| Rate limit | 429 + Retry-After | CT-WA-RATE-* |
| Consentimento/estado | cada linha da tabela §4.6 | API-CONS-NEG-01, CT-WA-010..014 |
| Unitários | `data_referencia` (fusos, meia-noite, turno noturno), regras de recomendação, answer_state | UNIT-CHK-DATAREF-01, UNIT-RULE-01..08, UNIT-ANS-STATE-01 |
| Integração | retomada do Scan, outbox/polling | INT-ASM-RESUME-01, INT-EVT-01 |
| Privacidade | redaction de logs (telefone, valores) | RS-08 |
| Bot (2º dev) | fluxos contra Prism incluindo erros forçados | — |

Dados sempre sintéticos (telefones `+55000000000NN`).

## 9. Monitoramento e observabilidade
Métricas por `client_id` e rota (sem `participant_ref` como label): latência p50/p95, 2xx/4xx/5xx, contagem por `code` (401/403/409/429), taxa de `NOT_RESOLVED`, replays de idempotência, backlog e idade do evento mais antigo da outbox, idade do último poll. Alertas: 5xx > 2% 5 min; pico de 403/404 (possível BOLA); `NOT_RESOLVED` > 3× a linha de base (enumeração); bot sem poll > 10 min; 401 em sequência (credencial revogada/expirada). Logs JSON com allowlist: `correlation_id`, client, rota, status, `code`, duração — nunca corpo.

## 10. Plano de rollback
Feature flags por grupo de rotas (`WA_ASSESSMENTS_ENABLED`, `WA_EXPERIMENTS_ENABLED`, `SAFETY_RULES_ENABLED`, `ESS_ENABLED`) retornando `503 service_unavailable` controlado; bot cai em fluxo alternativo (CA-8.2.2). Deploy por imagem versionada; rollback = tag anterior. Revogação imediata do client em incidente. Contrato: mudança aditiva revertida não quebra o bot (ignora campos desconhecidos); breaking nunca em `/v1`.

## 11. Métricas de sucesso
0 quebras de contrato não versionadas; 100% das rotas WA com contract tests; p95 < 300 ms; 0 ocorrências de PII em logs (teste de redaction); check-in completo em 30–60 s no teste de usabilidade; tempo de integração do bot contra o mock < 1 semana.

## 12. Glossário
`participant_ref` (ref opaca do participante para o bot), `data_referencia` (data civil da noite/dia avaliado no fuso do participante), `answer_state`, `ApprovedMessage` (texto aprovado e versionado), outbox, Idempotency-Key, Problem Details (RFC 9457), client credentials, scope, Prism (mock), Schemathesis (contract tests).

## 13. Alternativas consideradas

| Opção | Prós | Contras | Decisão |
|---|---|---|---|
| API por casos de uso (escolhida) | regras no backend; minimização | mais endpoints | **Escolhida** |
| CRUD genérico de tabelas | rápido | bot replica regras; expõe dados | Rejeitada |
| Bot com acesso direto ao banco | zero API | viola RNF-01, RS-04 | Rejeitada |
| API key estática | simples | sem expiração/escopo | Rejeitada (ADR-0004) |
| Webhook já no MVP | baixa latência | mais peças, assinatura, DLQ | Adiada (OQ-WA-02) |
| GraphQL | flexível | consultas livres contrariam princípios | Rejeitada |

## 14. Dependências
ADR-0004/0005/0006/0010 (PROPOSED); TDD-001 (dados) e TDD-003 (segurança/privacidade); aprovações jurídicas (OQ-LGPD-02/07/08) e científicas (OQ-SCI-01/02/04/06); hospedagem do bot (OQ-WA-01); domínio/TLS (OQ-INF-06).

## 15. Requisitos de desempenho
p95 < 300 ms a 50 req/s (RNF-09); rate limit 20 req/s por client (burst 40); 60 escritas/min por participante; polling 30–60 s; idempotência 24 h; outbox servida por 7 dias (proposta, OQ-WA-15).

## 16. Migração
Não há integração anterior. O SQL/protótipos usam rótulos como valor e CPF; o contrato já adota códigos estáveis e não coleta CPF (CONF-04, CONF-14).

## 17. Questões em aberto

| ID | Questão | Hipótese | Responsável | Bloqueia |
|---|---|---|---|---|
| OQ-WA-01 | Plataforma WhatsApp e hospedagem do bot | Bot do 2º dev via HTTPS | 2º dev + TI | APPROVED |
| OQ-WA-02 | Polling vs webhook no MVP | Polling 30–60 s | Arquitetura + 2º dev | Não |
| OQ-WA-03 | Mapeamento de comandos e templates | Bot interpreta; backend aplica efeito | Produto + 2º dev | Não |
| OQ-LGPD-07 | Tratamento dos dados após saída | `data_handling=PENDING_POLICY` | Jurídico/DPO | withdraw final |
| OQ-LGPD-08 | Dados permitidos a LLM | Nenhum dado de saúde/identificador | Jurídico + TI + 2º dev | APPROVED |
| OQ-SCI-04 | Regras/mensagens de segurança | Sinais candidatos do PRD US8.1 | Científico | safety em produção |
| **OQ-WA-10** | Participante retirado pode voltar? Mesmo `participant_ref` ou novo? | Novo convite e novo ref; resolve = `NOT_RESOLVED` até lá | Produto + Jurídico | Não |
| **OQ-WA-11** | Scope dedicado `wa.events.read` (ADR-0004 não lista) | Usar `wa.participants.read` no MVP | Arquitetura | Não |
| **OQ-WA-12** | Base legal do registro de interações antes do consentimento | Registro operacional sem dado de saúde, permitido | Jurídico/DPO | Não |
| **OQ-WA-13** | Sinal de segurança relatado antes do consentimento | 403; bot exibe mensagem estática aprovada de orientação geral sem registrar | Científico + Jurídico | safety |
| **OQ-WA-14** | Janela de aceitação do check-in matinal (até quando vale a `data_referencia` da noite) | Até 23:59 local do dia seguinte à noite avaliada | Científico + Produto | Seed check-in |
| **OQ-WA-15** | Retenção da outbox para polling e das chaves de idempotência | 7 dias / 24 h | Arquitetura + DPO | Não |
| **OQ-WA-17** | (Resolvido 2026-12-07: privacidade alinhada ao contrato) Caminho do DSR: contrato adota `…/participants/{ref}/data-requests`. Ex-participante sem `participant_ref` usa e-mail do encarregado | Contrato vigente; alinhar o doc de privacidade | DPO + Arquitetura | Não |
| **OQ-WA-16** | Limites de taxa definitivos e sandbox hospedado (quem mantém, URL) | 20 rps/burst 40; sandbox no mesmo Traefik | TI + 2º dev | Handoff M2 |

## 18. Roadmap
M1 contrato DRAFT (este documento) → M1.5 contrato APPROVED após revisão conjunta → M2 sandbox hospedado + credencial `sandbox` (fim de F6) → M3 homologação com bot real e dados sintéticos → M4 piloto (após RIPD e OQ bloqueadoras).

### Processo de mudança de contrato
Nenhuma alteração unilateral: change request (`contract-change`) com diff do OpenAPI e classificação aditiva/breaking → revisão Tech Lead + dev WA (+ DPO se dado pessoal novo) → PR atualizando OpenAPI, guia, este TDD e changelog com lint/contract tests verdes → publicação no mock/sandbox. Breaking → `/v2` com ≥ 90 dias de convivência (`Deprecation`/`Sunset`).

## 19. Rastreabilidade
RF-01, RF-02, RF-03, RF-05/06/07, RF-08, RF-09, RF-10, RF-11, RF-12, RF-14, RF-14b, RNF-01/03/04/07, RS-01/06/07/08/10/12/15 — endpoints idênticos a `docs/requirements/traceability-matrix.md`; acréscimos: `GET …/wa/events` (RNF-07, ADR-0005) e `POST …/wa/participants/{ref}/data-requests` (LGPD art. 18, TDD-003).

## 20. Aprovações

| Papel | Nome | Status | Data |
|---|---|---|---|
| Tech Lead | TBD | Pendente | — |
| Dev WhatsApp (contrato) | TBD | Pendente | — |
| DPO/Jurídico | TBD | Pendente | — |
| Responsável científico | TBD | Pendente | — |
| Gestão INTEGRA | TBD | Pendente | — |

## Checklist de validação (skill)
Obrigatórias 7/7 ✔ · Críticas: Segurança ✔, Testes ✔, Monitoramento ✔, Rollback ✔ · Sugeridas: todas ✔ · Pendências: nomes de aprovadores (OQ-GOV-01), OQ-WA-10..17.
