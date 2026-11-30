"""Saved history (M3.10): whether the person chose to keep a conversation in their list, and its title.

`saved` is false unless the person chose it, for the conversations that exist as well. The title is the person's
own text, so it is kept encrypted like their other words. The index serves the list of one caller's kept
conversations, newest first.

Revision ID: 0022
Revises: 0021
"""

from alembic import op

revision = "0022"
down_revision = "0021"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE sessions ADD COLUMN saved boolean NOT NULL DEFAULT false")
    op.execute("ALTER TABLE sessions ADD COLUMN title_encrypted bytea")
    op.execute(
        "CREATE INDEX sessions_saved_by_owner ON sessions (owner_subject, created_at DESC) "
        "WHERE saved AND deleted_at IS NULL"
    )


def downgrade() -> None:
    op.execute("DROP INDEX sessions_saved_by_owner")
    op.execute("ALTER TABLE sessions DROP COLUMN title_encrypted")
    op.execute("ALTER TABLE sessions DROP COLUMN saved")
