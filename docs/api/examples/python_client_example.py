"""INTEGRA Sono — cliente de exemplo da Integration API v1 (WhatsApp).

Fluxo: token -> resolve -> consentimento -> resposta de Scan -> check-in matinal.
Demonstra: OAuth2 client credentials, retry com backoff exponencial + jitter,
Idempotency-Key reutilizada nas retentativas, X-Correlation-ID, Retry-After e
renovação única de token em 401.

Uso (sandbox Prism):
    set -a; source docs/api/examples/.env; set +a
    python3 docs/api/examples/python_client_example.py

Requer: httpx>=0.27. Sem segredos neste arquivo; tudo vem do ambiente.
Regras de privacidade: nunca logar telefone, respostas, texto livre ou token.
"""

from __future__ import annotations

import os
import random
import sys
import time
import uuid
from dataclasses import dataclass, field
from typing import Any

import httpx

RETRYABLE_STATUS = {429, 500, 502, 503, 504}
RETRYABLE_CODES = {"rate_limited", "request_in_progress", "internal_error", "service_unavailable"}
MAX_ATTEMPTS = 5
BASE_DELAY_S = 0.5
MAX_DELAY_S = 30.0
TIMEOUT = httpx.Timeout(10.0, connect=3.0)
WA = "/api/v1/integrations/whatsapp"


class ApiError(Exception):
    """Erro não retentável (RFC 9457). Contém apenas `code`, status e correlation_id."""

    def __init__(self, status: int, code: str, correlation_id: str) -> None:
        super().__init__(f"HTTP {status} code={code} correlation_id={correlation_id}")
        self.status, self.code, self.correlation_id = status, code, correlation_id


@dataclass
class IntegraClient:
    base_url: str
    client_id: str
    client_secret: str
    scopes: str
    correlation_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    _token: str | None = None
    _token_exp: float = 0.0

    def __post_init__(self) -> None:
        self._http = httpx.Client(base_url=self.base_url, timeout=TIMEOUT)

    # ---------------------------------------------------------------- auth
    def _get_token(self, force: bool = False) -> str:
        if not force and self._token and time.monotonic() < self._token_exp - 60:
            return self._token
        resp = self._http.post(
            "/api/v1/oauth/token",
            data={"grant_type": "client_credentials", "client_id": self.client_id,
                  "client_secret": self.client_secret, "scope": self.scopes},
            headers={"X-Correlation-ID": self.correlation_id},
        )
        if resp.status_code != 200:
            raise ApiError(resp.status_code, resp.json().get("error", "unknown"), self.correlation_id)
        body = resp.json()
        self._token = body["access_token"]
        self._token_exp = time.monotonic() + int(body["expires_in"])
        return self._token

    # ---------------------------------------------------------------- core
    @staticmethod
    def _backoff(attempt: int, retry_after: str | None) -> float:
        if retry_after and retry_after.isdigit():
            return min(float(retry_after), MAX_DELAY_S)
        # "full jitter": aleatório entre 0 e min(cap, base * 2^attempt)
        return random.uniform(0, min(MAX_DELAY_S, BASE_DELAY_S * 2 ** attempt))

    def request(self, method: str, path: str, json: dict[str, Any] | None = None,
                extra_headers: dict[str, str] | None = None) -> httpx.Response:
        """Executa com retry. A Idempotency-Key é gerada UMA vez por operação lógica."""
        idem_key = str(uuid.uuid4()) if method in {"POST", "PUT"} else None
        refreshed = False
        for attempt in range(MAX_ATTEMPTS):
            headers = {"Authorization": f"Bearer {self._get_token()}",
                       "X-Correlation-ID": self.correlation_id,
                       "Accept": "application/json, application/problem+json"}
            if idem_key:
                headers["Idempotency-Key"] = idem_key
            headers.update(extra_headers or {})
            try:
                resp = self._http.request(method, path, json=json, headers=headers)
            except (httpx.ConnectError, httpx.ReadTimeout, httpx.RemoteProtocolError):
                time.sleep(self._backoff(attempt, None))
                continue  # seguro: mesma Idempotency-Key
            if resp.status_code < 400:
                return resp
            code = "unknown"
            if resp.headers.get("content-type", "").startswith("application/problem+json"):
                code = resp.json().get("code", "unknown")
            if resp.status_code == 401 and not refreshed:
                self._get_token(force=True)
                refreshed = True
                continue
            if resp.status_code in RETRYABLE_STATUS or code in RETRYABLE_CODES:
                time.sleep(self._backoff(attempt, resp.headers.get("Retry-After")))
                continue
            raise ApiError(resp.status_code, code, self.correlation_id)
        raise ApiError(503, "retries_exhausted", self.correlation_id)

    # ---------------------------------------------------------------- casos de uso
    def resolve(self, phone_e164: str) -> dict[str, Any]:
        return self.request("POST", f"{WA}/participants/resolve", {"phone_e164": phone_e164}).json()

    def consent_status(self, pr: str) -> dict[str, Any]:
        return self.request("GET", f"{WA}/participants/{pr}/consents/status").json()

    def grant_consent(self, pr: str, notice_version_id: str, provider_message_id: str) -> dict[str, Any]:
        now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        body = {"notice_version_id": notice_version_id, "decision": "GRANTED",
                "purposes": ["PROGRAM_PARTICIPATION", "HEALTH_DATA_PROCESSING", "AGGREGATED_INDICATORS"],
                "channel": "WHATSAPP", "evidence": {"provider_message_id": provider_message_id, "received_at": now}}
        return self.request("POST", f"{WA}/participants/{pr}/consents", body).json()

    def start_scan(self, pr: str) -> dict[str, Any]:
        return self.request("POST", f"{WA}/participants/{pr}/assessments", {"type": "SCAN_T0"}).json()

    def active_assessment(self, pr: str) -> dict[str, Any] | None:
        resp = self.request("GET", f"{WA}/participants/{pr}/assessments/active")
        return None if resp.status_code == 204 else resp.json()

    def answer(self, assessment_ref: str, question_code: str, catalog_version: str,
               **value: Any) -> dict[str, Any]:
        body = {"catalog_version": catalog_version, "answer_state": "ANSWERED", **value}
        return self.request("PUT", f"{WA}/assessments/{assessment_ref}/answers/{question_code}", body).json()

    def next_checkin(self, pr: str) -> dict[str, Any] | None:
        resp = self.request("GET", f"{WA}/participants/{pr}/checkins/next")
        return None if resp.status_code == 204 else resp.json()

    def submit_checkin(self, pr: str, nxt: dict[str, Any], answers: list[dict[str, Any]]) -> dict[str, Any]:
        body = {"checkin_ref": nxt["checkin_ref"], "data_referencia": nxt["data_referencia"],
                "catalog_version": nxt["catalog_version"], "answers": answers}
        return self.request("POST", f"{WA}/participants/{pr}/checkins", body).json()


