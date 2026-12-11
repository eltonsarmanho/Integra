"""Consentimento (ADR-0010): log append-only, gate de coleta e comprovante emitido no servidor."""

import hashlib
import json
import secrets
import uuid
from datetime import UTC, datetime

from sqlalchemy import Connection, text
from sqlalchemy.exc import IntegrityError

from integra.modules.audit import service as audit
from integra.modules.identity import service as identity
from integra.shared.errors import Conflict, Forbidden, NotFound, Unprocessable
from integra.shared.identifiers import InvalidCpf, mask_cpf, normalize_cpf

_ALNUM = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
ACCEPTANCE_KEYS = {"TERMS": "terms", "VOLUNTARINESS": "voluntariness", "WHATSAPP_CONTACT": "whatsapp_contact"}


class ConsentRequired(Forbidden):
    code = "consent_required"
    title = "Consentimento necessário"


def published_notice(conn: Connection) -> dict:
    v = conn.execute(text(
        "SELECT v.id, v.version_label, v.body_sha256, v.published_at, v.parameters, v.steps_count "
        "FROM privacy.notice_version v JOIN privacy.notice n ON n.id=v.notice_id "
        "WHERE n.code='TERMO_CONSENTIMENTO' AND v.status='PUBLISHED' AND v.language='pt-BR'")).mappings().first()
    if v is None:
        raise NotFound("Nenhuma versão do Termo publicada.")
    steps = conn.execute(text("SELECT step_number, title, summary, body_text FROM privacy.notice_step "
                              "WHERE notice_version_id=:v ORDER BY step_number"), {"v": v["id"]}).mappings().all()
    acc = conn.execute(text(
        "SELECT p.code, p.description, vp.required FROM privacy.notice_version_purpose vp "
        "JOIN privacy.purpose p ON p.code=vp.purpose_code WHERE vp.notice_version_id=:v ORDER BY vp.ordinal"),
        {"v": v["id"]}).mappings().all()
    return {
        "notice_version_id": str(v["id"]), "version": v["version_label"], "text_sha256": bytes(v["body_sha256"]).hex(),
        "published_at": v["published_at"].isoformat(), "approved": bool(v["parameters"].get("approved", False)),
        "parameters": v["parameters"],
        "steps": [{"step": s["step_number"], "title": s["title"], "summary": s["summary"],
                   "official_text": s["body_text"]} for s in steps],
        "acceptances": [{"purpose": ACCEPTANCE_KEYS[a["code"]], "text": a["description"], "required": a["required"]} for a in acc],
    }


def record_step_viewed(conn: Connection, ctx, notice_version_id: str, step: int) -> None:
    try:
        conn.execute(text(
            "INSERT INTO privacy.consent_step_view(id,tenant_id,link_session_id,notice_version_id,step_number) "
            "VALUES (:i,:t,:s,:v,:n) ON CONFLICT DO NOTHING"),
            {"i": uuid.uuid4(), "t": ctx.tenant_id, "s": ctx.session_id, "v": notice_version_id, "n": step})
    except IntegrityError as e:
        raise Unprocessable("Etapa inexistente para esta versão.", code="invalid_step") from e


def consent_state(conn: Connection, participant_id) -> str:
    if participant_id is None:
        return "NOT_GRANTED"
    rows = conn.execute(text(
        "SELECT DISTINCT ON (purpose_code) purpose_code, decision FROM privacy.consent_event "
        "WHERE participant_id=:p ORDER BY purpose_code, recorded_at DESC, id"), {"p": participant_id}).all()
    if not rows:
        return "NOT_GRANTED"
    decisions = {r[0]: r[1] for r in rows}
    if all(decisions.get(p) == "GRANTED" for p in ACCEPTANCE_KEYS):
        return "GRANTED"
    return "REVOKED" if any(d == "REVOKED" for d in decisions.values()) else "NOT_GRANTED"


def require_consent(conn: Connection, participant_id) -> None:
    """Gate de coleta: 403 consent_required (ADR-0010)."""
    if consent_state(conn, participant_id) != "GRANTED":
        raise ConsentRequired("Não há consentimento vigente para esta coleta.")


