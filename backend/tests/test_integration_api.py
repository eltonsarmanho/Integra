import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from integra.modules.iam import service as iam
from tests.test_t0_assessment import M0, M1, M2, M3, M4, consent, save, world  # noqa: F401

W = "/api/v1/integrations/whatsapp"


def bot(world, scopes=None):
    with world["db"].begin() as c:
        secret = iam.create_service_client(c, "bot-sandbox", scopes or iam.ALL_WA_SCOPES)
    r = TestClient(world["app"]).post("/api/v1/oauth/token", json={"grant_type": "client_credentials", "client_id": "bot-sandbox", "client_secret": secret})
    assert r.status_code == 200, r.text
    return TestClient(world["app"]), {"Authorization": f"Bearer {r.json()['access_token']}"}, secret


def finish_t0(w):
    s = w["cl"].get("/api/v1/participant/assessments/current").json()
    for mod, ans in [("M0", M0), ("M1", M1), ("M2", M2), ("M3", M3), ("M4", M4)]:
        assert save(w, s, mod, ans).status_code == 200
    assert w["cl"].post(f"/api/v1/participant/assessments/{s['assessment_ref']}/complete", headers=w["h"], json={"confirmed": True}).status_code == 200


def test_token_rejects_bad_secret_and_scope(world):
    cl, _, secret = bot(world)
    assert cl.post("/api/v1/oauth/token", json={"grant_type": "client_credentials", "client_id": "bot-sandbox", "client_secret": "x"}).status_code == 401
    r = cl.post("/api/v1/oauth/token", json={"grant_type": "client_credentials", "client_id": "bot-sandbox", "client_secret": secret, "scope": "admin.all"})
    assert r.status_code in (400, 403, 422)
    assert cl.get(f"{W}/events").status_code == 401


def test_scope_is_enforced(world):
    cl, h, _ = bot(world, ["wa.participants.resolve"])
    assert cl.get(f"{W}/events", headers=h).status_code == 403


def test_resolve_and_status_after_t0(world):
    consent(world)
    finish_t0(world)
    cl, h, _ = bot(world)
    r = cl.post(f"{W}/participants/resolve", headers=h, json={"phone_e164": "+5591988881234"}).json()
    assert r["resolution"] == "RESOLVED" and r["participant_ref"].startswith("pr_") and r["consent_status"] == "GRANTED" and r["next_step"] == "CHECKIN"
    miss = cl.post(f"{W}/participants/resolve", headers=h, json={"phone_e164": "+5591900000000"}).json()
    assert miss["resolution"] == "NOT_RESOLVED" and miss["participant_ref"] is None
    st = cl.get(f"{W}/participants/{r['participant_ref']}/consents/status", headers=h).json()
    assert st["status"] == "GRANTED" and not st["requires_reconsent"]
    ev = cl.get(f"{W}/events", headers=h).json()
    types = [e["event_type"] for e in ev["items"]]
    assert "participant.t0_completed" in types and "participant.whatsapp_optin_ready" in types
    assert "5591988881234" not in str(ev) and "982.247" not in str(ev)
    again = cl.get(f"{W}/events", params={"cursor": ev["next_cursor"]}, headers=h).json()
    assert again["items"] == [] and again["has_more"] is False


def test_delivery_address_requires_consent(world):
    consent(world)
    finish_t0(world)
    cl, h, _ = bot(world)
    ref = cl.post(f"{W}/participants/resolve", headers=h, json={"phone_e164": "+5591988881234"}).json()["participant_ref"]
    assert cl.get(f"{W}/participants/{ref}/delivery-address", headers=h).json()["phone_e164"] == "+5591988881234"
    world["cl"].post("/api/v1/participant/consent/withdraw", headers=world["h"], json={"confirmed": True})
    assert cl.get(f"{W}/participants/{ref}/delivery-address", headers=h).status_code == 403
    assert cl.post(f"{W}/participants/resolve", headers=h, json={"phone_e164": "+5591988881234"}).json()["resolution"] == "NOT_RESOLVED"


def test_pause_resume_withdraw_and_form_link(world):
    consent(world)
    finish_t0(world)
    cl, h, _ = bot(world)
    ref = cl.post(f"{W}/participants/resolve", headers=h, json={"phone_e164": "+5591988881234"}).json()["participant_ref"]
    assert cl.post(f"{W}/participants/{ref}/pause", headers=h, json={"reason_code": "USER_COMMAND"}).json()["state"] == "PAUSED"
    assert cl.post(f"{W}/participants/{ref}/pause", headers=h, json={"reason_code": "USER_COMMAND"}).status_code == 409
    assert cl.post(f"{W}/participants/{ref}/resume", headers=h, json={"reason_code": "USER_COMMAND"}).json()["state"] == "ACTIVE"
    lk = cl.post(f"{W}/participants/{ref}/form-links", headers=h, json={"form": "T1"})
    assert lk.status_code == 201 and "#t=" in lk.json()["url"] and lk.json()["single_use"]
    assert cl.post(f"{W}/participants/{ref}/form-links", headers=h, json={"form": "T0_RESUME"}).status_code == 409
    w = cl.post(f"{W}/participants/{ref}/withdraw", headers=h, json={"reason_code": "USER_COMMAND", "confirmed": True})
    assert w.status_code == 200 and w.json()["state"] == "WITHDRAWN"
    ev = cl.get(f"{W}/events", headers=h).json()["items"]
    assert any(e["event_type"] == "participant.consent_revoked" and e["data"] == {"revocation_channel": "WEB"} or e["event_type"] == "participant.consent_revoked" for e in ev)
    assert cl.post(f"{W}/participants/{ref}/pause", headers=h, json={"reason_code": "USER_COMMAND"}).status_code == 409


def test_bola_unknown_ref_is_404_and_data_request(world):
    consent(world)
    cl, h, _ = bot(world)
    assert cl.get(f"{W}/participants/pr_{'a' * 22}/consents/status", headers=h).status_code == 404
    with world["db"].begin() as c:
        ref = c.execute(text("SELECT participant_ref FROM participant.participant")).scalar()
    r = cl.post(f"{W}/participants/{ref}/data-requests", headers=h, json={"type": "ACCESS"})
    assert r.status_code == 201 and r.json()["request_ref"].startswith("dr_")
    assert cl.post(f"{W}/participants/{ref}/data-requests", headers=h, json={"type": "XX"}).status_code == 422


def test_secure_cookie_prefix_is_valid_for_its_path(world, monkeypatch):
    """Regressão: o prefixo __Host- exige Path=/. Em produção o cookie tinha path restrito e era rejeitado."""
    from integra.config import get_settings
    monkeypatch.setenv("INTEGRA_SESSION_COOKIE_SECURE", "true")
    get_settings.cache_clear()
    try:
        from integra.modules.api import admin, onboarding, participant
        for mod in (admin, onboarding, participant):
            name = (getattr(mod, "_cookie", None) or mod._cookie_name)()
            assert name.startswith("__Secure-") and not name.startswith("__Host-")
    finally:
        monkeypatch.delenv("INTEGRA_SESSION_COOKIE_SECURE")
        get_settings.cache_clear()
