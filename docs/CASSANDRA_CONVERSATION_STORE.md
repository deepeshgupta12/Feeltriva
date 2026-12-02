# Conversation store on Apache Cassandra — design for sub-step C1

Status: **boundary confirmed by the owner on 2026-11-16** (decisions E25, E27, E28 in
`DECISIONS.md`). Built: the node, roles, keyspace and tables (C2), the interface the service
works through (C3, section 7a), the store (C4 to C7, section 4a), the 30 days (C8, section
5), and the switch (C9, C10): **the service keeps conversations here and the six PostgreSQL
tables of section 1 are gone.** Running it (copies, backup and restore, room, what to watch) is
in `CASSANDRA_OPERATIONS.md` (C11). The check of references to PostgreSQL is section 7b (C12).
**Step C is complete.**

## 1. What moves and what stays

Owner's instruction: user conversations are recorded in Cassandra, not PostgreSQL.

| Data | Today (PostgreSQL table) | Proposed home |
|---|---|---|
| Session header: owner, state, observation version, consent version, demographics, expiry | `sessions` | **Cassandra** |
| What the user wrote and what the assistant asked | `session_messages` | **Cassandra** |
| Interpreted observations and every correction | `session_observations` | **Cassandra** |
| Follow-up answers | `session_answers` | **Cassandra** |
| Assessments returned to the user | `assessments` | **Cassandra** |
| Replay bodies for idempotent requests (they contain the responses above) | `idempotency_keys` | **Cassandra** |
| Audit events (who did what, counts and versions, never content) | `audit_events` | PostgreSQL, without the foreign key to `sessions` |
| Reference, knowledge and review data; imported dataset cases | `sources`, `diseases`, `features`, `statements`, `dataset_cases`, … | PostgreSQL (unchanged) |

Result: after C9 no table in PostgreSQL holds anything a user said or was told.

**Confirmed.** The owner chose this strict boundary: everything in a conversation moves.

### Two sources of truth

| Store | Source of truth for | Never holds |
|---|---|---|
| PostgreSQL | Data: datasets, diseases, features, aliases, statements, evidence, rules, questions, releases, review state | Anything a user said or was told |
| Cassandra | Conversations: session header, messages, answers, observations and corrections, assessments, summaries, replay bodies | Definitions of entities; it stores their PostgreSQL IDs and the release versions in force |

A conversation record therefore says "feature `fx.signal_alpha` under rules release
`fixture-rules-0`", never the feature's name or definition. Renaming or retiring an entity
happens once, in PostgreSQL.

### New entities discovered from conversations go to PostgreSQL

When learning from conversations (step L) finds something the data does not have yet — a
symptom term nobody mapped, a new alias, a new disease label — it is added to PostgreSQL as a
**new record**, not kept in Cassandra. The flow is one-way and deliberately careful:

1. **Aggregate in Cassandra's domain.** Only consented sessions; candidates are counted by
   normalised term across distinct sessions.
2. **Threshold.** Nothing is raised below a minimum number of distinct sessions (D-L3), which
   also keeps a single user's wording from becoming a record.
3. **Strip.** Only the normalised term and counts cross to PostgreSQL. No sentence, session
   ID or user identity.
4. **De-duplicate.** The term is normalised exactly like the dataset crosswalk (casefold,
   trim, collapse whitespace). If it already exists, the existing record gains provenance;
   no second record is created.
5. **Insert as `pending`.** A new `features` / `diseases` / alias record plus a provenance row
   in the same transaction. Approved records are never changed by discovery.
6. **Review and release.** A reviewer approves; a release publishes; only then is the entity
   served or used for extraction, and later conversation records refer to it by ID.

## 2. What changes technically

| Guarantee | PostgreSQL today | Cassandra |
|---|---|---|
| A write is all-or-nothing | Multi-table transaction | Atomic only inside one partition → one session = one partition |
| Stale version rejected | Row lock + conditional `UPDATE` | Lightweight transaction: `… IF observation_version = ?` |
| Caller isolation | Forced row-level security + service filter | No row-level security. Owner is part of the partition key; service builds every query from the verified token |
| Foreign keys to features and questions | Database constraint | Validation in the service (already done before writing) |
| Correction chain cannot fork | Partial unique index on `supersedes` | Follows from the version condition: two corrections on one version cannot both apply |
| Delete | Row deletes in one transaction | Partition tombstone; data disappears from disk after compaction |
| Expiry | `expires_at` checked by the service | Same check, plus TTL so expired data is removed by the database |

