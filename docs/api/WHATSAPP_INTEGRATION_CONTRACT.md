# Contrato de Integração WhatsApp: Integration API v1

Versão 0.2.0 · DRAFT · 2026-12-11 · Normativo. Fonte de verdade técnica: [`openapi.yaml`](openapi.yaml). Em caso de divergência, prevalece o OpenAPI e este guia é corrigido. Desenho: [TDD-002](../technical-design-docs/TDD-002-WHATSAPP-INTEGRATION.md). Decisões: ADR-0004, ADR-0005, ADR-0006, ADR-0010 e ADR-0011.

**Mudança da versão 0.2.0 (PRD 2.3).** O Termo de Consentimento, o diagnóstico inicial (T0) e a reavaliação (T1) passaram para formulários web. O bot não grava mais consentimento nem respostas do Scan. Ele inicia a conversa com o template de opt-in depois do evento `participant.whatsapp_optin_ready`, atende às palavras-chave MEUS DADOS, PAUSAR e SAIR e envia links de uso único para o T1 e para a retomada do T0. O fluxo completo está na seção 16.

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
| `wa.participants.read` | `GET` journey, preferences, consents/status, checkins/next, recommendations, experiments/available, insights/weekly, events |
| `wa.preferences.write` | `PATCH …/preferences` |
| `wa.consents.write` | `POST` pause (PAUSAR), resume e withdraw (SAIR). Não concede consentimento |
| `wa.forms.links` | `POST participants/{ref}/form-links` (links de uso único para T1 e retomada do T0) |
| `wa.checkins.write` | `POST` checkins, `POST checkins/{ref}/skip` |
| `wa.content.read` | `GET content/{ref}` |
| `wa.experiments.write` | `POST` experiments, logs, finish |
| `wa.safety.write` | `POST safety-events` |
| `wa.interactions.write` | `POST interactions`, `POST content/{ref}/viewed` |
| `wa.dsr.write` | `POST participants/{ref}/data-requests` (requisições de titular, LGPD art. 18, inclusive MEUS DADOS) |

Prefixo omitido: `/api/v1/integrations/whatsapp`. Scope ausente → `403 forbidden_scope`. O scope `wa.assessments.write` foi retirado na versão 0.2.0. Leitura de eventos usa `wa.participants.read` (scope dedicado proposto em OQ-WA-11).

## 4. Operações permitidas e proibidas
**Permitido:** apenas as 27 operações do OpenAPI com as tags `integration-whatsapp` (24), `oauth` e `health`. As tags `participant-web` e `company-onboarding` são superfícies dos formulários web, com sessão em cookie, e o bot NÃO DEVE chamá-las.

**Proibido (o backend rejeita ou não oferece):**
- SQL, filtros livres, `include_sensitive`, campos extras no corpo (schemas com `additionalProperties: false` → 422).
- Ler telefone, nome, CPF ou qualquer identificador direto. O bot só conhece `participant_ref` opaco.
- Registrar consentimento, exibir o Termo ou coletar respostas do T0/T1 na conversa. Esses fluxos são exclusivos da web.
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
| 403 | `consent_required` | sem consentimento válido | não coletar e orientar o participante a usar o link do convite (o Termo é aceito na web) |
| 404 | `not_found` | inexistente ou fora do tenant | não repetir |
| 409 | `participant_paused` | participação pausada | não coletar e oferecer "retomar" |
| 409 | `participant_withdrawn` | participante saiu | encerrar e não enviar mensagens |
| 409 | `idempotency_conflict` | chave reutilizada com outro corpo | bug: não repetir |
| 409 | `request_in_progress` | mesma chave em processamento | retentar com backoff |
| 409 | `invalid_state` | transição não permitida (ex.: check-in expirado) | consultar `journey`/recurso e seguir |
| 412 | `precondition_failed` | ETag divergente | `GET` e reaplicar |
| 409 | `form_not_available` | não há T1 disponível, T0 concluído ou rascunho vencido | consultar `journey` e não insistir |
| 422 | `validation_error` | regra semântica (`errors[]` com JSON Pointer) | corrigir entrada/pedir de novo |
| 429 | `rate_limited` | limite excedido | aguardar `Retry-After` |
| 500 | `internal_error` | falha interna | retentar com backoff |
| 503 | `service_unavailable` | indisponível | retentar, com fluxo alternativo ao participante (CA-8.2.2) |

