# Contrato de Integração WhatsApp: Integration API v1

Versão 0.1.0 · DRAFT · 2026-12-07 · Normativo. Fonte de verdade técnica: [`openapi.yaml`](openapi.yaml). Em caso de divergência, prevalece o OpenAPI e este guia é corrigido. Desenho: [TDD-002](../technical-design-docs/TDD-002-WHATSAPP-INTEGRATION.md). Decisões: ADR-0004, ADR-0005, ADR-0006, ADR-0010.

Palavras **DEVE / NÃO DEVE / PODE** têm sentido normativo (RFC 2119).

## 1. Identidade do serviço
- O bot é um **service principal** (`client_id` por ambiente: `sandbox`, `homolog`, `prod`), não um usuário. Um client nunca é compartilhado entre ambientes.
- O client pertence a um único tenant/programa, e toda consulta é limitada a ele. Recurso de outro tenant → `404 not_found` (indistinguível de inexistente).
- Credenciais (`client_secret` ≥ 256 bits) são entregues **por canal seguro** (cofre de senhas compartilhado ou mensagem cifrada com expiração), nunca por Git, e-mail em claro, chat ou issue. Rotação: a cada 90 dias, por incidente ou desligamento de pessoa, com suporte a dois segredos válidos durante a janela de troca (24 h).
- O bot NÃO recebe: acesso ao repositório completo, ao banco ou ao `.env` do backend, nem credenciais administrativas.

## 2. Fluxo de autenticação
1. `POST /api/v1/oauth/token` (`application/x-www-form-urlencoded`, `grant_type=client_credentials`, `client_id`, `client_secret`, `scope` opcional) ou HTTP Basic.
2. Resposta: JWT EdDSA, `aud=integra-integration`, `expires_in=600` (10 min), `kid` para rotação de chave.
3. O bot DEVE reutilizar o token até ~60 s antes de expirar e NÃO DEVE pedir um token por requisição (limite 10 req/min no endpoint de token).
4. Em `401`, renovar o token **uma vez** e repetir. Um segundo `401` → alarme, sem loop.
5. O token NÃO DEVE ser logado nem persistido em disco.
6. Produção (opcional, a decidir com a hospedagem do bot, OQ-WA-01): allowlist de IP e/ou mTLS no Traefik.

## 3. Scopes

| Scope | Operações |
|---|---|
| `wa.participants.resolve` | `POST …/participants/resolve` |
| `wa.participants.read` | `GET` journey, preferences, consents/status, assessments/active, checkins/next, recommendations, experiments/available, insights/weekly, events |
| `wa.preferences.write` | `PATCH …/preferences` |
| `wa.consents.write` | `POST` consents, pause, resume, withdraw |
| `wa.assessments.write` | `POST` assessments, `PUT` answers, `POST` complete |
| `wa.checkins.write` | `POST` checkins, `POST checkins/{ref}/skip` |
| `wa.content.read` | `GET content/{ref}` |
| `wa.experiments.write` | `POST` experiments, logs, finish |
| `wa.safety.write` | `POST safety-events` |
| `wa.interactions.write` | `POST interactions`, `POST content/{ref}/viewed` |
| `wa.dsr.write` | `POST participants/{ref}/data-requests` (requisições de titular, LGPD art. 18) |

Prefixo omitido: `/api/v1/integrations/whatsapp`. Scope ausente → `403 forbidden_scope`. Leitura de eventos usa `wa.participants.read` (scope dedicado proposto em OQ-WA-11).

## 4. Operações permitidas e proibidas
**Permitido:** apenas as 31 operações do OpenAPI (tags `integration-whatsapp`, `oauth`, `health`).

**Proibido (o backend rejeita ou não oferece):**
- SQL, filtros livres, `include_sensitive`, campos extras no corpo (schemas com `additionalProperties: false` → 422).
- Ler telefone, nome, CPF ou qualquer identificador direto. O bot só conhece `participant_ref` opaco.
- Listar participantes, ler respostas brutas de outros fluxos, acessar agregados corporativos ou dados assistenciais.
- Decidir elegibilidade, consentimento, próximo passo, recomendação, regra de segurança ou `data_referencia` localmente: o bot pergunta ao backend.
- Reescrever ou gerar por LLM textos de aviso, segurança, explicação ou conteúdo científico: textos `ApprovedMessage`/`Content` são enviados literalmente.

