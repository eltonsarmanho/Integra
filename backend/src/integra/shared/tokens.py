"""Tokens opacos de link e de sessão. O banco guarda apenas o hash SHA-256."""

import hashlib
import hmac
import secrets


def generate_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> bytes:
    return hashlib.sha256(token.encode()).digest()


def verify_token(token: str, digest: bytes) -> bool:
    return hmac.compare_digest(hash_token(token), digest)
