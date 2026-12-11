"""Superfície web do participante: /api/v1/participant/* (ADR-0011)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from integra.config import get_settings
from integra.db import tx
from integra.modules.assessments import service as assess
from integra.modules.audit import service as audit
from integra.modules.campaigns import links
from integra.modules.privacy import consent
from integra.shared.errors import Conflict, Forbidden, Unprocessable

router = APIRouter(prefix="/api/v1/participant", tags=["participant"])


def _cookie_name() -> str:
    return "__Secure-integra_part" if get_settings().session_cookie_secure else "integra_part"


def link_ctx(request: Request) -> links.LinkContext:
    ctx = links.load_context(request.cookies.get(_cookie_name()))
    if request.method not in ("GET", "HEAD", "OPTIONS") and not links.verify_csrf(
            ctx.session_token, request.headers.get("x-csrf-token")):
        raise Forbidden("Token CSRF ausente ou inválido.", code="csrf_failed")
    return ctx


Ctx = Annotated[links.LinkContext, Depends(link_ctx)]


class SessionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    token: str = Field(min_length=20, max_length=200)
    cpf: str | None = Field(default=None, max_length=20)


class StepViewedIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    notice_version_id: str


class AcceptancesIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    terms: bool
    voluntariness: bool
    whatsapp_contact: bool


class GrantIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    notice_version_id: str
    cpf: str = Field(max_length=20)
    acceptances: AcceptancesIn


class ConfirmIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    confirmed: bool


@router.post("/sessions", status_code=201)
def create_session(body: SessionIn, response: Response):
    token, info = links.exchange_token(body.token, body.cpf)
    s = get_settings()
    response.set_cookie(_cookie_name(), token, httponly=True, secure=s.session_cookie_secure, samesite="strict",
                        path="/api/v1/participant", max_age=s.link_session_minutes * 60)
    with tx(info["tenant_id"]) as conn:
        state = consent.consent_state(conn, info["participant_id"])
        masked = None
        if info["participant_id"]:
            masked = consent.receipt_dict(conn, info["participant_id"])["cpf_masked"] if state != "NOT_GRANTED" else None
    camp = info["campaign"]
    return {"csrf_token": links.csrf_for(token), "expires_at": info["expires_at"].isoformat(),
            "form": "CONSENT_AND_T0",
            "company": {"display_name": info["company"], "logo_url": None},
            "campaign": {"campaign_ref": str(camp["id"]), "start_date": camp["start_date"].isoformat() if camp["start_date"] else None,
                         "end_date": camp["end_date"].isoformat() if camp["end_date"] else None},
            "consent": {"state": state, "cpf_masked": masked},
            "assessments": {"t0": "NOT_STARTED", "t1": "NOT_AVAILABLE"}}


@router.get("/consent/notice")
def get_notice(ctx: Ctx):
    with tx(ctx.tenant_id) as conn:
        return consent.published_notice(conn)


@router.post("/consent/steps/{step}/viewed", status_code=204)
def step_viewed(step: int, body: StepViewedIn, ctx: Ctx):
    if not 1 <= step <= 20:
        raise Unprocessable("Etapa inválida.", code="invalid_step")
    with tx(ctx.tenant_id) as conn:
        consent.record_step_viewed(conn, ctx, body.notice_version_id, step)
    return Response(status_code=204)


@router.post("/consent", status_code=201)
def grant_consent(body: GrantIn, ctx: Ctx):
    with tx(ctx.tenant_id) as conn:
        return consent.grant(conn, ctx, body.notice_version_id, body.cpf, body.acceptances.model_dump())


def _bound(ctx: links.LinkContext) -> links.LinkContext:
    """Recarrega o vínculo participante da sessão (pode ter sido criado depois da abertura)."""
    if ctx.participant_id is None:
        with tx(ctx.tenant_id) as conn:
            from sqlalchemy import text
            ctx.participant_id = conn.execute(text("SELECT participant_id FROM campaign.link_session WHERE id=:s"),
                                              {"s": ctx.session_id}).scalar()
    return ctx


@router.get("/consent/receipt")
def get_receipt(ctx: Ctx):
    ctx = _bound(ctx)
    with tx(ctx.tenant_id) as conn:
        return consent.receipt_dict(conn, ctx.participant_id) if ctx.participant_id else consent.receipt_dict(conn, None)


@router.post("/consent/withdraw")
def withdraw(body: ConfirmIn, ctx: Ctx):
    if not body.confirmed:
        raise Unprocessable("Confirmação necessária.", code="confirmation_required")
    ctx = _bound(ctx)
    with tx(ctx.tenant_id) as conn:
        return consent.withdraw(conn, ctx)


@router.get("/access-history")
def access_history(ctx: Ctx):
    ctx = _bound(ctx)
    with tx(ctx.tenant_id) as conn:
        items = audit.participant_history(conn, ctx.participant_id) if ctx.participant_id else []
    return {"items": items, "next_cursor": None, "has_more": False}


class ModuleIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    catalog_version: str
    answers: list[dict] = Field(min_length=1, max_length=40)


@router.get("/assessments/current")
def assessment_current(ctx: Ctx):
    ctx = _bound(ctx)
    with tx(ctx.tenant_id) as conn:
        return assess.current(conn, ctx)


@router.put("/assessments/{assessment_ref}/modules/{module_code}")
def assessment_module(assessment_ref: str, module_code: str, body: ModuleIn, ctx: Ctx):
    ctx = _bound(ctx)
    ineligible = False
    with tx(ctx.tenant_id) as conn:
        res = assess.save_module(conn, ctx, assessment_ref, module_code, body.catalog_version, body.answers)
        if res.get("ineligible"):
            ineligible = True
            assess.end_ineligible(conn, ctx)
    if ineligible:
        raise Conflict("Esta pesquisa é destinada a pessoas com 18 anos ou mais.", code="ineligible_age")
    return res


@router.post("/assessments/{assessment_ref}/restart")
def assessment_restart(assessment_ref: str, body: ConfirmIn, ctx: Ctx):
    if not body.confirmed:
        raise Unprocessable("Confirmação necessária.", code="confirmation_required")
    ctx = _bound(ctx)
    with tx(ctx.tenant_id) as conn:
        return assess.restart(conn, ctx, assessment_ref)


@router.post("/assessments/{assessment_ref}/complete")
def assessment_complete(assessment_ref: str, body: ConfirmIn, ctx: Ctx):
    if not body.confirmed:
        raise Unprocessable("Confirmação necessária.", code="confirmation_required")
    ctx = _bound(ctx)
    with tx(ctx.tenant_id) as conn:
        return assess.complete(conn, ctx, assessment_ref)
