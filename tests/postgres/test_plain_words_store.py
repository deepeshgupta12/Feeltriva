"""E2E1c1 and E2E1c2 (E165), on PostgreSQL: the application's role reads the everyday words; it may add or change one
only inside a reviewer's transaction (migration 0028) and delete none. The command writes them with the owner's role."""

from __future__ import annotations

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

pytestmark = pytest.mark.postgres

ADD = "INSERT INTO plain_words (feature_id, name, question, written_by) VALUES (:f, 'x', 'x?', 'x')"
CHANGE = "UPDATE plain_words SET name = 'other' WHERE feature_id = :f"


def test_the_application_reads_the_everyday_words_and_only_a_reviewer_adds_or_changes_one(db, owner_db):
    if not db.is_postgres:
        pytest.skip("the roles are PostgreSQL's")
    worded, bare = "feat_plain_test_w", "feat_plain_test_b"
    with owner_db.transaction(None, role="migration") as tx:
        for feature_id in (worded, bare):
            tx.execute(
                text(
                    "INSERT INTO features (feature_id, preferred_name, kind, value_type, aliases, status)"
                    " VALUES (:f, 'invented sign', 'symptom', 'boolean', '[]'::jsonb, 'pending')"
                ),
                {"f": feature_id},
            )
        tx.execute(
            text(
                "INSERT INTO plain_words (feature_id, name, question, written_by)"
                " VALUES (:f, 'an invented sign', 'Do you have the invented sign?', 'test')"
            ),
            {"f": worded},
        )
    try:
        with db.transaction(None) as tx:
            assert tx.execute(text("SELECT name FROM plain_words WHERE feature_id = :f"), {"f": worded}).scalar() == (
                "an invented sign"
            )
        # Outside a reviewer's transaction: an added row is refused, a change changes nothing, nothing is deleted.
        with pytest.raises(DBAPIError, match="row-level security"):
            with db.transaction("someone") as tx:
                tx.execute(text(ADD), {"f": bare})
        with db.transaction("someone") as tx:
            assert tx.execute(text(CHANGE), {"f": worded}).rowcount == 0
        with pytest.raises(DBAPIError, match="permission denied"):
            with db.transaction("a-reviewer", role="reviewer") as tx:
                tx.execute(text("DELETE FROM plain_words WHERE feature_id = :f"), {"f": worded})
        # Inside a reviewer's transaction both are allowed.
        with db.transaction("a-reviewer", role="reviewer") as tx:
            tx.execute(text(ADD), {"f": bare})
            assert tx.execute(text(CHANGE), {"f": worded}).rowcount == 1
    finally:
        with owner_db.transaction(None, role="migration") as tx:
            tx.execute(text("DELETE FROM plain_words WHERE feature_id IN (:w, :b)"), {"w": worded, "b": bare})
            tx.execute(text("DELETE FROM features WHERE feature_id IN (:w, :b)"), {"w": worded, "b": bare})
