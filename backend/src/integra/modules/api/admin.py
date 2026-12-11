"""Superfície administrativa: /api/v1/admin/* (cookie HttpOnly + CSRF + MFA, ADR-0007)."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from integra.config import get_settings
from integra.db import tx
from integra.modules.audit import service as audit
from integra.modules.campaigns import admin_service as svc
from integra.modules.iam import service as iam
from integra.shared.errors import Conflict, Forbidden

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])
ADMIN_ROLES = ("PLATFORM_ADMIN",)


def _cookie() -> str:
    return "__Secure-integra_admin" if get_settings().session_cookie_secure else "integra_admin"


def admin_ctx(request: Request) -> iam.AdminCtx:
    ctx = iam.load_admin(request.cookies.get(_cookie()))
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        import hmac
        sent = request.headers.get("x-csrf-token") or ""
        if not hmac.compare_digest(iam.csrf_for(ctx.session_token), sent):
            raise Forbidden("Token CSRF ausente ou inválido.", code="csrf_failed")
    return ctx


Admin = Annotated[iam.AdminCtx, Depends(admin_ctx)]


class LoginIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str = Field(max_length=254)
    password: str = Field(max_length=200)
    totp: str | None = Field(default=None, max_length=10)


class RegInviteIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    prospect_label: str = Field(min_length=1, max_length=120)
    valid_days: int = 14


class InvitesIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    department_id: str
    count: int = Field(ge=1, le=200)
    channel: Literal["WEB_LINK", "QR_CODE"] = "WEB_LINK"


@router.post("/auth/login")
def login(body: LoginIn, response: Response):
    token, user = iam.login(body.email, body.password, body.totp)
    s = get_settings()
    response.set_cookie(_cookie(), token, httponly=True, secure=s.session_cookie_secure, samesite="strict",
                        path="/api/v1/admin", max_age=int(iam.ABSOLUTE.total_seconds()))
    return {"csrf_token": iam.csrf_for(token), "user": user}


@router.post("/auth/logout", status_code=204)
def logout(request: Request, ctx: Admin):
    iam.logout(ctx.session_token)
    r = Response(status_code=204)
    r.delete_cookie(_cookie(), path="/api/v1/admin")
    return r


@router.get("/me")
def me(ctx: Admin):
    return {"display_name": ctx.display_name, "role": ctx.role}


@router.post("/registration-invites", status_code=201)
def reg_invite(body: RegInviteIn, ctx: Admin):
    iam.require_role(ctx, *ADMIN_ROLES)
    with tx(scope="platform") as conn:
        return svc.issue_registration_invite(conn, ctx.user_id, body.prospect_label, body.valid_days)


@router.get("/companies")
def companies(ctx: Admin):
    iam.require_role(ctx, *ADMIN_ROLES)
    with tx(scope="platform") as conn:
        return {"items": svc.list_companies(conn)}


@router.post("/companies/{company_id}/approve")
def approve(company_id: str, ctx: Admin):
    iam.require_role(ctx, *ADMIN_ROLES)
    with tx(company_id, scope="platform") as conn:
        return svc.approve_company(conn, ctx.user_id, company_id)


def _tenant_of_campaign(campaign_id: str) -> str:
    from sqlalchemy import text

    from integra.shared.errors import NotFound
    with tx(scope="platform") as conn:
        t = conn.execute(text("SELECT tenant_id FROM campaign.campaign WHERE id=:c"), {"c": campaign_id}).scalar()
    if t is None:
        raise NotFound("Campanha não encontrada.")
    return str(t)


@router.post("/campaigns/{campaign_id}/activate")
def activate(campaign_id: str, ctx: Admin):
    iam.require_role(ctx, *ADMIN_ROLES)
    tenant = _tenant_of_campaign(campaign_id)
    err: Conflict | None = None
    result = None
    with tx(tenant, scope="platform") as conn:
        try:
            result = svc.activate_campaign(conn, ctx.user_id, tenant, campaign_id)
        except Conflict as e:
            err = e
    if err is not None:
        with tx(tenant, scope="platform") as conn:
            audit.record(conn, actor_kind="ADMIN", actor_ref=str(ctx.user_id), action="campaign_activation_blocked",
                         outcome="BLOCKED", tenant_id=tenant, campaign_id=campaign_id, reason_code=err.code)
        raise err
    return result


@router.post("/campaigns/{campaign_id}/invites", status_code=201)
def invites(campaign_id: str, body: InvitesIn, ctx: Admin):
    iam.require_role(ctx, *ADMIN_ROLES)
    tenant = _tenant_of_campaign(campaign_id)
    with tx(tenant, scope="platform") as conn:
        return {"items": svc.issue_participant_invites(conn, ctx.user_id, tenant, campaign_id, body.department_id, body.count, body.channel)}


@router.get("/campaigns/{campaign_id}/adhesion")
def adhesion(campaign_id: str, ctx: Admin):
    iam.require_role(ctx, *ADMIN_ROLES)
    tenant = _tenant_of_campaign(campaign_id)
    with tx(tenant, scope="platform") as conn:
        return {"items": svc.adhesion(conn, campaign_id)}
