"""E2E1f2a and E2E1f2b (E168), on PostgreSQL: the application's role reads the wording of the questions with several
answers; it may change one only inside a reviewer's transaction (migration 0030) and add or delete none. The command
writes them with the owner's role."""

from __future__ import annotations

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

pytestmark = pytest.mark.postgres

CHANGE = "UPDATE choice_words SET question = 'other?' WHERE feature_id = :f"


def test_the_application_reads_the_wording_of_a_question_and_only_a_reviewer_changes_one(db, owner_db):
    if not db.is_postgres:
        pytest.skip("the roles are PostgreSQL's")
    feature = "feat_choice_test_q"
    with owner_db.transaction(None, role="migration") as tx:
        tx.execute(
            text(
                "INSERT INTO features (feature_id, preferred_name, kind, value_type, aliases, status)"
                " VALUES (:f, 'invented question', 'symptom', 'boolean', '[]'::jsonb, 'pending')"
            ),
            {"f": feature},
        )
        tx.execute(
            text(
                "INSERT INTO choice_words (feature_id, question, answers, written_by)"
                """ VALUES (:f, 'How does it feel?', '{"V_1": "tearing"}'::jsonb, 'test')"""
            ),
            {"f": feature},
        )
    try:
        with db.transaction(None) as tx:
            row = tx.execute(text("SELECT question, answers FROM choice_words WHERE feature_id = :f"), {"f": feature})
            assert tuple(row.one()) == ("How does it feel?", {"V_1": "tearing"})
        # Outside a reviewer's transaction a change changes nothing; adding and deleting are refused to anyone.
        with db.transaction("someone") as tx:
            assert tx.execute(text(CHANGE), {"f": feature}).rowcount == 0
        for statement in (
            "DELETE FROM choice_words WHERE feature_id = :f",
            "INSERT INTO choice_words (feature_id, question, answers, written_by) VALUES (:f, 'x?', '{}'::jsonb, 'x')",
        ):
            with pytest.raises(DBAPIError, match="permission denied"):
                with db.transaction("a-reviewer", role="reviewer") as tx:
                    tx.execute(text(statement), {"f": feature})
        with db.transaction("a-reviewer", role="reviewer") as tx:
            assert tx.execute(text(CHANGE), {"f": feature}).rowcount == 1
        # E2E1f3a (migration 0031): which detail a question is asked after is the source's; a reviewer cannot change it.
        with pytest.raises(DBAPIError, match="permission denied"):
            with db.transaction("a-reviewer", role="reviewer") as tx:
                tx.execute(text("UPDATE choice_words SET follows = :f WHERE feature_id = :f"), {"f": feature})
    finally:
        with owner_db.transaction(None, role="migration") as tx:
            tx.execute(text("DELETE FROM choice_words WHERE feature_id = :f"), {"f": feature})
            tx.execute(text("DELETE FROM features WHERE feature_id = :f"), {"f": feature})