def main() -> int:
    env = os.environ
    try:
        client = IntegraClient(env["INTEGRA_API_BASE_URL"], env["INTEGRA_CLIENT_ID"],
                               env["INTEGRA_CLIENT_SECRET"], env["INTEGRA_SCOPES"])
    except KeyError as missing:
        print(f"variável ausente: {missing}", file=sys.stderr)
        return 2
    phone = env.get("INTEGRA_TEST_PHONE", "+5500000000001")  # sintético

    res = client.resolve(phone)
    print("resolve:", res["resolution"], res["next_step"])
    if res["resolution"] != "RESOLVED":
        return 0  # bot mostra mensagem genérica; não revela motivo
    pr = res["participant_ref"]

    status = client.consent_status(pr)
    if status["status"] != "GRANTED":
        # aqui o bot exibe status["current_notice"]["text"] literalmente e aguarda aceite explícito
        ev = client.grant_consent(pr, status["current_notice"]["notice_version_id"], "wamid.SINTETICO0001")
        print("consent:", ev["status"])

    try:
        assessment = client.start_scan(pr)
    except ApiError as err:
        if err.code != "invalid_state":  # já existe avaliação ativa -> retomar
            raise
        assessment = client.active_assessment(pr)
    if assessment and assessment["next_question_code"]:
        ans = client.answer(assessment["assessment_ref"], assessment["next_question_code"],
                            assessment["catalog_version"], numeric_value=2)
        print("answer:", ans["question_code"], ans["answer_state"], "next:", ans["next_question_code"])

    nxt = client.next_checkin(pr)
    if nxt:
        result = client.submit_checkin(pr, nxt, [
            {"item_code": "CHK.1.SLEEP_HOURS", "answer_state": "ANSWERED", "numeric_value": 6.5},
            {"item_code": "CHK.1.SLEEP_QUALITY", "answer_state": "SKIPPED"},
        ])
        print("checkin:", result["status"], result["data_referencia"])
    else:
        print("checkin: nenhum disponível (204)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
