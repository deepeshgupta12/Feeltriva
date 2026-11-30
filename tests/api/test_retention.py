"""The 30 days hold by themselves (M3.16b): the service deletes what is older, under its own role, when it
starts and then every day; the database lets that run reach nothing younger; a backup of a conversation table
does not outlive the conversation."""

from __future__ import annotations

import os
import time
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from feeltriva_api import retention
from feeltriva_api.main import create_app
from feeltriva_api.models import AuditEvent, IdempotencyKey, Session, SessionMessage, SessionObservation
from sqlalchemy import func, select, text
from starlette.testclient import TestClient

from tests.conftest import Api


def _aged(api: Api, owner_db, days: float) -> str:
    """A conversation with something in it, started `days` ago."""
    sid = api.start({"age_years": 30}).json()["session_id"]
    assert api.text(sid, 0, "I have alpha").status_code == 200
    with owner_db.transaction(None, role="migration") as tx:
        tx.get(Session, uuid.UUID(sid)).created_at = datetime.now(UTC) - timedelta(days=days)
    return sid


def _left(owner_db, sid: str) -> dict[str, int]:
    key = uuid.UUID(sid)
    with owner_db.transaction(None, role="migration") as tx:
        count = lambda model: tx.scalar(select(func.count()).select_from(model).where(model.session_id == key))  # noqa: E731
        return {
            "sessions": int(tx.get(Session, key) is not None),
            "messages": count(SessionMessage),
            "observations": count(SessionObservation),
            "replay records": count(IdempotencyKey),
            "audit records still linked": count(AuditEvent),
        }


def test_the_service_deletes_what_is_older_than_thirty_days_under_its_own_role(api: Api, other: Api, db, owner_db):
    old = _aged(api, owner_db, 31)
    almost = _aged(other, owner_db, 29.9)
    recent = _aged(api, owner_db, 0)
    with owner_db.transaction(None, role="migration") as tx:
        audit_before = tx.scalar(select(func.count()).select_from(AuditEvent))
    assert _left(owner_db, old)["messages"] == 1

    assert retention.purge_as_service(db) >= 1  # other rows of the test database may be old as well
    assert _left(owner_db, old) == {
        "sessions": 0,
        "messages": 0,
        "observations": 0,
        "replay records": 0,
        "audit records still linked": 0,
    }
    # What was not yet 30 days old is whole, whoever it belongs to.
    for kept in (almost, recent):
        left = _left(owner_db, kept)
        assert (left["sessions"], left["messages"]) == (1, 1), kept
    assert api.get(old).status_code == 404 and api.get(recent).status_code == 200
    # The audit records stay, without the link: they hold no health content.
    with owner_db.transaction(None, role="migration") as tx:
        assert tx.scalar(select(func.count()).select_from(AuditEvent)) == audit_before
    assert retention.purge_as_service(db) == 0  # nothing is left to delete a second time


@pytest.mark.postgres
def test_the_database_lets_a_retention_run_reach_nothing_younger_than_thirty_days(api: Api, db, owner_db):
    old = uuid.UUID(_aged(api, owner_db, 31))
    recent = uuid.UUID(_aged(api, owner_db, 5))
    # In a retention run the application sees the old conversation and not the recent one, without any filter.
    with db.transaction(None, role="retention") as tx:
        seen = set(tx.scalars(select(Session.session_id)))
        assert old in seen and recent not in seen
        # A delete that names the recent one deletes nothing; an update of the old one changes nothing.
        assert tx.execute(text("DELETE FROM sessions WHERE session_id = :s"), {"s": recent}).rowcount == 0
        assert tx.execute(text("UPDATE sessions SET state = 'closed' WHERE session_id = :s"), {"s": old}).rowcount == 0
    # Outside a retention run nothing has changed: a transaction for nobody sees no session at all.
    with db.transaction(None) as tx:
        assert list(tx.scalars(select(Session.session_id))) == []
    with db.transaction("dev:someone-else") as tx:
        assert old not in set(tx.scalars(select(Session.session_id)))
    with owner_db.transaction(None, role="migration") as tx:
        assert tx.get(Session, recent) is not None and tx.get(Session, old).state != "closed"


def test_the_daily_run_starts_with_the_service_and_stops_with_it(api: Api, settings, container, owner_db, tmp_path):
    old = _aged(api, owner_db, 40)
    stale = tmp_path / "2026-01-01" / "sessions.csv"
    stale.parent.mkdir()
    stale.write_text("a conversation backup")
    long_ago = time.time() - 31 * 86400
    os.utime(stale, (long_ago, long_ago))

    off = settings.model_copy(update={"retention_purge_enabled": False, "backup_directory": str(tmp_path)})
    with TestClient(create_app(off, container)) as running:
        assert running.app.state.retention is None
    assert _left(owner_db, old)["sessions"] == 1 and stale.exists()  # switched off: nothing is touched

    on = settings.model_copy(update={"backup_directory": str(tmp_path)})
    with TestClient(create_app(on, container)) as running:
        # The first run is made when the service starts; the test waits for it to be over before it looks.
        assert running.app.state.retention.ran.wait(timeout=10)
    assert _left(owner_db, old)["sessions"] == 0 and not stale.exists()
    assert not [thread for thread in __import__("threading").enumerate() if thread.name == "retention"]


def test_a_run_that_fails_is_tried_again_and_does_not_stop_the_runs(db, monkeypatch):
    calls: list[int] = []

    def failing_once(_db) -> int:
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError("the database is away")
        return 0

    monkeypatch.setattr(retention, "purge_as_service", failing_once)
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

    old_conversations = [file("2026-01-01/sessions.csv", 31), file("2026-01-01/session_messages.csv.gz", 45)]
    young = file("2026-11-29/sessions.csv", 2)
    reference = file("2026-01-01/diseases.csv", 400)  # not a conversation: kept however old
    whole = file("2026-01-01/everything.dump", 400)  # may hold conversations: reported, not deleted

    conversations, dumps = retention.backups_due(tmp_path)
    assert conversations == sorted(old_conversations) and dumps == [whole]
    assert retention.purge_backups(tmp_path) == 2
    assert not any(path.exists() for path in old_conversations)
    assert young.exists() and reference.exists() and whole.exists()
    assert retention.purge_backups(tmp_path) == 0
    assert retention.backups_due(tmp_path / "no-such-folder") == ([], [])
