import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from integra.main import create_app
from tests.helpers import CPF_A, CPF_B, expire_invite, make_company, make_invite

ACCEPT_ALL = {"terms": True, "voluntariness": True, "whatsapp_contact": True}


@pytest.fixture
def world(seeded):
    with seeded.begin() as c:
        co = make_company(c)
        token, inv = make_invite(c, co)
    app = create_app()
    client = TestClient(app, base_url="http://testserver")
    return {"db": seeded, "co": co, "token": token, "inv": inv, "client": client, "app": app}


def open_session(world, token=None, cpf=None):
    body = {"token": token or world["token"]}
    if cpf:
        body["cpf"] = cpf
    return world["client"].post("/api/v1/participant/sessions", json=body)


def csrf(world, r):
    return {"X-CSRF-Token": r.json()["csrf_token"]}


def view_all(world, h, notice):
    for s in notice["steps"]:
        r = world["client"].post(f"/api/v1/participant/consent/steps/{s['step']}/viewed",
                                 json={"notice_version_id": notice["notice_version_id"]}, headers=h)
        assert r.status_code == 204


def grant(world, h, notice, cpf=CPF_A, acc=None):
    return world["client"].post("/api/v1/participant/consent", headers=h, json={
        "notice_version_id": notice["notice_version_id"], "cpf": cpf, "acceptances": acc or ACCEPT_ALL})


def test_invalid_token_is_generic_401(world):
    r = open_session(world, token="x" * 43)
    assert r.status_code == 401 and r.json()["code"] == "invalid_link"


def test_expired_invite_is_410(world):
    with world["db"].begin() as c:
        expire_invite(c, world["inv"])
    r = open_session(world)
    assert r.status_code == 410 and r.json()["code"] == "link_expired"


def test_session_sets_httponly_cookie_and_hides_token(world):
    r = open_session(world)
    assert r.status_code == 201
    body = r.json()
    assert body["form"] == "CONSENT_AND_T0" and body["company"]["display_name"] == "Empresa Sintética"
    assert body["consent"]["state"] == "NOT_GRANTED"
    cookie = r.headers["set-cookie"]
    assert "HttpOnly" in cookie and "SameSite=strict" in cookie.replace("Strict", "strict")
    assert world["token"] not in r.text


def test_notice_requires_session_and_has_eight_steps(world):
    assert world["client"].get("/api/v1/participant/consent/notice").status_code == 401
    open_session(world)
    n = world["client"].get("/api/v1/participant/consent/notice").json()
    assert len(n["steps"]) == 8 and len(n["acceptances"]) == 3
    assert len(n["text_sha256"]) == 64 and n["approved"] is False


def test_writes_require_csrf(world):
    open_session(world)
    n = world["client"].get("/api/v1/participant/consent/notice").json()
    r = world["client"].post("/api/v1/participant/consent/steps/1/viewed", json={"notice_version_id": n["notice_version_id"]})
    assert r.status_code == 403 and r.json()["code"] == "csrf_failed"


def test_grant_requires_all_steps_viewed(world):
    r = open_session(world); h = csrf(world, r)
    n = world["client"].get("/api/v1/participant/consent/notice").json()
    g = grant(world, h, n)
    assert g.status_code == 422 and g.json()["code"] == "steps_not_viewed"


def test_grant_requires_all_acceptances_and_valid_cpf(world):
    r = open_session(world); h = csrf(world, r)
    n = world["client"].get("/api/v1/participant/consent/notice").json()
    view_all(world, h, n)
    g = grant(world, h, n, acc={**ACCEPT_ALL, "whatsapp_contact": False})
    assert g.status_code == 422 and g.json()["code"] == "acceptance_required"
    g = grant(world, h, n, cpf="11111111111")
    assert g.status_code == 422 and g.json()["code"] == "invalid_cpf"


