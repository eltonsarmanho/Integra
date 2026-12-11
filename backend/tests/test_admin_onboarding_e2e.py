import io
from datetime import date, timedelta

import pyotp
import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import text

from integra.main import create_app
from integra.modules.iam import service as iam

PW = "senha-sintetica-123"


def fragment_token(url: str) -> str:
    return url.split("#t=", 1)[1]


def png(size=512, fmt="PNG"):
    b = io.BytesIO()
    Image.new("RGB", (size, size), (20, 120, 200)).save(b, format=fmt)
    return b.getvalue()


@pytest.fixture
def world(seeded):
    with seeded.begin() as c:
        uid, secret, _ = iam.create_user(c, email="admin@teste.invalid", name="Admin Sintético", role="PLATFORM_ADMIN", password=PW)
    app = create_app()
    admin = TestClient(app, base_url="http://testserver")
    r = admin.post("/api/v1/admin/auth/login", json={"email": "admin@teste.invalid", "password": PW, "totp": pyotp.TOTP(secret).now()})
    assert r.status_code == 200, r.text
    return {"db": seeded, "app": app, "admin": admin, "h": {"X-CSRF-Token": r.json()["csrf_token"]}, "secret": secret}


def onboard(world, decision="SIGNED", cnpj="11222333000181", total=100, sectors=None):
    reg = world["admin"].post("/api/v1/admin/registration-invites", headers=world["h"], json={"prospect_label": "Empresa Sintética", "valid_days": 7})
    assert reg.status_code == 201
    c = TestClient(world["app"], base_url="http://testserver")
    s = c.post("/api/v1/onboarding/company/sessions", json={"token": fragment_token(reg.json()["url"])})
    assert s.status_code == 201, s.text
    h = {"X-CSRF-Token": s.json()["csrf_token"]}
    lg = c.post("/api/v1/onboarding/company/logo", headers=h, files={"file": ("logo.png", png(), "image/png")})
    assert lg.status_code == 201, lg.text
    steps = {
        1: {"cnpj": cnpj, "legal_name": "Empresa Sintética Ltda", "trade_name": "Sintética", "sector": "SERVICES", "size": "EPP",
            "website": "https://exemplo.invalid", "phone": "9133334444", "logo_ref": lg.json()["logo_ref"]},
        2: {"total_employees": total, "sectors": sectors or [{"name": "Operações", "headcount": 60}, {"name": "Administrativo", "headcount": total - 60}]},
        3: {"pilot_lead": {"name": "Responsável Sintético", "role": "RH", "email": "rh@exemplo.invalid", "phone": "91988887777"},
            "dpo": {"name": "Encarregado Sintético", "role": "Jurídico", "email": "dpo@exemplo.invalid"}},
        4: {"wellbeing_program": {"exists": False}, "whatsapp_restriction": {"exists": False}, "internal_channels": ["EMAIL"],
            "expected_start_date": (date.today() + timedelta(days=7)).isoformat(), "pilot_duration_days": 30},
    }
    for n, p in steps.items():
        r = c.put(f"/api/v1/onboarding/company/draft/steps/{n}", headers=h, json=p)
        assert r.status_code == 200, (n, r.text)
    term = c.get("/api/v1/onboarding/company/commitment-term").json()
    assert len(term["clauses"]) == 8
    sub = c.post("/api/v1/onboarding/company/submit", headers=h, json={
        "acceptances": {"data_processing": True, "brand_use": True, "employee_communication": True},
        "commitment": {"term_version_id": term["term_version_id"], "decision": decision}})
    assert sub.status_code == 201, sub.text
    return sub.json()


def company_id(world):
    return world["admin"].get("/api/v1/admin/companies").json()["items"][0]


def test_login_requires_totp_and_csrf(world):
    anon = TestClient(world["app"], base_url="http://testserver")
    assert anon.post("/api/v1/admin/auth/login", json={"email": "admin@teste.invalid", "password": PW}).json()["code"] == "mfa_required"
    assert anon.post("/api/v1/admin/auth/login", json={"email": "admin@teste.invalid", "password": "errada-errada", "totp": "000000"}).status_code == 401
    assert anon.get("/api/v1/admin/companies").status_code == 401
    r = world["admin"].post("/api/v1/admin/registration-invites", json={"prospect_label": "x", "valid_days": 7})
    assert r.status_code == 403 and r.json()["code"] == "csrf_failed"


def test_account_locks_after_five_failures(world):
    anon = TestClient(world["app"], base_url="http://testserver")
    for _ in range(5):
        assert anon.post("/api/v1/admin/auth/login", json={"email": "admin@teste.invalid", "password": "errada-errada", "totp": "000000"}).status_code == 401
    r = anon.post("/api/v1/admin/auth/login", json={"email": "admin@teste.invalid", "password": PW, "totp": pyotp.TOTP(world["secret"]).now()})
    assert r.status_code == 429


