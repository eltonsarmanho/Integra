"""Acesso ao banco. Toda transação define o contexto de tenant para o RLS."""

from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache

from sqlalchemy import Connection, create_engine, text
from sqlalchemy.engine import Engine

from integra.config import database_url


@lru_cache
def get_engine() -> Engine:
    return create_engine(database_url(), pool_size=5, max_overflow=5, pool_pre_ping=True)


@contextmanager
def tx(tenant_id: str | None = None, scope: str = "tenant") -> Iterator[Connection]:
    """Transação com `app.tenant_id` e `app.actor_scope` locais (RLS)."""
    with get_engine().begin() as conn:
        conn.execute(text("SELECT set_config('app.tenant_id', :t, true), "
                          "set_config('app.actor_scope', :s, true)"),
                     {"t": str(tenant_id) if tenant_id else "", "s": scope})
        yield conn
