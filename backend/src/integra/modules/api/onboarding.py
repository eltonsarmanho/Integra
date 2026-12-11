"""Superfície do cadastro da empresa: /api/v1/onboarding/company/* (ADR-0011)."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, File, Request, Response, UploadFile
from pydantic import BaseModel, ConfigDict

from integra.config import get_settings
from integra.modules.organizations import onboarding as ob
from integra.shared.errors import Forbidden, NotFound

router = APIRouter(prefix="/api/v1/onboarding/company", tags=["onboarding"])


def _cookie() -> str:
    return "__Secure-integra_onb" if get_settings().session_cookie_secure else "integra_onb"


def onb_ctx(request: Request) -> ob.OnbCtx:
    ctx = ob.load_ctx(request.cookies.get(_cookie()))
    if request.method not in ("GET", "HEAD", "OPTIONS") and not ob.verify_csrf(ctx.session_token, request.headers.get("x-csrf-token")):
        raise Forbidden("Token CSRF ausente ou inválido.", code="csrf_failed")
    return ctx


Ctx = Annotated[ob.OnbCtx, Depends(onb_ctx)]


class TokenIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    token: str


class SubmitIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    acceptances: dict[str, bool]
    commitment: dict[str, Any]


@router.post("/sessions", status_code=201)
def create_session(body: TokenIn, response: Response):
    token, info = ob.exchange(body.token)
    s = get_settings()
    response.set_cookie(_cookie(), token, httponly=True, secure=s.session_cookie_secure, samesite="strict",
                        path="/api/v1/onboarding", max_age=ob.SESSION_MINUTES * 60)
    return {"csrf_token": ob.csrf_for(token), "expires_at": info["expires_at"].isoformat(),
            "draft_expires_at": info["draft_expires_at"].isoformat()}


@router.get("/draft")
def get_draft(ctx: Ctx):
    return ob.get_draft(ctx)


@router.put("/draft/steps/{step}")
def put_step(step: int, payload: dict[str, Any], ctx: Ctx):
    return ob.save_step(ctx, step, payload)


@router.get("/cnpj-lookup/{cnpj}")
def cnpj_lookup(cnpj: str, ctx: Ctx):
    # consulta real a base cadastral é decisão pendente: sem provedor, a rota não inventa dados
    raise NotFound("Consulta automática de CNPJ indisponível. Preencha os dados manualmente.", code="lookup_unavailable")


@router.post("/logo", status_code=201)
async def upload_logo(ctx: Ctx, file: UploadFile = File(...)):
    raw = await file.read(ob.MAX_LOGO_BYTES + 1)
    return ob.save_logo(ctx, raw)


@router.get("/commitment-term")
def term(ctx: Ctx):
    return ob.get_commitment_term(ctx)


@router.post("/submit", status_code=201)
def submit(body: SubmitIn, ctx: Ctx):
    return ob.submit(ctx, body.acceptances, body.commitment)
