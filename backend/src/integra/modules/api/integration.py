"""Integration API do bot WhatsApp: /api/v1/integrations/whatsapp/* (ADR-0004). O bot só vê participant_ref."""

import secrets
import uuid
from datetime import UTC, datetime, timedelta
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Header, Query, Request, Response
from pydantic import BaseModel, ConfigDict
from sqlalchemy import text

from integra.config import get_settings
from integra.db import tx
from integra.modules.audit import service as audit
from integra.modules.campaigns import links
from integra.modules.iam import service as iam
from integra.modules.identity import service as identity
from integra.modules.privacy import consent
from integra.shared.errors import Conflict, Forbidden, NotFound, Unprocessable
from integra.shared.identifiers import InvalidPhone, normalize_phone
from integra.shared.tokens import generate_token, hash_token

router = APIRouter(tags=["integration"])
W = "/api/v1/integrations/whatsapp"
_ALNUM = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"


def svc(required: str):
    def dep(authorization: Annotated[str | None, Header()] = None) -> iam.ServiceCtx:
        ctx = iam.load_service(authorization)
        if required not in ctx.scopes:
            raise Forbidden("Escopo insuficiente.", code="insufficient_scope")
        return ctx
    return dep


def _resolve_ref(ref: str):
    with tx(scope="platform") as conn:
        r = conn.execute(text("SELECT participant_id, tenant_id FROM participant.resolve_ref(:r)"), {"r": ref}).first()
    if r is None:
        raise NotFound("Participante não encontrado.")
    return r[0], r[1]


class TokenIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    grant_type: str
    client_id: str
    client_secret: str
    scope: str | None = None


@router.post("/api/v1/oauth/token")
async def token(request: Request):
    ctype = request.headers.get("content-type", "")
    data = dict((await request.form()).items()) if "form" in ctype else await request.json()
    body = TokenIn(**data)
    if body.grant_type != "client_credentials":
        raise Unprocessable("grant_type não suportado.", code="unsupported_grant_type")
    return iam.issue_service_token(body.client_id, body.client_secret, body.scope)


@router.get("/health/live", include_in_schema=False)
def live():
    return {"status": "ok"}


@router.get("/health/ready", include_in_schema=False)
def ready():
    with tx(scope="platform") as conn:
        conn.execute(text("SELECT 1"))
    return {"status": "ready"}


class ResolveIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    phone_e164: str


def _status(conn, tenant, pid) -> tuple[str, str, str]:
    st = conn.execute(text("SELECT status FROM participant.participant WHERE id=:p"), {"p": pid}).scalar_one()
    c = consent.consent_state(conn, pid)
    cs = {"GRANTED": "GRANTED", "REVOKED": "REVOKED"}.get(c, "NONE")
    t0 = conn.execute(text("SELECT status FROM assessment.assessment_session WHERE participant_id=:p AND kind='T0' "
                           "AND status IN ('IN_PROGRESS','COMPLETED') LIMIT 1"), {"p": pid}).scalar()
    nxt = "NONE" if st == "WITHDRAWN" else ("CONSENT" if cs != "GRANTED" else ("SCAN" if t0 != "COMPLETED" else "CHECKIN"))
    return {"ACTIVE": "ACTIVE", "PAUSED": "PAUSED"}.get(st, "PAUSED" if st != "WITHDRAWN" else "PAUSED"), cs, nxt


