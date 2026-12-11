# Quickstart: Integração WhatsApp (2º desenvolvedor)

Versão 0.2.0 · DRAFT · 2026-12-11. Normas: [WHATSAPP_INTEGRATION_CONTRACT.md](WHATSAPP_INTEGRATION_CONTRACT.md). Contrato: [openapi.yaml](openapi.yaml).

> **Novidade da versão 0.2.0:** o Termo de Consentimento e o T0/T1 são formulários web. O bot não registra consentimento nem respostas do Scan. Ele espera o evento `participant.whatsapp_optin_ready`, envia o template de opt-in e, para T1 ou retomada do T0, pede um link em `form-links` (contrato §16).

> Estado atual: **nenhum backend implementado**. Você desenvolve contra um **mock** gerado do contrato (Prism). O mock devolve os exemplos do OpenAPI, mas não guarda estado nem aplica regras de negócio.

## 1. O que você recebe (e o que não recebe)
- Recebe: `docs/api/` (contrato, guias, exemplos), credencial de integração individual por ambiente, sandbox.
- Não recebe nem precisa: repositório completo, banco, `.env` do backend, credenciais administrativas.

## 2. Subir o sandbox mock (local)
Requisitos: Node.js ≥ 20, Python ≥ 3.11 (`pip install httpx`), `curl`, `jq`, `uuidgen`.

```bash
npx @stoplight/prism-cli mock docs/api/openapi.yaml -p 4010 -h 127.0.0.1
# saúde
curl -s http://127.0.0.1:4010/health/live
```

Dicas do Prism:
- Valida requisições contra o contrato: corpo com campo extra, `Idempotency-Key` ausente ou `Authorization` ausente são rejeitados (o mock responde `422`/`401`, enquanto o backend real responde `400 idempotency_key_required` para cabeçalho ausente).
- Forçar respostas de erro para testar seus fluxos: cabeçalho `Prefer: code=409, example=participant_paused` (ou `code=403, example=consent_required`, `code=429`, `code=409, example=form_not_available`).
- Qualquer token Bearer é aceito pelo mock.

## 3. Credenciais de desenvolvimento
1. Solicite ao Tech Lead o `client_id`/`client_secret` do ambiente `sandbox`. A entrega é **por canal seguro** (cofre compartilhado ou mensagem cifrada com expiração).
2. Copie `docs/api/examples/.env.example` para `docs/api/examples/.env` (ou para o seu projeto) e preencha. **Nunca** commitar `.env`.
3. Para o mock local, qualquer valor fictício funciona (ex.: `INTEGRA_CLIENT_SECRET=dummy-local-only`).

```bash
set -a; source docs/api/examples/.env; set +a
```

## 4. Fluxo ponta a ponta com curl
Script completo: [`examples/curl_examples.sh`](examples/curl_examples.sh) (token → eventos de opt-in → resolve → estado do consentimento → jornada → check-in → recomendações → link do T1 → PAUSAR → MEUS DADOS).

```bash
B=$INTEGRA_API_BASE_URL; WA=$B/api/v1/integrations/whatsapp; CORR=$(uuidgen)

# 1. token (reutilize por ~9 min)
TOKEN=$(curl -s -X POST $B/api/v1/oauth/token \
  --data-urlencode grant_type=client_credentials \
  --data-urlencode client_id=$INTEGRA_CLIENT_ID \
  --data-urlencode client_secret=$INTEGRA_CLIENT_SECRET \
  --data-urlencode "scope=$INTEGRA_SCOPES" | jq -r .access_token)

# 2. resolver telefone (sintético!)
curl -s -X POST $WA/participants/resolve \
  -H "Authorization: Bearer $TOKEN" -H "X-Correlation-ID: $CORR" \
  -H "Idempotency-Key: $(uuidgen)" -H 'Content-Type: application/json' \
  -d '{"phone_e164":"+5500000000001"}'
# → {"resolution":"RESOLVED","participant_ref":"pr_…","state":"ACTIVE","consent_status":"GRANTED","next_step":"CHECKIN"}

# 3. pedir link de uso único para a reavaliação T1 (após participant.reassessment_due)
curl -s -X POST $WA/participants/pr_7Hq2LmX9aB3cD4eF5gH6iJ/form-links \
  -H "Authorization: Bearer $TOKEN" -H "X-Correlation-ID: $CORR" \
  -H "Idempotency-Key: $(uuidgen)" -H 'Content-Type: application/json' \
  -d '{"form":"T1"}'
# → {"form_link_ref":"fl_…","form":"T1","url":"https://…/p/#t=…","expires_at":"…","single_use":true,"message":{…}}
# A url é credencial: envie só ao participante, nunca registre em log.
```

