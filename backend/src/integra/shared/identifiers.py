"""Normalização, validação e máscara de identificadores diretos (CPF e telefone)."""

import re


class InvalidCpf(ValueError):
    pass


class InvalidPhone(ValueError):
    pass


def normalize_cpf(raw: str) -> str:
    digits = re.sub(r"\D", "", raw or "")
    if len(digits) != 11 or digits == digits[0] * 11:
        raise InvalidCpf("cpf inválido")
    for size in (9, 10):
        total = sum(int(d) * w for d, w in zip(digits[:size], range(size + 1, 1, -1), strict=True))
        check = (total * 10) % 11 % 10
        if check != int(digits[size]):
            raise InvalidCpf("cpf inválido")
    return digits


def mask_cpf(cpf: str) -> str:
    return f"***.{cpf[3:6]}.{cpf[6:9]}-**"


def normalize_phone(raw: str) -> str:
    """Devolve E.164 brasileiro (+55DDNNNNNNNN ou +55DDNNNNNNNNN)."""
    digits = re.sub(r"\D", "", raw or "")
    if digits.startswith("55") and len(digits) in (12, 13):
        digits = digits[2:]
    if len(digits) not in (10, 11) or digits[0] == "0":
        raise InvalidPhone("telefone inválido")
    return "+55" + digits


def mask_phone(e164: str) -> str:
    d = re.sub(r"\D", "", e164)
    return f"**{d[-4:-2]}-**{d[-2:]}"


class InvalidCnpj(ValueError):
    pass


def normalize_cnpj(raw: str) -> str:
    digits = re.sub(r"\D", "", raw or "")
    if len(digits) != 14 or digits == digits[0] * 14:
        raise InvalidCnpj("cnpj inválido")

    def dv(base: str) -> int:
        weights = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2] if len(base) == 12 else [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        r = sum(int(d) * w for d, w in zip(base, weights, strict=True)) % 11
        return 0 if r < 2 else 11 - r

    if dv(digits[:12]) != int(digits[12]) or dv(digits[:13]) != int(digits[13]):
        raise InvalidCnpj("cnpj inválido")
    return digits
