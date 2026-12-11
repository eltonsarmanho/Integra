"""CLI de operação: `python -m integra.cli <comando>`. Segredos saem uma única vez na saída padrão."""

import argparse
import json
import os
import secrets
import sys
from pathlib import Path


def gen_keys(a: argparse.Namespace) -> int:
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True, mode=0o700)
    kek, hm = out / "kek.hex", out / "hmac_keys.json"
    if kek.exists() or hm.exists():
        print("Chaves já existem. Nada foi sobrescrito.", file=sys.stderr)
        return 1
    kek.write_text(secrets.token_hex(32))
    hm.write_text(json.dumps({"1": secrets.token_hex(32)}))
    kek.chmod(0o600)
    hm.chmod(0o600)
    print(f"Chaves geradas em {out} (permissão 600). Guarde uma cópia fora do servidor.")
    return 0


def seed(_: argparse.Namespace) -> int:
    from integra.db import tx
    from integra.seeds import seed_reference_data
    with tx(scope="platform") as conn:
        seed_reference_data(conn)
    print("Dados de referência aplicados (idempotente).")
    return 0


def create_admin(a: argparse.Namespace) -> int:
    from integra.db import tx
    from integra.modules.iam import service as iam
    password = os.environ.get("INTEGRA_ADMIN_PASSWORD") or secrets.token_urlsafe(18)
    generated = "INTEGRA_ADMIN_PASSWORD" not in os.environ
    with tx(scope="platform") as conn:
        _, secret, uri = iam.create_user(conn, email=a.email, name=a.name, role=a.role, password=password)
    print(f"Usuário criado: {a.email} ({a.role})")
    if generated:
        print(f"Senha inicial (exibida uma vez): {password}")
    print(f"Segredo TOTP (exibido uma vez): {secret}")
    print(f"URI para o aplicativo autenticador: {uri}")
    return 0


def create_bot_client(a: argparse.Namespace) -> int:
    from integra.db import tx
    from integra.modules.iam import service as iam
    with tx(scope="platform") as conn:
        secret = iam.create_service_client(conn, a.client_id, iam.ALL_WA_SCOPES, a.environment)
    print(f"client_id: {a.client_id}\nclient_secret (exibido uma vez): {secret}")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(prog="integra")
    sub = p.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("gen-keys"); g.add_argument("--out", required=True); g.set_defaults(fn=gen_keys)
    sub.add_parser("seed").set_defaults(fn=seed)
    c = sub.add_parser("create-admin"); c.add_argument("--email", required=True); c.add_argument("--name", required=True)
    c.add_argument("--role", default="PLATFORM_ADMIN", choices=["PLATFORM_ADMIN", "SCIENTIFIC_LEAD", "DPO_ADMIN"]); c.set_defaults(fn=create_admin)
    b = sub.add_parser("create-bot-client"); b.add_argument("--client-id", required=True)
    b.add_argument("--environment", default="sandbox", choices=["sandbox", "staging", "production"]); b.set_defaults(fn=create_bot_client)
    a = p.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    raise SystemExit(main())
