"""Conversations are not kept in PostgreSQL (step C): what PostgreSQL holds of one is the record of what was
done, without content; a deleted conversation is unreadable on every path; and what Cassandra holds cannot be
read without the service's key.

They run on whatever store the tests use: in memory, or on the Cassandra node when its address is given.

    uv run pytest tests/api/test_conversations_elsewhere.py
    TEST_CASSANDRA_CONTACT_POINT=127.0.0.1 TEST_CASSANDRA_PORT=9043 uv run pytest tests/api/test_conversations_elsewhere.py

All content is invented (`fx.*` items of the test rule set).
"""

from __future__ import annotations

import uuid

import pytest
from feeltriva_api.models import AuditEvent, Base
from feeltriva_api.settings import Settings
from sqlalchemy import select

from tests.conftest import CONSENT, DEFAULT_ANSWERS, STORE, Api

WERE_CONVERSATION_TABLES = {
    "sessions",
    "session_messages",
    "session_observations",
    "session_answers",
    "assessments",
    "idempotency_keys",
}
PHRASE = "alpha-marker-plaintext-check alpha"


def _whole_conversation(api: Api) -> dict:
    """A conversation that uses every kind of record: text, confirmation, answers, an assessment, a summary."""
    started = api.client.post(
        "/v1/sessions",
        headers=api.headers(),
        json={"consent_version": CONSENT, "demographics": {"age_years": 37}, "saved": True},
    )
    assert started.status_code == 201, started.text
    session = api.confirm_all(api.text(started.json()["session_id"], 0, PHRASE).json())
    session = api.answer_all(session, DEFAULT_ANSWERS)
    assert api.assess(session["session_id"], session["observation_version"]).status_code == 200
    assert api.summary(session["session_id"], session["observation_version"]).status_code == 200
    titled = api.client.patch(
        f"/v1/sessions/{session['session_id']}", headers=api.headers(None), json={"title": "title-marker-plaintext"}
    )
    assert titled.status_code == 200
    return session


def test_postgresql_holds_of_a_conversation_only_the_record_of_what_was_done(api: Api, owner_db):
    # The service's own description of its tables has none for a conversation. (That the database has none
    # either is checked on PostgreSQL itself: tests/postgres.)
    assert not set(Base.metadata.tables) & WERE_CONVERSATION_TABLES
    session = _whole_conversation(api)
    assert api.get(session["session_id"]).status_code == 200  # it is kept, elsewhere
    with owner_db.transaction(None, role="migration") as tx:
        events = list(
            tx.execute(select(AuditEvent).where(AuditEvent.session_id == uuid.UUID(session["session_id"]))).scalars()
        )
    assert {"session_started", "observations_submitted", "answer_submitted", "assessment_created"} <= {
        e.event_type for e in events
    }
    # Kinds of action, counts and versions. Nothing that was said.
    said = " ".join(str(e.redacted_metadata) for e in events)
    assert "alpha" not in said and "title-marker" not in said and "age_years" not in said