## 5. Idempotência
- `Idempotency-Key` (UUID v4) **obrigatória** em todo `POST`/`PUT` da tag `integration-whatsapp` (exceto `/oauth/token`). Ausente → `400 idempotency_key_required`.
- Uma chave por **operação lógica** (ex.: uma resposta do participante). Retentativas DEVEM reutilizar a mesma chave.
- Janela: 24 h, escopo `client_id + método + rota`. Mesma chave + mesmo corpo → resposta original com `Idempotency-Replayed: true`. Mesma chave + corpo diferente → `409 idempotency_conflict` (não retentar). Requisição concorrente com a mesma chave → `409 request_in_progress` (retentar com backoff).
- `PATCH preferences` usa `If-Match` (ETag do `GET`). Se divergente → `412 precondition_failed`.
- Operações de estado (pause, resume, withdraw, finish, skip, complete) são idempotentes também por estado: repetir após sucesso devolve 200.

## 6. Retries, timeouts e limites

| Item | Valor |
|---|---|
| Timeout do cliente | conexão 3 s · leitura 10 s |
| SLO do servidor | p95 < 300 ms (RNF-09) |
| Tentativas máximas | 5 (inclui a primeira) |
| Backoff | exponencial `min(30 s, 0,5 s × 2^n)` com *full jitter*. Se houver `Retry-After`, usar o valor |
| Retentável | erros de rede/timeout, `429`, `500`, `502`, `503`, `504`, `409 request_in_progress` |
| Não retentável | `400`, `403`, `404`, `409` (demais códigos), `412` (recarregar e refazer), `422`. Já o `401`, só após renovar o token uma vez |
| Rate limit por client | 20 req/s sustentado, burst 40 |
| Rate limit por `participant_ref` | 60 escritas/min |
| Endpoint de token | 10 req/min por client |
| Polling de eventos | 1 requisição a cada 30–60 s, com `limit` padrão 100 e máximo 500 |

Excedido → `429 rate_limited` + `Retry-After` (segundos). Valores são do piloto (≤ 500 participantes, picos < 20 req/s, conforme TDD-000 §14) e podem ser revistos por change request.

## 7. Paginação
Cursor opaco: `GET …/events?after=<next_cursor>&limit=100`. Resposta `{items, next_cursor, has_more}`. O bot persiste `next_cursor` **depois** de processar a página (at-least-once) e deduplica por `event_id`. Cursor inválido → `422`. Retenção proposta da outbox para polling: 7 dias. Listas curtas (recomendações ≤ 5, experimentos ≤ 10) não são paginadas.

## 8. Correlação
`X-Correlation-ID` (UUID/ULID aleatório, 8–64 chars `[A-Za-z0-9-]`) por conversa/fluxo, sempre ecoado na resposta e incluído no Problem (`correlation_id`). NÃO DEVE conter telefone, `participant_ref` ou dado de negócio. Para suporte, o bot informa apenas `correlation_id` e horário UTC.

## 9. Datas e fusos
Datas em `YYYY-MM-DD`, timestamps em UTC ISO-8601 com `Z` e horários locais em `HH:MM`, acompanhados de `timezone` IANA. `data_referencia` é **calculada pelo backend** (em `checkins/next`) e apenas ecoada pelo bot.

## 10. Catálogo de erros (RFC 9457, `application/problem+json`)

| HTTP | `code` | Significado | Ação do bot |
|---|---|---|---|
| 400 | `validation_error` | JSON malformado | corrigir (bug) |
| 400 | `idempotency_key_required` | cabeçalho ausente | corrigir (bug) |
| 401 | `unauthorized` | token ausente/expirado | renovar 1×, repetir |
| 403 | `forbidden_scope` | scope não concedido | não repetir e abrir change request |
| 403 | `consent_required` | sem consentimento válido | conduzir ao fluxo de consentimento |
| 404 | `not_found` | inexistente ou fora do tenant | não repetir |
| 409 | `participant_paused` | participação pausada | não coletar e oferecer "retomar" |
| 409 | `participant_withdrawn` | participante saiu | encerrar e não enviar mensagens |
| 409 | `idempotency_conflict` | chave reutilizada com outro corpo | bug: não repetir |
| 409 | `request_in_progress` | mesma chave em processamento | retentar com backoff |
| 409 | `invalid_state` | transição não permitida (ex.: avaliação concluída, check-in expirado) | consultar `journey`/recurso e seguir |
| 412 | `precondition_failed` | ETag divergente | `GET` e reaplicar |
| 412 | `notice_version_outdated` | aviso mudou | reexibir aviso vigente |
| 412 | `catalog_version_mismatch` | catálogo mudou | recarregar `assessments/active` |
| 422 | `validation_error` | regra semântica (`errors[]` com JSON Pointer) | corrigir entrada/pedir de novo |
| 429 | `rate_limited` | limite excedido | aguardar `Retry-After` |
| 500 | `internal_error` | falha interna | retentar com backoff |
| 503 | `service_unavailable` | indisponível | retentar, com fluxo alternativo ao participante (CA-8.2.2) |

