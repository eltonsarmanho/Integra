"""Erros de domínio e resposta RFC 9457 (application/problem+json)."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

PROBLEM = "application/problem+json"


class AppError(Exception):
    status = 400
    code = "bad_request"
    title = "Requisição inválida"

    def __init__(self, detail: str | None = None, **extra: object) -> None:
        super().__init__(detail or self.title)
        self.detail = detail or self.title
        if "code" in extra:
            self.code = str(extra.pop("code"))
        self.extra = extra


class NotFound(AppError):
    status, code, title = 404, "not_found", "Recurso não encontrado"


class Unauthorized(AppError):
    status, code, title = 401, "unauthorized", "Não autenticado"


class Forbidden(AppError):
    status, code, title = 403, "forbidden", "Acesso negado"


class Conflict(AppError):
    status, code, title = 409, "conflict", "Conflito de estado"


class Gone(AppError):
    status, code, title = 410, "gone", "Recurso expirado"


class Unprocessable(AppError):
    status, code, title = 422, "unprocessable", "Dados inválidos"


class TooManyRequests(AppError):
    status, code, title = 429, "rate_limited", "Muitas tentativas"


def problem(status: int, code: str, title: str, detail: str | None = None, **extra: object):
    body = {"type": f"https://integra.example/problems/{code}", "title": title,
            "status": status, "code": code}
    if detail:
        body["detail"] = detail
    body.update(extra)
    return JSONResponse(body, status_code=status, media_type=PROBLEM)


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app_error(_: Request, exc: AppError):
        return problem(exc.status, exc.code, exc.title, exc.detail, **exc.extra)

    @app.exception_handler(StarletteHTTPException)
    async def _http(_: Request, exc: StarletteHTTPException):
        code = {404: "not_found", 405: "method_not_allowed"}.get(exc.status_code, "http_error")
        return problem(exc.status_code, code, "Erro HTTP")

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError):
        # nunca devolve o valor recebido (pode conter dado pessoal)
        errs = [{"field": ".".join(str(p) for p in e["loc"][1:]), "type": e["type"]}
                for e in exc.errors()]
        return problem(422, "validation_error", "Dados inválidos", errors=errs)

    @app.exception_handler(Exception)
    async def _unhandled(_: Request, __: Exception):
        return problem(500, "internal_error", "Erro interno")