def test_a_deleted_conversation_is_unreadable_on_every_path_and_the_receipt_claims_no_more(api: Api):
    start_key, text_key, delete_key = uuid.uuid4().hex, uuid.uuid4().hex, uuid.uuid4().hex
    started = api.client.post(
        "/v1/sessions",
        headers=api.headers(start_key),
        json={"consent_version": CONSENT, "demographics": {"age_years": 37}, "saved": True},
    )
    sid = started.json()["session_id"]
    first = api.text(sid, 0, PHRASE, key=text_key)
    session = api.answer_all(api.confirm_all(first.json()), DEFAULT_ANSWERS)
    version = session["observation_version"]
    assert api.assess(sid, version).status_code == 200
    assert [s["session_id"] for s in api.client.get("/v1/sessions", headers=api.headers(None)).json()["sessions"]] == [
        sid
    ]

    receipt = api.delete(sid, key=delete_key)
    assert receipt.status_code == 200
    # Removed from where conversations are kept. Copies the node or a backup may still hold are not claimed.
    assert receipt.json()["status"] == "deletion_scheduled" and receipt.json()["session_id"] == sid
    assert api.delete(sid, key=delete_key).json() == receipt.json()  # the same request again: the same receipt

    gone = {
        "read": api.get(sid),
        "write text": api.text(sid, version, "beta"),
        "write details": api.observe(
            sid, version, [{"feature_id": "fx.signal_beta", "presence": "present", "confirmed": True}]
        ),
        "answer": api.answer(sid, version, "fx.q.beta", "yes"),
        "next question": api.next_question(sid, version),
        "assess": api.assess(sid, version),
        "read the result": api.client.get(f"/v1/sessions/{sid}/assessment", headers=api.headers(None)),
        "summary": api.summary(sid, version),
        "rename": api.client.patch(f"/v1/sessions/{sid}", headers=api.headers(None), json={"title": "x"}),
        "delete again": api.delete(sid),
        # A request made before the deletion, sent again with its own key: its kept answer held what the
        # person was told, and is gone with the conversation.
        "an earlier request again": api.text(sid, 0, PHRASE, key=text_key),
    }
    for path, answer in gone.items():
        assert answer.status_code == 404 and answer.json()["code"] == "session_not_found", (path, answer.text)
    assert api.client.get("/v1/sessions", headers=api.headers(None)).json()["sessions"] == []
    # The request that started it, sent again, does not bring it back: it starts another conversation.
    again = api.client.post(
        "/v1/sessions",
        headers=api.headers(start_key),
        json={"consent_version": CONSENT, "demographics": {"age_years": 37}, "saved": True},
    )
    assert again.status_code == 201 and again.json()["session_id"] != sid and again.json()["observations"] == []


@pytest.mark.skipif(STORE != "cassandra", reason="reads what the Cassandra node holds")
def test_what_cassandra_holds_cannot_be_read_without_the_services_key(api: Api, settings: Settings, container):
    from feeltriva_api import conversation_schema as cs

    session = _whole_conversation(api)
    owner, number = f"dev:{api.subject}", uuid.UUID(session["session_id"])
    with cs.connect(settings, cs.owner_credentials(settings), settings.cassandra_keyspace) as node:
        rows = list(node.execute("SELECT * FROM session WHERE owner_subject = %s AND session_id = %s", (owner, number)))
        listed = list(node.execute("SELECT * FROM session_by_owner WHERE owner_subject = %s", (owner,)))
        keys = list(node.execute("SELECT * FROM idempotency WHERE owner_subject = %s", (owner,)))
    kinds = {row.record_type for row in rows}
    assert kinds == {"message", "observation", "answer", "assessment", "op"}
    held = b" ".join(
        value if isinstance(value, bytes) else str(value).encode()
        for row in [*rows, *listed, *keys]
        for value in row
        if value is not None
    )
    # Nothing a person wrote, was asked or was told, and nothing that says what it was about.
    # (The age itself is two digits, which any number or time contains; its name stands for it.)
    for secret in (PHRASE, "alpha", "fx.signal", "fx.q.", "age_years", "title-marker", "sample units", "present"):
        assert secret.encode() not in held, secret
    # In the clear is only what the store computes with.
    head = rows[0]
    assert (head.state, head.observation_version, head.saved) == (
        api.get(session["session_id"]).json()["state"],
        session["observation_version"],
        True,
    )
    # And the service reads all of it back.
    read = api.get(session["session_id"]).json()
    assert read["demographics"]["age_years"] == 37 and read["title"] == "title-marker-plaintext"
    assert any(o["raw_phrase"] and "alpha" in o["raw_phrase"] for o in read["observations"])
    transcript = container.assessments._store.transcript(owner, number)
    assert [container.assessments._cipher.decrypt(m.encrypted_content) for m in transcript] == [PHRASE]
