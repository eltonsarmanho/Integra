"""Avaliações T0/T1: sessão com rascunho no servidor, validação por módulo e Epworth derivada (nunca informada)."""

import json
import secrets
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import Connection, text

from integra.config import get_settings
from integra.modules.audit import service as audit
from integra.modules.identity import service as identity
from integra.modules.privacy import consent
from integra.shared.errors import Conflict, Gone, NotFound, Unprocessable
from integra.shared.identifiers import InvalidPhone, mask_cpf, normalize_phone

_ALNUM = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
PROFILE_COLS = {"age_band", "work_shifts", "preferred_contact_periods"}


def _ref() -> str:
    return "as_" + "".join(secrets.choice(_ALNUM) for _ in range(22))


def _catalog(conn: Connection, catalog_id=None) -> tuple[uuid.UUID, dict, str, bool]:
    q = "SELECT id, content, version_label, approved FROM assessment.catalog_version WHERE "
    row = conn.execute(text(q + ("id=:i" if catalog_id else "code='T0' AND status='PUBLISHED'")), {"i": catalog_id}).mappings().first()
    if row is None:
        raise NotFound("Catálogo do T0 não publicado.")
    return row["id"], row["content"], row["version_label"], row["approved"]


def _enrollment_active(conn: Connection, participant_id) -> None:
    st = conn.execute(text("SELECT status FROM campaign.enrollment WHERE participant_id=:p"), {"p": participant_id}).scalar()
    if st != "ACTIVE":
        raise Conflict("A participação não está ativa.", code="enrollment_not_active")


def _open_session(conn: Connection, ctx, kind: str = "T0") -> dict:
    now = datetime.now(UTC)
    row = conn.execute(text("SELECT * FROM assessment.assessment_session WHERE participant_id=:p AND kind=:k "
                            "AND status IN ('IN_PROGRESS','COMPLETED') ORDER BY started_at DESC LIMIT 1"),
                       {"p": ctx.participant_id, "k": kind}).mappings().first()
    if row and row["status"] == "IN_PROGRESS" and row["expires_at"] <= now:
        conn.execute(text("UPDATE assessment.assessment_session SET status='EXPIRED' WHERE id=:i"), {"i": row["id"]})
        row = None
    if row:
        return dict(row)
    cid, _, _, _ = _catalog(conn)
    sid = uuid.uuid4()
    conn.execute(text("INSERT INTO assessment.assessment_session(id,tenant_id,participant_id,campaign_id,assessment_ref,kind,catalog_version_id,expires_at) "
                      "VALUES (:i,:t,:p,:c,:r,:k,:v,:e)"),
                 {"i": sid, "t": ctx.tenant_id, "p": ctx.participant_id, "c": ctx.campaign_id, "r": _ref(), "k": kind, "v": cid,
                  "e": now + timedelta(days=get_settings().draft_days)})
    return dict(conn.execute(text("SELECT * FROM assessment.assessment_session WHERE id=:i"), {"i": sid}).mappings().one())


def _modules_view(content: dict, completed: list[str]) -> tuple[list[dict], dict | None]:
    mods, current = [], None
    total = len(content["modules"])
    for pos, m in enumerate(content["modules"], start=1):
        done = m["code"] in completed
        st = "COMPLETED" if done else ("IN_PROGRESS" if current is None else "NOT_STARTED")
        view = {"code": m["code"], "title": m["title"], "position": pos, "total": total, "status": st}
        if not done and current is None:
            current = view
        mods.append(view)
    return mods, current


def _question(item: dict, cpf_masked: str | None) -> dict:
    text_ = item["text"]
    if item["code"] == "Q03":
        text_ = f"{text_}: {cpf_masked or '***.***.***-**'}"
    opts = [{k: o[k] for k in ("code", "label", "exclusive", "opens_text") if k in o} for o in item["options"]]
    allowed = ["ANSWERED"]
    return {"code": item["code"], "text": text_, "type": item["type"], "required": item["type"] != "DISPLAY_ONLY", "options": opts,
            "min": None, "max": item.get("max_text"), "unit": "min" if item["type"] == "TIME_PAIR" else None, "allowed_states": allowed,
            "step_minutes": item.get("step_minutes")}


