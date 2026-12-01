"""The statements of the Cassandra store, read without a node (C7).

Cassandra has no row-level security. What stands in its place is that the caller's name is part of every
address: these tests read every statement the store can send and check that none can reach a conversation,
a list or a retry key without it.
"""

from __future__ import annotations

import re

from feeltriva_api.conversations_cassandra import ADDRESS, CQL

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
