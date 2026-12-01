-- The tables of the conversation store (design: docs/CASSANDRA_CONVERSATION_STORE.md, section 3).
--
-- Run inside the conversation keyspace by `python -m feeltriva_api.conversation_schema`, which creates the
-- keyspace itself because its replication differs from one environment to the next. Nothing here names the
-- keyspace.
--
-- A migration that has been applied is never edited. A change is a new file with the next number.

-- Everything about one session, in one partition. The caller is part of the partition key: a request for
-- another caller's session addresses another partition and finds nothing.
CREATE TABLE IF NOT EXISTS session (
    owner_subject          text,
    session_id             uuid,
    record_type            text,       -- 'message' | 'observation' | 'answer' | 'assessment' | 'op'
    record_id              timeuuid,   -- ordered by time within a type
    -- The session itself: stored once for the partition.
    state                  text static,
    observation_version    bigint static,
    consent_version        text static,
    training_consent       boolean static,   -- the separate choice (M3.16)
    saved                  boolean static,   -- kept in the person's list (M3.10)
    title_enc              blob static,      -- the person's own title, encrypted by the service
    demographics_enc       blob static,
    created_at             timestamp static,
    expires_at             timestamp static,
    -- One record.
    observation_version_at bigint,     -- the version this record was written at
    body_enc               blob,       -- encrypted by the service: message, observation, answer or assessment
    supersedes             timeuuid,   -- an observation: the record it corrects
    idempotency_key        text,       -- an 'op' record: the request that made this write
    PRIMARY KEY ((owner_subject, session_id), record_type, record_id)
);

-- A caller's sessions, newest first, for the list of kept conversations. No content of a conversation.
CREATE TABLE IF NOT EXISTS session_by_owner (
    owner_subject text,
    created_at    timestamp,
    session_id    uuid,
    state         text,
    saved         boolean,
    title_enc     blob,
    expires_at    timestamp,
    deleted_at    timestamp,
    PRIMARY KEY ((owner_subject), created_at, session_id)
) WITH CLUSTERING ORDER BY (created_at DESC, session_id ASC);

-- The reservation of an Idempotency-Key by a caller. The answer itself is kept with the session.
CREATE TABLE IF NOT EXISTS idempotency (
    owner_subject text,
    key           text,
    request_hash  text,
    operation     text,
    session_id    uuid,
    PRIMARY KEY ((owner_subject), key)
);