`detail` nunca contém dados pessoais. O bot decide por `code`, nunca por `title`/`detail`. Os demais códigos do OpenAPI (`invalid_link`, `csrf_failed`, `invalid_cpf` e outros) pertencem às superfícies web e não chegam ao bot.

## 11. Comportamento por estado do participante
Resumo (detalhe por operação no OpenAPI e no TDD-002 §4.6): **sem consentimento** → apenas resolve, journey, consents/status, pause, withdraw, data-requests, content e interactions. Nas demais → `403 consent_required`. Na prática o bot só conhece participantes que já aceitaram o Termo, porque o telefone é informado no T0, depois do aceite. **Pausado** → leituras de estado e ajustes permitidos. Coleta e leituras que disparam abordagem (`checkins/next`, `recommendations`, `form-links`, `experiments`, `insights`) → `409 participant_paused`. Safety-events e skip são aceitos. **Retirado** → resolve devolve `NOT_RESOLVED`, `data-requests` e `withdraw` continuam aceitos (direitos persistem) e tudo o mais → `409 participant_withdrawn`. Requisições de titular (`data-requests`) são aceitas em qualquer estado. Para `DELETION`, o bot confirma em 2 passos antes de chamar.

## 12. Versionamento e depreciação
- `/v1` só recebe mudanças **aditivas** (novo endpoint, novo campo opcional na requisição, novo campo na resposta, novo valor de enum **somente** quando marcado como extensível no changelog). O bot DEVE ignorar campos de resposta desconhecidos. Já o backend rejeita campos desconhecidos na requisição.
- Breaking change (remover/renomear campo, tornar obrigatório, mudar semântica, novo valor de enum não anunciado) → `/v2`, com `/v1` mantida por ≥ 90 dias após `/v2` em produção.
- Depreciação sinalizada por cabeçalhos `Deprecation` e `Sunset` (RFC 8594) e entrada em `docs/change-log/DOCUMENTATION_CHANGELOG.md`.
- `info.version` segue SemVer do contrato, e `x-status` passa de DRAFT a APPROVED somente com aprovação do Tech Lead e do dev WhatsApp.

## 13. Regras de privacidade para o bot (obrigatórias)
1. NÃO logar conteúdo de mensagens, telefone, respostas, `comment` de experimento, textos de aviso preenchidos ou token. Logs do bot: `correlation_id`, rota, status, `code`, latência.
2. O modelo de linguagem recebe **apenas o texto necessário, sem dado identificável** (PRD 2.3, RS-15): nunca telefone, CPF, `participant_ref`, URL de `form-links`, respostas ou dados retornados pela API. Contrato com o provedor e transferência internacional seguem em **OQ-LGPD-08**. Até a aprovação, o LLM só pode classificar intenção sem persistência, ou então não ser usado.
3. NÃO manter banco local de respostas. Estado permitido: sessão conversacional transitória (≤ 24 h, janela de atendimento do WhatsApp) com `participant_ref`, passo corrente, `Idempotency-Key` pendente e `next_cursor`. O mapeamento telefone→`participant_ref` fica apenas em memória/cache cifrado com TTL ≤ 24 h.
4. Textos de aviso, segurança e explicação são enviados **literalmente**. O bot nunca promete atendimento de emergência ou vigilância.
4a. **Minimização no WhatsApp:** nenhuma mensagem cita nome de doença, diagnóstico ou escore clínico (por exemplo, a pontuação da Epworth). Resultados do T0 e do T1 aparecem só na web.
4b. A URL devolvida por `form-links` é credencial: vai só para o próprio participante e nunca para log, métrica, LLM ou armazenamento.
5. Registrar cada interação relevante em `POST /interactions` (tipo, contexto, regra, resultado, sem conteúdo).
6. Ao receber `participant.consent_revoked`, `participant.withdrawn` ou `409 participant_withdrawn` (após concluir eventual `data-requests` na mesma conversa), apagar a sessão local daquele participante e cessar envios.
7. Incidente (vazamento, credencial exposta) → comunicar imediatamente ao Tech Lead e ao DPO. A credencial é revogada.

