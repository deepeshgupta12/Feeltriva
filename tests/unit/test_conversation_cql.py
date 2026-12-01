"""The statements of the Cassandra store, read without a node (C7).

Cassandra has no row-level security. What stands in its place is that the caller's name is part of every
address: these tests read every statement the store can send and check that none can reach a conversation,
a list or a retry key without it.
"""

from __future__ import annotations

import inspect
import re

from feeltriva_api import conversations_cassandra, conversations_cassandra_records
from feeltriva_api.conversations import Conversation, StoredSession, references
from feeltriva_api.conversations_cassandra import ADDRESS, CQL, EVERY_RECORD

TABLES = {"session", "session_by_owner", "idempotency"}


def _table(statement: str) -> str:
    found = re.search(r"\b(?:FROM|INTO|UPDATE)\s+([a-z_]+)", statement)
    assert found, statement
    return found.group(1)


def test_every_statement_names_the_caller():
    assert CQL, "the store has statements"
    for name, statement in CQL.items():
        assert _table(statement) in TABLES, name
        if statement.startswith("INSERT"):
            columns = statement[statement.index("(") + 1 : statement.index(")")]
            assert columns.split(",")[0].strip() == "owner_subject", name
        else:
            where = statement[statement.index(" WHERE ") :]
            assert where.startswith(" WHERE owner_subject = ?"), name


def test_a_conversation_is_addressed_by_caller_and_number_together():
    assert ADDRESS == "owner_subject = ? AND session_id = ?"
    for name, statement in CQL.items():
        if _table(statement) != "session" or statement.startswith("INSERT"):
            continue
        # One conversation, or several of one caller: never a conversation by its number alone.
        assert ADDRESS in statement or "owner_subject = ? AND session_id IN ?" in statement, name


def test_nothing_is_searched_across_callers():
    for name, statement in CQL.items():
        if "ALLOW FILTERING" in statement:
            # Filtering is used only inside one conversation, never across the table.
            assert ADDRESS in statement, name
    # No statement empties a table or changes the tables themselves.
    assert not any(s.split()[0] in {"TRUNCATE", "DROP", "ALTER", "CREATE", "GRANT"} for s in CQL.values())


def test_the_one_reading_across_callers_asks_only_for_the_kind_and_the_body_of_a_record():
    # C12: the check of references reads every conversation. It is the one statement that names no caller, and
    # it is held to asking for nothing that says whose a record is or which conversation it belongs to.
    assert EVERY_RECORD == "SELECT record_type, body_enc FROM session"
    assert EVERY_RECORD not in CQL.values()
    source = inspect.getsource(conversations_cassandra)
    # It is used in one place, and no other statement is written outside the table of statements.
    assert source.count("EVERY_RECORD") == 2  # where it is defined, and where `references` runs it
    assert source.count("SimpleStatement(") == 1
    assert "def references(self)" in source


def test_a_record_written_before_c12_names_no_rule_set_and_is_still_read():
    import uuid
    from datetime import UTC, datetime

    nobody = StoredSession(uuid.uuid4(), "", "", 0, "", datetime.now(UTC), datetime.now(UTC))
    conversation = Conversation(nobody)
    at = datetime.now(UTC).isoformat()
    # As such records are on the node since C4 to C7: without the field.
    conversations_cassandra_records.into(
        conversation,
        "observation",
        {
            "observation_id": str(uuid.uuid4()),
            "feature_id": "fx.signal_alpha",
            "presence": "present",
            "observation_version": 1,
            "created_at": at,
            "confirmed": True,
            "value": None,
            "modifiers": {},
            "raw_phrase": None,
            "supersedes": None,
            "message_id": None,
        },
    )
    conversations_cassandra_records.into(
        conversation,
        "answer",
        {
            "answer_id": str(uuid.uuid4()),
            "question_id": "fx.q.beta",
            "value": "yes",
            "observation_version": 1,
            "created_at": at,
        },
    )
    assert conversation.observations[0].rule_bundle_id is None and conversation.answers[0].rule_bundle_id is None
    assert sorted(references(conversation)) == [("feature", "fx.signal_alpha"), ("question", "fx.q.beta")]
    # And what is written now says it.
    body = conversations_cassandra_records.observation_body(conversation.observations[0])
    assert "rule_bundle_id" in body and "rule_bundle_id" in conversations_cassandra_records.answer_body(
        conversation.answers[0]
    )
