"""A reviewer changes the wording of a question with several answers (E2E1f2b; decision E168).

The application's role may change a row of `choice_words` only inside a reviewer's transaction (row-level security), as
with the everyday words (migration 0028); it adds and deletes none (the command writes them) and reads all. A change
records who made it and why (`written_by`, `note`).

Revision ID: 0030
Revises: 0029
"""

from alembic import op

revision = "0030"
down_revision = "0029"
branch_labels = None
depends_on = None

APP = "feeltriva_app"
IS_REVIEWER = "current_setting('app.role', true) = 'reviewer'"


def upgrade() -> None:
    op.execute("ALTER TABLE choice_words ADD COLUMN note text")
    op.execute(f"GRANT UPDATE (question, answers, written_by, instructions_sha256, written_at, note) "
               f"ON choice_words TO {APP}")  # fmt: skip
    op.execute("ALTER TABLE choice_words ENABLE ROW LEVEL SECURITY")
    op.execute("CREATE POLICY choice_words_read ON choice_words FOR SELECT USING (true)")
    op.execute(
        f"CREATE POLICY choice_words_change ON choice_words FOR UPDATE USING ({IS_REVIEWER}) WITH CHECK ({IS_REVIEWER})"
    )


def downgrade() -> None:
    for policy in ("choice_words_change", "choice_words_read"):
        op.execute(f"DROP POLICY IF EXISTS {policy} ON choice_words")
    op.execute("ALTER TABLE choice_words DISABLE ROW LEVEL SECURITY")
    op.execute(f"REVOKE UPDATE ON choice_words FROM {APP}")
    op.execute("ALTER TABLE choice_words DROP COLUMN note")
