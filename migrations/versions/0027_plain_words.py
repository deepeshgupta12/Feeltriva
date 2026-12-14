"""Everyday words for each symptom and other detail (E2E1c1; the owner's decisions E165).

One row per detail: a short name and a yes / no question in words a person without medical training understands,
written by the model and kept only when the checks pass, or later by a reviewer. The stored name of the detail is not
changed. The application's role reads the rows and may not add, change or delete any: the command writes them with the
owner's role.

Revision ID: 0027
Revises: 0026
"""

from alembic import op

revision = "0027"
down_revision = "0026"
branch_labels = None
depends_on = None

APP = "feeltriva_app"


def upgrade() -> None:
    op.execute(
        """CREATE TABLE plain_words (
               feature_id text PRIMARY KEY REFERENCES features (feature_id),
               name text NOT NULL,
               question text NOT NULL,
               written_by text NOT NULL,
               instructions_sha256 text,
               written_at timestamptz NOT NULL DEFAULT now()
           )"""
    )
    op.execute(f"GRANT SELECT ON plain_words TO {APP}")


def downgrade() -> None:
    op.execute("DROP TABLE plain_words")
