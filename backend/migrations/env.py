import os

from alembic import context
from sqlalchemy import create_engine

url = os.environ["INTEGRA_MIGRATION_DATABASE_URL"]  # papel dono do schema (nunca o da aplicação)


def run() -> None:
    engine = create_engine(url)
    with engine.connect() as conn:
        context.configure(connection=conn, target_metadata=None)
        with context.begin_transaction():
            context.run_migrations()


run()
