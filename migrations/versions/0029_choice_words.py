"""The questions with several answers in a doctor's words, and their answers in everyday words (E2E1f2a, E168).

One row per question (its detail): the question as a doctor asks it, and the answers that passed the checks, by the
source's answer code. An answer without words here keeps the source's own; a 0 to 10 scale has none. Written by the
model when the checks pass, with the hash of the instructions it was given. The application's role reads the rows and
may not add, change or delete any: the command writes them with the owner's role.

Revision ID: 0029
Revises: 0028
"""

from alembic import op

revision = "0029"
down_revision = "0028"
branch_labels = None
depends_on = None

APP = "feeltriva_app"


def upgrade() -> None:
    op.execute(
        """CREATE TABLE choice_words (
               feature_id text PRIMARY KEY REFERENCES features (feature_id),
               question text NOT NULL,
               answers jsonb NOT NULL DEFAULT '{}'::jsonb,
               written_by text NOT NULL,
               instructions_sha256 text,
               written_at timestamptz NOT NULL DEFAULT now()
           )"""
    )
    op.execute(f"GRANT SELECT ON choice_words TO {APP}")


def downgrade() -> None:
    op.execute("DROP TABLE choice_words")