def grant(conn: Connection, ctx, notice_version_id: str, cpf_raw: str, acceptances: dict) -> dict:
    if ctx.participant_id is not None:
        raise Conflict("Consentimento já registrado.", code="already_consented")
    notice = published_notice(conn)
    if notice["notice_version_id"] != notice_version_id:
        raise Conflict("A versão do Termo mudou. Recarregue a página.", code="notice_version_mismatch")
    try:
        cpf = normalize_cpf(cpf_raw)
    except InvalidCpf as e:
        raise Unprocessable("CPF inválido.", code="invalid_cpf") from e
    required = [a["purpose"] for a in notice["acceptances"] if a["required"]]
    if not all(acceptances.get(k) is True for k in required):
        raise Unprocessable("Todos os aceites obrigatórios devem ser marcados.", code="acceptance_required")
    viewed = {r[0] for r in conn.execute(text(
        "SELECT step_number FROM privacy.consent_step_view WHERE link_session_id=:s AND notice_version_id=:v"),
        {"s": ctx.session_id, "v": notice_version_id}).all()}
    if viewed != {s["step"] for s in notice["steps"]}:
        raise Unprocessable("Leia todas as etapas antes de aceitar.", code="steps_not_viewed")
    if identity.find_participant_by_cpf(conn, ctx.tenant_id, cpf) is not None:
        raise Conflict("Consentimento já registrado.", code="already_consented")

    inv = conn.execute(text("SELECT department_id FROM campaign.invite WHERE id=:i FOR UPDATE"), {"i": ctx.invite_id}).mappings().one()
    camp = conn.execute(text("SELECT timezone FROM campaign.campaign WHERE id=:c"), {"c": ctx.campaign_id}).mappings().one()
    pid, ref = uuid.uuid4(), "pr_" + "".join(secrets.choice(_ALNUM) for _ in range(22))
    conn.execute(text(
        "INSERT INTO participant.participant(id,tenant_id,participant_ref,department_id,origin_invite_id,timezone) "
        "VALUES (:i,:t,:r,:d,:inv,:tz)"),
        {"i": pid, "t": ctx.tenant_id, "r": ref, "d": inv["department_id"], "inv": ctx.invite_id, "tz": camp["timezone"]})
    try:
        identity.store_cpf(conn, ctx.tenant_id, pid, cpf)
    except IntegrityError as e:
        raise Conflict("Consentimento já registrado.", code="already_consented") from e
    conn.execute(text(
        "INSERT INTO campaign.enrollment(id,tenant_id,campaign_id,participant_id,department_id,invite_id,activated_at) "
        "VALUES (:i,:t,:c,:p,:d,:inv,now())"),
        {"i": uuid.uuid4(), "t": ctx.tenant_id, "c": ctx.campaign_id, "p": pid, "d": inv["department_id"], "inv": ctx.invite_id})
    now = datetime.now(UTC)
    masked = mask_cpf(cpf)
    canonical = json.dumps({"version": notice["version"], "text_sha256": notice["text_sha256"], "purposes": sorted(required),
                            "steps": sorted(viewed), "cpf_masked": masked, "issued_at": now.isoformat()}, sort_keys=True)
    content_hash = hashlib.sha256(canonical.encode()).digest()
    rid = uuid.uuid4()
    conn.execute(text(
        "INSERT INTO privacy.consent_receipt(id,tenant_id,participant_id,notice_version_id,notice_body_sha256,cpf_masked,"
        "accepted_purposes,steps_viewed,issued_at,content_sha256) VALUES (:i,:t,:p,:v,:b,:m,:ap,:sv,:ia,:ch)"),
        {"i": rid, "t": ctx.tenant_id, "p": pid, "v": notice_version_id, "b": bytes.fromhex(notice["text_sha256"]),
         "m": masked, "ap": [p for p, k in ACCEPTANCE_KEYS.items() if k in required], "sv": sorted(viewed), "ia": now, "ch": content_hash})
    for code, key in ACCEPTANCE_KEYS.items():
        if key in required:
            conn.execute(text(
                "INSERT INTO privacy.consent_event(id,tenant_id,participant_id,notice_version_id,purpose_code,decision,channel,source,receipt_id,link_session_id) "
                "VALUES (:i,:t,:p,:v,:c,'GRANTED','WEB','web',:r,:s)"),
                {"i": uuid.uuid4(), "t": ctx.tenant_id, "p": pid, "v": notice_version_id, "c": code, "r": rid, "s": ctx.session_id})
    conn.execute(text("UPDATE campaign.invite SET status='CONSENTED', use_count=1, participant_id=:p, consented_at=now() WHERE id=:i"),
                 {"p": pid, "i": ctx.invite_id})
    conn.execute(text("UPDATE campaign.link_session SET participant_id=:p WHERE id=:s"), {"p": pid, "s": ctx.session_id})
    audit.record(conn, actor_kind="PARTICIPANT", action="consent_granted", tenant_id=ctx.tenant_id, campaign_id=ctx.campaign_id,
                 participant_id=pid, resource=f"notice:{notice['version']}")
    return receipt_dict(conn, pid)


