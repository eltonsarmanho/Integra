"""Cofre de identidade: AES-256-GCM com AAD e HMAC-SHA-256 versionado (ADR-0006)."""

import hashlib
import hmac
import os
from dataclasses import dataclass

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

_NONCE = 12


@dataclass(frozen=True)
class VaultKeys:
    kek: bytes
    hmac_keys: dict[int, bytes]
    current_hmac_version: int

    def __post_init__(self) -> None:
        if len(self.kek) != 32:
            raise ValueError("KEK deve ter 32 bytes")
        if self.current_hmac_version not in self.hmac_keys:
            raise ValueError("versão HMAC atual ausente")


class Vault:
    def __init__(self, keys: VaultKeys) -> None:
        self._keys = keys
        self._aead = AESGCM(keys.kek)

    def encrypt(self, plaintext: str, *, aad: bytes) -> bytes:
        nonce = os.urandom(_NONCE)
        return nonce + self._aead.encrypt(nonce, plaintext.encode(), aad)

    def decrypt(self, blob: bytes, *, aad: bytes) -> str:
        nonce, ct = blob[:_NONCE], blob[_NONCE:]
        return self._aead.decrypt(nonce, ct, aad).decode()

    def _hash(self, version: int, value: str, scope: str) -> bytes:
        msg = f"{scope}\x00{value}".encode()
        return hmac.new(self._keys.hmac_keys[version], msg, hashlib.sha256).digest()

    def lookup_hash(self, value: str, *, scope: str) -> tuple[int, bytes]:
        v = self._keys.current_hmac_version
        return v, self._hash(v, value, scope)

    def lookup_hash_candidates(self, value: str, *, scope: str) -> list[tuple[int, bytes]]:
        """Versão atual primeiro, depois as anteriores (rotação de chave)."""
        versions = sorted(self._keys.hmac_keys, reverse=True)
        return [(v, self._hash(v, value, scope)) for v in versions]

    # --- envelope: DEK por registro, embrulhada pela KEK (ADR-0006) ---
    @staticmethod
    def new_dek() -> bytes:
        return os.urandom(32)

    def wrap_dek(self, dek: bytes, *, aad: bytes) -> bytes:
        nonce = os.urandom(_NONCE)
        return nonce + self._aead.encrypt(nonce, dek, aad)

    def unwrap_dek(self, wrapped: bytes, *, aad: bytes) -> bytes:
        return self._aead.decrypt(wrapped[:_NONCE], wrapped[_NONCE:], aad)

    @staticmethod
    def encrypt_with(dek: bytes, plaintext: str, *, aad: bytes) -> bytes:
        nonce = os.urandom(_NONCE)
        return nonce + AESGCM(dek).encrypt(nonce, plaintext.encode(), aad)

    @staticmethod
    def decrypt_with(dek: bytes, blob: bytes, *, aad: bytes) -> str:
        return AESGCM(dek).decrypt(blob[:_NONCE], blob[_NONCE:], aad).decode()

    def mac(self, label: str, value: str) -> str:
        key = self._keys.hmac_keys[self._keys.current_hmac_version]
        return hmac.new(key, f"{label}\x00{value}".encode(), hashlib.sha256).hexdigest()
