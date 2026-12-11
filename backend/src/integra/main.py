from fastapi import FastAPI, Request

from integra.modules.api import admin, integration, onboarding, participant
from integra.shared.errors import install_error_handlers

CSP = ("default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; "
       "frame-ancestors 'none'; base-uri 'none'; form-action 'self'")


def create_app(*, testing: bool = False) -> FastAPI:
    app = FastAPI(title="INTEGRA Sono API", version="0.2.0", docs_url=None, redoc_url=None,
                  openapi_url="/api/v1/openapi.json")
    install_error_handlers(app)

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        resp = await call_next(request)
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["Referrer-Policy"] = "no-referrer"
        resp.headers["Content-Security-Policy"] = CSP
        resp.headers["Cache-Control"] = "no-store"
        return resp

    app.include_router(participant.router)
    app.include_router(admin.router)
    app.include_router(onboarding.router)
    app.include_router(integration.router)

    @app.get("/healthz", include_in_schema=False)
    def healthz():
        return {"status": "ok"}

    return app
