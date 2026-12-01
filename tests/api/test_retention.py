"""The 30 days hold by themselves (M3.16b, C8, C9).

The conversation is in Cassandra, which removes it 30 days after its start (tests/cassandra, and
`test_a_conversation_is_gone_when_it_is_older_than_thirty_days` in the consent tests). What is left to the
service's own daily run is in PostgreSQL and in the backup folder: the record of what was done loses its link
to the conversation when it is 30 days old, under the application's role, and the database lets that run do
nothing else; a backup of a conversation table does not outlive the conversation."""

from __future__ import annotations

import os
import time
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from feeltriva_api import retention
from feeltriva_api.main import create_app
from feeltriva_api.models import AuditEvent
from sqlalchemy import func, select, text, update
from sqlalchemy.exc import DBAPIError
from starlette.testclient import TestClient

from tests.conftest import Api


def _recorded(api: Api, owner_db, days: float) -> str:
    """A conversation with something in it, whose audit records were written `days` ago."""
    sid = api.start({"age_years": 30}).json()["session_id"]
    assert api.text(sid, 0, "I have alpha").status_code == 200
    with owner_db.transaction(None, role="migration") as tx:
        tx.execute(
            update(AuditEvent)
            .where(AuditEvent.session_id == uuid.UUID(sid))
            .values(created_at=datetime.now(UTC) - timedelta(days=days))
        )
    return sid


def _linked(owner_db, sid: str) -> int:
    with owner_db.transaction(None, role="migration") as tx:
        return tx.scalar(select(func.count()).select_from(AuditEvent).where(AuditEvent.session_id == uuid.UUID(sid)))


def test_an_audit_record_loses_its_link_to_the_conversation_after_thirty_days(api: Api, other: Api, db, owner_db):
    old = _recorded(api, owner_db, 31)
    almost = _recorded(other, owner_db, 29.9)
    recent = _recorded(api, owner_db, 0)
    with owner_db.transaction(None, role="migration") as tx:
        records_before = tx.scalar(select(func.count()).select_from(AuditEvent))
    assert (_linked(owner_db, old), _linked(owner_db, almost), _linked(owner_db, recent)) == (2, 2, 2)

    assert retention.unlink_as_service(db) >= 2  # other records of the test database may be old as well
    # The old records no longer say which conversation they were about. The younger ones do, whoever's they are.
    assert (_linked(owner_db, old), _linked(owner_db, almost), _linked(owner_db, recent)) == (0, 2, 2)
    # No record was removed, and none was changed in anything else.
    with owner_db.transaction(None, role="migration") as tx:
        assert tx.scalar(select(func.count()).select_from(AuditEvent)) == records_before
        kinds = set(tx.scalars(select(AuditEvent.event_type).where(AuditEvent.actor_subject == f"dev:{api.subject}")))
    assert kinds == {"session_started", "observations_submitted"}
    assert retention.unlink_as_service(db) == 0  # nothing is left to do a second time
    # The conversation itself is not touched by this run: it is not kept here.
    assert api.get(recent).status_code == 200


def test_the_command_counts_first_and_can_ask_about_another_day(api: Api, owner_db):
    sid = api.start({"age_years": 30}).json()["session_id"]
    # Its audit record is given a time in the year 2000, and the command is asked about days of that year, so
    # that no record of another test is old enough to be counted.
    long_ago = datetime(2000, 1, 1, tzinfo=UTC)
    with owner_db.transaction(None, role="migration") as tx:
        tx.execute(update(AuditEvent).where(AuditEvent.session_id == uuid.UUID(sid)).values(created_at=long_ago))
    day_30 = long_ago + timedelta(days=30)
    assert retention.links_due(owner_db, now=day_30 - timedelta(hours=1)) == 0  # 30 days are not over yet
    assert retention.unlink(owner_db, now=day_30 - timedelta(hours=1)) == 0
    assert retention.links_due(owner_db, now=day_30 + timedelta(hours=1)) == 1
    assert _linked(owner_db, sid) == 1  # counting changed nothing
    assert retention.unlink(owner_db, now=day_30 + timedelta(hours=1)) == 1
    assert _linked(owner_db, sid) == 0


