"""Identidade administrativa: senha (argon2id), TOTP obrigatório, sessão em cookie HttpOnly e CSRF."""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import pyotp
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from sqlalchemy import text

from integra.config import get_settings, load_vault
from integra.db import tx
from integra.modules.audit import service as audit
from integra.shared.errors import AppError, Forbidden, TooManyRequests, Unauthorized
from integra.shared.tokens import generate_token, hash_token

_ph = PasswordHasher()
IDLE = timedelta(minutes=30)
ABSOLUTE = timedelta(hours=8)
MAX_FAILURES = 5
LOCK = timedelta(minutes=15)


class MfaRequired(Unauthorized):
    code = "mfa_required"
    title = "Código de verificação necessário"


class InvalidCredentials(Unauthorized):
    code = "invalid_credentials"
    title = "Credenciais inválidas"


@dataclass
class AdminCtx:
    user_id: uuid.UUID
    role: str
    display_name: str
    session_token: str


def create_user(conn, *, email: str, name: str, role: str, password: str) -> tuple[uuid.UUID, str, str]:
    """Cria usuário com MFA já provisionado. Devolve (id, segredo TOTP, URI de provisionamento)."""
    if len(password) < 12:
        raise AppError("A senha deve ter ao menos 12 caracteres.", code="weak_password")
    uid = uuid.uuid4()
    secret = pyotp.random_base32()
    ct = load_vault().encrypt(secret, aad=str(uid).encode())
    conn.execute(text(
        "INSERT INTO iam.user_account(id,email,display_name,role_code,password_hash,mfa_secret_ct,mfa_enrolled_at) "
        "VALUES (:i,:e,:n,:r,:h,:c,now())"),
        {"i": uid, "e": email.strip().lower(), "n": name, "r": role, "h": _ph.hash(password), "c": ct})
    return uid, secret, pyotp.TOTP(secret).provisioning_uri(name=email, issuer_name="INTEGRA Sono")


def login(email: str, password: str, totp: str | None) -> tuple[str, dict]:
    # Desvio TEMPORÁRIO de homologação (INTEGRA_ADMIN_MFA_REQUIRED=false). Em produção real deve ser true.
    mfa_required = get_settings().admin_mfa_required
    with tx(scope="platform") as conn:
        u = conn.execute(text("SELECT * FROM iam.user_account WHERE lower(email)=lower(:e) AND active"),
                         {"e": email.strip()}).mappings().first()
        now = datetime.now(UTC)
        if u is None:
            raise InvalidCredentials("E-mail ou senha incorretos.")
        if u["locked_until"] and u["locked_until"] > now:
            raise TooManyRequests("Conta temporariamente bloqueada. Tente mais tarde.")
        ok = False
        try:
            ok = _ph.verify(u["password_hash"], password)
        except VerifyMismatchError:
            ok = False
        if ok:
            if mfa_required:
                if not totp:
                    raise MfaRequired("Informe o código do aplicativo autenticador.")
                secret = load_vault().decrypt(bytes(u["mfa_secret_ct"]), aad=str(u["id"]).encode())
                ok = pyotp.TOTP(secret).verify(totp.strip(), valid_window=1)
        failed = False
        if not ok:
            fails = u["failed_logins"] + 1
            conn.execute(text("UPDATE iam.user_account SET failed_logins=:f, locked_until=:l WHERE id=:i"),
                         {"f": 0 if fails >= MAX_FAILURES else fails, "l": now + LOCK if fails >= MAX_FAILURES else None, "i": u["id"]})
            audit.record(conn, actor_kind="ADMIN", actor_ref=str(u["id"]), action="login", outcome="BLOCKED", reason_code="BAD_CREDENTIALS")
            failed = True
    if failed:
        _fail()
    with tx(scope="platform") as conn:
        conn.execute(text("UPDATE iam.user_account SET failed_logins=0, locked_until=NULL WHERE id=:i"), {"i": u["id"]})
        token = generate_token()
        conn.execute(text(
            "INSERT INTO iam.session(id,user_id,token_sha256,csrf_sha256,mfa_verified,idle_expires_at,absolute_expires_at) "
            "VALUES (:i,:u,:h,:c,:mfa,:idle,:abs)"),
            {"i": uuid.uuid4(), "u": u["id"], "h": hash_token(token), "c": hash_token(csrf_for(token)), "mfa": mfa_required,
             "idle": now + IDLE, "abs": now + ABSOLUTE})
        audit.record(conn, actor_kind="ADMIN", actor_ref=str(u["id"]), action="login")
    return token, {"display_name": u["display_name"], "role": u["role_code"]}


