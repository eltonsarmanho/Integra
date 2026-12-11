"""Cadastro da empresa (PRD 2.3 E0, ADR-0011, ADR-0012). Rascunho no servidor, sem dado de participante."""

import hashlib
import hmac
import io
import json
import secrets
import uuid
from datetime import UTC, date, datetime, timedelta

from PIL import Image, UnidentifiedImageError
from sqlalchemy import Connection, text

from integra.config import get_settings, load_vault
from integra.db import tx
from integra.modules.audit import service as audit
from integra.shared.errors import AppError, Conflict, Forbidden, Gone, NotFound, Unauthorized, Unprocessable
from integra.shared.identifiers import InvalidCnpj, normalize_cnpj
from integra.shared.tokens import generate_token, hash_token

DRAFT_DAYS = 30  # proposta CONF-34, a confirmar
SESSION_MINUTES = 120
MAX_LOGO_BYTES = 2_000_000
STEPS = {1: "identification", 2: "structure", 3: "contacts", 4: "context"}
SECTORS = {"INFORMATION_TECHNOLOGY", "HEALTH", "EDUCATION", "INDUSTRY", "COMMERCE", "FINANCIAL_SERVICES",
           "SERVICES", "AGRIBUSINESS", "PUBLIC_SECTOR", "OTHER"}
SIZES = {"MEI", "ME", "EPP", "MEDIUM", "LARGE"}
CHANNELS = {"EMAIL", "PHYSICAL_BOARD", "INTRANET", "WHATSAPP_GROUPS", "OTHER"}


class OnbCtx:
    def __init__(self, session_id, invite_id, token):
        self.session_id, self.invite_id, self.session_token = session_id, invite_id, token


def csrf_for(token: str) -> str:
    return load_vault().mac("csrf-onb", token)


def verify_csrf(token: str, header: str | None) -> bool:
    return bool(header) and hmac.compare_digest(csrf_for(token), header)


def exchange(token: str) -> tuple[str, dict]:
    now = datetime.now(UTC)
    with tx(scope="platform") as conn:
        inv = conn.execute(text("SELECT id, status, expires_at FROM org.registration_invite WHERE token_sha256=:h FOR UPDATE"),
                           {"h": hash_token(token)}).mappings().first()
        if inv is None:
            raise Unauthorized("Link inválido.", code="invalid_link")
        if inv["status"] in ("EXPIRED", "REVOKED", "SUBMITTED") or inv["expires_at"] <= now:
            raise Gone("Este link não está mais disponível.", code="link_expired")
        if inv["status"] == "ISSUED":
            conn.execute(text("UPDATE org.registration_invite SET status='IN_USE' WHERE id=:i"), {"i": inv["id"]})
        draft = conn.execute(text("SELECT expires_at FROM org.registration_draft WHERE registration_invite_id=:i"), {"i": inv["id"]}).first()
        if draft is None:
            exp = now + timedelta(days=DRAFT_DAYS)
            conn.execute(text("INSERT INTO org.registration_draft(id,registration_invite_id,schema_version,expires_at) VALUES (:i,:r,1,:e)"),
                         {"i": uuid.uuid4(), "r": inv["id"], "e": exp})
        else:
            exp = draft[0]
        stoken = generate_token()
        conn.execute(text("INSERT INTO org.registration_session(id,registration_invite_id,token_sha256,idle_expires_at,absolute_expires_at) "
                          "VALUES (:i,:r,:h,:idle,:abs)"),
                     {"i": uuid.uuid4(), "r": inv["id"], "h": hash_token(stoken), "idle": now + timedelta(minutes=30),
                      "abs": now + timedelta(minutes=SESSION_MINUTES)})
        audit.record(conn, actor_kind="COMPANY", action="onboarding_session_opened", resource=f"reg:{inv['id']}")
    return stoken, {"expires_at": now + timedelta(minutes=SESSION_MINUTES), "draft_expires_at": exp}