def test_grant_happy_path_stores_no_plaintext_identifier(world):
    r = open_session(world); h = csrf(world, r)
    n = world["client"].get("/api/v1/participant/consent/notice").json()
    view_all(world, h, n)
    g = grant(world, h, n)
    assert g.status_code == 201, g.text
    rec = g.json()
    assert rec["cpf_masked"] == "***.982.247-**" and len(rec["receipt_sha256"]) == 64
    assert world["client"].get("/api/v1/participant/consent/receipt").json()["receipt_ref"] == rec["receipt_ref"]
    with world["db"].begin() as c:
        ev = c.execute(text("SELECT purpose_code, decision, source FROM privacy.consent_event ORDER BY purpose_code")).all()
        assert [(e[0], e[1], e[2]) for e in ev] == [("TERMS", "GRANTED", "web"), ("VOLUNTARINESS", "GRANTED", "web"), ("WHATSAPP_CONTACT", "GRANTED", "web")]
        dump = "".join(str(v) for v in c.execute(text("SELECT cpf_ct::text FROM identity.participant_identity")).scalars())
        assert CPF_A not in dump
        assert c.execute(text("SELECT count(*) FROM privacy.consent_receipt WHERE cpf_masked <> '***.982.247-**'")).scalar() == 0
        st = c.execute(text("SELECT status FROM campaign.invite")).scalar()
        assert st == "CONSENTED"
        dept = c.execute(text("SELECT department_id FROM participant.participant")).scalar()
        assert dept == world["co"]["dep"]
    assert world["client"].post("/api/v1/participant/consent", headers=h, json={
        "notice_version_id": n["notice_version_id"], "cpf": CPF_A, "acceptances": ACCEPT_ALL}).status_code == 409


def test_same_cpf_cannot_consent_twice_in_same_tenant(world):
    r = open_session(world); h = csrf(world, r)
    n = world["client"].get("/api/v1/participant/consent/notice").json()
    view_all(world, h, n); assert grant(world, h, n).status_code == 201
    with world["db"].begin() as c:
        token2, _ = make_invite(c, world["co"])
    other = TestClient(world["app"], base_url="http://testserver")
    w2 = {**world, "client": other}
    r2 = open_session(w2, token=token2); h2 = csrf(w2, r2)
    view_all(w2, h2, n)
    g = grant(w2, h2, n)
    assert g.status_code == 409 and g.json()["code"] == "already_consented"


def test_reopen_after_consent_needs_cpf_confirmation_with_attempt_limit(world):
    r = open_session(world); h = csrf(world, r)
    n = world["client"].get("/api/v1/participant/consent/notice").json()
    view_all(world, h, n); assert grant(world, h, n).status_code == 201
    fresh = TestClient(world["app"], base_url="http://testserver")
    w2 = {**world, "client": fresh}
    a = open_session(w2)
    assert a.status_code == 401 and a.json()["code"] == "cpf_confirmation_required"
    for _ in range(5):
        assert open_session(w2, cpf=CPF_B).status_code == 401
    assert open_session(w2, cpf=CPF_B).status_code == 429
    assert open_session(w2, cpf=CPF_A).status_code == 429  # bloqueado mesmo com o CPF certo


def test_reopen_with_correct_cpf_resumes(world):
    r = open_session(world); h = csrf(world, r)
    n = world["client"].get("/api/v1/participant/consent/notice").json()
    view_all(world, h, n); grant(world, h, n)
    fresh = TestClient(world["app"], base_url="http://testserver")
    w2 = {**world, "client": fresh}
    b = open_session(w2, cpf=CPF_A)
    assert b.status_code == 201 and b.json()["consent"]["state"] == "GRANTED"
    assert b.json()["consent"]["cpf_masked"] == "***.982.247-**"


def test_withdraw_appends_revocations_and_closes_enrollment(world):
    r = open_session(world); h = csrf(world, r)
    n = world["client"].get("/api/v1/participant/consent/notice").json()
    view_all(world, h, n); grant(world, h, n)
    assert world["client"].post("/api/v1/participant/consent/withdraw", headers=h, json={"confirmed": False}).status_code == 422
    w = world["client"].post("/api/v1/participant/consent/withdraw", headers=h, json={"confirmed": True})
    assert w.status_code == 200 and w.json()["state"] == "WITHDRAWN"
    with world["db"].begin() as c:
        assert c.execute(text("SELECT count(*) FROM privacy.consent_event WHERE decision='REVOKED'")).scalar() == 3
        assert c.execute(text("SELECT count(*) FROM privacy.consent_event WHERE decision='GRANTED'")).scalar() == 3
        assert c.execute(text("SELECT status FROM participant.participant")).scalar() == "WITHDRAWN"
        assert c.execute(text("SELECT end_reason FROM campaign.enrollment")).scalar() == "WITHDRAWN"
        assert c.execute(text("SELECT count(*) FROM integration.outbox_event WHERE event_type='participant.consent_revoked'")).scalar() == 1
    assert world["client"].get("/api/v1/participant/consent/receipt", headers=h).status_code in (200, 404)


def test_access_history_lists_only_own_events_without_content(world):
    r = open_session(world); h = csrf(world, r)
    n = world["client"].get("/api/v1/participant/consent/notice").json()
    view_all(world, h, n); grant(world, h, n)
    ah = world["client"].get("/api/v1/participant/access-history")
    assert ah.status_code == 200
    body = ah.json()
    assert body["has_more"] is False and isinstance(body["items"], list)
    assert CPF_A not in ah.text
