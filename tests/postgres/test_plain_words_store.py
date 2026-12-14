"""E2E1c1 (E165), on PostgreSQL: the application's role reads the everyday words and may not add, change or delete
any (migration 0027); they are written by the command with the owner's role."""

from __future__ import annotations

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

pytestmark = pytest.mark.postgres


def test_the_application_reads_the_everyday_words_and_changes_none(db, owner_db):
    if not db.is_postgres:
        pytest.skip("the roles are PostgreSQL's")
    with owner_db.transaction(None, role="migration") as tx:
        tx.execute(
            text(
                "INSERT INTO features (feature_id, preferred_name, kind, value_type, aliases, status)"
                " VALUES ('feat_plain_test', 'invented sign', 'symptom', 'boolean', '[]'::jsonb, 'pending')"
            )
        )
        tx.execute(
            text(
                "INSERT INTO plain_words (feature_id, name, question, written_by)"
                " VALUES ('feat_plain_test', 'an invented sign', 'Do you have the invented sign?', 'test')"
            )
        )
    try:
        with db.transaction(None) as tx:
            assert tx.execute(text("SELECT name FROM plain_words WHERE feature_id = 'feat_plain_test'")).scalar() == (
                "an invented sign"
            )
        for statement in (
            "INSERT INTO plain_words (feature_id, name, question, written_by) VALUES ('feat_plain_test', 'x', 'x?', 'x')",
            "UPDATE plain_words SET name = 'other' WHERE feature_id = 'feat_plain_test'",
            "DELETE FROM plain_words WHERE feature_id = 'feat_plain_test'",
        ):
            with pytest.raises(DBAPIError, match="permission denied"):
                with db.transaction(None) as tx:
                    tx.execute(text(statement))
    finally:
        with owner_db.transaction(None, role="migration") as tx:
            tx.execute(text("DELETE FROM plain_words WHERE feature_id = 'feat_plain_test'"))
            tx.execute(text("DELETE FROM features WHERE feature_id = 'feat_plain_test'"))