def load_ctx(token: str | None) -> OnbCtx:
    if not token:
        raise Unauthorized("Sessão ausente.")
    now = datetime.now(UTC)
    with tx(scope="platform") as conn:
        r = conn.execute(text("SELECT id, registration_invite_id, idle_expires_at, absolute_expires_at, revoked_at "
                              "FROM org.registration_session WHERE token_sha256=:h"), {"h": hash_token(token)}).mappings().first()
        if r is None or r["revoked_at"] or r["idle_expires_at"] <= now or r["absolute_expires_at"] <= now:
            raise Unauthorized("Sessão expirada.")
        st = conn.execute(text("SELECT status FROM org.registration_invite WHERE id=:i"), {"i": r["registration_invite_id"]}).scalar()
        if st == "SUBMITTED":
            raise Gone("O cadastro já foi enviado.", code="already_submitted")
        conn.execute(text("UPDATE org.registration_session SET idle_expires_at=LEAST(:n, absolute_expires_at) WHERE id=:i"),
                     {"n": now + timedelta(minutes=30), "i": r["id"]})
    return OnbCtx(r["id"], r["registration_invite_id"], token)


def _draft_row(conn: Connection, ctx: OnbCtx):
    d = conn.execute(text("SELECT * FROM org.registration_draft WHERE registration_invite_id=:i FOR UPDATE"), {"i": ctx.invite_id}).mappings().one()
    if d["status"] != "OPEN" or d["expires_at"] <= datetime.now(UTC):
        raise Gone("O rascunho expirou. Peça um novo link.", code="draft_expired")
    return d


def draft_view(d) -> dict:
    data = d["data"] or {}
    return {"draft_ref": "rd_" + hashlib.sha256(str(d["id"]).encode()).hexdigest()[:22], "current_step": d["current_step"],
            "completed_steps": sorted(d["completed_steps"]), "expires_at": d["expires_at"].isoformat(),
            "identification": data.get("identification"), "structure": data.get("structure"),
            "contacts": data.get("contacts"), "context": data.get("context")}


def get_draft(ctx: OnbCtx) -> dict:
    with tx(scope="platform") as conn:
        return draft_view(_draft_row(conn, ctx))


def _person(p: dict, label: str) -> dict:
    name, email = (p.get("name") or "").strip(), (p.get("email") or "").strip()
    if not name or "@" not in email or len(email) > 254 or " " in email:
        raise Unprocessable(f"Dados de {label} inválidos.", code="invalid_contact", field=label)
    phone = "".join(c for c in (p.get("phone") or "") if c.isdigit())
    if phone and len(phone) not in (10, 11):
        raise Unprocessable(f"Telefone de {label} inválido.", code="invalid_contact", field=label)
    return {"name": name[:120], "role": (p.get("role") or "")[:120], "email": email, "phone": phone or None}