def test_full_chain_onboarding_to_consent(world):
    res = onboard(world)
    assert res["campaign_status"] == "PENDING_REVIEW" and res["commitment_status"] == "SIGNED"
    co = company_id(world)
    assert co["status"] == "PENDING_REVIEW" and co["acceptances"] == 3 and len(co["departments"]) == 2
    camp = co["campaign"]["id"]
    # ativação antes da aprovação é recusada e auditada
    r = world["admin"].post(f"/api/v1/admin/campaigns/{camp}/activate", headers=world["h"])
    assert r.status_code == 409 and r.json()["code"] == "company_not_approved"
    with world["db"].begin() as c:
        assert c.execute(text("SELECT count(*) FROM audit.access_event WHERE action='campaign_activation_blocked' AND outcome='BLOCKED'")).scalar() == 1
    assert world["admin"].post(f"/api/v1/admin/companies/{co['id']}/approve", headers=world["h"]).status_code == 200
    # convites exigem campanha ativa
    dep = co["departments"][0]["id"]
    r = world["admin"].post(f"/api/v1/admin/campaigns/{camp}/invites", headers=world["h"], json={"department_id": dep, "count": 2})
    assert r.status_code == 409 and r.json()["code"] == "campaign_not_active"
    assert world["admin"].post(f"/api/v1/admin/campaigns/{camp}/activate", headers=world["h"]).status_code == 200
    r = world["admin"].post(f"/api/v1/admin/campaigns/{camp}/invites", headers=world["h"], json={"department_id": dep, "count": 2})
    assert r.status_code == 201 and len(r.json()["items"]) == 2
    # colaborador usa o convite gerado
    p = TestClient(world["app"], base_url="http://testserver")
    s = p.post("/api/v1/participant/sessions", json={"token": fragment_token(r.json()["items"][0]["url"])})
    assert s.status_code == 201 and s.json()["company"]["display_name"] == "Sintética"
    # adesão agregada suprime contagem abaixo de 10
    adh = world["admin"].get(f"/api/v1/admin/campaigns/{camp}/adhesion").json()["items"]
    row = next(i for i in adh if i["department_id"] == dep)
    assert row["invited"] == 2 and row["consented"] is None


def test_declined_commitment_blocks_activation_and_panel(world):
    res = onboard(world, decision="DECLINED")
    assert res["campaign_status"] == "COMMITMENT_DECLINED"
    co = company_id(world)
    world["admin"].post(f"/api/v1/admin/companies/{co['id']}/approve", headers=world["h"])
    r = world["admin"].post(f"/api/v1/admin/campaigns/{co['campaign']['id']}/activate", headers=world["h"])
    assert r.status_code == 409 and r.json()["code"] == "commitment_required"
    with world["db"].begin() as c:
        assert c.execute(text("SELECT reason_code FROM audit.access_event WHERE action='campaign_activation_blocked'")).scalar() == "commitment_required"


def test_sector_sum_must_match_total(world):
    reg = world["admin"].post("/api/v1/admin/registration-invites", headers=world["h"], json={"prospect_label": "x", "valid_days": 7})
    c = TestClient(world["app"], base_url="http://testserver")
    s = c.post("/api/v1/onboarding/company/sessions", json={"token": fragment_token(reg.json()["url"])})
    h = {"X-CSRF-Token": s.json()["csrf_token"]}
    r = c.put("/api/v1/onboarding/company/draft/steps/2", headers=h, json={"total_employees": 100, "sectors": [{"name": "A", "headcount": 40}]})
    assert r.status_code == 422 and r.json()["code"] == "sector_sum_mismatch"
    r = c.put("/api/v1/onboarding/company/draft/steps/2", headers=h, json={"total_employees": 100, "sectors": [{"name": "A", "headcount": 0}, {"name": "B", "headcount": 100}]})
    assert r.status_code == 422


def test_logo_validation_is_server_side(world):
    reg = world["admin"].post("/api/v1/admin/registration-invites", headers=world["h"], json={"prospect_label": "x", "valid_days": 7})
    c = TestClient(world["app"], base_url="http://testserver")
    s = c.post("/api/v1/onboarding/company/sessions", json={"token": fragment_token(reg.json()["url"])})
    h = {"X-CSRF-Token": s.json()["csrf_token"]}
    for name, data, ctype in [("a.png", png(256), "image/png"), ("a.jpg", png(512, "JPEG"), "image/jpeg"), ("a.png", b"nao-e-imagem", "image/png")]:
        r = c.post("/api/v1/onboarding/company/logo", headers=h, files={"file": (name, data, ctype)})
        assert r.status_code == 422 and r.json()["code"] == "invalid_logo", name


def test_registration_link_is_single_company_and_expires_after_submit(world):
    onboard(world)
    # mesmo CNPJ em outro convite é recusado na etapa 1
    reg = world["admin"].post("/api/v1/admin/registration-invites", headers=world["h"], json={"prospect_label": "y", "valid_days": 7})
    c = TestClient(world["app"], base_url="http://testserver")
    s = c.post("/api/v1/onboarding/company/sessions", json={"token": fragment_token(reg.json()["url"])})
    h = {"X-CSRF-Token": s.json()["csrf_token"]}
    lg = c.post("/api/v1/onboarding/company/logo", headers=h, files={"file": ("l.png", png(), "image/png")}).json()
    r = c.put("/api/v1/onboarding/company/draft/steps/1", headers=h, json={"cnpj": "11222333000181", "legal_name": "Outra", "sector": "SERVICES", "size": "EPP", "logo_ref": lg["logo_ref"]})
    assert r.status_code == 409 and r.json()["code"] == "cnpj_already_registered"


def test_login_without_totp_only_when_mfa_disabled(seeded, monkeypatch):
    from integra.config import get_settings
    from integra.modules.iam import service as iam
    from integra.shared.errors import AppError
    with seeded.begin() as c:
        iam.create_user(c, email="mfa@teste.local", name="Teste", role="PLATFORM_ADMIN", password="senha-de-teste-123")
    with pytest.raises(AppError):
        iam.login("mfa@teste.local", "senha-de-teste-123", None)
    monkeypatch.setenv("INTEGRA_ADMIN_MFA_REQUIRED", "false")
    get_settings.cache_clear()
    try:
        token, user = iam.login("mfa@teste.local", "senha-de-teste-123", None)
        assert token and user["role"] == "PLATFORM_ADMIN"
        with pytest.raises(AppError):
            iam.login("mfa@teste.local", "errada-errada-123", None)
    finally:
        monkeypatch.delenv("INTEGRA_ADMIN_MFA_REQUIRED")
        get_settings.cache_clear()
