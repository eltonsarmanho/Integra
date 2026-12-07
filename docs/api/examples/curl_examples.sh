#!/usr/bin/env bash
# INTEGRA Sono — fluxo ponta a ponta via curl contra o sandbox (Prism) ou backend local.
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

step "2. Resolver telefone sintético"
RES="$(call POST "$WA/participants/resolve" "{\"phone_e164\":\"$PHONE\"}")"
echo "$RES" | jq -c '{resolution, state, next_step}'
PR="$(echo "$RES" | jq -r .participant_ref)"
[[ "$PR" != "null" ]] || { echo "NOT_RESOLVED: bot mostra mensagem genérica e encerra" >&2; exit 0; }

step "3. Status de consentimento + aviso vigente"
NV="$(call GET "$WA/participants/$PR/consents/status" | jq -r .current_notice.notice_version_id)"
echo "notice_version_id=$NV"

step "4. Registrar consentimento (após aceite explícito)"
NOW="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
call POST "$WA/participants/$PR/consents" "{\"notice_version_id\":\"$NV\",\"decision\":\"GRANTED\",\"purposes\":[\"PROGRAM_PARTICIPATION\",\"HEALTH_DATA_PROCESSING\",\"AGGREGATED_INDICATORS\"],\"channel\":\"WHATSAPP\",\"evidence\":{\"provider_message_id\":\"wamid.SINTETICO0001\",\"received_at\":\"$NOW\"}}" | jq -c '{status, recorded_at}'

step "5. Jornada"
call GET "$WA/participants/$PR/journey" | jq -c '{state, next_step}'

step "6. Iniciar Scan T0 e responder uma pergunta"
AS="$(call POST "$WA/participants/$PR/assessments" '{"type":"SCAN_T0"}' | jq -r .assessment_ref)"
ACTIVE="$(call GET "$WA/participants/$PR/assessments/active")"
CAT="$(echo "$ACTIVE" | jq -r .catalog_version)"; Q="$(echo "$ACTIVE" | jq -r .next_question_code)"
call PUT "$WA/assessments/$AS/answers/$Q" "{\"catalog_version\":\"$CAT\",\"answer_state\":\"ANSWERED\",\"numeric_value\":2}" | jq -c '{question_code, answer_state, next_question_code}'

step "7. Check-in matinal (data_referencia vem do backend)"
NEXT="$(call GET "$WA/participants/$PR/checkins/next")"
if [[ -n "$NEXT" ]]; then
  CK="$(echo "$NEXT" | jq -r .checkin_ref)"; DR="$(echo "$NEXT" | jq -r .data_referencia)"; CC="$(echo "$NEXT" | jq -r .catalog_version)"
  call POST "$WA/participants/$PR/checkins" "{\"checkin_ref\":\"$CK\",\"data_referencia\":\"$DR\",\"catalog_version\":\"$CC\",\"answers\":[{\"item_code\":\"CHK.1.SLEEP_HOURS\",\"answer_state\":\"ANSWERED\",\"numeric_value\":6.5},{\"item_code\":\"CHK.1.SLEEP_QUALITY\",\"answer_state\":\"SKIPPED\"}]}" | jq -c '{status, data_referencia}'
else
  echo "204: nenhum check-in disponível agora" >&2
fi

step "8. Recomendações com explicação"
call GET "$WA/participants/$PR/recommendations" | jq -c '[.items[] | {content_ref, rule: .reason.rule_id}]'

step "9. Eventos (polling por cursor)"
call GET "$WA/events?limit=50" | jq -c '{n: (.items|length), next_cursor, has_more}'

step "10. Pausar (comando 'pausar')"
call POST "$WA/participants/$PR/pause" '{"reason_code":"USER_COMMAND"}' | jq -c '{state, effective_at}'
echo "fim" >&2