`detail` nunca contém dados pessoais. O bot decide por `code`, nunca por `title`/`detail`.

## 11. Comportamento por estado do participante
Resumo (detalhe por operação no OpenAPI e no TDD-002 §5.6): **sem consentimento** → apenas resolve, journey, consents/status, consents, pause, withdraw, data-requests, content e interactions. Nas demais → `403 consent_required`. **Pausado** → leituras de estado e ajustes permitidos. Coleta e leituras que disparam abordagem (`checkins/next`, `recommendations`, `assessments`, `experiments`, `insights`) → `409 participant_paused`. Safety-events e skip são aceitos. **Retirado** → resolve devolve `NOT_RESOLVED`, `data-requests` e `withdraw` continuam aceitos (direitos persistem) e tudo o mais → `409 participant_withdrawn`. Requisições de titular (`data-requests`) são aceitas em qualquer estado. Para `DELETION`, o bot confirma em 2 passos antes de chamar.

## 12. Versionamento e depreciação
- `/v1` só recebe mudanças **aditivas** (novo endpoint, novo campo opcional na requisição, novo campo na resposta, novo valor de enum **somente** quando marcado como extensível no changelog). O bot DEVE ignorar campos de resposta desconhecidos. Já o backend rejeita campos desconhecidos na requisição.
- Breaking change (remover/renomear campo, tornar obrigatório, mudar semântica, novo valor de enum não anunciado) → `/v2`, com `/v1` mantida por ≥ 90 dias após `/v2` em produção.
- Depreciação sinalizada por cabeçalhos `Deprecation` e `Sunset` (RFC 8594) e entrada em `docs/change-log/DOCUMENTATION_CHANGELOG.md`.
- `info.version` segue SemVer do contrato, e `x-status` passa de DRAFT a APPROVED somente com aprovação do Tech Lead e do dev WhatsApp.

## 13. Regras de privacidade para o bot (obrigatórias)
1. NÃO logar conteúdo de mensagens, telefone, respostas, `comment` de experimento, textos de aviso preenchidos ou token. Logs do bot: `correlation_id`, rota, status, `code`, latência.
2. NÃO enviar dados de saúde, respostas, `participant_ref` ou identificadores a provedor de LLM sem avaliação aprovada (**OQ-LGPD-08**, RS-15). Até lá, LLM só pode classificar intenção de mensagens sem persistência e sem envio de dados retornados pela API, ou então não ser usado.
3. NÃO manter banco local de respostas. Estado permitido: sessão conversacional transitória (≤ 24 h, janela de atendimento do WhatsApp) com `participant_ref`, passo corrente, `Idempotency-Key` pendente e `next_cursor`. O mapeamento telefone→`participant_ref` fica apenas em memória/cache cifrado com TTL ≤ 24 h.
4. Textos de aviso, segurança e explicação são enviados **literalmente**. O bot nunca promete atendimento de emergência ou vigilância.
5. Registrar cada interação relevante em `POST /interactions` (tipo, contexto, regra, resultado, sem conteúdo).
6. Ao receber `participant.withdrawn` ou `409 participant_withdrawn` (após concluir eventual `data-requests` na mesma conversa), apagar a sessão local daquele participante e cessar envios.
7. Incidente (vazamento, credencial exposta) → comunicar imediatamente ao Tech Lead e ao DPO. A credencial é revogada.

## 14. Testes de contrato compartilhados
- Fonte única: `docs/api/openapi.yaml`, validado por `redocly lint` em CI.
- Backend: Schemathesis contra o backend em CI (todas as rotas `…/wa/*`), mais testes negativos CT-WA-AUTH/IDEMP/RATE e API-CONS-NEG.
- Bot: testes contra o mock Prism (mesmo arquivo) e, quando disponível, contra o sandbox de homologação.
- Exemplos do contrato servem de fixtures (sintéticos). Uma mudança que quebre testes do outro lado é *breaking* por definição.

## 15. Processo de mudança (sem alterações unilaterais)
1. Quem precisa da mudança abre um **change request** (issue com rótulo `contract-change`): motivação, operação, diff proposto do OpenAPI, classificação (aditiva/breaking), impacto em privacidade.
2. Revisão conjunta Tech Lead + dev WhatsApp (e DPO se envolver dado pessoal/sensível novo). Nenhum lado altera o contrato sozinho.
3. Aprovado → PR que atualiza, na ordem: OpenAPI, este guia, TDD-002, changelog, com lint + contract tests verdes.
4. Publicação: mock/sandbox atualizado, backend implementa e bot adapta. Breaking → `/v2` e plano de depreciação.
