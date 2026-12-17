"""Typed relationships between conditions, for a reviewer to approve or reject (E2E1g3a; decisions E172 (3), E174).

One row per proposed relationship: the left condition stands in the relation to the right one (`subtype_of`: the
left is a subtype of the right). The six relations are the owner's: exact synonym, subtype, exacerbation, stage,
associated, broader than. A row keeps the evidence it was proposed on and, once stated, its clinical implication; a
reviewer approves it only with one. Each condition keeps its own identity, links, description, urgency, sources and
classifier mapping: nothing reads this table to give one condition anything of another.

Proposals are written with the owner's role. The API role may read the rows and set a decision and the clinical
implication only inside a reviewer transaction.

Revision ID: 0032
Revises: 0031
"""

from alembic import op

revision = "0032"
down_revision = "0031"
branch_labels = None
depends_on = None

APP = "feeltriva_app"
IS_REVIEWER = "current_setting('app.role', true) = 'reviewer'"
RELATIONS = ("exact_synonym", "subtype_of", "exacerbation_of", "stage_of", "associated_with", "broader_than")


def upgrade() -> None:
    op.execute(
        f"""CREATE TABLE condition_relationships (
            relationship_id text PRIMARY KEY,
            left_id text NOT NULL REFERENCES diseases (disease_id),
            relation text NOT NULL CHECK (relation IN ({", ".join(f"'{r}'" for r in RELATIONS)})),
            right_id text NOT NULL REFERENCES diseases (disease_id),
            left_label text NOT NULL,
            right_label text NOT NULL,
            evidence jsonb NOT NULL DEFAULT '[]',
            clinical_implication text,
            proposed_by text NOT NULL,
            status review_state NOT NULL DEFAULT 'pending',
            created_at timestamptz NOT NULL DEFAULT now(),
            CHECK (left_id <> right_id),
            UNIQUE (left_id, relation, right_id)
        )"""
    )
    op.execute(f"GRANT SELECT ON condition_relationships TO {APP}")
    op.execute(f"GRANT UPDATE (status, clinical_implication) ON condition_relationships TO {APP}")
    op.execute("ALTER TABLE condition_relationships ENABLE ROW LEVEL SECURITY")
    op.execute(
        f"CREATE POLICY condition_relationships_read ON condition_relationships FOR SELECT USING ({IS_REVIEWER})"
    )
    op.execute(
        f"CREATE POLICY condition_relationships_review ON condition_relationships FOR UPDATE USING ({IS_REVIEWER}) "
        f"WITH CHECK ({IS_REVIEWER})"
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS condition_relationships")