## 3. Tables

One keyspace, `feeltriva_conversations`. Table design follows the queries the service runs.

```sql
-- Everything about one session, in one partition.
CREATE TABLE session (
    owner_subject       text,
    session_id          uuid,
    record_type         text,        -- 'message' | 'observation' | 'answer' | 'assessment' | 'op'
    record_id           timeuuid,    -- time-ordered within a type
    -- session header: static = stored once per partition
    state               text static,
    observation_version bigint static,
    consent_version     text static,
    training_consent    boolean static,  -- added in C2: the separate choice of M3.16
    saved               boolean static,  -- added in C2: kept in the person's list (M3.10)
    title_enc           blob static,     -- added in C2: the person's own title, encrypted
    demographics_enc    blob static,
    created_at          timestamp static,
    expires_at          timestamp static,
    -- one record
    observation_version_at bigint,   -- version this record was written at
    body_enc            blob,        -- encrypted JSON: message text, observation, answer or assessment
    supersedes          timeuuid,    -- observations: the record this one corrects
    idempotency_key     text,        -- 'op' records: which request produced this write
    PRIMARY KEY ((owner_subject, session_id), record_type, record_id)
);

-- Saved history: a caller's sessions, newest first. No conversation content.
CREATE TABLE session_by_owner (
    owner_subject text,
    created_at    timestamp,
    session_id    uuid,
    state         text,
    saved         boolean,    -- added in C2, with the next two, for the list of M3.10
    title_enc     blob,
    expires_at    timestamp,
    deleted_at    timestamp,
    PRIMARY KEY ((owner_subject), created_at, session_id)
) WITH CLUSTERING ORDER BY (created_at DESC, session_id ASC);

-- Reservation of an Idempotency-Key per caller. No response content here.
CREATE TABLE idempotency (
    owner_subject text,
    key           text,
    request_hash  text,
    operation     text,
    session_id    uuid,
    PRIMARY KEY ((owner_subject), key)
);
```

These tables exist since C2: `infra/cassandra/migrations/0001_conversation_tables.cql`, applied by
`python -m feeltriva_api.conversation_schema`. The columns marked "added in C2" were not in the design of C1;
the product gained them in M3.10 and M3.16.

Why this shape:

- **A session is small** (tens to a few hundred records), so one partition per session is well
  within Cassandra's comfortable partition size and makes a whole-session read one query.
- **The owner is in the partition key.** A request for someone else's session computes a
  different partition and finds nothing: the same 404 as today, by construction.
- **Free text and structured bodies are encrypted by the service** before they are sent
  (the Fernet envelope already used), so Cassandra holds ciphertext.

## 4. How each operation maps

| Operation | Cassandra statements |
|---|---|
| Start session | Reserve key (`INSERT … IF NOT EXISTS` in `idempotency`); `INSERT` header `IF NOT EXISTS` in `session`; row in `session_by_owner` |
| Get session | One partition read; the service resolves current observations (not superseded) as it does now |
| Submit observations / answer | One **conditional batch on the session partition**: `UPDATE session SET observation_version = v+1, state = ? … IF observation_version = v`, plus the new message / observation / answer records and an `op` record carrying the idempotency key and encrypted response. Not applied → HTTP 409 |
| Next question | Partition read, then the rule engine (unchanged) |
| Assess | Partition read → rule engine → conditional batch (`IF observation_version = v`) writing the assessment and `op` record |
| Summary | Partition read → `op` record with the encrypted summary |
| Delete | Delete the partition (removes messages, records and replay bodies together); mark `session_by_owner.deleted_at` |

**Idempotent replay without a cross-table transaction.** The reservation in `idempotency`
only says "this caller used this key for this request and session". The response body is
written as an `op` record *inside the session's conditional batch*, so the write and its
replay record succeed or fail together. A retry finds the reservation, checks the request
hash (different → 409), then looks for the `op` record: present → return it; absent → the
first attempt never applied, so run it again (the version condition prevents double
application).

Consistency: `SERIAL` for the conditional statements, `LOCAL_QUORUM` for other reads and
writes.