## 14. Testes de contrato compartilhados
- Fonte única: `docs/api/openapi.yaml`, validado por `redocly lint` em CI.
- Backend: Schemathesis contra o backend em CI (todas as rotas `/api/v1/integrations/whatsapp/*`), mais testes negativos CT-WA-AUTH/IDEMP/RATE e API-CONS-NEG.
- Bot: testes contra o mock Prism (mesmo arquivo) e, quando disponível, contra o sandbox de homologação.
- Exemplos do contrato servem de fixtures (sintéticos). Uma mudança que quebre testes do outro lado é *breaking* por definição.

## 15. Processo de mudança (sem alterações unilaterais)
1. Quem precisa da mudança abre um **change request** (issue com rótulo `contract-change`): motivação, operação, diff proposto do OpenAPI, classificação (aditiva/breaking), impacto em privacidade.
2. Revisão conjunta Tech Lead + dev WhatsApp (e DPO se envolver dado pessoal/sensível novo). Nenhum lado altera o contrato sozinho.
3. Aprovado → PR que atualiza, na ordem: OpenAPI, este guia, TDD-002, changelog, com lint + contract tests verdes.
4. Publicação: mock/sandbox atualizado, backend implementa e bot adapta. Breaking → `/v2` e plano de depreciação.

## 16. Fluxo híbrido web e WhatsApp (PRD 2.3)
1. **Convite e Termo (web).** O colaborador abre o link do convite, lê as 8 etapas do Termo e registra o aceite com CPF e três aceites (`terms`, `voluntariness`, `whatsapp_contact`). O bot não participa.
2. **T0 (web).** O colaborador responde aos 5 módulos. O telefone (Q04) entra no cofre de identidade. O rascunho fica no servidor por 3 dias.
3. **Opt-in.** Na conclusão do T0, com telefone e aceite de contato, o backend publica `participant.whatsapp_optin_ready`. O bot envia o **template de opt-in** aprovado (Meta Cloud API) e só conduz a conversa depois da resposta do participante, respeitando a janela de 24 horas. Texto e aprovação dos templates: OQ-WA-18.
4. **Jornada no WhatsApp.** Check-ins, conteúdos, experimentos e insights seguem pelas operações da Integration API.
5. **Reavaliação.** Com `participant.reassessment_due`, o bot chama `POST …/form-links` com `{"form":"T1"}` e envia a URL com o texto aprovado de `message`. Se o participante pedir para continuar um T0 incompleto (`journey.next_step=SCAN`), o bot usa `{"form":"T0_RESUME"}`. O link vale 24 horas, para um único uso, e a retomada do T0 pede confirmação do CPF na web.

### 16.1 Palavras-chave
| Palavra-chave | Operação | Observação |
|---|---|---|
| MEUS DADOS | `POST …/data-requests` com `type=ACCESS` | Resposta ao titular chega depois (resumo no WhatsApp ou link seguro) |
| PAUSAR | `POST …/pause` | Efeito imediato, cancela envios agendados |
| SAIR | `POST …/withdraw` após confirmação explícita | Revogação imediata. **Não notifica o gestor nem a empresa** |

Cada palavra-chave reconhecida é registrada em `POST /interactions` com `interaction_type=KEYWORD_COMMAND` e `keyword_code` (`MEUS_DADOS`, `PAUSAR` ou `SAIR`), sem o texto digitado. Variações aceitas (maiúsculas, acentos, sinônimos) seguem OQ-WA-03.

## 17. Protocolo de autolesão (RS-20)
- Ao identificar menção a autolesão ou ideação suicida, o bot envia **imediatamente** a mensagem aprovada de acolhimento, com CVV (188), SAMU (192) e orientação de procurar a equipe de saúde. A mensagem só orienta. O INTEGRA não é serviço de emergência e o bot não promete atendimento, retorno ou vigilância.
- A mensagem é enviada mesmo que a API esteja indisponível ou que o participante esteja pausado. Depois, o bot registra o sinal em `POST /safety-events` com `signal_code=SELF_HARM_MENTION` e `source=CONVERSATION_DETECTION`, sem texto da conversa, e a exibição em `POST /interactions` (`SAFETY_MESSAGE_SHOWN`).
- O critério de detecção (lista de termos aprovada ou classificador) e os textos finais dependem de OQ-SCI-09. Se um LLM for usado na detecção, valem as restrições da regra 2 da seção 13.