def _fail():
    raise InvalidCredentials("E-mail, senha ou código incorretos.")


def csrf_for(token: str) -> str:
    return load_vault().mac("csrf-admin", token)


def load_admin(token: str | None) -> AdminCtx:
    if not token:
        raise Unauthorized("Sessão ausente.")
    with tx(scope="platform") as conn:
        r = conn.execute(text(
            "SELECT s.id, s.idle_expires_at, s.absolute_expires_at, s.revoked_at, u.id AS uid, u.role_code, u.display_name, u.active "
            "FROM iam.session s JOIN iam.user_account u ON u.id=s.user_id WHERE s.token_sha256=:h"),
            {"h": hash_token(token)}).mappings().first()
        now = datetime.now(UTC)
        if r is None or r["revoked_at"] or not r["active"] or r["idle_expires_at"] <= now or r["absolute_expires_at"] <= now:
            raise Unauthorized("Sessão expirada.")
        conn.execute(text("UPDATE iam.session SET idle_expires_at=LEAST(:n, absolute_expires_at) WHERE id=:i"),
                     {"n": now + IDLE, "i": r["id"]})
    return AdminCtx(r["uid"], r["role_code"], r["display_name"], token)


def logout(token: str) -> None:
    with tx(scope="platform") as conn:
        conn.execute(text("UPDATE iam.session SET revoked_at=now() WHERE token_sha256=:h"), {"h": hash_token(token)})


def require_role(ctx: AdminCtx, *roles: str) -> None:
    if ctx.role not in roles:
        raise Forbidden("Perfil sem permissão para esta ação.")


# ===== clientes de serviço (bot WhatsApp, ADR-0004) =====
TOKEN_TTL = 600
ALL_WA_SCOPES = ["wa.participants.resolve", "wa.participants.read", "wa.consents.write", "wa.forms.links", "wa.interactions.write",
                 "wa.contacts.read", "wa.data_requests.write"]


def create_service_client(conn, client_id: str, scopes: list[str], environment: str = "sandbox") -> str:
    secret = generate_token()
    conn.execute(text("INSERT INTO iam.service_client(id,client_id,secret_hash,scopes,environment) VALUES (:i,:c,:h,:s,:e)"),
                 {"i": uuid.uuid4(), "c": client_id, "h": _ph.hash(secret), "s": scopes, "e": environment})
    return secret


def issue_service_token(client_id: str, secret: str, scope: str | None) -> dict:
    with tx(scope="platform") as conn:
        c = conn.execute(text("SELECT id, secret_hash, scopes FROM iam.service_client WHERE client_id=:c AND active"), {"c": client_id}).mappings().first()
        ok = False
        if c is not None:
            try:
                ok = _ph.verify(c["secret_hash"], secret)
            except VerifyMismatchError:
                ok = False
        if not ok:
            raise Unauthorized("Credenciais inválidas.", code="invalid_client")
        asked = scope.split() if scope else list(c["scopes"])
        if not set(asked) <= set(c["scopes"]):
            raise AppError("Escopo não permitido.", code="invalid_scope")
        token = generate_token()
        conn.execute(text("INSERT INTO iam.service_token(token_sha256,service_client_id,scopes,expires_at) VALUES (:h,:c,:s,now()+make_interval(secs => :t))"),
                     {"h": hash_token(token), "c": c["id"], "s": asked, "t": TOKEN_TTL})
    return {"access_token": token, "token_type": "Bearer", "expires_in": TOKEN_TTL, "scope": " ".join(asked)}


@dataclass
class ServiceCtx:
    client_pk: uuid.UUID
    scopes: set[str]


def load_service(authorization: str | None) -> ServiceCtx:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise Unauthorized("Token ausente.")
    with tx(scope="platform") as conn:
        r = conn.execute(text("SELECT service_client_id, scopes FROM iam.service_token WHERE token_sha256=:h AND expires_at > now()"),
                         {"h": hash_token(authorization[7:].strip())}).first()
    if r is None:
        raise Unauthorized("Token inválido ou expirado.")
    return ServiceCtx(r[0], set(r[1]))
