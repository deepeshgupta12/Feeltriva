"""Other names of conditions, proposed with their evidence and reviewed, for finding evidence only (E2E1g3c2; E176).

One row per condition and other name: the condition's own name when it was proposed, the other name, how it relates to
the condition (the same, an abbreviation, narrower, broader, related), the evidence and its citation, who proposed it,
the clinical implication once stated, and the review status (the history of decisions is in `review_notes`). The scope
is fixed: an approved other name is used to find passages in outside sources and nothing else. It is never shown to
anyone, never merges two conditions and never gives one condition anything of another; a patient-facing use would need
a qualified clinician's approval first (the owner, 2026-12-21).

Proposals are written with the owner's role. The API role reads the rows and sets a decision and the clinical
implication only inside a reviewer transaction.

Revision ID: 0034
Revises: 0033
"""

from alembic import op

revision = "0034"
down_revision = "0033"
branch_labels = None
depends_on = None

APP = "feeltriva_app"
IS_REVIEWER = "current_setting('app.role', true) = 'reviewer'"
RELATIONS = ("exact_synonym", "abbreviation", "narrower", "broader", "related")


def upgrade() -> None:
    op.execute(
        f"""CREATE TABLE condition_aliases (
            alias_id text PRIMARY KEY,
            disease_id text NOT NULL REFERENCES diseases (disease_id),
            original_name text NOT NULL,
            alias text NOT NULL,
            relation text NOT NULL CHECK (relation IN ({", ".join(f"'{r}'" for r in RELATIONS)})),
            evidence jsonb NOT NULL DEFAULT '[]',
            proposed_by text NOT NULL,
            clinical_implication text,
            scope text NOT NULL DEFAULT 'evidence_retrieval' CHECK (scope = 'evidence_retrieval'),
            status review_state NOT NULL DEFAULT 'pending',
            created_at timestamptz NOT NULL DEFAULT now(),
            CHECK (lower(alias) <> lower(original_name))
        )"""
    )
    op.execute("CREATE UNIQUE INDEX condition_aliases_once ON condition_aliases (disease_id, lower(alias))")
    op.execute(f"GRANT SELECT ON condition_aliases TO {APP}")
    op.execute(f"GRANT UPDATE (status, clinical_implication) ON condition_aliases TO {APP}")
    op.execute("ALTER TABLE condition_aliases ENABLE ROW LEVEL SECURITY")
    op.execute(f"CREATE POLICY condition_aliases_read ON condition_aliases FOR SELECT USING ({IS_REVIEWER})")
    op.execute(
        f"CREATE POLICY condition_aliases_review ON condition_aliases FOR UPDATE USING ({IS_REVIEWER}) "
        f"WITH CHECK ({IS_REVIEWER})"
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS condition_aliases")
