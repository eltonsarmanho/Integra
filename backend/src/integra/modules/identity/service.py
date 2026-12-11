"""Cofre de identidade (ADR-0006). Único módulo que toca `identity.*` e o conteúdo dos identificadores."""

import uuid

from sqlalchemy import Connection, text

from integra.config import load_vault
from integra.shared.identifiers import mask_cpf


def _scope(tenant_id) -> str:
    return str(tenant_id)


def find_participant_by_cpf(conn: Connection, tenant_id, cpf: str):
    vault = load_vault()
    for version, digest in vault.lookup_hash_candidates(cpf, scope=_scope(tenant_id)):
        row = conn.execute(text(
            "SELECT participant_id FROM identity.contact_lookup WHERE kind='CPF' AND hmac_key_version=:v "
            "AND hmac=:h AND retired_at IS NULL"), {"v": version, "h": digest}).first()
        if row:
            return row[0]
    return None


def store_cpf(conn: Connection, tenant_id, participant_id, cpf: str) -> None:
    vault = load_vault()
    aad = str(participant_id).encode()
    dek = vault.new_dek()
    version, digest = vault.lookup_hash(cpf, scope=_scope(tenant_id))
    conn.execute(text(
        "INSERT INTO identity.contact_lookup(id,tenant_id,participant_id,kind,hmac,hmac_key_version) "
        "VALUES (:i,:t,:p,'CPF',:h,:v)"), {"i": uuid.uuid4(), "t": tenant_id, "p": participant_id, "h": digest, "v": version})
    conn.execute(text(
        "INSERT INTO identity.participant_identity(participant_id,tenant_id,wrapped_dek,kek_version,cpf_ct) "
        "VALUES (:p,:t,:w,1,:c)"),
        {"p": participant_id, "t": tenant_id, "w": vault.wrap_dek(dek, aad=aad),
         "c": vault.encrypt_with(dek, cpf, aad=aad + b":cpf")})


def masked_cpf(cpf: str) -> str:
    return mask_cpf(cpf)


def _dek(conn: Connection, participant_id):
    row = conn.execute(text("SELECT wrapped_dek FROM identity.participant_identity WHERE participant_id=:p"),
                       {"p": participant_id}).first()
    if row is None:
        return None
    return load_vault().unwrap_dek(bytes(row[0]), aad=str(participant_id).encode())


class PhoneInUse(Exception):
    pass


def store_phone(conn: Connection, tenant_id, participant_id, phone_e164: str) -> None:
    vault = load_vault()
    dek = _dek(conn, participant_id)
    aad = str(participant_id).encode() + b":phone"
    version, digest = vault.lookup_hash(phone_e164, scope=_scope(tenant_id))
    if conn.execute(text("SELECT 1 FROM identity.contact_lookup WHERE kind='PHONE' AND hmac_key_version=:v AND hmac=:h "
                         "AND retired_at IS NULL AND participant_id<>:p"), {"v": version, "h": digest, "p": participant_id}).first():
        raise PhoneInUse()
    conn.execute(text("UPDATE identity.contact_lookup SET retired_at=now() WHERE participant_id=:p AND kind='PHONE' AND retired_at IS NULL"),
                 {"p": participant_id})
    conn.execute(text("INSERT INTO identity.contact_lookup(id,tenant_id,participant_id,kind,hmac,hmac_key_version) "
                      "VALUES (:i,:t,:p,'PHONE',:h,:v)"), {"i": uuid.uuid4(), "t": tenant_id, "p": participant_id, "h": digest, "v": version})
    conn.execute(text("UPDATE identity.participant_identity SET phone_ct=:c, phone_collected_at=now() WHERE participant_id=:p"),
                 {"c": vault.encrypt_with(dek, phone_e164, aad=aad), "p": participant_id})


def read_phone(conn: Connection, participant_id) -> str | None:
    row = conn.execute(text("SELECT phone_ct FROM identity.participant_identity WHERE participant_id=:p"), {"p": participant_id}).first()
    if row is None or row[0] is None:
        return None
    return load_vault().decrypt_with(_dek(conn, participant_id), bytes(row[0]), aad=str(participant_id).encode() + b":phone")


def find_participant_by_phone(conn: Connection, tenant_id, phone_e164: str):
    vault = load_vault()
    for version, digest in vault.lookup_hash_candidates(phone_e164, scope=_scope(tenant_id)):
        row = conn.execute(text("SELECT participant_id FROM identity.contact_lookup WHERE kind='PHONE' AND hmac_key_version=:v "
                                "AND hmac=:h AND retired_at IS NULL"), {"v": version, "h": digest}).first()
        if row:
            return row[0]
    return None