def _saved(conn, session_id, codes) -> list[dict]:
    rows = conn.execute(text("SELECT item_code, answer_state, value FROM assessment.answer WHERE session_id=:s"), {"s": session_id}).mappings().all()
    return [{"item_code": r["item_code"], "answer_state": r["answer_state"], **(r["value"] or {})} for r in rows if r["item_code"] in codes]


def current(conn: Connection, ctx) -> dict:
    consent.require_consent(conn, ctx.participant_id)
    _enrollment_active(conn, ctx.participant_id)
    s = _open_session(conn, ctx)
    _, content, label, _approved = _catalog(conn, s["catalog_version_id"])
    mods, cur = _modules_view(content, s["completed_modules"])
    items, saved = [], []
    if s["status"] == "IN_PROGRESS" and cur:
        cpf = None
        r = conn.execute(text("SELECT cpf_masked FROM privacy.consent_receipt WHERE participant_id=:p ORDER BY issued_at DESC LIMIT 1"),
                         {"p": ctx.participant_id}).scalar()
        cpf = r
        its = [i for i in content["items"] if i["module"] == cur["code"]]
        items = [_question(i, cpf) for i in its]
        saved = _saved(conn, s["id"], {i["code"] for i in its})
    return {"assessment_ref": s["assessment_ref"], "kind": s["kind"], "status": s["status"], "catalog_version": label,
            "started_at": s["started_at"].isoformat(), "expires_at": s["expires_at"].isoformat(), "current_module": cur,
            "modules": mods, "items": items, "saved_answers": saved}


def _load(conn, ctx, ref: str) -> dict:
    s = conn.execute(text("SELECT * FROM assessment.assessment_session WHERE assessment_ref=:r AND participant_id=:p"),
                     {"r": ref, "p": ctx.participant_id}).mappings().first()
    if s is None:
        raise NotFound("Avaliação não encontrada.")
    if s["status"] == "IN_PROGRESS" and s["expires_at"] <= datetime.now(UTC):
        raise Gone("O rascunho expirou. Reinicie o diagnóstico.", code="draft_expired")
    return dict(s)


def _validate(items: list[dict], answers: list[dict]) -> tuple[dict, list[dict]]:
    errors, out = [], {}
    by = {a.get("item_code"): a for a in answers}
    for it in items:
        if it["type"] == "DISPLAY_ONLY":
            continue
        a, code = by.get(it["code"]), it["code"]
        if a is None or a.get("answer_state") != "ANSWERED":
            errors.append({"item_code": code, "code": "required"}); continue
        opts = {o["code"]: o for o in it["options"]}
        t = it["type"]
        if t == "SINGLE_CHOICE":
            if a.get("option_code") not in opts:
                errors.append({"item_code": code, "code": "invalid_option"}); continue
            out[code] = {"option_code": a["option_code"]}
        elif t == "MULTI_CHOICE":
            sel = a.get("option_codes") or []
            if not sel or len(set(sel)) != len(sel) or not set(sel) <= set(opts):
                errors.append({"item_code": code, "code": "invalid_option"}); continue
            if any(opts[c].get("exclusive") for c in sel) and len(sel) > 1:
                errors.append({"item_code": code, "code": "exclusive_option"}); continue
            val = {"option_codes": sorted(sel)}
            has_other = any(opts[c].get("opens_text") for c in sel)
            txt = (a.get("other_text") or "").strip()
            if has_other and not txt or (not has_other and txt) or len(txt) > it.get("max_text", 500):
                errors.append({"item_code": code, "code": "other_text"}); continue
            if has_other:
                val["other_text"] = txt
            out[code] = val
        elif t == "TIME_PAIR":
            tp = a.get("time_pair") or {}
            ok = all(isinstance(tp.get(k), str) and len(tp[k]) == 5 and tp[k][2] == ":" and tp[k][:2].isdigit() and tp[k][3:].isdigit()
                     and int(tp[k][:2]) < 24 and int(tp[k][3:]) % it.get("step_minutes", 30) == 0 for k in ("start", "end"))
            if not ok:
                errors.append({"item_code": code, "code": "invalid_time"}); continue
            out[code] = {"time_pair": {"start": tp["start"], "end": tp["end"]}}
        elif t == "PHONE":
            try:
                out[code] = {"phone_e164": normalize_phone(a.get("phone_e164", ""))}
            except InvalidPhone:
                errors.append({"item_code": code, "code": "invalid_phone"})
    unknown = set(by) - {i["code"] for i in items}
    errors += [{"item_code": str(c), "code": "unknown_item"} for c in unknown]
    return out, errors


