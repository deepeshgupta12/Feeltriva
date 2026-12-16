"""The detail a question with several answers is asked after (E2E1f3a; decision E169).

The publisher names, for each question, the question it is asked after (`code_question`): how strong a pain is, after
"Do you have pain somewhere?". The wording command stores that detail beside the wording; the serving bundle asks the
question only once the detail is there. It is the source's, so the application's role reads it and changes it nowhere:
the column is not among those migration 0030 lets a reviewer change.

Revision ID: 0031
Revises: 0030
"""

from alembic import op

revision = "0031"
down_revision = "0030"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE choice_words ADD COLUMN follows text REFERENCES features (feature_id)")


def downgrade() -> None:
    op.execute("ALTER TABLE choice_words DROP COLUMN follows")
