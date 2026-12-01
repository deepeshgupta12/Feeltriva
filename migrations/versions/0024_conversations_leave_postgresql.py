"""Conversations leave PostgreSQL (step C, sub-step C9; owner decisions E25, E27, E28).

Everything in a conversation is kept in Cassandra since C4 to C8. The six tables that held conversations here
are removed with their rules and indexes: `sessions`, `session_messages`, `session_observations`,
`session_answers`, `assessments`, `idempotency_keys`. After this migration no table in PostgreSQL holds
anything a person said or was told.

Two tables that stay pointed at them:

- `audit_events.session_id` pointed at `sessions`. The audit record stays in PostgreSQL and keeps the number of
  the conversation it is about; the database no longer checks that number against a table of its own.
- `assessment_feedback.assessment_id` pointed at `assessments`. The table is from the supplied schema, is empty
  and has no code yet; it keeps the assessment's number in the same way.

The audit record and the 30 days. A conversation is gone 30 days after its start (owner decision E33), and
the record of what was done to it must not keep pointing at it for ever. Until now the foreign key cleared the
link when the session row was deleted. Cassandra removes a conversation by itself and tells nobody, so the
link is cleared by age instead: in a retention run the application may set `session_id` to nothing on an audit
record that is older than 30 days, and may do nothing else to any audit record. The 30 days are written here,
in the database, as in migration 0023. An audit record of a conversation's last days therefore keeps the
number until the record itself is 30 days old; the number is random and points at nothing by then.

To make that possible without loosening anything else, the one rule that let a caller see and write their own
audit records "for every command" becomes two, for reading and for adding. A caller still cannot change or
delete an audit record: there is no rule and no permission for it.

Downgrade puts the six tables back, empty, as migrations 0001 to 0023 had left them. It does not bring
conversations back: they are in Cassandra.

Revision ID: 0024
Revises: 0023
"""

from alembic import op

revision = "0024"
down_revision = "0023"
branch_labels = None
depends_on = None

APP = "feeltriva_app"
OWNER = "current_setting('app.owner_subject', true)"
RUN = "current_setting('app.role', true) = 'retention'"
OLD = "created_at < now() - interval '30 days'"
TABLES = ["idempotency_keys", "assessments", "session_answers", "session_observations", "session_messages", "sessions"]
MINE = f"actor_subject = {OWNER}"


def upgrade() -> None:
    op.execute("ALTER TABLE audit_events DROP CONSTRAINT IF EXISTS audit_events_session_id_fkey")
    op.execute("ALTER TABLE assessment_feedback DROP CONSTRAINT IF EXISTS assessment_feedback_assessment_id_fkey")
    for table in TABLES:
        op.execute(f"DROP TABLE {table}")

    op.execute("DROP POLICY audit_events_owner ON audit_events")
    op.execute(f"CREATE POLICY audit_events_read ON audit_events FOR SELECT USING ({MINE})")
    op.execute(f"CREATE POLICY audit_events_add ON audit_events FOR INSERT WITH CHECK ({MINE})")
    op.execute(f"CREATE POLICY audit_events_retention_read ON audit_events FOR SELECT USING ({RUN} AND {OLD})")
    op.execute(
        f"CREATE POLICY audit_events_retention_unlink ON audit_events FOR UPDATE "
        f"USING ({RUN} AND {OLD}) WITH CHECK (session_id IS NULL)"
    )
    op.execute(f"GRANT UPDATE (session_id) ON audit_events TO {APP}")


def downgrade() -> None:
    op.execute(f"REVOKE UPDATE (session_id) ON audit_events FROM {APP}")
    for policy in (
        "audit_events_retention_unlink",
        "audit_events_retention_read",
        "audit_events_add",
        "audit_events_read",
    ):
        op.execute(f"DROP POLICY IF EXISTS {policy} ON audit_events")
    op.execute(f"CREATE POLICY audit_events_owner ON audit_events USING ({MINE}) WITH CHECK ({MINE})")

    for statement in TABLES_AS_THEY_WERE:
        op.execute(statement)
    # The records that point at a conversation or an assessment are not checked against the empty tables:
    # what they point at is in Cassandra.
    op.execute(
        "ALTER TABLE audit_events ADD CONSTRAINT audit_events_session_id_fkey "
        "FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE SET NULL NOT VALID"
    )
    op.execute(
        "ALTER TABLE assessment_feedback ADD CONSTRAINT assessment_feedback_assessment_id_fkey "
        "FOREIGN KEY (assessment_id) REFERENCES assessments(assessment_id) ON DELETE CASCADE NOT VALID"
    )