def save_module(conn: Connection, ctx, ref: str, module: str, catalog_version: str, answers: list[dict]) -> dict:
    consent.require_consent(conn, ctx.participant_id)
    _enrollment_active(conn, ctx.participant_id)
    s = _load(conn, ctx, ref)
    if s["status"] != "IN_PROGRESS":
        raise Conflict("Avaliação já concluída.", code="assessment_closed")
    _, content, label, _ = _catalog(conn, s["catalog_version_id"])
    if catalog_version != label:
        raise Conflict("A versão do instrumento mudou. Reinicie o diagnóstico.", code="catalog_version_mismatch")
    codes = [m["code"] for m in content["modules"]]
    if module not in codes:
        raise NotFound("Módulo inexistente.")
    done = s["completed_modules"]
    first_open = next((c for c in codes if c not in done), None)
    if module not in done and module != first_open:
        raise Conflict("Conclua o módulo anterior primeiro.", code="module_out_of_order")
    items = [i for i in content["items"] if i["module"] == module]
    clean, errors = _validate(items, answers)
    if errors:
        raise Unprocessable("Há respostas inválidas.", code="invalid_answers", errors=errors)
    # elegibilidade: nunca grava a faixa menor de 18 anos (CONF-26, proposta)
    q02 = next((i for i in items if i["code"] == "Q02"), None)
    if q02 and any(o.get("ineligible") and o["code"] == clean["Q02"]["option_code"] for o in q02["options"]):
        return {"ineligible": True}
    profile, phone = {}, None
    for it in items:
        if it["code"] not in clean:
            continue
        if it["dest"] == "ANSWER":
            conn.execute(text(
                "INSERT INTO assessment.answer(id,tenant_id,session_id,module_code,item_code,answer_state,value) "
                "VALUES (:i,:t,:s,:m,:c,'ANSWERED',CAST(:v AS jsonb)) ON CONFLICT (session_id,item_code) DO UPDATE SET value=EXCLUDED.value"),
                {"i": uuid.uuid4(), "t": ctx.tenant_id, "s": s["id"], "m": module, "c": it["code"], "v": json.dumps(clean[it["code"]])})
        elif it["dest"] == "PROFILE":
            v = clean[it["code"]]
            profile[it["field"]] = v.get("option_code") or v.get("option_codes")
        elif it["dest"] == "VAULT":
            phone = clean[it["code"]]["phone_e164"]
    if phone:
        try:
            identity.store_phone(conn, ctx.tenant_id, ctx.participant_id, phone)
        except identity.PhoneInUse as e:
            raise Conflict("Não foi possível usar este telefone.", code="phone_unavailable") from e
    if profile:
        conn.execute(text("UPDATE participant.participant SET age_band=:a, work_shifts=:w, preferred_contact_periods=:c, "
                          "context_collected_at=now(), adult_attested_at=now() WHERE id=:p"),
                     {"a": profile["age_band"], "w": profile["work_shifts"], "c": profile["preferred_contact_periods"], "p": ctx.participant_id})
    if module not in done:
        done = [c for c in codes if c in done or c == module]
        conn.execute(text("UPDATE assessment.assessment_session SET completed_modules=:d WHERE id=:i"), {"d": done, "i": s["id"]})
    _, nxt = _modules_view(content, done)
    audit.record(conn, actor_kind="PARTICIPANT", action="assessment_module_saved", tenant_id=ctx.tenant_id, campaign_id=ctx.campaign_id,
                 participant_id=ctx.participant_id, resource=f"{s['assessment_ref']}:{module}")
    return {"assessment_ref": ref, "module_code": module, "module_status": "COMPLETED", "next_module": nxt,
            "expires_at": s["expires_at"].isoformat(), "messages": []}


def end_ineligible(conn: Connection, ctx) -> None:
    """Menor de 18 anos: encerra sem gravar respostas e revoga o consentimento (CONF-26, proposta)."""
    consent.withdraw(conn, ctx)
    conn.execute(text("UPDATE campaign.enrollment SET end_reason='INELIGIBLE' WHERE participant_id=:p"), {"p": ctx.participant_id})


