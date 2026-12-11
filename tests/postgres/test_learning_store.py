"""L1b (E156), on PostgreSQL: the application's role may add to the learning copy and may read, change or delete
nothing of it (migration 0026)."""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

pytestmark = pytest.mark.postgres


def test_the_application_adds_to_the_learning_copy_and_reads_changes_and_deletes_nothing(db, owner_db):
    if not db.is_postgres:
        pytest.skip("the roles are PostgreSQL's")
    event = uuid.uuid4()
    with db.transaction(None) as tx:
        tx.execute(
            text(
                "INSERT INTO learning_events (event_id, conversation_code, kind, payload, consent_version)"
                " VALUES (:e, 'a-code', 'started', '{}'::jsonb, 'consent-in-en-2')"
            ),
            {"e": event},
        )
    for statement in (
        "SELECT count(*) FROM learning_events",
        "UPDATE learning_events SET kind = 'other' WHERE event_id = :e",
        "DELETE FROM learning_events WHERE event_id = :e",
    ):
        with pytest.raises(DBAPIError, match="permission denied"):
            with db.transaction(None) as tx:
                tx.execute(text(statement), {"e": event})
    with owner_db.transaction(None, role="migration") as tx:
        assert (
            tx.execute(text("SELECT kind FROM learning_events WHERE event_id = :e"), {"e": event}).scalar() == "started"
        )
        tx.execute(text("DELETE FROM learning_events WHERE event_id = :e"), {"e": event})