@router.post(f"{W}/participants/resolve")
def resolve(body: ResolveIn, ctx: Annotated[iam.ServiceCtx, Depends(svc("wa.participants.resolve"))]):
    try:
        phone = normalize_phone(body.phone_e164)
    except InvalidPhone:
        return {"resolution": "NOT_RESOLVED", "participant_ref": None, "state": None, "consent_status": None, "next_step": None}
    # o telefone é global para o bot: procura em cada tenant com número registrado (HMAC por tenant)
    with tx(scope="platform") as conn:
        tenants = [r[0] for r in conn.execute(text("SELECT id FROM org.company")).all()]
    for t in tenants:
        with tx(t) as conn:
            pid = identity.find_participant_by_phone(conn, t, phone)
            if pid:
                ref = conn.execute(text("SELECT participant_ref, status FROM participant.participant WHERE id=:p"), {"p": pid}).first()
                if ref[1] == "WITHDRAWN":
                    break
                state, cs, nxt = _status(conn, t, pid)
                return {"resolution": "RESOLVED", "participant_ref": ref[0], "state": state, "consent_status": cs, "next_step": nxt}
    return {"resolution": "NOT_RESOLVED", "participant_ref": None, "state": None, "consent_status": None, "next_step": None}


@router.get(W + "/participants/{participant_ref}/consents/status")
def consent_status(participant_ref: str, ctx: Annotated[iam.ServiceCtx, Depends(svc("wa.participants.read"))]):
    pid, tenant = _resolve_ref(participant_ref)
    with tx(tenant) as conn:
        state = consent.consent_state(conn, pid)
        n = consent.published_notice(conn)
        granted = conn.execute(text("SELECT DISTINCT notice_version_id FROM privacy.consent_event WHERE participant_id=:p AND decision='GRANTED'"), {"p": pid}).scalars().all()
        purposes = [k for k, v in {"TERMS": "terms", "VOLUNTARINESS": "voluntariness", "WHATSAPP_CONTACT": "whatsapp_contact"}.items()
                    if state == "GRANTED"]
    return {"participant_ref": participant_ref, "status": {"GRANTED": "GRANTED", "REVOKED": "REVOKED"}.get(state, "NONE"),
            "granted_notice_version_id": str(granted[0]) if granted and state == "GRANTED" else None,
            "granted_purposes": [p.lower() for p in purposes], "requires_reconsent": False,
            "current_notice": {"notice_version_id": n["notice_version_id"], "version": n["version"]}}


class PauseIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reason_code: str


class WithdrawIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    confirmed: bool
    reason_code: str


def _change(participant_ref, to_status: str, event: str):
    pid, tenant = _resolve_ref(participant_ref)
    with tx(tenant) as conn:
        cur = conn.execute(text("SELECT status FROM participant.participant WHERE id=:p"), {"p": pid}).scalar_one()
        if cur == "WITHDRAWN" or cur == to_status:
            raise Conflict("Estado atual não permite esta mudança.", code="invalid_state")
        conn.execute(text("UPDATE participant.participant SET status=:s, paused_at=CASE WHEN :s='PAUSED' THEN now() ELSE NULL END WHERE id=:p"),
                     {"s": to_status, "p": pid})
        conn.execute(text("INSERT INTO integration.outbox_event(event_id,tenant_id,event_type,participant_ref,payload) "
                          "VALUES (:e,:t,:ty,:r,'{}')"), {"e": uuid.uuid4(), "t": tenant, "ty": event, "r": participant_ref})
        audit.record(conn, actor_kind="SERVICE", action=event, tenant_id=tenant, participant_id=pid)
    return {"participant_ref": participant_ref, "state": to_status, "effective_at": datetime.now(UTC).isoformat()}


@router.post(W + "/participants/{participant_ref}/pause")
def pause(participant_ref: str, body: PauseIn, ctx: Annotated[iam.ServiceCtx, Depends(svc("wa.consents.write"))]):
    return _change(participant_ref, "PAUSED", "participant.paused")


@router.post(W + "/participants/{participant_ref}/resume")
def resume(participant_ref: str, body: PauseIn, ctx: Annotated[iam.ServiceCtx, Depends(svc("wa.consents.write"))]):
    pid, tenant = _resolve_ref(participant_ref)
    with tx(tenant) as conn:
        consent.require_consent(conn, pid)
    return _change(participant_ref, "ACTIVE", "participant.resumed")


