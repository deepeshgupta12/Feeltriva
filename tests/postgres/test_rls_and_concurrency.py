"""Guarantees that are PostgreSQL's own: a least-privilege application role, and forced row-level security
on what PostgreSQL still holds about a caller, the record of what was done. And two that need a real database
beside the conversation store: requests that arrive together.

Conversations themselves are not in PostgreSQL since C9. What stood behind them here (row-level security on
six tables, a unique index against a forked correction chain) is replaced by what the conversation store
keeps, and that is checked on the store: `tests/api/test_conversation_store.py`, `tests/unit/test_conversation_cql.py`,
`tests/cassandra`."""

from __future__ import annotations

import threading
import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from tests.conftest import Api

pytestmark = pytest.mark.postgres
WERE_CONVERSATION_TABLES = [
    "sessions",
    "session_messages",
    "session_observations",
    "session_answers",
    "assessments",
    "idempotency_keys",
]


def test_application_role_is_not_privileged(db):
    with db.engine.connect() as conn:
        row = conn.execute(
            text("SELECT rolsuper, rolbypassrls, rolcreaterole, rolcreatedb FROM pg_roles WHERE rolname = current_user")
        ).one()
        owns = conn.execute(
            text("SELECT count(*) FROM pg_tables WHERE schemaname = 'public' AND tableowner = current_user")
        ).scalar_one()
    assert tuple(row) == (False, False, False, False) and owns == 0


def test_no_table_in_postgresql_holds_a_conversation(owner_db, api: Api):
    # A whole exchange is made first, so that anything the service still wrote here would be found.
    session = api.confirm_all(api.text(api.start({"age_years": 30}).json()["session_id"], 0, "alpha").json())
    api.assess(session["session_id"], session["observation_version"])
    with owner_db.engine.connect() as conn:
        tables = {row[0] for row in conn.execute(text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'"))}
        pointing = conn.execute(
            text(
                "SELECT count(*) FROM pg_constraint WHERE contype = 'f' "
                "AND conrelid IN ('audit_events'::regclass, 'assessment_feedback'::regclass)"
            )
        ).scalar_one()
    assert not tables & set(WERE_CONVERSATION_TABLES)
    assert pointing == 0  # the records that name a conversation or an assessment are not tied to a table here
    assert api.get(session["session_id"]).status_code == 200  # and the conversation is kept, elsewhere


def test_rls_hides_other_callers_audit_records_even_without_a_where_clause(db, api: Api, other: Api):
    mine = api.text(api.start({"age_years": 30}).json()["session_id"], 0, "alpha").json()
    theirs = other.text(other.start({"age_years": 30}).json()["session_id"], 0, "alpha").json()

    with db.transaction(f"dev:{api.subject}") as tx:
        visible = {str(r[0]) for r in tx.execute(text("SELECT session_id FROM audit_events"))}
        assert visible == {mine["session_id"]}  # unfiltered query, still only the caller's records
        # A change to someone else's record affects nothing.
        hijack = tx.execute(
            text("UPDATE audit_events SET session_id = NULL WHERE session_id = :s"), {"s": theirs["session_id"]}
        )
        assert hijack.rowcount == 0
    with db.transaction(None) as tx:  # no caller bound to the transaction: nothing is visible
        assert tx.execute(text("SELECT count(*) FROM audit_events")).scalar_one() == 0
    with db.transaction(f"dev:{other.subject}") as tx:
        assert {str(r[0]) for r in tx.execute(text("SELECT session_id FROM audit_events"))} == {theirs["session_id"]}


def test_rls_blocks_adding_an_audit_record_in_someone_elses_name(db, api: Api, other: Api):
    with pytest.raises(DBAPIError, match="row-level security"), db.transaction(f"dev:{api.subject}") as tx:
        tx.execute(
            text("INSERT INTO audit_events(event_id, actor_subject, event_type) VALUES (:i, :o, 'session_started')"),
            {"i": str(uuid.uuid4()), "o": f"dev:{other.subject}"},
        )


def test_application_role_cannot_alter_reference_or_schema(db):
    for statement in (
        "UPDATE features SET preferred_name = 'x'",
        "DELETE FROM features",
        "DELETE FROM rule_bundles",
        "INSERT INTO diseases(disease_id, preferred_name, status) VALUES ('x', 'x', 'approved')",
        "DROP TABLE audit_events",
        "ALTER TABLE audit_events DISABLE ROW LEVEL SECURITY",
        "DELETE FROM audit_events",
        "UPDATE audit_events SET event_type = 'x'",
    ):
        with pytest.raises(DBAPIError, match="permission denied|must be owner"), db.transaction("dev:x") as tx:
            tx.execute(text(statement))
    # Since migration 0014 a reviewer decides a feature through the review path, so the role may set a feature's
    # status, but only in a reviewer's transaction: in a user's transaction the statement changes no row.
    with db.transaction("dev:x") as tx:
        before = tx.execute(text("SELECT count(*) FROM features WHERE status = 'approved'")).scalar_one()
        assert tx.execute(text("UPDATE features SET status = 'approved'")).rowcount == 0
        assert tx.execute(text("SELECT count(*) FROM features WHERE status = 'approved'")).scalar_one() == before


def test_concurrent_writers_on_one_version_exactly_one_wins(client, api: Api):
    sid = api.start({"age_years": 30}).json()["session_id"]
    barrier = threading.Barrier(6)
    codes: list[int] = []

    def write(i: int) -> None:
        barrier.wait()
        codes.append(api.text(sid, 0, f"alpha attempt {i}").status_code)

    threads = [threading.Thread(target=write, args=(i,)) for i in range(6)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(codes) == [200, 409, 409, 409, 409, 409]
    session = api.get(sid).json()
    assert session["observation_version"] == 1 and len(session["observations"]) == 1


def test_concurrent_identical_retries_apply_once(client, api: Api):
    sid = api.start({"age_years": 30}).json()["session_id"]
    key = uuid.uuid4().hex
    barrier = threading.Barrier(5)
    results: list[tuple[int, str]] = []

    def write() -> None:
        barrier.wait()
        r = api.text(sid, 0, "alpha", key=key)
        results.append((r.status_code, r.json().get("code", "")))

    threads = [threading.Thread(target=write) for _ in range(5)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    # Each concurrent duplicate either replays the stored response or is told to retry; none re-applies.
    assert all(status == 200 or code == "request_in_progress" for status, code in results), results
    assert any(status == 200 for status, _ in results)
    assert api.get(sid).json()["observation_version"] == 1
    assert api.text(sid, 0, "alpha", key=key).status_code == 200  # a later retry replays