@pytest.mark.postgres
def test_the_database_lets_a_retention_run_take_the_link_away_and_nothing_else(api: Api, db, owner_db):
    old = uuid.UUID(_recorded(api, owner_db, 31))
    recent = uuid.UUID(_recorded(api, owner_db, 5))
    mine = f"dev:{api.subject}"
    # In a retention run the application sees the old records and not the recent ones, without any filter.
    with db.transaction(None, role="retention") as tx:
        seen = set(tx.scalars(select(AuditEvent.session_id).where(AuditEvent.actor_subject == mine)))
        assert old in seen and recent not in seen
        # A change that names the recent ones changes nothing.
        assert (
            tx.execute(text("UPDATE audit_events SET session_id = NULL WHERE session_id = :s"), {"s": recent}).rowcount
            == 0
        )
    # It may not point an old record at another conversation ...
    with pytest.raises(DBAPIError, match="row-level security"), db.transaction(None, role="retention") as tx:
        tx.execute(text("UPDATE audit_events SET session_id = :n WHERE session_id = :s"), {"n": recent, "s": old})
    # ... nor change anything else about it, nor remove it.
    for statement in (
        "UPDATE audit_events SET event_type = 'x' WHERE session_id = :s",
        "UPDATE audit_events SET actor_subject = 'x' WHERE session_id = :s",
        "UPDATE audit_events SET redacted_metadata = '{}' WHERE session_id = :s",
        "DELETE FROM audit_events WHERE session_id = :s",
    ):
        with pytest.raises(DBAPIError, match="permission denied"), db.transaction(None, role="retention") as tx:
            tx.execute(text(statement), {"s": old})
    # Outside a retention run nobody can take a link away, not even from their own records.
    with db.transaction(mine) as tx:
        assert (
            tx.execute(text("UPDATE audit_events SET session_id = NULL WHERE session_id = :s"), {"s": old}).rowcount
            == 0
        )
    with db.transaction(None) as tx:
        assert tx.scalar(text("SELECT count(*) FROM audit_events")) == 0  # for nobody, nothing is visible
    assert (_linked(owner_db, str(old)), _linked(owner_db, str(recent))) == (2, 2)


def test_the_daily_run_starts_with_the_service_and_stops_with_it(api: Api, settings, container, owner_db, tmp_path):
    old = _recorded(api, owner_db, 40)
    stale = tmp_path / "2026-01-01" / "sessions.csv"
    stale.parent.mkdir()
    stale.write_text("a conversation backup")
    long_ago = time.time() - 31 * 86400
    os.utime(stale, (long_ago, long_ago))

    off = settings.model_copy(update={"retention_purge_enabled": False, "backup_directory": str(tmp_path)})
    with TestClient(create_app(off, container)) as running:
        assert running.app.state.retention is None
    assert _linked(owner_db, old) == 2 and stale.exists()  # switched off: nothing is touched

    on = settings.model_copy(update={"backup_directory": str(tmp_path)})
    with TestClient(create_app(on, container)) as running:
        # The first run is made when the service starts; the test waits for it to be over before it looks.
        assert running.app.state.retention.ran.wait(timeout=10)
    assert _linked(owner_db, old) == 0 and not stale.exists()
    assert not [thread for thread in __import__("threading").enumerate() if thread.name == "retention"]


def test_a_run_that_fails_is_tried_again_and_does_not_stop_the_runs(db, monkeypatch):
    calls: list[int] = []

    def failing_once(_db) -> int:
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError("the database is away")
        return 0

    monkeypatch.setattr(retention, "unlink_as_service", failing_once)
    runner = retention.DailyPurge(db, backups=None, interval_seconds=0.05)
    runner.start()
    deadline = time.time() + 5
    while len(calls) < 3 and time.time() < deadline:
        time.sleep(0.02)
    runner.stop()
    assert len(calls) >= 3  # the failure was followed by further runs


def test_a_backup_of_a_conversation_table_does_not_outlive_the_conversation(tmp_path: Path):
    def file(name: str, age_days: float) -> Path:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x")
        stamp = time.time() - age_days * 86400
        os.utime(path, (stamp, stamp))
        return path

    old_conversations = [
        file("2026-01-01/sessions.csv", 31),  # a table PostgreSQL had until C9
        file("2026-01-01/session_messages.csv.gz", 45),
        file("2026-01-01/session_by_owner.csv", 31),  # a table of the Cassandra keyspace
    ]
    young = file("2026-11-29/sessions.csv", 2)
    reference = file("2026-01-01/diseases.csv", 400)  # not a conversation: kept however old
    whole = file("2026-01-01/everything.dump", 400)  # may hold conversations: reported, not deleted

    conversations, dumps = retention.backups_due(tmp_path)
    assert conversations == sorted(old_conversations) and dumps == [whole]
    assert retention.purge_backups(tmp_path) == 3
    assert not any(path.exists() for path in old_conversations)
    assert young.exists() and reference.exists() and whole.exists()
    assert retention.purge_backups(tmp_path) == 0
    assert retention.backups_due(tmp_path / "no-such-folder") == ([], [])