def validate_step(conn: Connection, d, step: int, p: dict) -> dict:
    if step == 1:
        try:
            cnpj = normalize_cnpj(p.get("cnpj", ""))
        except InvalidCnpj as e:
            raise Unprocessable("CNPJ inválido.", code="invalid_cnpj") from e
        if p.get("sector") not in SECTORS or p.get("size") not in SIZES:
            raise Unprocessable("Setor de atuação ou porte inválido.", code="invalid_field")
        if not (p.get("legal_name") or "").strip():
            raise Unprocessable("Razão social obrigatória.", code="invalid_field")
        site = p.get("website")
        if site and not str(site).startswith("https://"):
            raise Unprocessable("O site deve começar com https://.", code="invalid_field")
        if d["logo_png"] is None or p.get("logo_ref") != _logo_ref(bytes(d["logo_png"])):
            raise Unprocessable("Envie o logo antes de concluir esta etapa.", code="invalid_logo")
        if conn.execute(text("SELECT 1 FROM org.company WHERE cnpj=:c"), {"c": cnpj}).first():
            raise Conflict("Este CNPJ já possui cadastro.", code="cnpj_already_registered")
        return {**{k: p.get(k) for k in ("legal_name", "trade_name", "sector", "size", "website", "phone", "address", "logo_ref")}, "cnpj": cnpj}
    if step == 2:
        sectors = p.get("sectors") or []
        total = int(p.get("total_employees") or 0)
        names = [(s.get("name") or "").strip().lower() for s in sectors]
        if total < 1 or not sectors or any(int(s.get("headcount") or 0) < 1 for s in sectors) or "" in names:
            raise Unprocessable("Informe setores com nome e quantidade maior que zero.", code="invalid_sectors")
        if len(set(names)) != len(names):
            raise Unprocessable("Há setores com o mesmo nome.", code="duplicate_sector")
        if sum(int(s["headcount"]) for s in sectors) != total:
            raise Unprocessable("A soma dos setores deve ser igual ao total de colaboradores.", code="sector_sum_mismatch")
        return {"total_employees": total, "sectors": [{"name": s["name"].strip()[:80], "headcount": int(s["headcount"])} for s in sectors]}
    if step == 3:
        return {"pilot_lead": _person(p.get("pilot_lead") or {}, "responsável pelo piloto"), "dpo": _person(p.get("dpo") or {}, "encarregado (DPO)")}
    if step == 4:
        dur = int(p.get("pilot_duration_days") or 0)
        if not 1 <= dur <= 90:
            raise Unprocessable("A duração do piloto deve ficar entre 1 e 90 dias.", code="invalid_duration")
        try:
            start = date.fromisoformat(str(p.get("expected_start_date")))
        except ValueError as e:
            raise Unprocessable("Data prevista de início inválida.", code="invalid_date") from e
        if start < date.today() - timedelta(days=1):
            raise Unprocessable("A data de início não pode estar no passado.", code="invalid_date")
        channels = list(p.get("internal_channels") or [])
        if not set(channels) <= CHANNELS or len(set(channels)) != len(channels):
            raise Unprocessable("Canal interno inválido.", code="invalid_field")
        wp, wr = p.get("wellbeing_program") or {}, p.get("whatsapp_restriction") or {}
        if "exists" not in wp or "exists" not in wr:
            raise Unprocessable("Responda as perguntas sobre programa de bem-estar e restrição de WhatsApp.", code="invalid_field")
        return {"wellbeing_program": {"exists": bool(wp["exists"]), "name": (wp.get("name") or "")[:200]},
                "whatsapp_restriction": {"exists": bool(wr["exists"])}, "internal_channels": channels,
                "expected_start_date": start.isoformat(), "pilot_duration_days": dur}
    raise NotFound("Etapa inexistente.")


def save_step(ctx: OnbCtx, step: int, payload: dict) -> dict:
    if step not in STEPS:
        raise Unprocessable("Etapa inválida.", code="invalid_step")
    with tx(scope="platform") as conn:
        d = _draft_row(conn, ctx)
        clean = validate_step(conn, d, step, payload)
        data = dict(d["data"] or {})
        data[STEPS[step]] = clean
        done = sorted(set(d["completed_steps"]) | {step})
        conn.execute(text("UPDATE org.registration_draft SET data=CAST(:d AS jsonb), completed_steps=:c, current_step=:n, "
                          "last_saved_at=now(), row_version=row_version+1 WHERE id=:i"),
                     {"d": json.dumps(data), "c": done, "n": min(step + 1, 5), "i": d["id"]})
        return draft_view(conn.execute(text("SELECT * FROM org.registration_draft WHERE id=:i"), {"i": d["id"]}).mappings().one())


def _logo_ref(png: bytes) -> str:
    return "lg_" + hashlib.sha256(png).hexdigest()[:22]


def save_logo(ctx: OnbCtx, raw: bytes) -> dict:
    if len(raw) > MAX_LOGO_BYTES:
        raise Unprocessable("O arquivo excede 2 MB.", code="invalid_logo")
    try:
        img = Image.open(io.BytesIO(raw))
        img.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as e:
        raise Unprocessable("Arquivo de imagem inválido.", code="invalid_logo") from e
    if img.format != "PNG":
        raise Unprocessable("O logo deve ser PNG.", code="invalid_logo")
    w, h = img.size
    if w != h or w < 512:
        raise Unprocessable("O logo deve ser quadrado (1:1) e ter ao menos 512 por 512 pixels.", code="invalid_logo")
    out = io.BytesIO()
    img.convert("RGBA").save(out, format="PNG", optimize=True)  # recodifica e remove metadados
    png = out.getvalue()
    with tx(scope="platform") as conn:
        d = _draft_row(conn, ctx)
        conn.execute(text("UPDATE org.registration_draft SET logo_png=:l, last_saved_at=now() WHERE id=:i"), {"l": png, "i": d["id"]})
    return {"logo_ref": _logo_ref(png), "width_px": w, "height_px": h, "sha256": hashlib.sha256(png).hexdigest()}