# The six tables as `pg_dump --schema-only` gave them at revision 0023: columns and checks (0001, 0002, 0021,
# 0022), keys and indexes (0001, 0002, 0022), row-level security (0003, 0023) and the application's
# permissions (0003).
_VISIBLE = "EXISTS (SELECT 1 FROM sessions s WHERE s.session_id = {table}.session_id)"
TABLES_AS_THEY_WERE = [
    """
CREATE TABLE sessions (
    session_id uuid NOT NULL,
    owner_subject text NOT NULL,
    state text NOT NULL,
    observation_version bigint DEFAULT 0 NOT NULL,
    consent_version text NOT NULL,
    demographics jsonb DEFAULT '{}'::jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    expires_at timestamp with time zone NOT NULL,
    deleted_at timestamp with time zone,
    training_consent boolean DEFAULT false NOT NULL,
    saved boolean DEFAULT false NOT NULL,
    title_encrypted bytea,
    CONSTRAINT sessions_pkey PRIMARY KEY (session_id),
    CONSTRAINT sessions_state_check CHECK (state = ANY (ARRAY['intake', 'clarifying', 'assessing', 'result_ready',
        'urgent_handoff', 'out_of_scope', 'insufficient_information', 'system_unavailable', 'closed'])),
    CONSTRAINT sessions_version_check CHECK (observation_version >= 0)
)
    """,
    """
CREATE TABLE session_messages (
    message_id uuid NOT NULL,
    session_id uuid NOT NULL,
    role text NOT NULL,
    encrypted_content bytea NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT session_messages_pkey PRIMARY KEY (message_id),
    CONSTRAINT session_messages_role_check CHECK (role = ANY (ARRAY['user', 'assistant'])),
    CONSTRAINT session_messages_session_id_fkey FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
)
    """,
    """
CREATE TABLE session_observations (
    observation_id uuid NOT NULL,
    session_id uuid NOT NULL,
    message_id uuid,
    feature_id text,
    raw_phrase_encrypted bytea,
    presence presence_state NOT NULL,
    value jsonb,
    modifiers jsonb DEFAULT '{}'::jsonb NOT NULL,
    confirmed boolean DEFAULT false NOT NULL,
    observation_version bigint NOT NULL,
    supersedes uuid,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT session_observations_pkey PRIMARY KEY (observation_id),
    CONSTRAINT session_observations_no_self_supersede CHECK (supersedes IS NULL OR supersedes <> observation_id),
    CONSTRAINT session_observations_feature_id_fkey FOREIGN KEY (feature_id) REFERENCES features(feature_id),
    CONSTRAINT session_observations_message_id_fkey FOREIGN KEY (message_id)
        REFERENCES session_messages(message_id) ON DELETE SET NULL,
    CONSTRAINT session_observations_session_id_fkey FOREIGN KEY (session_id)
        REFERENCES sessions(session_id) ON DELETE CASCADE,
    CONSTRAINT session_observations_supersedes_fkey FOREIGN KEY (supersedes)
        REFERENCES session_observations(observation_id)
)
    """,
    """
CREATE TABLE session_answers (
    answer_id uuid NOT NULL,
    session_id uuid NOT NULL,
    question_id text NOT NULL,
    value jsonb NOT NULL,
    observation_version bigint NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT session_answers_pkey PRIMARY KEY (answer_id),
    CONSTRAINT session_answers_question_id_fkey FOREIGN KEY (question_id) REFERENCES followup_questions(question_id),
    CONSTRAINT session_answers_session_id_fkey FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
)
    """,
    """
CREATE TABLE assessments (
    assessment_id uuid NOT NULL,
    session_id uuid NOT NULL,
    observation_version bigint NOT NULL,
    status text NOT NULL,
    urgency text NOT NULL,
    candidates jsonb DEFAULT '[]'::jsonb NOT NULL,
    unknowns jsonb DEFAULT '[]'::jsonb NOT NULL,
    evidence_ids jsonb DEFAULT '[]'::jsonb NOT NULL,
    model_release_id text,
    knowledge_release_id text,
    rule_bundle_id text,
    prompt_version text NOT NULL,
    provider_model_id text,
    next_action jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT assessments_pkey PRIMARY KEY (assessment_id),
    CONSTRAINT assessments_status_check CHECK (status = ANY (ARRAY['needs_clarification', 'provisional',
        'urgent_handoff', 'out_of_scope', 'insufficient_information', 'system_unavailable'])),
    CONSTRAINT assessments_urgency_check CHECK (urgency = ANY (ARRAY['not_assessed', 'emergency', 'urgent',
        'routine', 'self_care_with_safety_net'])),
    CONSTRAINT assessments_knowledge_release_id_fkey FOREIGN KEY (knowledge_release_id)
        REFERENCES knowledge_releases(release_id),
    CONSTRAINT assessments_model_release_id_fkey FOREIGN KEY (model_release_id)
        REFERENCES model_releases(model_release_id),
    CONSTRAINT assessments_rule_bundle_id_fkey FOREIGN KEY (rule_bundle_id) REFERENCES rule_bundles(bundle_id),
    CONSTRAINT assessments_session_id_fkey FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
)
    """,
    """
CREATE TABLE idempotency_keys (
    owner_subject text NOT NULL,
    key text NOT NULL,
    request_hash text NOT NULL,
    operation text NOT NULL,
    session_id uuid,
    response_status integer,
    encrypted_response bytea,
    state text NOT NULL,
    expires_at timestamp with time zone NOT NULL,
    CONSTRAINT idempotency_keys_pkey PRIMARY KEY (owner_subject, key),
    CONSTRAINT idempotency_keys_state_check CHECK (state = ANY (ARRAY['in_progress', 'completed', 'failed'])),
    CONSTRAINT idempotency_keys_session_id_fkey FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
)
    """,
    "CREATE INDEX assessments_session_idx ON assessments (session_id, observation_version DESC)",
    "CREATE INDEX idempotency_keys_expiry_idx ON idempotency_keys (expires_at)",
    "CREATE INDEX idempotency_keys_session_idx ON idempotency_keys (session_id)",
    "CREATE INDEX session_answers_session_idx ON session_answers (session_id, observation_version)",
    "CREATE INDEX session_messages_session_idx ON session_messages (session_id)",
    "CREATE INDEX session_observations_session_idx ON session_observations (session_id, observation_version)",
    "CREATE UNIQUE INDEX session_observations_supersedes_uidx ON session_observations (supersedes) "
    "WHERE supersedes IS NOT NULL",
    "CREATE INDEX sessions_owner_idx ON sessions (owner_subject) WHERE deleted_at IS NULL",
    "CREATE INDEX sessions_saved_by_owner ON sessions (owner_subject, created_at DESC) "
    "WHERE saved AND deleted_at IS NULL",
    *(
        statement
        for table in (
            "sessions",
            "session_messages",
            "session_observations",
            "session_answers",
            "assessments",
            "idempotency_keys",
        )
        for statement in (
            f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY",
            f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY",
            f"GRANT SELECT, INSERT, UPDATE, DELETE ON {table} TO {APP}",
        )
    ),
    f"CREATE POLICY sessions_owner ON sessions USING (owner_subject = {OWNER}) WITH CHECK (owner_subject = {OWNER})",
    f"CREATE POLICY sessions_retention_read ON sessions FOR SELECT USING ({RUN} AND {OLD})",
    f"CREATE POLICY sessions_retention_delete ON sessions FOR DELETE USING ({RUN} AND {OLD})",
    f"CREATE POLICY idempotency_keys_owner ON idempotency_keys "
    f"USING (owner_subject = {OWNER}) WITH CHECK (owner_subject = {OWNER})",
    *(
        f"CREATE POLICY {table}_owner ON {table} USING ({_VISIBLE.format(table=table)}) "
        f"WITH CHECK ({_VISIBLE.format(table=table)})"
        for table in ("session_messages", "session_observations", "session_answers", "assessments")
    ),
]
