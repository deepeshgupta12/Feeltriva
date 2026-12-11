"""The learning copy of conversations with training consent (L1b; the owner's decisions E156).

One row per thing that happened in such a conversation, copied as it happened. A row names neither the person nor
the conversation (a one-way code), and stays when the conversation is deleted. The application's role may add rows
and may not read, change or delete any: the copy is read by the training pipeline with its own role.

Revision ID: 0026
Revises: 0025
"""

from alembic import op

revision = "0026"
down_revision = "0025"
branch_labels = None
depends_on = None

APP = "feeltriva_app"


def upgrade() -> None:
    op.execute(
        """CREATE TABLE learning_events (
               event_id uuid PRIMARY KEY,
               conversation_code text NOT NULL,
               kind text NOT NULL,
               payload jsonb NOT NULL DEFAULT '{}'::jsonb,
               consent_version text NOT NULL,
               rule_bundle_id text,
               created_at timestamptz NOT NULL DEFAULT now()
           )"""
    )
    op.execute("CREATE INDEX ix_learning_events_conversation_code ON learning_events (conversation_code)")
    op.execute(f"GRANT INSERT ON learning_events TO {APP}")


def downgrade() -> None:
    op.execute("DROP TABLE learning_events")