def restart(conn: Connection, ctx, ref: str) -> dict:
    consent.require_consent(conn, ctx.participant_id)
    s = _load(conn, ctx, ref)
    if s["status"] != "IN_PROGRESS":
        raise Conflict("Só é possível reiniciar um rascunho em andamento.", code="assessment_closed")
    conn.execute(text("UPDATE assessment.assessment_session SET status='DISCARDED' WHERE id=:i"), {"i": s["id"]})
    audit.record(conn, actor_kind="PARTICIPANT", action="assessment_restarted", tenant_id=ctx.tenant_id, participant_id=ctx.participant_id)
    return current(conn, ctx)


def complete(conn: Connection, ctx, ref: str) -> dict:
    consent.require_consent(conn, ctx.participant_id)
    s = _load(conn, ctx, ref)
    if s["status"] != "IN_PROGRESS":
        raise Conflict("Avaliação já concluída.", code="assessment_closed")
    _, content, _, _ = _catalog(conn, s["catalog_version_id"])
    codes = [m["code"] for m in content["modules"]]
    if set(s["completed_modules"]) != set(codes):
        raise Unprocessable("Conclua todos os módulos antes de finalizar.", code="incomplete_assessment")
    rule = content["scoring"]["ESS_TOTAL"]
    vals = {r[0]: r[1] for r in conn.execute(text("SELECT item_code, value FROM assessment.answer WHERE session_id=:s"), {"s": s["id"]}).all()}
    ess = {i["code"]: {o["code"]: o["value"] for o in i["options"]} for i in content["items"] if i["code"] in rule["items"]}
    if not all(c in vals for c in rule["items"]):
        raise Unprocessable("Epworth incompleta.", code="incomplete_assessment")
    total = sum(ess[c][vals[c]["option_code"]] for c in rule["items"])
    conn.execute(text("INSERT INTO assessment.score(id,tenant_id,session_id,score_code,value,rule_version) VALUES (:i,:t,:s,'ESS_TOTAL',:v,:r)"),
                 {"i": uuid.uuid4(), "t": ctx.tenant_id, "s": s["id"], "v": total, "r": rule["rule_version"]})
    conn.execute(text("UPDATE assessment.assessment_session SET status='COMPLETED', completed_at=now() WHERE id=:i"), {"i": s["id"]})
    ref_p = conn.execute(text("SELECT participant_ref FROM participant.participant WHERE id=:p"), {"p": ctx.participant_id}).scalar_one()
    _event(conn, ctx, "participant.t0_completed", ref_p, {"form": "T0", "assessment_ref": ref})
    has_phone = conn.execute(text("SELECT phone_ct IS NOT NULL FROM identity.participant_identity WHERE participant_id=:p"), {"p": ctx.participant_id}).scalar()
    wa = conn.execute(text("SELECT decision FROM privacy.consent_event WHERE participant_id=:p AND purpose_code='WHATSAPP_CONTACT' "
                           "ORDER BY recorded_at DESC, id LIMIT 1"), {"p": ctx.participant_id}).scalar()
    if has_phone and wa == "GRANTED":
        _event(conn, ctx, "participant.whatsapp_optin_ready", ref_p, {"form": "T0"})
    audit.record(conn, actor_kind="PARTICIPANT", action="assessment_completed", tenant_id=ctx.tenant_id, participant_id=ctx.participant_id, resource=ref)
    return {"assessment_ref": ref, "kind": s["kind"], "completed_at": datetime.now(UTC).isoformat(), "modules_completed": codes,
            "epworth": {"score": total, "max": 24, "display": f"{total} de 24"},
            "messages": [
                {"message_ref": "msg_t0_done", "kind": "INFO", "version": "1", "text": "Obrigado por concluir o diagnóstico inicial. Suas respostas ficam protegidas e a empresa não as vê."},
                {"message_ref": "msg_ess_scope", "kind": "EXPLANATION", "version": "1",
                 "text": "A escala de Epworth mostra a sua percepção de sonolência. Ela não é um diagnóstico e não substitui a avaliação de um profissional de saúde."}]}


def _event(conn, ctx, etype: str, participant_ref: str, data: dict) -> None:
    conn.execute(text("INSERT INTO integration.outbox_event(event_id,tenant_id,event_type,participant_ref,payload) "
                      "VALUES (:e,:t,:ty,:r,CAST(:p AS jsonb))"),
                 {"e": uuid.uuid4(), "t": ctx.tenant_id, "ty": etype, "r": participant_ref, "p": json.dumps(data)})


__all__ = ["mask_cpf"]
