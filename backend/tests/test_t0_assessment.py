import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from integra.main import create_app
from tests.helpers import CPF_A, make_company, make_invite

ACCEPT_ALL = {"terms": True, "voluntariness": True, "whatsapp_contact": True}
M0 = [{"item_code": "Q02", "answer_state": "ANSWERED", "option_code": "AGE_25_34"},
      {"item_code": "Q04", "answer_state": "ANSWERED", "phone_e164": "+5591988881234"},
      {"item_code": "Q05", "answer_state": "ANSWERED", "option_codes": ["MORNING"]},
      {"item_code": "Q06", "answer_state": "ANSWERED", "option_codes": ["ANY"]}]
M1 = [{"item_code": "Q07", "answer_state": "ANSWERED", "time_pair": {"start": "23:00", "end": "06:30"}},
      {"item_code": "Q08", "answer_state": "ANSWERED", "time_pair": {"start": "00:00", "end": "08:00"}}] + [
      {"item_code": c, "answer_state": "ANSWERED", "option_code": o} for c, o in
      [("Q09", "LT_15_MIN"), ("Q10", "NEVER"), ("Q11", "BEFORE_12H"), ("Q12", "D_1_2"), ("Q13", "LT_30_MIN")]]
M2 = [{"item_code": c, "answer_state": "ANSWERED", "option_code": o} for c, o in
      [("Q14", "GOOD"), ("Q15", "RESTED"), ("Q16", "M_3_4"), ("Q17", "CALM"), ("Q18", "GOOD")]]
M3 = [{"item_code": c, "answer_state": "ANSWERED", "option_code": o} for c, o in
      [("Q19", "NEVER"), ("Q20", "ADEQUATE"), ("Q21", "QUIET"), ("Q23", "NEVER"), ("Q24", "NO"), ("Q25", "NO")]] + [
      {"item_code": "Q22", "answer_state": "ANSWERED", "option_codes": ["NONE"]}]
M4 = [{"item_code": f"ESS-{n:02d}", "answer_state": "ANSWERED", "option_code": f"C{n % 4}"} for n in range(1, 9)]  # soma 0+1+2+3+0+1+2+3... n%4


@pytest.fixture
def world(seeded):
    with seeded.begin() as c:
        co = make_company(c)
        token, inv = make_invite(c, co)
    app = create_app()
    cl = TestClient(app, base_url="http://testserver")
    s = cl.post("/api/v1/participant/sessions", json={"token": token}).json()
    h = {"X-CSRF-Token": s["csrf_token"]}
    n = cl.get("/api/v1/participant/consent/notice").json()
    return {"db": seeded, "cl": cl, "h": h, "notice": n, "app": app, "co": co}


def consent(w):
    for s in w["notice"]["steps"]:
        w["cl"].post(f"/api/v1/participant/consent/steps/{s['step']}/viewed", headers=w["h"], json={"notice_version_id": w["notice"]["notice_version_id"]})
    r = w["cl"].post("/api/v1/participant/consent", headers=w["h"], json={"notice_version_id": w["notice"]["notice_version_id"], "cpf": CPF_A, "acceptances": ACCEPT_ALL})
    assert r.status_code == 201, r.text


def save(w, session, module, answers, version=None):
    return w["cl"].put(f"/api/v1/participant/assessments/{session['assessment_ref']}/modules/{module}", headers=w["h"],
                       json={"catalog_version": version or session["catalog_version"], "answers": answers})


def test_collection_without_consent_is_403(world):
    r = world["cl"].get("/api/v1/participant/assessments/current")
    assert r.status_code == 403 and r.json()["code"] == "consent_required"


def test_current_returns_first_module_with_catalog_from_server(world):
    consent(world)
    s = world["cl"].get("/api/v1/participant/assessments/current").json()
    assert s["kind"] == "T0" and s["status"] == "IN_PROGRESS" and s["current_module"]["code"] == "M0"
    assert [m["code"] for m in s["modules"]] == ["M0", "M1", "M2", "M3", "M4"]
    codes = [i["code"] for i in s["items"]]
    assert codes == ["Q02", "Q03", "Q04", "Q05", "Q06"]
    q3 = next(i for i in s["items"] if i["code"] == "Q03")
    assert q3["type"] == "DISPLAY_ONLY" and "***.982.247-**" in q3["text"]


