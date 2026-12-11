import os
import subprocess
import sys
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text

ADMIN_URL = os.environ.get("INTEGRA_TEST_ADMIN_URL",
                           "postgresql+psycopg://postgres:test@localhost:55432/postgres")
DB = "integra_test"
APP_PASSWORD = "app_test_pw"
BASE = ADMIN_URL.rsplit("/", 1)[0]
OWNER_URL = f"{BASE}/{DB}"
APP_URL = OWNER_URL.replace("postgres:test@", f"integra_app:{APP_PASSWORD}@")

TRANSACTIONAL = [
    "assessment.score", "assessment.answer", "assessment.assessment_session",
    "privacy.consent_event", "privacy.consent_receipt", "privacy.consent_step_view",
    "privacy.data_subject_request", "identity.contact_lookup", "identity.participant_identity",
    "campaign.link_session", "campaign.form_link", "campaign.enrollment", "participant.participant",
    "campaign.invite", "org.commitment_signature_event", "org.contract_acceptance", "campaign.campaign",
    "org.pilot_context", "org.company_contact", "org.department", "org.company",
    "org.registration_draft", "org.registration_session", "org.registration_invite",
    "iam.session", "iam.service_token", "iam.service_client", "iam.user_account",
    "audit.access_event", "integration.outbox_event", "integration.idempotency_key",
]


def _reachable() -> bool:
    try:
        with create_engine(ADMIN_URL).connect() as c:
            c.execute(text("select 1"))
        return True
    except Exception:
        return False


@pytest.fixture(scope="session")
def migrated_db():
    if not _reachable():
        pytest.skip("PostgreSQL de teste indisponível (INTEGRA_TEST_ADMIN_URL)")
    admin = create_engine(ADMIN_URL, isolation_level="AUTOCOMMIT")
    with admin.connect() as c:
        c.execute(text(f"DROP DATABASE IF EXISTS {DB} WITH (FORCE)"))
        c.execute(text(f"CREATE DATABASE {DB}"))
    env = {**os.environ, "INTEGRA_MIGRATION_DATABASE_URL": OWNER_URL}
    root = Path(__file__).resolve().parent.parent
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=root, env=env, check=True)
    with create_engine(OWNER_URL, isolation_level="AUTOCOMMIT").connect() as c:
        c.execute(text(f"ALTER ROLE integra_app LOGIN PASSWORD '{APP_PASSWORD}'"))
    os.environ["INTEGRA_DATABASE_URL"] = APP_URL
    os.environ["INTEGRA_KEK_HEX"] = "00" * 32
    os.environ["INTEGRA_HMAC_KEYS_JSON"] = '{"1": "' + "11" * 32 + '"}'
    os.environ["INTEGRA_HMAC_CURRENT_VERSION"] = "1"
    os.environ["INTEGRA_SESSION_COOKIE_SECURE"] = "false"
    from integra.config import get_settings
    from integra.db import get_engine
    get_settings.cache_clear()
    get_engine.cache_clear()
    yield OWNER_URL


@pytest.fixture
def owner(migrated_db):
    """Conexão privilegiada (dono) para preparar e inspecionar dados nos testes."""
    eng = create_engine(migrated_db)
    with eng.begin() as c:
        c.execute(text("TRUNCATE " + ", ".join(TRANSACTIONAL) + " CASCADE"))
    yield eng
    eng.dispose()


@pytest.fixture
def seeded(owner):
    from integra.seeds import seed_reference_data
    with owner.begin() as c:
        seed_reference_data(c)
    return owner
