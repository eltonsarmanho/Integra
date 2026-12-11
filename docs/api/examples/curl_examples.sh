#!/usr/bin/env bash
# INTEGRA Sono: fluxo do bot via curl contra o sandbox (Prism) ou backend local. Contrato 0.2.0.
# Consentimento e T0/T1 acontecem na web: este script não chama rotas de consentimento nem de avaliação.
# Uso: set -a; source docs/api/examples/.env; set +a; bash docs/api/examples/curl_examples.sh
# Requer: curl, jq, uuidgen. Sem segredos neste arquivo; tudo vem de variáveis de ambiente.
# Obs.: no mock Prism as respostas são os exemplos do contrato (refs fixas), não estado real.
set -euo pipefail

: "${INTEGRA_API_BASE_URL:?defina INTEGRA_API_BASE_URL}"
: "${INTEGRA_CLIENT_ID:?defina INTEGRA_CLIENT_ID}"
: "${INTEGRA_CLIENT_SECRET:?defina INTEGRA_CLIENT_SECRET}"
: "${INTEGRA_SCOPES:?defina INTEGRA_SCOPES}"
PHONE="${INTEGRA_TEST_PHONE:-+5500000000001}"
WA="$INTEGRA_API_BASE_URL/api/v1/integrations/whatsapp"
CORR="$(uuidgen)"   # um id de correlação por conversa/fluxo; não sensível

step() { printf '\n== %s\n' "$*" >&2; }

# Chamada JSON autenticada. $1=método $2=URL $3=corpo (opcional). Idempotency-Key nova por operação lógica.
# Em retry da MESMA operação, reutilize a mesma chave (ver python_client_example.py).
call() {
  local method="$1" url="$2" body="${3:-}" args=()
  args=(-sS --fail-with-body --connect-timeout 3 --max-time 10 -X "$method" "$url"
        -H "Authorization: Bearer $TOKEN" -H "X-Correlation-ID: $CORR" -H "Accept: application/json, application/problem+json")
  if [[ "$method" == "POST" || "$method" == "PUT" ]]; then
    args+=(-H "Idempotency-Key: $(uuidgen)")
  fi
  if [[ -n "$body" ]]; then
    args+=(-H "Content-Type: application/json" --data "$body")
  fi
  curl "${args[@]}"
}

step "1. Token (client credentials)"
TOKEN="$(curl -sS --fail-with-body -X POST "$INTEGRA_API_BASE_URL/api/v1/oauth/token" \
  -H "X-Correlation-ID: $CORR" \
  --data-urlencode "grant_type=client_credentials" \
  --data-urlencode "client_id=$INTEGRA_CLIENT_ID" \
  --data-urlencode "client_secret=$INTEGRA_CLIENT_SECRET" \
  --data-urlencode "scope=$INTEGRA_SCOPES" | jq -r .access_token)"
echo "token obtido (não imprimir em logs)" >&2

step "2. Eventos: aguardar participant.whatsapp_optin_ready (T0 concluído na web)"
call GET "$WA/events?limit=50" | jq -c '[.items[] | select(.event_type=="participant.whatsapp_optin_ready") | .participant_ref]'
echo "o bot envia o template de opt-in aprovado e espera a resposta do participante" >&2

step "3. Resolver telefone sintético (mensagem recebida após o opt-in)"
RES="$(call POST "$WA/participants/resolve" "{\"phone_e164\":\"$PHONE\"}")"
echo "$RES" | jq -c '{resolution, state, next_step}'
PR="$(echo "$RES" | jq -r .participant_ref)"
[[ "$PR" != "null" ]] || { echo "NOT_RESOLVED: bot mostra mensagem genérica e encerra" >&2; exit 0; }

step "4. Estado do consentimento (concedido só na web; o bot apenas consulta)"
call GET "$WA/participants/$PR/consents/status" | jq -c '{status, granted_purposes}'

step "5. Jornada"
call GET "$WA/participants/$PR/journey" | jq -c '{state, next_step}'

step "6. Check-in matinal (data_referencia vem do backend)"
NEXT="$(call GET "$WA/participants/$PR/checkins/next")"
if [[ -n "$NEXT" ]]; then
  CK="$(echo "$NEXT" | jq -r .checkin_ref)"; DR="$(echo "$NEXT" | jq -r .data_referencia)"; CC="$(echo "$NEXT" | jq -r .catalog_version)"
  call POST "$WA/participants/$PR/checkins" "{\"checkin_ref\":\"$CK\",\"data_referencia\":\"$DR\",\"catalog_version\":\"$CC\",\"answers\":[{\"item_code\":\"CHK.1.SLEEP_HOURS\",\"answer_state\":\"ANSWERED\",\"numeric_value\":6.5},{\"item_code\":\"CHK.1.SLEEP_QUALITY\",\"answer_state\":\"SKIPPED\"}]}" | jq -c '{status, data_referencia}'
else
  echo "204: nenhum check-in disponível agora" >&2
fi

step "7. Recomendações com explicação"
call GET "$WA/participants/$PR/recommendations" | jq -c '[.items[] | {content_ref, rule: .reason.rule_id}]'

step "8. Link de uso único para o T1 (após participant.reassessment_due)"
# A url é credencial: enviar só ao participante. Aqui só imprimimos metadados, nunca a url.
call POST "$WA/participants/$PR/form-links" '{"form":"T1"}' | jq -c '{form_link_ref, form, expires_at, single_use}'

step "9. Palavra-chave PAUSAR"
call POST "$WA/interactions" "{\"participant_ref\":\"$PR\",\"interaction_type\":\"KEYWORD_COMMAND\",\"keyword_code\":\"PAUSAR\",\"context_code\":\"PRIVACY_RIGHTS\",\"outcome\":\"SUCCESS\",\"llm_used\":false,\"occurred_at\":\"$(date -u +%Y-%m-%dT%H:%M:%SZ)\"}" | jq -c '{interaction_ref}'
call POST "$WA/participants/$PR/pause" '{"reason_code":"USER_COMMAND"}' | jq -c '{state, effective_at}'

step "10. Palavra-chave MEUS DADOS (pedido de acesso, LGPD art. 18)"
call POST "$WA/participants/$PR/data-requests" '{"type":"ACCESS","channel_preference":"SECURE_LINK"}' | jq -c '{request_ref, type, status}'
echo "fim" >&2
