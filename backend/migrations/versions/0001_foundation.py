"""fundação: schemas app, iam, org, campaign, participant, identity, privacy, audit, integration"""
from pathlib import Path

from alembic import op

revision = "0001"
down_revision = None


def upgrade() -> None:
    sql = (Path(__file__).parent.parent / "sql" / "0001_foundation.sql").read_text(encoding="utf-8")
    op.get_bind().exec_driver_sql(sql.replace("%", "%%"))


def downgrade() -> None:
    raise RuntimeError("migração de fundação não é reversível (sem DROP automático de dados)")