**Every write to a conversation's partition is conditional, and the node stamps it** (found in C3,
BUG-042). Cassandra stamps a plain write with the clock of the machine that sends it and a
conditional write with its own. Mixed on one partition, a conditional write that is reported as
applied can lose to an earlier plain one, and the version check then lets a stale write
through: measured, 23 of 300 tries on the development machine, and none when the first write
was conditional or stamped by the node. So the store creates the head with `IF NOT EXISTS`,
changes it only in conditional batches, and its connection does not send its own time
(`use_client_timestamp = False`).

## 4a. The store as built in C4 to C7, where it differs from sections 3 and 4

`services/api/feeltriva_api/conversations_cassandra.py`; its statements are the `CQL` table at
the top of that file. Migration `0002_conversation_store.cql` adds three columns:
`session.assessed_version` (static), `session.kept_until` and `idempotency.held_until`.

- **Delete is a conditional batch, not a partition delete.** Cassandra refuses a conditional
  deletion of a whole partition. The batch empties the head `IF observation_version = v`,
  removes the records of every kind, and adds the receipt as a record of the kind `receipt`,
  which the removal does not cover. Afterwards the partition holds the receipt and nothing else.
- **The list holds numbers only.** `session_by_owner` gets `(owner, created_at, session_id)`.
  Whether a conversation is kept, its title and whether a result stands (`assessed_version`
  equal to the version) are read from the heads, at most 2,000 newest per caller.
- **A conversation is read with its head in one query** (`record_type IN (…)`); a conversation
  without records has its head read alone. Messages and kept answers are not read with it.
- **Encrypted beyond the design:** the whole record, with the names of items and questions, and
  the head's personal part with the exact times. Section 3 said "free text and structured bodies".
- **Retry keys:** `held_until` says until when a key is held for an unfinished request (two
  minutes). A key whose request never finished, or whose answer is no longer kept, is taken
  over with `UPDATE … IF held_until = ?`, by one request only.
- **A conditional write that times out** is settled by a reading at `LOCAL_SERIAL` and then
  judged by whether the request's answer row is there.
  A deletion does the same since BUG-044 (it had asked for the receipt without settling first,
  and answered "not found" for a deletion the node finished a moment later); and a try that
  finds the conversation gone and its own receipt there reports the deletion as made.
- **Not used, left in place:** `session.supersedes`, and in `session_by_owner` the columns
  `state`, `saved`, `title_enc`, `expires_at`, `deleted_at`.
- **The audit record** stays in PostgreSQL and names the conversation by its number. Until C9
  a foreign key tied that number to the `sessions` table; migration 0024 removed it with the
  table.
- **The connection is made on first use**, not when the service starts. The readiness check
  (`/readyz`) asks the store and answers 503 with `"conversations": "down"` when the node
  cannot be reached.

Measured on the development node, idle: a start, a change and a read together take about
24 ms (median of 30; slowest 71 ms).

## 5. Deletion, expiry and honesty of the receipt

As built in C8 (decision E124):

- **30 days, kept by the node.** Every row of a conversation is written `USING TTL` with the
  seconds the conversation has left, counted from its start. All of it ends at one moment. The
  list entry and the receipt of a deletion end with it. No run of the service is needed.
- **Behind that:** `default_time_to_live = 2592000` on `session`, `session_by_owner` and
  `idempotency` (migration 0003), for a row that should ever be written without a time.
- **Deletion on request** is the conditional batch of section 4a. For every reader the
  conversation is gone at once.
- **What the node still holds afterwards.** A removed or expired row leaves a marker, and the
  node's files hold the row's bytes until it tidies them: after `gc_grace_seconds` (10 days,
  the default, unchanged) and its next compaction of those files. A copy of the files taken
  earlier holds them until the copy ends. This is why the receipt says `deletion_scheduled`
  and not "deleted".
- **The node's own copies.** It copies every table that is dropped or emptied
  (`auto_snapshot`), by default for ever. `infra/cassandra/start.sh` sets
  `auto_snapshot_ttl: 30d` and the container does not start without it. A copy taken by hand
  has an end only if it is given one (`nodetool snapshot --ttl`); the backup command of C11
  always gives one.
- **Not on Cassandra's side:** the audit record in PostgreSQL names the conversation. The
  service's daily run takes that number away when the record is 30 days old (C9, migration
  0024, `retention.py`). Cassandra tells nobody when it removes a conversation, so this goes
  by the record's own age.

## 6. Access control

- Cassandra authentication and authorisation enabled; the API uses a role limited to
  `SELECT`/`MODIFY` on this keyspace. Schema changes use a separate role (C2). Built in C2: the
  role every Cassandra starts with is barred from logging in on the first set-up.
