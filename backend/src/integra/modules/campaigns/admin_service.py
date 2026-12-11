"""Casos de uso administrativos: convites de cadastro, aprovação, ativação e convites de participantes."""

import uuid
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import Connection, text

from integra.config import get_settings
from integra.modules.audit import service as audit
from integra.shared.errors import Conflict, NotFound, Unprocessable
from integra.shared.tokens import generate_token, hash_token

REG_INVITE_DAYS_MAX = 60
PARTICIPANT_INVITE_DAYS = 14
K = 10


def _url(path: str, token: str) -> str:
    return f"{get_settings().public_base_url.rstrip('/')}{path}#t={token}"


def issue_registration_invite(conn: Connection, admin_id, label: str, valid_days: int) -> dict:
    if not 1 <= valid_days <= REG_INVITE_DAYS_MAX:
        raise Unprocessable("Validade inválida.", code="invalid_validity")
    token, rid = generate_token(), uuid.uuid4()
    conn.execute(text(
        "INSERT INTO org.registration_invite(id,token_sha256,prospect_label,issued_by_user_id,expires_at) "
        "VALUES (:i,:h,:l,:u,now()+make_interval(days => :d))"),
        {"i": rid, "h": hash_token(token), "l": label.strip()[:120], "u": admin_id, "d": valid_days})
    audit.record(conn, actor_kind="ADMIN", actor_ref=str(admin_id), action="registration_invite_issued", resource=f"reg:{rid}")
    return {"id": str(rid), "url": _url("/cadastro", token)}


def list_companies(conn: Connection) -> list[dict]:
    rows = conn.execute(text(
        "SELECT c.id, c.legal_name, c.cnpj, c.status, k.id AS campaign_id, k.status AS campaign_status, "
        "k.compliance_status, k.duration_days, k.planned_start_date, "
        "(SELECT count(*) FROM org.contract_acceptance a WHERE a.tenant_id=c.id) AS acceptances "
        "FROM org.company c LEFT JOIN campaign.campaign k ON k.tenant_id=c.id ORDER BY c.created_at DESC")).mappings().all()
    out = []
    for r in rows:
        deps = conn.execute(text("SELECT id, name, headcount FROM org.department WHERE tenant_id=:t AND archived_at IS NULL ORDER BY name"),
                            {"t": r["id"]}).mappings().all()
        out.append({"id": str(r["id"]), "legal_name": r["legal_name"], "cnpj": r["cnpj"], "status": r["status"],
                    "campaign": None if r["campaign_id"] is None else {
                        "id": str(r["campaign_id"]), "status": r["campaign_status"], "compliance_status": r["compliance_status"],
                        "duration_days": r["duration_days"], "planned_start_date": r["planned_start_date"].isoformat()},
                    "acceptances": r["acceptances"],
                    "departments": [{"id": str(d["id"]), "name": d["name"], "headcount": d["headcount"]} for d in deps]})
    return out


def approve_company(conn: Connection, admin_id, company_id) -> dict:
    r = conn.execute(text("UPDATE org.company SET status='ACTIVE', approved_by_user_id=:u, approved_at=now() "
                          "WHERE id=:c AND status='PENDING_REVIEW' RETURNING id"), {"u": admin_id, "c": company_id}).first()
    if r is None:
        raise Conflict("Cadastro não está pendente de revisão.", code="not_pending_review")
    audit.record(conn, actor_kind="ADMIN", actor_ref=str(admin_id), action="company_approved", tenant_id=company_id)
    return {"status": "ACTIVE"}


def commitment_state(conn: Connection, campaign_id) -> str | None:
    return conn.execute(text("SELECT state FROM org.v_commitment_current WHERE campaign_id=:c"), {"c": campaign_id}).scalar()


