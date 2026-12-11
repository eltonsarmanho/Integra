"""Fachada de auditoria. Eventos são append-only e nunca carregam conteúdo de saúde."""

import uuid

from sqlalchemy import Connection, text


def record(conn: Connection, *, actor_kind: str, action: str, outcome: str = "ALLOWED",
           tenant_id=None, campaign_id=None, participant_id=None, actor_ref: str | None = None,
           resource: str | None = None, scope_label: str | None = None, reason_code: str | None = None) -> None:
    conn.execute(text(
        "INSERT INTO audit.access_event(id,tenant_id,actor_kind,actor_ref,campaign_id,participant_id,action,"
        "resource,scope_label,outcome,reason_code) VALUES (:id,:t,:ak,:ar,:c,:p,:a,:r,:s,:o,:rc)"),
        {"id": uuid.uuid4(), "t": tenant_id, "ak": actor_kind, "ar": actor_ref, "c": campaign_id,
         "p": participant_id, "a": action, "r": resource, "s": scope_label, "o": outcome, "rc": reason_code})


def count_recent(conn: Connection, *, action: str, resource: str, outcome: str, minutes: int = 60) -> int:
    return conn.execute(text(
        "SELECT count(*) FROM audit.access_event WHERE action=:a AND resource=:r AND outcome=:o "
        "AND occurred_at > now() - make_interval(mins => :m)"),
        {"a": action, "r": resource, "o": outcome, "m": minutes}).scalar_one()


def participant_history(conn: Connection, participant_id, limit: int = 100) -> list[dict]:
    rows = conn.execute(text(
        "SELECT occurred_at, actor_kind, action, outcome FROM audit.access_event "
        "WHERE participant_id=:p ORDER BY occurred_at DESC, id LIMIT :l"), {"p": participant_id, "l": limit}).all()
    return [{"occurred_at": r[0].isoformat(), "actor_kind": r[1], "action": r[2], "outcome": r[3]} for r in rows]