- Found in C2: Cassandra's `MODIFY` includes `TRUNCATE`, and the two cannot be granted apart.
  The application's role can therefore empty a conversation table. Nothing in the service does;
  the node keeps a snapshot of what a `TRUNCATE` removes, which C8 has to reckon with.
- Every statement is a prepared statement whose partition key comes from the verified
  principal. No tool or endpoint accepts an owner identifier (already true and tested).

## 7. Testing plan

- `ConversationStore` interface with two adapters: in-memory (unit tests, no service needed)
  and Cassandra (integration tests, CI service container).
- The existing API, MCP-parity and contract suites must pass unchanged on both.
- New Cassandra tests: six concurrent writers on one version → one succeeds; five concurrent
  identical retries apply once; another caller cannot address a partition; deleted session is
  unreadable; ciphertext only at rest; TTL expiry.

## 7a. The interface, as built in C3

`services/api/feeltriva_api/conversations.py`. The service loads a whole conversation, decides,
and commits one change. Seven operations; the caller's name is an argument of each.

| Operation | What it promises | On Cassandra (section 4) |
|---|---|---|
| `reserve` | Of requests with one retry key, one is given the key; the others see the earlier use | `INSERT … IF NOT EXISTS` in `idempotency`, with a time-to-live |
| `release` | A key whose request failed is free again | `DELETE … IF` the request has not finished |
| `create` | A new conversation and the answer of the request that started it | Header `IF NOT EXISTS`, the `op` record, the row in `session_by_owner` |
| `load` | The whole conversation, or nothing when it is not this caller's | One partition read |
| `commit` | Head, new records and the request's answer, all or nothing, only at the version read | One conditional batch on the partition |
| `delete` | Everything gone, earlier answers included; only the receipt kept | Partition delete, then the receipt |
| `kept` | The caller's kept conversations, newest first | `session_by_owner`, then the heads |

The order of the two things that are no longer one transaction (decision E122): the retry key is
taken first and held for two minutes until the request finishes; the audit record is written to
PostgreSQL after the change is stored.

Stores: `conversations_cassandra` (the service) and `conversations_memory` (tests). The third,
over the PostgreSQL tables, was removed with the tables in C9. Since C9 the interface has an
eighth operation, `ready`, for the readiness check.
`tests/api/test_conversation_store.py` checks every store through the interface alone; the
Cassandra store has to pass the same file.

## 7b. References to PostgreSQL, as built in C12

Cassandra has no foreign keys to PostgreSQL. In their place:

- **Before writing**, the service takes an identifier only from the release it has loaded: an item
  or question that is not in it is refused (422, `unknown_feature`, `unknown_question`), what a
  text extractor returns outside it is left out, and a condition comes from the release's own
  candidates.
- **Each record names what it was written under**: observations and answers the rule set
  (`rule_bundle_id`, since C12), assessments the rule set, the knowledge release and the prompt
  version.
- **A check reads every identifier the conversations name and looks it up in PostgreSQL**
  (`conversation_references.py`; the store's ninth operation, `references`). Not there:
  *missing*. There but retired or rejected: *out of use*. Each with how often it is named.
  Nothing is dropped or changed. The service runs it once a day with its retention run and
  logs the result; `python -m feeltriva_api.conversation_references` prints it.
- **The one reading across callers.** `SELECT record_type, body_enc FROM session`: the kind and
  the body of each record, not whose it is and not which conversation. What it gives out are
  identifiers of reference data and counts.
- **Samples.** While clinical mode is off the service runs on the synthetic test rule set. Its
  invented conditions are not in PostgreSQL; the check counts them apart and does not call them
  missing (decision E127).

## 8. Costs and risks to accept knowingly

- **No database-enforced ownership.** PostgreSQL row-level security currently backstops a
  forgotten filter; in Cassandra the partition key and code review are the only barriers.
- **Operational weight.** Cassandra needs noticeably more memory than PostgreSQL even idle;
  this development machine is already resource-constrained (see the M1.7 log entry), and CI
  start-up will take longer.
- **Lightweight transactions are slower** than plain writes (several round trips). Fine at
  conversation rates; to be measured in C11.
- **Two databases to back up, restore and secure** instead of one.
- **Step L depends on this store**: learning events are derived from the conversation log, so
  the export path (change data capture or a scheduled reader) is designed in L1 on top of it.
