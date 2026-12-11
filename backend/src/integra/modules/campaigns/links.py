"""Acesso por link (ADR-0011): troca do token do convite por sessão web de escopo restrito."""

import hmac
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import text

from integra.config import get_settings, load_vault
from integra.db import tx
from integra.modules.audit import service as audit
from integra.modules.identity import service as identity
from integra.shared.errors import AppError, Gone, TooManyRequests, Unauthorized
from integra.shared.identifiers import InvalidCpf, normalize_cpf
from integra.shared.tokens import generate_token, hash_token

MAX_CPF_FAILURES = 5
IDLE_MINUTES = 30


class InvalidLink(Unauthorized):
    code = "invalid_link"
    title = "Link inválido"


class LinkExpired(Gone):
    code = "link_expired"
    title = "Link expirado"


class CpfConfirmationRequired(Unauthorized):
    code = "cpf_confirmation_required"
    title = "Confirmação necessária"


@dataclass
class LinkContext:
    session_id: uuid.UUID
    tenant_id: uuid.UUID
    campaign_id: uuid.UUID
    invite_id: uuid.UUID | None
    participant_id: uuid.UUID | None
    session_token: str


def csrf_for(session_token: str) -> str:
    return load_vault().mac("csrf", session_token)


def verify_csrf(session_token: str, header: str | None) -> bool:
    return bool(header) and hmac.compare_digest(csrf_for(session_token), header)


def exchange_token(token: str, cpf_raw: str | None) -> tuple[str, dict]:
    """Devolve (token de sessão, dados da sessão). Mensagens de erro não revelam existência de CPF."""
    digest = hash_token(token)
    with tx() as conn:
        row = conn.execute(text("SELECT * FROM campaign.resolve_invite(:h)"), {"h": digest}).mappings().first()
    if row is None:
        raise InvalidLink()
    now = datetime.now(UTC)
    if row["revoked_at"] or row["status"] in ("EXPIRED", "REVOKED") or row["expires_at"] <= now:
        raise LinkExpired()
    tenant, invite_id = row["tenant_id"], row["invite_id"]
    s = get_settings()
    mismatch = False
    result = None
    with tx(tenant) as conn:
        inv = conn.execute(text("SELECT status, participant_id FROM campaign.invite WHERE id=:i FOR UPDATE"),
                           {"i": invite_id}).mappings().one()
        participant_id = inv["participant_id"]
        if participant_id is not None:
            # convite já consumido: só quem confirma o CPF retoma (RS-12)
            res = f"invite:{invite_id}"
            if audit.count_recent(conn, action="cpf_confirm", resource=res, outcome="BLOCKED") >= MAX_CPF_FAILURES:
                raise TooManyRequests("Muitas tentativas. Tente novamente mais tarde.")
            if not cpf_raw:
                raise CpfConfirmationRequired("Informe o CPF usado no aceite para continuar.")
            ok = False
            try:
                ok = identity.find_participant_by_cpf(conn, tenant, normalize_cpf(cpf_raw)) == participant_id
            except InvalidCpf:
                ok = False
            if not ok:
                # grava a falha e confirma a transação antes de recusar (o limite depende do registro)
                audit.record(conn, actor_kind="PARTICIPANT", action="cpf_confirm", outcome="BLOCKED",
                             tenant_id=tenant, resource=res, reason_code="MISMATCH")
                mismatch = True
        elif inv["status"] in ("ISSUED", "DELIVERED"):
            conn.execute(text("UPDATE campaign.invite SET status='OPENED', first_opened_at=now() WHERE id=:i"), {"i": invite_id})
        if mismatch:
            result = None
        else:
            result = _open_session(conn, tenant, row, invite_id, participant_id, now, s)
    if mismatch:
        raise CpfConfirmationRequired("Não foi possível confirmar. Verifique o CPF e tente de novo.")
    return result


def _open_session(conn, tenant, row, invite_id, participant_id, now, s):
    session_token = generate_token()
    sid = uuid.uuid4()
    conn.execute(text(
        "INSERT INTO campaign.link_session(id,tenant_id,campaign_id,invite_id,participant_id,token_sha256,"
        "idle_expires_at,absolute_expires_at) VALUES (:i,:t,:c,:inv,:p,:h,:idle,:abs)"),
        {"i": sid, "t": tenant, "c": row["campaign_id"], "inv": invite_id, "p": participant_id,
         "h": hash_token(session_token), "idle": now + timedelta(minutes=IDLE_MINUTES),
         "abs": now + timedelta(minutes=s.link_session_minutes)})
    audit.record(conn, actor_kind="PARTICIPANT", action="link_session_opened", tenant_id=tenant,
                 campaign_id=row["campaign_id"], participant_id=participant_id, resource=f"invite:{invite_id}")
    comp = conn.execute(text("SELECT COALESCE(trade_name, legal_name) AS name FROM org.company WHERE id=:t"), {"t": tenant}).scalar_one()
    camp = conn.execute(text("SELECT id, start_date, end_date FROM campaign.campaign WHERE id=:c"), {"c": row["campaign_id"]}).mappings().one()
    return session_token, {"tenant_id": tenant, "campaign": camp, "company": comp,
                           "participant_id": participant_id,
                           "expires_at": now + timedelta(minutes=s.link_session_minutes)}


def load_context(session_token: str | None) -> LinkContext:
    if not session_token:
        raise Unauthorized("Sessão ausente.")
    with tx() as conn:
        row = conn.execute(text("SELECT * FROM campaign.resolve_link_session(:h)"),
                           {"h": hash_token(session_token)}).mappings().first()
    now = datetime.now(UTC)
    if row is None or row["revoked_at"] or row["absolute_expires_at"] <= now or row["idle_expires_at"] <= now:
        raise Unauthorized("Sessão expirada ou inválida.")
    with tx(row["tenant_id"]) as conn:
        conn.execute(text("UPDATE campaign.link_session SET idle_expires_at = LEAST(:n, absolute_expires_at) WHERE id=:i"),
                     {"n": now + timedelta(minutes=IDLE_MINUTES), "i": row["session_id"]})
    return LinkContext(row["session_id"], row["tenant_id"], row["campaign_id"], row["invite_id"],
                       row["participant_id"], session_token)


__all__ = ["AppError", "LinkContext", "exchange_token", "load_context", "csrf_for", "verify_csrf"]
