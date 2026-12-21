"""Evidence read with the conditions' approved other names, versioned by them (E2E1g3c3b; decision E178).

A relationship's evidence depends on the source file, the rules and the approved other names of its two conditions
(migration 0034). Each row now records a fingerprint of those names ('' when there are none, as for every row stored
before this migration). A run adds a row for a relationship whenever its current setting (source version, rules,
fingerprint) differs from its latest row: approving an other name, and rejecting it again, each give a new row, and
no row is ever changed. The one-row-per-version-and-method rule of migration 0033 is therefore replaced by the
identifier alone.

Revision ID: 0035
Revises: 0034
"""

from alembic import op

revision = "0035"
down_revision = "0034"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE relationship_evidence ADD COLUMN alias_fingerprint text NOT NULL DEFAULT ''")
    op.execute(
        "ALTER TABLE relationship_evidence DROP CONSTRAINT relationship_evidence_relationship_id_source_source_version_key"
    )


def downgrade() -> None:
    op.execute(
        "ALTER TABLE relationship_evidence ADD CONSTRAINT relationship_evidence_relationship_id_source_source_version_key "
        "UNIQUE (relationship_id, source, source_version, method)"
    )
    op.execute("ALTER TABLE relationship_evidence DROP COLUMN alias_fingerprint")
