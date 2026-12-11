import pytest

from integra.shared.crypto import Vault, VaultKeys
from integra.shared.identifiers import (
    InvalidCpf,
    InvalidCnpj,
    InvalidPhone,
    mask_cpf,
    mask_phone,
    normalize_cnpj,
    normalize_cpf,
    normalize_phone,
)
from integra.shared.tokens import generate_token, hash_token, verify_token

VALID_CPF = "52998224725"  # sintético com dígitos verificadores válidos


def test_normalize_cpf_accepts_formatted_and_digits():
    assert normalize_cpf("529.982.247-25") == VALID_CPF
    assert normalize_cpf(VALID_CPF) == VALID_CPF


@pytest.mark.parametrize("bad", ["", "123", "11111111111", "52998224726", "abc", "529982247250"])
def test_normalize_cpf_rejects_invalid(bad):
    with pytest.raises(InvalidCpf):
        normalize_cpf(bad)


def test_mask_cpf_shows_only_middle_digits():
    assert mask_cpf(VALID_CPF) == "***.982.247-**"


def test_normalize_phone_and_mask():
    assert normalize_phone("(91) 98888-7777") == "+5591988887777"
    assert normalize_phone("+55 91 3333-4444") == "+559133334444"
    assert mask_phone("+5591988881234") == "**12-**34"
    with pytest.raises(InvalidPhone):
        normalize_phone("12345")


@pytest.fixture
def vault():
    keys = VaultKeys(
        kek=bytes(range(32)),
        hmac_keys={1: b"a" * 32, 2: b"b" * 32},
        current_hmac_version=2,
    )
    return Vault(keys)


def test_encrypt_roundtrip_with_aad(vault):
    blob = vault.encrypt("529.982.247-25", aad=b"p1:cpf")
    assert "529" not in blob.hex()
    assert vault.decrypt(blob, aad=b"p1:cpf") == "529.982.247-25"


def test_decrypt_fails_with_other_aad(vault):
    blob = vault.encrypt("x", aad=b"p1:cpf")
    with pytest.raises(Exception):  # noqa: B017
        vault.decrypt(blob, aad=b"p2:cpf")


def test_encrypt_is_randomized(vault):
    assert vault.encrypt("x", aad=b"a") != vault.encrypt("x", aad=b"a")


def test_hmac_is_scoped_per_tenant_and_versioned(vault):
    v, h1 = vault.lookup_hash(VALID_CPF, scope="tenant-A")
    _, h2 = vault.lookup_hash(VALID_CPF, scope="tenant-B")
    assert v == 2 and h1 != h2
    candidates = vault.lookup_hash_candidates(VALID_CPF, scope="tenant-A")
    assert [c[0] for c in candidates] == [2, 1]
    assert candidates[0][1] == h1


def test_token_hash_roundtrip():
    token = generate_token()
    assert len(token) >= 43
    digest = hash_token(token)
    assert len(digest) == 32
    assert verify_token(token, digest)
    assert not verify_token(token + "x", digest)


def test_dek_wrap_and_field_encryption(vault):
    dek = vault.new_dek()
    wrapped = vault.wrap_dek(dek, aad=b"participant-1")
    assert vault.unwrap_dek(wrapped, aad=b"participant-1") == dek
    with pytest.raises(Exception):  # noqa: B017
        vault.unwrap_dek(wrapped, aad=b"participant-2")
    ct = Vault.encrypt_with(dek, VALID_CPF, aad=b"participant-1:cpf")
    assert Vault.decrypt_with(dek, ct, aad=b"participant-1:cpf") == VALID_CPF


def test_mac_is_label_scoped_and_stable(vault):
    assert vault.mac("csrf", "abc") == vault.mac("csrf", "abc")
    assert vault.mac("csrf", "abc") != vault.mac("other", "abc")


def test_cnpj_validation():
    assert normalize_cnpj("11.222.333/0001-81") == "11222333000181"
    for bad in ["11222333000182", "00000000000000", "123"]:
        with pytest.raises(InvalidCnpj):
            normalize_cnpj(bad)
