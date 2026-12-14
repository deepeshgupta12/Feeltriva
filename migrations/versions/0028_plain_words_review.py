"""A reviewer changes the everyday words of a detail (E2E1c2; decision E165).

The application's role may add or change a row of `plain_words` only inside a reviewer's transaction (row-level
security), as with the links a reviewer makes (migration 0019); it still deletes none and reads all, since the serving
bundle is assembled from them. A change records who made it and why (`written_by`, `note`).

Revision ID: 0028
Revises: 0027
"""

from alembic import op

revision = "0028"
down_revision = "0027"
branch_labels = None
depends_on = None

APP = "feeltriva_app"
IS_REVIEWER = "current_setting('app.role', true) = 'reviewer'"


def upgrade() -> None:
    op.execute("ALTER TABLE plain_words ADD COLUMN note text")
    op.execute(f"GRANT INSERT, UPDATE (name, question, written_by, instructions_sha256, written_at, note) "
               f"ON plain_words TO {APP}")  # fmt: skip
    op.execute("ALTER TABLE plain_words ENABLE ROW LEVEL SECURITY")
    op.execute("CREATE POLICY plain_words_read ON plain_words FOR SELECT USING (true)")
    op.execute(f"CREATE POLICY plain_words_add ON plain_words FOR INSERT WITH CHECK ({IS_REVIEWER})")
    op.execute(
        f"CREATE POLICY plain_words_change ON plain_words FOR UPDATE USING ({IS_REVIEWER}) WITH CHECK ({IS_REVIEWER})"
    )


def downgrade() -> None:
    for policy in ("plain_words_change", "plain_words_add", "plain_words_read"):
        op.execute(f"DROP POLICY IF EXISTS {policy} ON plain_words")
    op.execute("ALTER TABLE plain_words DISABLE ROW LEVEL SECURITY")
    op.execute(f"REVOKE INSERT, UPDATE ON plain_words FROM {APP}")
    op.execute("ALTER TABLE plain_words DROP COLUMN note")
