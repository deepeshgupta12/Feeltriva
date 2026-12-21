"""Evidence from outside sources on the proposed relationships between conditions (E2E1g3b; decision E175).

One row per relationship, source, source version and method of reading it: the status the evidence gives (directly
supported, partially supported, contradicted, ambiguous, no evidence found), what the source covers of the two
conditions, every passage cited with what it says of the proposal, the file's version, checksum and retrieval time,
its licence and credit. A row is never changed: a newer source version, or a new method, is a new row, which names
what changed against the one before it. The status is the source's, not a decision: a relationship is approved or
rejected only by a reviewer (migration 0032).

Rows are written with the owner's role. The API role reads them only inside a reviewer transaction.

Revision ID: 0033
Revises: 0032
"""

from alembic import op

revision = "0033"
down_revision = "0032"
branch_labels = None
depends_on = None

APP = "feeltriva_app"
IS_REVIEWER = "current_setting('app.role', true) = 'reviewer'"
STATUSES = ("directly_supported", "partially_supported", "contradicted", "ambiguous", "no_evidence_found")
COVERAGE = ("evidence_found", "topics_for_both", "topic_for_one", "topic_for_neither", "extraction_failed")


def _one_of(values: tuple[str, ...]) -> str:
    return ", ".join(f"'{v}'" for v in values)


def upgrade() -> None:
    op.execute(
        f"""CREATE TABLE relationship_evidence (
            evidence_id text PRIMARY KEY,
            relationship_id text NOT NULL REFERENCES condition_relationships (relationship_id),
            source text NOT NULL,
            source_version text NOT NULL,
            method text NOT NULL,
            file_sha256 text NOT NULL,
            retrieved_at timestamptz NOT NULL,
            status text NOT NULL CHECK (status IN ({_one_of(STATUSES)})),
            coverage text NOT NULL CHECK (coverage IN ({_one_of(COVERAGE)})),
            citations jsonb NOT NULL DEFAULT '[]',
            topics jsonb NOT NULL DEFAULT '{{}}',
            licence text NOT NULL,
            attribution text NOT NULL,
            changes text,
            error text,
            checked_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE (relationship_id, source, source_version, method)
        )"""
    )
    op.execute(f"GRANT SELECT ON relationship_evidence TO {APP}")
    op.execute("ALTER TABLE relationship_evidence ENABLE ROW LEVEL SECURITY")
    op.execute(f"CREATE POLICY relationship_evidence_read ON relationship_evidence FOR SELECT USING ({IS_REVIEWER})")


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS relationship_evidence")
