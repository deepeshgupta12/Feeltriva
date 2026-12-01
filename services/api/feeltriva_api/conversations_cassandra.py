"""Conversations on Apache Cassandra (step C, sub-steps C4 to C7), behind `conversations.ConversationStore`.

One conversation is one partition, addressed by the caller's name and the conversation's number. The head of
the conversation is stored once for the partition; what was said, noted, answered and assessed are rows in it.

What this store rests on, each measured on the node before it was written (engineering log, C3 and C4 to C7):

- **Every write to a conversation is conditional and the node stamps it.** A change is one batch that names
  the version it read: `IF observation_version = ?`. Of several that arrive together Cassandra applies one.
  A plain write stamped by this machine beside a conditional one let a stale change through in 23 of 300
  tries (BUG-042), so there is none: the head is made with `IF NOT EXISTS`, changed only in such batches,
  and the connection does not send its own time.
- **The caller's name is in every statement** (`CQL` below; a test reads them). A statement cannot reach a
  conversation without it, so someone else's conversation is not found: there is nothing else to forget.
- **Nothing a person said or was told is stored in the clear.** Every record, and the head's personal part,
  is encrypted by the service before it is sent. In the clear are only what the store must compute with:
  state, version, consent version, the two choices, times, the kind of a record, and the retry key.
- **A conversation is gone 30 days after it started** (owner decision E33; C8). Every row is written with the
  time it has left until then, so the whole conversation goes at one moment, whenever a row was written, and
  the node removes it without any run of the service.
- **The answer of a request is a row of the same batch as its change**, so the two are stored together or
  not at all. A conditional write that times out may still have been applied; the store then asks the node
  for the settled state and looks for that row before it says what happened.
"""

from __future__ import annotations

import base64
import json
import threading
import uuid
from collections.abc import Callable, Sequence
from datetime import UTC, datetime, timedelta
from typing import Any

from cassandra import ConsistencyLevel, OperationTimedOut, WriteTimeout
from cassandra.cluster import Cluster, Session
from cassandra.query import UNSET_VALUE, BatchStatement, PreparedStatement
from cassandra.util import uuid_from_time

from . import conversation_schema as cs
from .conversations import (
    Change,
    Conversation,
    Earlier,
    Kept,
    Replay,
    StoredAnswer,
    StoredAssessment,
    StoredMessage,
    StoredObservation,
    StoredSession,
)
from .crypto import FieldCipher
from .settings import Settings

# The kinds of record a conversation is read with, the kinds a deletion removes, and where the kept answer of
# a request can be: beside its change, or, for a deletion, as the receipt that outlasts it.
RECORDS = ["answer", "assessment", "observation"]
EVERYTHING = ["answer", "assessment", "message", "observation", "op"]
ANSWERS = ["op", "receipt"]
# How many of a caller's conversations are looked through for the kept ones. Conversations are removed after
# 30 days, which bounds the list; a caller with more than this many in 30 days sees the newest.
SCAN = 2000
# How long a conversation is kept, counted from its start (owner decision E33).
KEEP = timedelta(days=30)
HEAD = (
    "state, observation_version, consent_version, training_consent, saved, title_enc, demographics_enc, "
    "assessed_version"
)
ADDRESS = "owner_subject = ? AND session_id = ?"

