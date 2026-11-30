"""The application may delete conversations older than 30 days, and no others (M3.16b; owner decision E33).

Until now only the owner of the schema could delete a conversation that had run out of its 30 days, with a
command somebody had to run. The service is to do it by itself, every day, and the service works under the
application's role, which sees one caller's rows at a time.

These two policies let a transaction that says it is a retention run see and delete sessions that are older
than 30 days by the database's own clock. The 30 days are written here, in the database: the application
cannot use a retention run to reach a younger conversation, whatever its code says. What belongs to a session
(messages, observations, answers, assessments) is reachable through the session, as it always was; replay
records and the link of an audit record go with the session by the tables' own foreign keys.

Revision ID: 0023
Revises: 0022
"""

from alembic import op

revision = "0023"
down_revision = "0022"
branch_labels = None
depends_on = None

RUN = "current_setting('app.role', true) = 'retention'"
OLD = "created_at < now() - interval '30 days'"


def upgrade() -> None:
    op.execute(f"CREATE POLICY sessions_retention_read ON sessions FOR SELECT USING ({RUN} AND {OLD})")
    op.execute(f"CREATE POLICY sessions_retention_delete ON sessions FOR DELETE USING ({RUN} AND {OLD})")


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS sessions_retention_delete ON sessions")
    op.execute("DROP POLICY IF EXISTS sessions_retention_read ON sessions")