@router.post(W + "/participants/{participant_ref}/withdraw")
def withdraw(participant_ref: str, body: WithdrawIn, ctx: Annotated[iam.ServiceCtx, Depends(svc("wa.consents.write"))]):
    if body.confirmed is not True:
        raise Unprocessable("Confirmação necessária.", code="confirmation_required")
    pid, tenant = _resolve_ref(participant_ref)
    with tx(tenant) as conn:
        c = conn.execute(text("SELECT campaign_id FROM campaign.enrollment WHERE participant_id=:p"), {"p": pid}).scalar()
        if conn.execute(text("SELECT status FROM participant.participant WHERE id=:p"), {"p": pid}).scalar() == "WITHDRAWN":
            raise Conflict("Participação já encerrada.", code="invalid_state")
        pctx = links.LinkContext(uuid.uuid4(), tenant, c, None, pid, "")
        res = consent.withdraw(conn, pctx, source="whatsapp_bot", channel="WHATSAPP", service_client_id=ctx.client_pk)
    return {"participant_ref": participant_ref, "state": "WITHDRAWN", "effective_at": res["effective_at"], "data_handling": "PENDING_POLICY",
            "message": {"message_ref": "msg_withdrawn", "kind": "INFO", "version": "1", "text": res["message"]}}


class FormLinkIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    form: str


@router.post(W + "/participants/{participant_ref}/form-links", status_code=201)
def form_link(participant_ref: str, body: FormLinkIn, ctx: Annotated[iam.ServiceCtx, Depends(svc("wa.forms.links"))]):
    if body.form not in ("T1", "T0_RESUME"):
        raise Unprocessable("Formulário inválido.", code="invalid_form")
    pid, tenant = _resolve_ref(participant_ref)
    with tx(tenant) as conn:
        consent.require_consent(conn, pid)
        t0 = conn.execute(text("SELECT status FROM assessment.assessment_session WHERE participant_id=:p AND kind='T0' "
                               "AND status IN ('IN_PROGRESS','COMPLETED') LIMIT 1"), {"p": pid}).scalar()
        ok = (body.form == "T0_RESUME" and t0 in (None, "IN_PROGRESS")) or (body.form == "T1" and t0 == "COMPLETED")
        if not ok:
            raise Conflict("Este formulário não está disponível agora.", code="form_not_available")
        if conn.execute(text("SELECT count(*) FROM campaign.form_link WHERE participant_id=:p AND created_at > now() - interval '1 day'"), {"p": pid}).scalar() >= 5:
            raise Unprocessable("Limite diário de links atingido.", code="rate_limited")
        enr = conn.execute(text("SELECT id, campaign_id FROM campaign.enrollment WHERE participant_id=:p AND status='ACTIVE'"), {"p": pid}).mappings().first()
        if enr is None:
            raise Conflict("A participação não está ativa.", code="enrollment_not_active")
        conn.execute(text("UPDATE campaign.form_link SET revoked_at=now() WHERE participant_id=:p AND purpose=:u AND used_at IS NULL AND revoked_at IS NULL"),
                     {"p": pid, "u": body.form})
        tok, lid, exp = generate_token(), uuid.uuid4(), datetime.now(UTC) + timedelta(hours=23, minutes=59)
        conn.execute(text("INSERT INTO campaign.form_link(id,tenant_id,enrollment_id,participant_id,campaign_id,purpose,token_sha256,requested_by_service_client_id,expires_at) "
                          "VALUES (:i,:t,:e,:p,:c,:u,:h,:s,:x)"),
                     {"i": lid, "t": tenant, "e": enr["id"], "p": pid, "c": enr["campaign_id"], "u": body.form, "h": hash_token(tok), "s": ctx.client_pk, "x": exp})
        audit.record(conn, actor_kind="SERVICE", action="form_link_issued", tenant_id=tenant, participant_id=pid, resource=body.form)
    url = f"{get_settings().public_base_url.rstrip('/')}/participante#t={tok}"
    return {"form_link_ref": "fl_" + "".join(secrets.choice(_ALNUM) for _ in range(22)), "form": body.form, "url": url,
            "expires_at": exp.isoformat(), "single_use": True,
            "message": {"message_ref": "msg_form_link", "kind": "INFO", "version": "1",
                        "text": "Use este link pessoal para continuar. Ele vale por 24 horas e só pode ser usado uma vez."}}