Regras do fluxo:
- `NOT_RESOLVED` → mensagem genérica, sem explicar o motivo (não revela existência).
- Início da conversa: só depois de `participant.whatsapp_optin_ready`, com o template de opt-in aprovado (janela de 24 horas da Meta).
- `next_step=CONSENT` → o Termo é aceito só na web. Não colete consentimento na conversa.
- `next_step=SCAN` (T0 incompleto) → `POST …/form-links` com `{"form":"T0_RESUME"}`. `participant.reassessment_due` ou `next_step=REASSESSMENT` → `{"form":"T1"}`.
- Check-in: `GET …/checkins/next` (204 = nada agora) → ecoe `checkin_ref` e `data_referencia` no `POST …/checkins`. Nunca calcule `data_referencia` no bot.
- Pular check-in: `POST …/checkins/{ref}/skip`, sem cobrança ou mensagem de culpa.
- Palavras-chave: **PAUSAR** → `POST …/pause`. **SAIR** → `POST …/withdraw` (após confirmação). **MEUS DADOS** → `POST …/data-requests` com `type=ACCESS`. Registre cada uma em `POST …/interactions` com `KEYWORD_COMMAND` e `keyword_code`. A revogação não notifica o gestor.
- Outros pedidos de titular ("exportar", "corrigir", "apagar meus dados") → `data-requests` com `PORTABILITY`, `CORRECTION`, `DELETION` ou `OPPOSITION`, sendo `DELETION` só após confirmação em 2 passos.
- Mensagens sem nomes de doenças nem escores clínicos. O LLM, se usado, recebe só o texto necessário, sem dado identificável.
- Menção a autolesão: envie na hora a mensagem aprovada com CVV 188 e SAMU 192 (apenas orientação) e depois registre `safety-events` com `SELF_HARM_MENTION` (contrato §17).

## 5. Python (httpx)
Exemplo tipado com retry, backoff com jitter e idempotência: [`examples/python_client_example.py`](examples/python_client_example.py).

```bash
python3 docs/api/examples/python_client_example.py
# optin_ready: 1 evento(s)
# resolve: RESOLVED CHECKIN
# consent: GRANTED
# checkin: COMPLETED 2026-12-07
# form-link: T1 expira em 2026-12-12T09:30:00Z
# keyword PAUSAR: PAUSED
```

Trecho essencial (a chave é criada **uma vez** por operação e reutilizada nas tentativas):

```python
idem_key = str(uuid.uuid4())
for attempt in range(5):
    resp = http.request(method, path, json=body, headers={
        "Authorization": f"Bearer {token}", "Idempotency-Key": idem_key,
        "X-Correlation-ID": correlation_id})
    if resp.status_code in {429, 500, 502, 503, 504}:
        time.sleep(float(resp.headers.get("Retry-After") or random.uniform(0, min(30, 0.5 * 2 ** attempt))))
        continue
    break
```

## 6. Retries com Idempotency-Key
- Mesma operação lógica → mesma chave em todas as tentativas, e nova operação → nova chave.
- Retentar: rede/timeout, 429 (respeitar `Retry-After`), 500/502/503/504, `409 request_in_progress`. Máx. 5 tentativas.
- Não retentar: 400, 403, 404, 409 (demais), 412 (recarregar e refazer), 422.
- Resposta com `Idempotency-Replayed: true` = sua tentativa anterior já tinha sido aplicada.

## 7. Eventos (polling)
`GET …/events?after=<cursor>&limit=100` a cada 30–60 s. Processe, deduplique por `event_id`, **depois** salve `next_cursor`. `participant.whatsapp_optin_ready` → enviar o template de opt-in. `participant.reassessment_due` → pedir link do T1. `checkin.due` traz `checkin_ref`. Já `participant.paused`, `participant.consent_revoked` e `participant.withdrawn` exigem parar envios imediatamente.

## 8. Testes de contrato (planejado)
- Lint do contrato: `npx --yes @redocly/cli@2 lint docs/api/openapi.yaml --config docs/api/redocly.yaml`.
- Schemathesis contra o sandbox/homologação quando o backend existir (planejado, ainda não executável):
  ```bash
  schemathesis run docs/api/openapi.yaml --url "$INTEGRA_API_BASE_URL" \
    -H "Authorization: Bearer $TOKEN" --checks all
  ```
- No lado do bot: rode seus testes contra o Prism local e use `Prefer: code=…` para cobrir 403/409/412/429.

## 9. Privacidade (resumo, ver contrato §13)
Nada de telefone, respostas, texto livre, token ou URL de `form-links` em logs. O LLM recebe só o texto necessário, sem dado identificável (OQ-LGPD-08). Nada de banco local de respostas. Textos aprovados são enviados literalmente, e dados de teste são sempre sintéticos (telefones `+55000000000NN`).

## 10. Precisa mudar o contrato?
Abra change request (contrato §15). Nenhum lado altera o contrato sozinho.