CQL = {
    # ---- retry keys
    "reserve": (
        "INSERT INTO idempotency (owner_subject, key, request_hash, operation, session_id, held_until) "
        "VALUES (?, ?, ?, ?, ?, ?) IF NOT EXISTS USING TTL ?"
    ),
    "held": "SELECT request_hash, session_id, held_until FROM idempotency WHERE owner_subject = ? AND key = ?",
    "take_over": (
        "UPDATE idempotency USING TTL ? SET request_hash = ?, operation = ?, session_id = ?, held_until = ? "
        "WHERE owner_subject = ? AND key = ? IF held_until = ?"
    ),
    "give_back": "DELETE FROM idempotency WHERE owner_subject = ? AND key = ? IF held_until = ?",
    "forget": "DELETE FROM idempotency WHERE owner_subject = ? AND key = ? IF EXISTS",
    "answer": (
        f"SELECT body_enc, kept_until FROM session WHERE {ADDRESS} AND record_type IN ? "
        "AND idempotency_key = ? ALLOW FILTERING"
    ),
    "keys": f"SELECT idempotency_key FROM session WHERE {ADDRESS} AND record_type = 'op'",
    # ---- a conversation
    "head_new": (
        "INSERT INTO session (owner_subject, session_id, state, observation_version, consent_version, "
        "training_consent, saved, title_enc, demographics_enc, created_at, expires_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?) IF NOT EXISTS USING TTL ?"
    ),
    "head_move": (
        "UPDATE session USING TTL ? SET state = ?, observation_version = ?, saved = ?, title_enc = ?, "
        f"demographics_enc = ?, assessed_version = ? WHERE {ADDRESS} IF observation_version = ?"
    ),
    "head_end": (
        "UPDATE session SET state = null, observation_version = null, consent_version = null, "
        "training_consent = null, saved = null, title_enc = null, demographics_enc = null, created_at = null, "
        f"expires_at = null, assessed_version = null WHERE {ADDRESS} IF observation_version = ?"
    ),
    "record": (
        "INSERT INTO session (owner_subject, session_id, record_type, record_id, observation_version_at, "
        "body_enc, idempotency_key, kept_until) VALUES (?, ?, ?, ?, ?, ?, ?, ?) USING TTL ?"
    ),
    "wipe": f"DELETE FROM session WHERE {ADDRESS} AND record_type = ?",
    "records": f"SELECT record_type, body_enc, {HEAD} FROM session WHERE {ADDRESS} AND record_type IN ?",
    "head": f"SELECT DISTINCT owner_subject, session_id, {HEAD} FROM session WHERE {ADDRESS}",
    "heads": (
        f"SELECT DISTINCT owner_subject, session_id, {HEAD} FROM session WHERE owner_subject = ? AND session_id IN ?"
    ),
    "transcript": f"SELECT body_enc FROM session WHERE {ADDRESS} AND record_type = 'message'",
    # ---- a caller's list: numbers only, no content
    "listed": "INSERT INTO session_by_owner (owner_subject, created_at, session_id) VALUES (?, ?, ?) USING TTL ?",
    "list": "SELECT session_id FROM session_by_owner WHERE owner_subject = ? LIMIT ?",
    "unlisted": "DELETE FROM session_by_owner WHERE owner_subject = ? AND created_at = ? AND session_id = ?",
}


def _utc(value: datetime | None) -> datetime | None:
    """A time as the node gives it back: without a zone, and it is UTC."""
    return value.replace(tzinfo=UTC) if value is not None and value.tzinfo is None else value


