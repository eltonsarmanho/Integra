from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="INTEGRA_", env_file=None)

    env: str = "dev"
    database_url: str = "postgresql+psycopg://integra:integra@localhost:5432/integra"
    database_url_file: Path | None = None  # Docker secret com a URL completa
    public_base_url: str = "http://localhost:8000"
    # segredos podem vir de arquivos (Docker secrets): <NOME>_FILE
    kek_file: Path | None = None
    kek_hex: str | None = None
    hmac_keys_file: Path | None = None  # JSON {"1": "hex", "2": "hex"}
    hmac_keys_json: str | None = None
    hmac_current_version: int = 1
    session_cookie_secure: bool = True
    admin_mfa_required: bool = True  # false apenas em homologação, por decisão do responsável
    link_session_minutes: int = 120
    draft_days: int = 3
    k_threshold: int = 10  # fixo pelo PRD 2.3. Não configurável por campanha.


def database_url() -> str:
    s = get_settings()
    return s.database_url_file.read_text().strip() if s.database_url_file else s.database_url


@lru_cache
def get_settings() -> Settings:
    return Settings()


def load_vault():
    """Monta o cofre a partir de segredos em arquivo (Docker secrets) ou variáveis (dev/teste)."""
    import json

    from integra.shared.crypto import Vault, VaultKeys
    s = get_settings()
    kek_hex = s.kek_file.read_text().strip() if s.kek_file else s.kek_hex
    keys_json = s.hmac_keys_file.read_text() if s.hmac_keys_file else s.hmac_keys_json
    if not kek_hex or not keys_json:
        raise RuntimeError("chaves do cofre não configuradas")
    hmac_keys = {int(k): bytes.fromhex(v) for k, v in json.loads(keys_json).items()}
    return Vault(VaultKeys(kek=bytes.fromhex(kek_hex), hmac_keys=hmac_keys,
                           current_hmac_version=s.hmac_current_version))