def activate_campaign(conn: Connection, admin_id, tenant_id, campaign_id) -> dict:
    camp = conn.execute(text("SELECT status, planned_start_date, duration_days FROM campaign.campaign WHERE id=:c"),
                        {"c": campaign_id}).mappings().first()
    if camp is None:
        raise NotFound("Campanha não encontrada.")
    if camp["status"] == "ACTIVE":
        raise Conflict("Campanha já está ativa.", code="already_active")
    if conn.execute(text("SELECT status FROM org.company WHERE id=:t"), {"t": tenant_id}).scalar() != "ACTIVE":
        raise Conflict("O cadastro da empresa ainda não foi aprovado.", code="company_not_approved")
    if conn.execute(text("SELECT count(DISTINCT term_code) FROM org.contract_acceptance WHERE tenant_id=:t"), {"t": tenant_id}).scalar() < 3:
        raise Conflict("Faltam aceites contratuais.", code="acceptances_missing")
    if commitment_state(conn, campaign_id) != "IN_FORCE":
        raise Conflict("O Termo de Compromisso de Vedação de Acesso Individual precisa estar vigente.", code="commitment_required")
    start = max(camp["planned_start_date"], date.today())
    conn.execute(text("UPDATE campaign.campaign SET status='ACTIVE', compliance_status='IN_FORCE', start_date=:s, "
                      "approved_by_user_id=:u, approved_at=COALESCE(approved_at, now()), activated_at=now() WHERE id=:c"),
                 {"s": start, "u": admin_id, "c": campaign_id})
    audit.record(conn, actor_kind="ADMIN", actor_ref=str(admin_id), action="campaign_activated", tenant_id=tenant_id, campaign_id=campaign_id)
    return {"status": "ACTIVE", "start_date": start.isoformat()}


def issue_participant_invites(conn: Connection, admin_id, tenant_id, campaign_id, department_id, count: int, channel: str) -> list[dict]:
    if not 1 <= count <= 200:
        raise Unprocessable("Quantidade inválida (1 a 200).", code="invalid_count")
    if conn.execute(text("SELECT status FROM campaign.campaign WHERE id=:c"), {"c": campaign_id}).scalar() != "ACTIVE":
        raise Conflict("A campanha precisa estar ativa para gerar convites.", code="campaign_not_active")
    if commitment_state(conn, campaign_id) != "IN_FORCE":
        raise Conflict("O Termo de Compromisso precisa estar vigente.", code="commitment_required")
    if conn.execute(text("SELECT 1 FROM org.department WHERE id=:d AND tenant_id=:t AND archived_at IS NULL"),
                    {"d": department_id, "t": tenant_id}).first() is None:
        raise NotFound("Setor não encontrado nesta empresa.")
    used = conn.execute(text("SELECT count(*) FROM campaign.invite WHERE department_id=:d AND status<>'REVOKED'"), {"d": department_id}).scalar()
    head = conn.execute(text("SELECT headcount FROM org.department WHERE id=:d"), {"d": department_id}).scalar()
    if used + count > head:
        raise Unprocessable("Convites excedem o número de colaboradores do setor.", code="exceeds_headcount")
    items, expires = [], datetime.now(UTC) + timedelta(days=PARTICIPANT_INVITE_DAYS)
    for _ in range(count):
        token, iid = generate_token(), uuid.uuid4()
        conn.execute(text(
            "INSERT INTO campaign.invite(id,tenant_id,campaign_id,department_id,token_sha256,channel,issued_by_user_id,expires_at) "
            "VALUES (:i,:t,:c,:d,:h,:ch,:u,:e)"),
            {"i": iid, "t": tenant_id, "c": campaign_id, "d": department_id, "h": hash_token(token), "ch": channel, "u": admin_id, "e": expires})
        items.append({"invite_ref": str(iid), "url": _url("/participante", token), "expires_at": expires.isoformat()})
    audit.record(conn, actor_kind="ADMIN", actor_ref=str(admin_id), action="participant_invites_issued", tenant_id=tenant_id,
                 campaign_id=campaign_id, scope_label=f"{count} convites")
    return items


def adhesion(conn: Connection, campaign_id) -> list[dict]:
    """Adesão agregada por setor. Contagem de quem consentiu só aparece com n >= 10 (supressão)."""
    rows = conn.execute(text(
        "SELECT d.id, d.name, d.headcount, count(i.id) AS invited, "
        "count(*) FILTER (WHERE i.status='OPENED') AS opened, count(*) FILTER (WHERE i.status='CONSENTED') AS consented "
        "FROM org.department d LEFT JOIN campaign.invite i ON i.department_id=d.id AND i.campaign_id=:c AND i.status<>'REVOKED' "
        "WHERE d.tenant_id=(SELECT tenant_id FROM campaign.campaign WHERE id=:c) AND d.archived_at IS NULL "
        "GROUP BY d.id, d.name, d.headcount ORDER BY d.name"), {"c": campaign_id}).mappings().all()
    out = []
    for r in rows:
        shown = r["consented"] >= K
        out.append({"department_id": str(r["id"]), "name": r["name"], "headcount": r["headcount"], "invited": r["invited"],
                    "consented": r["consented"] if shown else None, "suppressed": not shown and r["consented"] > 0})
    return out