def commitment_term(conn: Connection) -> dict:
    t = conn.execute(text("SELECT id, version_label, body_text, body_sha256, published_at FROM org.contract_term_version "
                          "WHERE term_code='INDIVIDUAL_ACCESS_COMMITMENT' AND status='PUBLISHED'")).mappings().first()
    if t is None:
        raise NotFound("Termo de Compromisso não publicado.")
    clauses = []
    for line in t["body_text"].split("\n"):
        n, title, body = line.split("\t", 2)
        clauses.append({"number": int(n), "title": title, "text": body})
    return {"term_version_id": str(t["id"]), "version": t["version_label"], "text_sha256": bytes(t["body_sha256"]).hex(),
            "published_at": t["published_at"].isoformat(), "clauses": clauses}


def get_commitment_term(ctx: OnbCtx) -> dict:
    with tx(scope="platform") as conn:
        return commitment_term(conn)


def submit(ctx: OnbCtx, acceptances: dict, commitment: dict) -> dict:
    if not all(acceptances.get(k) is True for k in ("data_processing", "brand_use", "employee_communication")):
        raise Unprocessable("Os três aceites contratuais são obrigatórios.", code="acceptance_required")
    if commitment.get("decision") not in ("SIGNED", "DECLINED"):
        raise Unprocessable("Decisão sobre o Termo de Compromisso inválida.", code="invalid_field")
    with tx(scope="platform") as conn:
        d = _draft_row(conn, ctx)
        if set(d["completed_steps"]) != {1, 2, 3, 4}:
            raise Unprocessable("Conclua as etapas 1 a 4 antes de enviar.", code="incomplete_draft")
        data = d["data"]
        term = commitment_term(conn)
        if commitment.get("term_version_id") != term["term_version_id"]:
            raise Conflict("A versão do Termo de Compromisso mudou. Recarregue a página.", code="term_version_mismatch")
        ident, struct, cont, cx = data["identification"], data["structure"], data["contacts"], data["context"]
        tenant, camp_id, now = uuid.uuid4(), uuid.uuid4(), datetime.now(UTC)
        conn.execute(text("SELECT set_config('app.tenant_id', :t, true)"), {"t": str(tenant)})
        if conn.execute(text("SELECT 1 FROM org.company WHERE cnpj=:c"), {"c": ident["cnpj"]}).first():
            raise Conflict("Este CNPJ já possui cadastro.", code="cnpj_already_registered")
        conn.execute(text(
            "INSERT INTO org.company(id,registration_invite_id,cnpj,legal_name,trade_name,activity_sector_code,size_code,website_url,"
            "phone_e164,address,total_employees,logo_png) VALUES (:i,:r,:c,:ln,:tn,:s,:z,:w,:p,CAST(:a AS jsonb),:t,:l)"),
            {"i": tenant, "r": ctx.invite_id, "c": ident["cnpj"], "ln": ident["legal_name"], "tn": ident.get("trade_name"),
             "s": ident["sector"], "z": ident["size"], "w": ident.get("website"),
             "p": ("+55" + ident["phone"]) if ident.get("phone") else None,
             "a": json.dumps(ident.get("address")) if ident.get("address") else None,
             "t": struct["total_employees"], "l": d["logo_png"]})
        for s in struct["sectors"]:
            conn.execute(text("INSERT INTO org.department(id,tenant_id,name,headcount) VALUES (:i,:t,:n,:h)"),
                         {"i": uuid.uuid4(), "t": tenant, "n": s["name"], "h": s["headcount"]})
        contacts = {}
        for role_key, role in (("pilot_lead", "PILOT_LEAD"), ("dpo", "DPO")):
            c = cont[role_key]; cid = uuid.uuid4(); contacts[role] = cid
            conn.execute(text("INSERT INTO org.company_contact(id,tenant_id,contact_role,full_name,job_title,email,phone_e164) "
                              "VALUES (:i,:t,:r,:n,:j,:e,:p)"),
                         {"i": cid, "t": tenant, "r": role, "n": c["name"], "j": c.get("role"), "e": c["email"],
                          "p": ("+55" + c["phone"]) if c.get("phone") else None})
        conn.execute(text(
            "INSERT INTO org.pilot_context(tenant_id,has_wellbeing_program,wellbeing_program_description,whatsapp_restricted,"
            "internal_channels,planned_start_date,duration_days) VALUES (:t,:hw,:wd,:wr,:ch,:ps,:du)"),
            {"t": tenant, "hw": cx["wellbeing_program"]["exists"], "wd": cx["wellbeing_program"].get("name") or None,
             "wr": cx["whatsapp_restriction"]["exists"], "ch": cx["internal_channels"],
             "ps": date.fromisoformat(cx["expected_start_date"]), "du": cx["pilot_duration_days"]})
        conn.execute(text(
            "INSERT INTO campaign.campaign(id,tenant_id,code,title,planned_start_date,duration_days,timezone,compliance_status) "
            "VALUES (:i,:t,'PILOTO-1','Piloto INTEGRA Sono',:ps,:du,'America/Sao_Paulo',:cs)"),
            {"i": camp_id, "t": tenant, "ps": date.fromisoformat(cx["expected_start_date"]), "du": cx["pilot_duration_days"],
             "cs": "IN_FORCE" if commitment["decision"] == "SIGNED" else "DECLINED"})
        for code in ("DATA_PROCESSING", "BRAND_USE", "EMPLOYEE_COMMUNICATION"):
            tv = conn.execute(text("SELECT id FROM org.contract_term_version WHERE term_code=:c AND status='PUBLISHED'"), {"c": code}).scalar_one()
            conn.execute(text("INSERT INTO org.contract_acceptance(id,tenant_id,term_version_id,term_code,signatory_contact_id,registration_invite_id) "
                              "VALUES (:i,:t,:v,:c,:s,:r)"),
                         {"i": uuid.uuid4(), "t": tenant, "v": tv, "c": code, "s": contacts["PILOT_LEAD"], "r": ctx.invite_id})
        conn.execute(text(
            "INSERT INTO org.commitment_signature_event(id,tenant_id,campaign_id,term_version_id,event_type,signatory_contact_id,registration_invite_id,body_sha256) "
            "VALUES (:i,:t,:c,:v,:e,:s,:r,:h)"),
            {"i": uuid.uuid4(), "t": tenant, "c": camp_id, "v": term["term_version_id"], "e": commitment["decision"],
             "s": contacts["PILOT_LEAD"], "r": ctx.invite_id, "h": bytes.fromhex(term["text_sha256"])})
        conn.execute(text("UPDATE org.registration_invite SET status='SUBMITTED', submitted_at=now() WHERE id=:i"), {"i": ctx.invite_id})
        conn.execute(text("UPDATE org.registration_draft SET status='SUBMITTED', submitted_at=now(), data='{}'::jsonb, logo_png=NULL WHERE id=:i"), {"i": d["id"]})
        conn.execute(text("UPDATE org.registration_session SET revoked_at=now() WHERE registration_invite_id=:i"), {"i": ctx.invite_id})
        audit.record(conn, actor_kind="COMPANY", action="company_submitted", tenant_id=tenant, campaign_id=camp_id,
                     reason_code=f"COMMITMENT_{commitment['decision']}")
    declined = commitment["decision"] == "DECLINED"
    return {"submission_ref": "cs_" + secrets.token_urlsafe(16)[:22], "campaign_ref": str(camp_id),
            "campaign_status": "COMMITMENT_DECLINED" if declined else "PENDING_REVIEW",
            "commitment_status": commitment["decision"], "submitted_at": now.isoformat(),
            "message": ("Cadastro recebido. Sem o Termo de Compromisso assinado a campanha não pode ser ativada."
                        if declined else "Cadastro recebido. A equipe INTEGRA fará a revisão e entrará em contato.")}


__all__ = ["AppError", "Forbidden", "get_settings"]