@router.get(W + "/participants/{participant_ref}/delivery-address")
def delivery_address(participant_ref: str, ctx: Annotated[iam.ServiceCtx, Depends(svc("wa.contacts.read"))]):
    """Número para o template de opt-in. Só com consentimento de contato vigente e participação ativa."""
    pid, tenant = _resolve_ref(participant_ref)
    with tx(tenant) as conn:
        if consent.consent_state(conn, pid) != "GRANTED" or conn.execute(text("SELECT status FROM participant.participant WHERE id=:p"), {"p": pid}).scalar() != "ACTIVE":
            raise Forbidden("Sem consentimento de contato vigente.", code="consent_required")
        phone = identity.read_phone(conn, pid)
        audit.record(conn, actor_kind="SERVICE", action="delivery_address_read", tenant_id=tenant, participant_id=pid)
    if phone is None:
        raise NotFound("Telefone não informado.")
    return {"participant_ref": participant_ref, "phone_e164": phone}


@router.get(W + "/events")
def poll_events(ctx: Annotated[iam.ServiceCtx, Depends(svc("wa.participants.read"))], cursor: str | None = None, limit: int = Query(100, ge=1, le=500)):
    last = int(cursor) if cursor and cursor.isdigit() else 0
    with tx(scope="platform") as conn:
        rows = conn.execute(text("SELECT id, event_id, event_type, participant_ref, payload, created_at FROM integration.outbox_event "
                                 "WHERE id > :c ORDER BY id LIMIT :l"), {"c": last, "l": limit + 1}).mappings().all()
    more = len(rows) > limit
    rows = rows[:limit]
    items = [{"event_id": str(r["event_id"]), "event_type": r["event_type"], "occurred_at": r["created_at"].isoformat(),
              "participant_ref": r["participant_ref"], "data": r["payload"] if "revocation" in r["event_type"] or r["payload"] else {}} for r in rows]
    for it, r in zip(items, rows, strict=True):
        if r["event_type"] == "participant.consent_revoked":
            it["data"] = {"revocation_channel": "WEB"}
    return {"items": items, "next_cursor": str(rows[-1]["id"]) if rows else (cursor or "0"), "has_more": more}


class DsrIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: str
    channel_preference: str | None = None


@router.post(W + "/participants/{participant_ref}/data-requests", status_code=201)
def data_request(participant_ref: str, body: DsrIn, ctx: Annotated[iam.ServiceCtx, Depends(svc("wa.consents.write"))]):
    if body.type not in ("ACCESS", "CORRECTION", "PORTABILITY", "DELETION", "OPPOSITION"):
        raise Unprocessable("Tipo inválido.", code="invalid_type")
    pid, tenant = _resolve_ref(participant_ref)
    mapped = {"OPPOSITION": "CONSENT_INFO"}.get(body.type, body.type)
    with tx(tenant) as conn:
        rid = uuid.uuid4()
        conn.execute(text("INSERT INTO privacy.data_subject_request(id,tenant_id,participant_id,request_type,channel,due_at) "
                          "VALUES (:i,:t,:p,:ty,'WHATSAPP',now()+interval '15 days')"), {"i": rid, "t": tenant, "p": pid, "ty": mapped})
        audit.record(conn, actor_kind="SERVICE", action="data_request_received", tenant_id=tenant, participant_id=pid, resource=body.type)
    return {"request_ref": "dr_" + "".join(secrets.choice(_ALNUM) for _ in range(22)), "type": body.type, "status": "RECEIVED",
            "received_at": datetime.now(UTC).isoformat(),
            "message": {"message_ref": "msg_dsr_received", "kind": "INFO", "version": "1",
                        "text": "Recebemos o seu pedido. O encarregado de dados responderá dentro do prazo legal."}}


__all__ = ["Any", "Response"]