def _ms(value: datetime) -> datetime:
    """A time as the node keeps it: to the millisecond."""
    return value.replace(microsecond=value.microsecond // 1000 * 1000)


def _b64(value: bytes | None) -> str | None:
    return base64.b64encode(bytes(value)).decode() if value is not None else None


def _raw(value: str | None) -> bytes | None:
    return base64.b64decode(value) if value is not None else None


def _id(value: str | None) -> uuid.UUID | None:
    return uuid.UUID(value) if value is not None else None


class CassandraConversationStore:
    def __init__(
        self,
        cipher: FieldCipher,
        *,
        key_seconds: int,
        connect: Callable[[], tuple[Cluster, Session]],
    ) -> None:
        self._cipher, self._connect = cipher, connect
        # A retry key is removed by the node itself some time after the service stops answering from it.
        self._key_seconds = key_seconds
        self._opening = threading.Lock()
        self._cluster: Cluster | None = None
        self._live: Session | None = None
        self._prepared: dict[str, PreparedStatement] = {}
        self._prepared_settled: dict[str, PreparedStatement] = {}

    @classmethod
    def later(cls, settings: Settings, cipher: FieldCipher) -> CassandraConversationStore:
        """A store on the node of the settings, as the application's role, which may read and write in the
        conversation keyspace and nothing else. The connection is made when the store is first used."""

        def connect() -> tuple[Cluster, Session]:
            cluster = cs.cluster(settings, cs.app_credentials(settings))
            try:
                session = cluster.connect(settings.cassandra_keyspace)
            except Exception:
                cluster.shutdown()
                raise
            session.use_client_timestamp = False  # the node stamps every write (BUG-042)
            return cluster, session

        return cls(cipher, key_seconds=settings.idempotency_ttl_minutes * 60 + 3600, connect=connect)

    @classmethod
    def open(cls, settings: Settings, cipher: FieldCipher) -> CassandraConversationStore:
        """The same store, connected now. A node that cannot be reached is an error here."""
        store = cls.later(settings, cipher)
        store._opened()
        return store

    def _opened(self) -> Session:
        if self._live is None:
            with self._opening:
                if self._live is None:
                    cluster, session = self._connect()
                    prepared = {name: session.prepare(text) for name, text in CQL.items()}
                    settled: dict[str, PreparedStatement] = {}
                    for name in ("head", "held"):
                        # The same reading, asked so that a conditional write still under way is finished first.
                        settled[name] = session.prepare(CQL[name])
                        settled[name].consistency_level = ConsistencyLevel.LOCAL_SERIAL
                    self._cluster, self._prepared, self._prepared_settled = cluster, prepared, settled
                    self._live = session
        return self._live

    @property
    def _session(self) -> Session:
        return self._opened()

    @property
    def _q(self) -> dict[str, PreparedStatement]:
        self._opened()
        return self._prepared

    @property
    def _settled(self) -> dict[str, PreparedStatement]:
        self._opened()
        return self._prepared_settled

    def close(self) -> None:
        with self._opening:
            if self._cluster is not None:
                self._cluster.shutdown()
            self._cluster, self._live = None, None

    def ready(self) -> bool:
        try:
            # A reading of the list of a caller that does not exist: it finds nothing, and it is answered
            # only when the node is there and the application's role may read the keyspace.
            self._session.execute(self._q["list"], ("(readiness check)", 1)).one()
            return True
        except Exception:  # the readiness check reports; it does not fail
            return False

    # ------------------------------------------------------------------ what is stored, and how it is read back
    def _seal(self, value: dict[str, Any]) -> bytes:
        return self._cipher.encrypt(json.dumps(value, default=str))

    def _open(self, value: Any) -> dict[str, Any]:
        opened: dict[str, Any] = json.loads(self._cipher.decrypt(bytes(value)))
        return opened

    def _head_sealed(self, session: StoredSession) -> bytes:
        # The times are kept exactly here; the node's own time columns hold them to the millisecond.
        return self._seal(
            {
                "demographics": session.demographics,
                "created_at": session.created_at.isoformat(),
                "expires_at": session.expires_at.isoformat(),
            }
        )

    def _head(self, owner: str, session_id: uuid.UUID, row: Any) -> StoredSession | None:
        if row is None or row.state is None:  # never started, or deleted
            return None
        personal = self._open(row.demographics_enc)
        return StoredSession(
            session_id=session_id,
            owner_subject=owner,
            state=row.state,
            observation_version=row.observation_version,
            consent_version=row.consent_version,
            created_at=datetime.fromisoformat(personal["created_at"]),
            expires_at=datetime.fromisoformat(personal["expires_at"]),
            training_consent=bool(row.training_consent),
            saved=bool(row.saved),
            title_encrypted=bytes(row.title_enc) if row.title_enc is not None else None,
            demographics=personal["demographics"] or {},
        )

    @staticmethod
    def _left(session: StoredSession) -> int:
        """The seconds a conversation has left of its 30 days. Every row written for it is given this, so
        that all of it ends at the same moment. Counted by the real clock: it is the node that removes it."""
        return max(1, int((session.created_at + KEEP - datetime.now(UTC)).total_seconds()))

    def _rows(self, session: StoredSession, change: Change, replay: Replay | None, kind: str = "op") -> list[tuple]:
        """The rows a change adds: one per record, and the answer of the request that made it."""
        address, left = (session.owner_subject, session.session_id), self._left(session)
        rows: list[tuple] = []

        def row(
            record_type: str, at: datetime, version: Any, body: bytes, key: Any = UNSET_VALUE, kept: Any = UNSET_VALUE
        ):
            rows.append((*address, record_type, uuid_from_time(at), version, body, key, kept, left))

        for m in change.messages:
            sealed = self._seal(
                {
                    "message_id": str(m.message_id),
                    "role": m.role,
                    "content": _b64(m.encrypted_content),
                    "created_at": m.created_at.isoformat(),
                }
            )
            row("message", m.created_at, UNSET_VALUE, sealed)
        for o in change.observations:
            sealed = self._seal(
                {
                    "observation_id": str(o.observation_id),
                    "feature_id": o.feature_id,
                    "presence": o.presence,
                    "observation_version": o.observation_version,
                    "created_at": o.created_at.isoformat(),
                    "confirmed": o.confirmed,
                    "value": o.value,
                    "modifiers": o.modifiers,
                    "raw_phrase": _b64(o.raw_phrase_encrypted),
                    "supersedes": str(o.supersedes) if o.supersedes else None,
                    "message_id": str(o.message_id) if o.message_id else None,
                }
            )
            row("observation", o.created_at, o.observation_version, sealed)
        for a in change.answers:
            sealed = self._seal(
                {
                    "answer_id": str(a.answer_id),
                    "question_id": a.question_id,
                    "value": a.value,
                    "observation_version": a.observation_version,
                    "created_at": a.created_at.isoformat(),
                }
            )
            row("answer", a.created_at, a.observation_version, sealed)
        for s in change.assessments:
            sealed = self._seal(
                {
                    "assessment_id": str(s.assessment_id),
                    "observation_version": s.observation_version,
                    "status": s.status,
                    "urgency": s.urgency,
                    "next_action": s.next_action,
                    "prompt_version": s.prompt_version,
                    "created_at": s.created_at.isoformat(),
                    "candidates": s.candidates,
                    "unknowns": s.unknowns,
                    "evidence_ids": s.evidence_ids,
                    "knowledge_release_id": s.knowledge_release_id,
                    "rule_bundle_id": s.rule_bundle_id,
                    "model_release_id": s.model_release_id,
                }
            )
            row("assessment", s.created_at, s.observation_version, sealed)
        if replay is not None:
            # Already encrypted by the service. It is stored as it came.
            row(kind, datetime.now(UTC), UNSET_VALUE, replay.response, replay.key, replay.expires_at)
        return rows

    def _record(self, conversation: Conversation, record_type: str, sealed: Any) -> None:
        body = self._open(sealed)
        at = datetime.fromisoformat(body["created_at"])
        if record_type == "observation":
            conversation.observations.append(
                StoredObservation(
                    observation_id=uuid.UUID(body["observation_id"]),
                    feature_id=body["feature_id"],
                    presence=body["presence"],
                    observation_version=body["observation_version"],
                    created_at=at,
                    confirmed=bool(body["confirmed"]),
                    value=body["value"],
                    modifiers=body["modifiers"] or {},
                    raw_phrase_encrypted=_raw(body["raw_phrase"]),
                    supersedes=_id(body["supersedes"]),
                    message_id=_id(body["message_id"]),
                )
            )
        elif record_type == "answer":
            conversation.answers.append(
                StoredAnswer(
                    answer_id=uuid.UUID(body["answer_id"]),
                    question_id=body["question_id"],
                    value=body["value"],
                    observation_version=body["observation_version"],
                    created_at=at,
                )
            )
        elif record_type == "assessment":
            conversation.assessments.append(
                StoredAssessment(
                    assessment_id=uuid.UUID(body["assessment_id"]),
                    observation_version=body["observation_version"],
                    status=body["status"],
                    urgency=body["urgency"],
                    next_action=body["next_action"] or {},
                    prompt_version=body["prompt_version"],
                    created_at=at,
                    candidates=body["candidates"] or [],
                    unknowns=body["unknowns"] or [],
                    evidence_ids=body["evidence_ids"] or [],
                    knowledge_release_id=body["knowledge_release_id"],
                    rule_bundle_id=body["rule_bundle_id"],
                    model_release_id=body["model_release_id"],
                )
            )

    # ------------------------------------------------------------------ conditional writes
    def _conditional(self, statement: Any, parameters: Sequence[Any] | None, landed: Callable[[], bool]) -> bool:
        """Run a conditional write and say whether it was applied. When the node does not answer in time the
        write may or may not have been applied: `landed` is then asked, after the node has settled it."""
        try:
            return bool(self._session.execute(statement, parameters).was_applied)
        except (WriteTimeout, OperationTimedOut):
            return landed()

    def _batch(
        self, head: tuple[str, tuple], rows: list[tuple], also: Sequence[tuple[str, tuple]] = ()
    ) -> BatchStatement:
        batch = BatchStatement()
        batch.add(self._q[head[0]], head[1])
        for name, parameters in also:
            batch.add(self._q[name], parameters)
        for row in rows:
            batch.add(self._q["record"], row)
        return batch

    def _answer(self, owner: str, session_id: uuid.UUID, key: str) -> tuple[bytes, datetime] | None:
        """The kept answer of the request that used this key on this conversation: the latest, if any."""
        found: list[tuple[bytes, datetime]] = []
        for row in self._session.execute(self._q["answer"], (owner, session_id, ANSWERS, key)):
            kept_until = _utc(row.kept_until)
            if row.body_enc is not None and kept_until is not None:
                found.append((bytes(row.body_enc), kept_until))
        return max(found, key=lambda pair: pair[1]) if found else None

    def _stored_with(self, session: StoredSession, replay: Replay | None) -> bool:
        """After a write that timed out: whether it is there. The node settles any conditional write still under
        way before it answers this reading."""
        address = (session.owner_subject, session.session_id)
        row = self._session.execute(self._settled["head"], address).one()
        if replay is not None:
            answer = self._answer(*address, replay.key)
            return answer is not None and answer[0] == replay.response
        head = self._head(*address, row)
        return head is not None and (head.observation_version, head.state, head.saved, head.title_encrypted) == (
            session.observation_version,
            session.state,
            session.saved,
            session.title_encrypted,
        )

    # ------------------------------------------------------------------ retry keys
    def reserve(
        self,
        owner: str,
        key: str,
        request_hash: str,
        operation: str,
        session_id: uuid.UUID,
        now: datetime,
        expires_at: datetime,
    ) -> Earlier | None:
        mine = (request_hash, operation, session_id, expires_at)
        try:
            taken = self._session.execute(self._q["reserve"], (owner, key, *mine, self._key_seconds)).one()
            if taken.applied:
                return None
            held = taken
        except (WriteTimeout, OperationTimedOut):
            held = self._session.execute(self._settled["held"], (owner, key)).one()
            if held is None:
                return Earlier(request_hash, None)  # not settled: the caller is told to try again
            if (held.request_hash, held.session_id, _utc(held.held_until)) == (
                request_hash,
                session_id,
                _ms(expires_at),
            ):
                return None  # the node took the key for this request and its answer was lost on the way
        answer = self._answer(owner, held.session_id, key) if held.session_id is not None else None
        if answer is not None and answer[1] > now:
            return Earlier(held.request_hash, answer[0])
        held_until = _utc(held.held_until)
        if answer is None and held_until is not None and held_until > now:
            return Earlier(held.request_hash, None)  # a request with this key is being processed
        # The earlier use is over: its answer is no longer kept, or its request never finished. The key is
        # taken over, and only by one of those that try.
        took = self._conditional(
            self._q["take_over"],
            (self._key_seconds, *mine, owner, key, held.held_until),
            lambda: False,
        )
        return None if took else Earlier(held.request_hash, None)

    def release(self, owner: str, key: str) -> None:
        held = self._session.execute(self._q["held"], (owner, key)).one()
        if held is None:
            return
        if held.session_id is not None and self._answer(owner, held.session_id, key) is not None:
            return  # the request finished: its answer stays for a retry
        self._conditional(self._q["give_back"], (owner, key, held.held_until), lambda: False)

    # ------------------------------------------------------------------ conversations
    def create(self, session: StoredSession, replay: Replay) -> None:
        address = (session.owner_subject, session.session_id)
        # Listed first: a number in the list without a conversation is skipped when the list is read; a
        # conversation that is not in the list would be lost to its owner.
        left = self._left(session)
        self._session.execute(self._q["listed"], (session.owner_subject, session.created_at, session.session_id, left))
        head = (
            *address,
            session.state,
            session.observation_version,
            session.consent_version,
            session.training_consent,
            session.saved,
            session.title_encrypted if session.title_encrypted is not None else UNSET_VALUE,
            self._head_sealed(session),
            session.created_at,
            session.expires_at,
            left,
        )
        batch = self._batch(("head_new", head), self._rows(session, Change(), replay))
        if not self._conditional(batch, None, lambda: self._stored_with(session, replay)):
            raise ValueError("a conversation with this number exists already")

    def load(self, owner: str, session_id: uuid.UUID) -> Conversation | None:
        # The records come with the head they belong to, in one reading. A conversation without records has
        # none to come with; its head is read alone, and that is still one moment: records are only added, so
        # there were none either when the head was read.
        rows = list(self._session.execute(self._q["records"], (owner, session_id, RECORDS)))
        row = rows[0] if rows else self._session.execute(self._q["head"], (owner, session_id)).one()
        head = self._head(owner, session_id, row)
        if head is None:
            return None
        conversation = Conversation(head)
        for record in rows:
            self._record(conversation, record.record_type, record.body_enc)
        conversation.observations.sort(key=lambda o: (o.observation_version, o.created_at))
        conversation.answers.sort(key=lambda a: (a.observation_version, a.created_at))
        conversation.assessments.sort(key=lambda a: a.created_at)
        return conversation

    def commit(
        self, session: StoredSession, expected_version: int, change: Change, replay: Replay | None = None
    ) -> bool:
        assessed = max((a.observation_version for a in change.assessments), default=None)
        head = (
            self._left(session),
            session.state,
            session.observation_version,
            session.saved,
            session.title_encrypted,
            self._head_sealed(session),
            assessed if assessed is not None else UNSET_VALUE,
            session.owner_subject,
            session.session_id,
            expected_version,
        )
        batch = self._batch(("head_move", head), self._rows(session, change, replay))
        return self._conditional(batch, None, lambda: self._stored_with(session, replay))

    def delete(self, owner: str, session_id: uuid.UUID, replay: Replay, now: datetime) -> bool:
        address = (owner, session_id)
        for _ in range(3):  # a change that lands between the reading and the deletion: read again
            row = self._session.execute(self._q["head"], address).one()
            head = self._head(owner, session_id, row)
            if head is None:
                return False
            earlier = {r.idempotency_key for r in self._session.execute(self._q["keys"], address)}
            # One batch: the head is emptied if the conversation is still as it was read, every record and
            # every kept answer is removed, and the receipt is added. The receipt is a kind of its own, so
            # the removal of the kept answers does not take it with them.
            batch = self._batch(
                ("head_end", (*address, head.observation_version)),
                self._rows(head, Change(), replay, kind="receipt"),
                [("wipe", (*address, kind)) for kind in EVERYTHING],
            )
            if self._conditional(batch, None, lambda: self._answer(owner, session_id, replay.key) is not None):
                self._session.execute(self._q["unlisted"], (owner, head.created_at, session_id))
                for key in earlier - {replay.key, None}:
                    # The keys of the earlier requests point at answers that are gone.
                    self._conditional(self._q["forget"], (owner, key), lambda: False)
                return True
        return False

    def kept(self, owner: str, limit: int) -> list[Kept]:
        numbers = [row.session_id for row in self._session.execute(self._q["list"], (owner, SCAN))]
        found: list[tuple[StoredSession, bool]] = []
        for start in range(0, len(numbers), 100):
            for row in self._session.execute(self._q["heads"], (owner, numbers[start : start + 100])):
                head = self._head(owner, row.session_id, row)
                # The head says whether a conversation is kept and still there. The list only says where to look.
                if head is not None and head.saved:
                    found.append((head, row.assessed_version == head.observation_version))
        found.sort(key=lambda pair: str(pair[0].session_id))
        found.sort(key=lambda pair: pair[0].created_at, reverse=True)
        return [Kept(head, assessed) for head, assessed in found[:limit]]

    # -- for tests: what is held, without going through the service ------------------------------------
    def transcript(self, owner: str, session_id: uuid.UUID) -> list[StoredMessage]:
        messages = []
        for row in self._session.execute(self._q["transcript"], (owner, session_id)):
            body = self._open(row.body_enc)
            messages.append(
                StoredMessage(
                    message_id=uuid.UUID(body["message_id"]),
                    role=body["role"],
                    encrypted_content=_raw(body["content"]) or b"",
                    created_at=datetime.fromisoformat(body["created_at"]),
                )
            )
        return sorted(messages, key=lambda m: m.created_at)