def receipt_dict(conn: Connection, participant_id) -> dict:
    r = conn.execute(text(
        "SELECT r.id, r.notice_version_id, v.version_label, r.cpf_masked, r.issued_at, r.accepted_purposes, r.content_sha256 "
        "FROM privacy.consent_receipt r JOIN privacy.notice_version v ON v.id=r.notice_version_id "
        "WHERE r.participant_id=:p ORDER BY r.issued_at DESC LIMIT 1"), {"p": participant_id}).mappings().first()
    if r is None:
        raise NotFound("Comprovante não encontrado.")
    return {"receipt_ref": str(r["id"]), "notice_version_id": str(r["notice_version_id"]), "version": r["version_label"],
            "cpf_masked": r["cpf_masked"], "accepted_at": r["issued_at"].isoformat(),
            "purposes": [ACCEPTANCE_KEYS[p] for p in r["accepted_purposes"]], "receipt_sha256": bytes(r["content_sha256"]).hex()}


def withdraw(conn: Connection, ctx, *, source: str = "web", channel: str = "WEB", service_client_id=None) -> dict:
    pid = ctx.participant_id
    if pid is None:
        raise NotFound("Participante não encontrado.")
    granted = conn.execute(text(
        "SELECT DISTINCT ON (purpose_code) purpose_code, notice_version_id, decision FROM privacy.consent_event "
        "WHERE participant_id=:p ORDER BY purpose_code, recorded_at DESC, id"), {"p": pid}).all()
    for code, version_id, decision in granted:
        if decision == "GRANTED":
            conn.execute(text(
                "INSERT INTO privacy.consent_event(id,tenant_id,participant_id,notice_version_id,purpose_code,decision,channel,source,service_client_id) "
                "VALUES (:i,:t,:p,:v,:c,'REVOKED',:ch,:s,:sc)"),
                {"i": uuid.uuid4(), "t": ctx.tenant_id, "p": pid, "v": version_id, "c": code, "ch": channel, "s": source, "sc": service_client_id})
    conn.execute(text("UPDATE participant.participant SET status='WITHDRAWN', withdrawn_at=now() WHERE id=:p"), {"p": pid})
    conn.execute(text("UPDATE campaign.enrollment SET status='ENDED', end_reason='WITHDRAWN', ended_at=now() WHERE participant_id=:p AND status<>'ENDED'"), {"p": pid})
    ref = conn.execute(text("SELECT participant_ref FROM participant.participant WHERE id=:p"), {"p": pid}).scalar_one()
    conn.execute(text("INSERT INTO integration.outbox_event(event_id,tenant_id,event_type,participant_ref,payload) "
                      "VALUES (:e,:t,'participant.consent_revoked',:r,'{}')"), {"e": uuid.uuid4(), "t": ctx.tenant_id, "r": ref})
    audit.record(conn, actor_kind="PARTICIPANT" if source == "web" else "SERVICE", action="consent_revoked",
                 tenant_id=ctx.tenant_id, campaign_id=ctx.campaign_id, participant_id=pid)
    # a revogação é imediata e não notifica a empresa (PRD 2.3)
    return {"state": "WITHDRAWN", "effective_at": datetime.now(UTC).isoformat(), "data_handling": "PENDING_POLICY",
            "message": "Sua participação foi encerrada. Nenhuma informação foi enviada à sua empresa."}