def test_full_t0_journey_stores_profile_phone_and_score(world):
    consent(world)
    s = world["cl"].get("/api/v1/participant/assessments/current").json()
    for mod, ans in [("M0", M0), ("M1", M1), ("M2", M2), ("M3", M3), ("M4", M4)]:
        r = save(world, s, mod, ans)
        assert r.status_code == 200, (mod, r.text)
    done = world["cl"].post(f"/api/v1/participant/assessments/{s['assessment_ref']}/complete", headers=world["h"], json={"confirmed": True})
    assert done.status_code == 200, done.text
    body = done.json()
    assert body["epworth"]["max"] == 24 and body["epworth"]["score"] == 12 and body["epworth"]["display"] == "12 de 24"
    assert body["modules_completed"] == ["M0", "M1", "M2", "M3", "M4"]
    with world["db"].begin() as c:
        p = c.execute(text("SELECT age_band, work_shifts, preferred_contact_periods, context_collected_at FROM participant.participant")).first()
        assert p[0] == "AGE_25_34" and p[1] == ["MORNING"] and p[2] == ["ANY"] and p[3] is not None
        assert "5591988881234" not in c.execute(text("SELECT phone_ct::text FROM identity.participant_identity")).scalar()
        assert c.execute(text("SELECT count(*) FROM assessment.answer WHERE item_code IN ('Q02','Q04','Q05','Q06','Q03')")).scalar() == 0  # perfil e cofre fora da tabela de respostas
        assert c.execute(text("SELECT count(*) FROM integration.outbox_event WHERE event_type='participant.t0_completed'")).scalar() == 1
        assert c.execute(text("SELECT count(*) FROM integration.outbox_event WHERE event_type='participant.whatsapp_optin_ready'")).scalar() == 1
        assert c.execute(text("SELECT value FROM assessment.score WHERE score_code='ESS_TOTAL'")).scalar() == 12
    again = world["cl"].get("/api/v1/participant/assessments/current").json()
    assert again["status"] == "COMPLETED" and again["items"] == []


def test_module_validation_rejects_bad_answers(world):
    consent(world)
    s = world["cl"].get("/api/v1/participant/assessments/current").json()
    bad = [dict(M0[0], option_code="NAO_EXISTE")] + M0[1:]
    r = save(world, s, "M0", bad)
    assert r.status_code == 422 and r.json()["code"] == "invalid_answers"
    excl = M0[:3] + [{"item_code": "Q06", "answer_state": "ANSWERED", "option_codes": ["ANY", "MORNING"]}]
    assert save(world, s, "M0", excl).status_code == 422  # "Indiferente" é exclusivo
    assert save(world, s, "M0", M0[:2]).status_code == 422  # itens faltando
    assert save(world, s, "M2", M2).status_code == 409  # não pode pular módulos
    assert save(world, s, "M0", M0, version="outra").status_code == 409


def test_q22_other_requires_text_and_none_is_exclusive(world):
    consent(world)
    s = world["cl"].get("/api/v1/participant/assessments/current").json()
    for mod, ans in [("M0", M0), ("M1", M1), ("M2", M2)]:
        assert save(world, s, mod, ans).status_code == 200
    q22 = lambda v: [a for a in M3 if a["item_code"] != "Q22"] + [dict({"item_code": "Q22", "answer_state": "ANSWERED"}, **v)]  # noqa: E731
    assert save(world, s, "M3", q22({"option_codes": ["OTHER"]})).status_code == 422
    assert save(world, s, "M3", q22({"option_codes": ["NONE", "SMALL_CHILDREN"]})).status_code == 422
    assert save(world, s, "M3", q22({"option_codes": ["OTHER"], "other_text": "turno rotativo"})).status_code == 200


def test_under_18_is_ineligible_and_not_stored(world):
    consent(world)
    s = world["cl"].get("/api/v1/participant/assessments/current").json()
    r = save(world, s, "M0", [dict(M0[0], option_code="UNDER_18")] + M0[1:])
    assert r.status_code == 409 and r.json()["code"] == "ineligible_age"
    with world["db"].begin() as c:
        assert c.execute(text("SELECT age_band FROM participant.participant")).scalar() is None
        assert c.execute(text("SELECT end_reason FROM campaign.enrollment")).scalar() == "INELIGIBLE"
        assert c.execute(text("SELECT count(*) FROM privacy.consent_event WHERE decision='REVOKED'")).scalar() == 3


def test_complete_requires_all_modules_and_restart_discards(world):
    consent(world)
    s = world["cl"].get("/api/v1/participant/assessments/current").json()
    assert save(world, s, "M0", M0).status_code == 200
    r = world["cl"].post(f"/api/v1/participant/assessments/{s['assessment_ref']}/complete", headers=world["h"], json={"confirmed": True})
    assert r.status_code == 422 and r.json()["code"] == "incomplete_assessment"
    r2 = world["cl"].post(f"/api/v1/participant/assessments/{s['assessment_ref']}/restart", headers=world["h"], json={"confirmed": True})
    assert r2.status_code == 200 and r2.json()["assessment_ref"] != s["assessment_ref"] and r2.json()["current_module"]["code"] == "M0"


def test_revoked_consent_blocks_collection(world):
    consent(world)
    s = world["cl"].get("/api/v1/participant/assessments/current").json()
    world["cl"].post("/api/v1/participant/consent/withdraw", headers=world["h"], json={"confirmed": True})
    r = save(world, s, "M0", M0)
    assert r.status_code == 403 and r.json()["code"] == "consent_required"
