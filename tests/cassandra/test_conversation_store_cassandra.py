"""What is particular to the Cassandra store, against a real node (C4 to C7).

What every store has to keep is checked for this store too, in `tests/api/test_conversation_store.py`. Here:
what happens when the node does not answer a conditional write in time, and that the node itself refuses a
question that leaves the caller out.

    TEST_CASSANDRA_CONTACT_POINT=127.0.0.1 TEST_CASSANDRA_PORT=9043 uv run pytest tests/cassandra

Each run works in a keyspace and with an application role of its own, removed after it. Invented rows only.
"""

from __future__ import annotations

import os
import time
import uuid
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import pytest
from cassandra import InvalidRequest, OperationTimedOut
from cassandra.query import BatchStatement
from feeltriva_api import conversation_schema as cs
from feeltriva_api.conversations import Change, Replay, StoredObservation, StoredSession
from feeltriva_api.conversations_cassandra import CassandraConversationStore
from feeltriva_api.crypto import FieldCipher
from feeltriva_api.settings import Settings

pytestmark = pytest.mark.cassandra

NOW = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)
LATER = NOW + timedelta(hours=24)


@pytest.fixture(scope="module")
def made() -> Iterator[tuple[Settings, CassandraConversationStore]]:
    tag = uuid.uuid4().hex[:10]
    settings = Settings(
        _env_file=None,
        app_env="test",
        auth_mode="mock",
        cassandra_contact_points=os.environ.get("TEST_CASSANDRA_CONTACT_POINT", "127.0.0.1"),
        cassandra_port=int(os.environ.get("TEST_CASSANDRA_PORT", "9043")),
        cassandra_keyspace=f"feeltriva_test_{tag}",
        cassandra_username=f"feeltriva_test_app_{tag}",
        cassandra_password=f"test-app-{tag}",
    )
    cs.wait_until_ready(settings, 180)
    said = cs.apply(settings)
    assert "applied 0002_conversation_store" in said and "applied 0003_thirty_days" in said
    store = CassandraConversationStore.open(settings, FieldCipher(settings))
    yield settings, store
    store.close()
    with cs.connect(settings, cs.owner_credentials(settings)) as session:
        session.execute(f"DROP KEYSPACE IF EXISTS {settings.cassandra_keyspace}")
        session.execute(f"DROP ROLE IF EXISTS {settings.cassandra_username}")


def _started(store: CassandraConversationStore) -> StoredSession:
    owner, key = f"dev:cassandra-{uuid.uuid4().hex[:12]}", uuid.uuid4().hex
    session = StoredSession(
        session_id=uuid.uuid4(),
        owner_subject=owner,
        state="intake",
        observation_version=0,
        consent_version="consent-test",
        created_at=NOW,
        expires_at=LATER,
    )
    assert store.reserve(owner, key, "hash-start", "start_session", session.session_id, NOW, LATER) is None
    store.create(session, Replay(key, b"sealed-start", LATER))
    return session


def _observation(version: int) -> StoredObservation:
    return StoredObservation(uuid.uuid4(), "fx.signal_alpha", "present", version, NOW)


class _Late:
    """The store's connection, with the answer to the next conditional batch lost: either after the node
    applied the batch, or before it reached the node."""

    def __init__(self, store: CassandraConversationStore, *, reaches_the_node: bool) -> None:
        self._store, self._real, self._reaches, self.lost = store, store._session.execute, reaches_the_node, 0

    def __enter__(self) -> _Late:
        def execute(statement, parameters=None, *args, **kwargs):
            if isinstance(statement, BatchStatement) and not self.lost:
                self.lost += 1
                if self._reaches:
                    self._real(statement, parameters, *args, **kwargs)
                raise OperationTimedOut()
            return self._real(statement, parameters, *args, **kwargs)

        self._store._session.execute = execute
        return self

    def __exit__(self, *_: object) -> None:
        self._store._session.execute = self._real


def test_a_change_whose_answer_was_lost_is_reported_as_what_it_was(made):
    _, store = made
    session = _started(store)
    owner = session.owner_subject

    # Applied by the node, the answer lost on the way back: the store finds the change there and says so.
    key = uuid.uuid4().hex
    assert store.reserve(owner, key, "hash", "submit_observations", session.session_id, NOW, LATER) is None
    session.observation_version = 1
    with _Late(store, reaches_the_node=True) as late:
        assert store.commit(session, 0, Change(observations=[_observation(1)]), Replay(key, b"sealed-1", LATER)) is True
    assert late.lost == 1
    loaded = store.load(owner, session.session_id)
    assert loaded is not None and loaded.session.observation_version == 1 and len(loaded.observations) == 1
    kept = store.reserve(owner, key, "hash", "submit_observations", session.session_id, NOW, LATER)
    assert kept is not None and kept.response == b"sealed-1"

    # Never reached the node: nothing is there, the store says so, and the same change can be made again.
    key = uuid.uuid4().hex
    assert store.reserve(owner, key, "hash", "submit_observations", session.session_id, NOW, LATER) is None
    session.observation_version = 2
    change = Change(observations=[_observation(2)])
    with _Late(store, reaches_the_node=False):
        assert store.commit(session, 1, change, Replay(key, b"sealed-2", LATER)) is False
    loaded = store.load(owner, session.session_id)
    assert loaded is not None and loaded.session.observation_version == 1 and len(loaded.observations) == 1
    assert store.commit(session, 1, change, Replay(key, b"sealed-2", LATER)) is True

    # A change that carries no answer (a new title, taking it out of the list) is recognised by the head.
    session.saved, session.title_encrypted = True, b"sealed-title"
    with _Late(store, reaches_the_node=True):
        assert store.commit(session, 2, Change()) is True
    session.saved = False
    with _Late(store, reaches_the_node=False):
        assert store.commit(session, 2, Change()) is False
    loaded = store.load(owner, session.session_id)
    assert loaded is not None and loaded.session.saved is True and loaded.session.title_encrypted == b"sealed-title"


def test_a_start_or_a_deletion_whose_answer_was_lost_is_reported_as_what_it_was(made):
    _, store = made
    owner, key = f"dev:cassandra-{uuid.uuid4().hex[:12]}", uuid.uuid4().hex
    session = StoredSession(uuid.uuid4(), owner, "intake", 0, "consent-test", NOW, LATER, saved=True)
    assert store.reserve(owner, key, "hash", "start_session", session.session_id, NOW, LATER) is None
    with _Late(store, reaches_the_node=True):
        store.create(session, Replay(key, b"sealed-start", LATER))  # no error: it is there
    assert store.load(owner, session.session_id) is not None
    assert [k.session.session_id for k in store.kept(owner, 10)] == [session.session_id]

    delete_key = uuid.uuid4().hex
    assert store.reserve(owner, delete_key, "hash-d", "delete_session", session.session_id, NOW, LATER) is None
    with _Late(store, reaches_the_node=True):
        assert store.delete(owner, session.session_id, Replay(delete_key, b"sealed-receipt", LATER), NOW) is True
    assert store.load(owner, session.session_id) is None and store.kept(owner, 10) == []
    receipt = store.reserve(owner, delete_key, "hash-d", "delete_session", session.session_id, NOW, LATER)
    assert receipt is not None and receipt.response == b"sealed-receipt"


def test_a_key_whose_taking_was_not_answered_is_still_this_requests(made):
    _, store = made
    owner, key, number = f"dev:cassandra-{uuid.uuid4().hex[:12]}", uuid.uuid4().hex, uuid.uuid4()
    real, lost = store._session.execute, []

    def execute(statement, parameters=None, *args, **kwargs):
        if statement is store._q["reserve"] and not lost:
            lost.append(real(statement, parameters, *args, **kwargs))
            raise OperationTimedOut()
        return real(statement, parameters, *args, **kwargs)

    store._session.execute = execute
    try:
        hold = NOW + timedelta(minutes=2, microseconds=123456)
        assert store.reserve(owner, key, "hash", "start_session", number, NOW, hold) is None  # it holds the key
        # Any other request with that key is told that one is being processed.
        other = store.reserve(owner, key, "hash", "start_session", uuid.uuid4(), NOW, hold)
        assert other is not None and other.response is None
    finally:
        store._session.execute = real
    assert len(lost) == 1


def test_the_store_counts_how_its_conditional_writes_went(made):
    _, store = made
    before = store.stats()
    session = _started(store)  # the key taken, the conversation made: two applied
    session.observation_version = 1
    assert store.commit(session, 0, Change(observations=[_observation(1)])) is True
    assert store.commit(session, 0, Change(observations=[_observation(1)])) is False  # stale
    with _Late(store, reaches_the_node=True):
        session.observation_version = 2
        assert store.commit(session, 1, Change(observations=[_observation(2)])) is True
    after = store.stats()
    assert {name: after[name] - before[name] for name in after} == {"applied": 4, "refused": 1, "unanswered": 1}


def test_after_a_deletion_only_the_receipt_is_left_on_the_node(made):
    settings, store = made
    session = _started(store)
    owner, key = session.owner_subject, uuid.uuid4().hex
    session.observation_version = 1
    assert store.commit(session, 0, Change(observations=[_observation(1)]))
    assert store.reserve(owner, key, "hash-d", "delete_session", session.session_id, NOW, LATER) is None
    assert store.delete(owner, session.session_id, Replay(key, b"sealed-receipt", LATER), NOW) is True
    with cs.connect(settings, cs.owner_credentials(settings), settings.cassandra_keyspace) as node:
        address = (owner, session.session_id)
        rows = list(node.execute("SELECT * FROM session WHERE owner_subject = %s AND session_id = %s", address))
        listed = list(node.execute("SELECT * FROM session_by_owner WHERE owner_subject = %s", (owner,)))
        keys = list(node.execute("SELECT key FROM idempotency WHERE owner_subject = %s", (owner,)))
    assert [(r.record_type, bytes(r.body_enc), r.state, r.demographics_enc) for r in rows] == [
        ("receipt", b"sealed-receipt", None, None)
    ]
    assert listed == [] and [k.key for k in keys] == [key]


def test_the_node_refuses_a_question_that_leaves_the_caller_out(made):
    settings, store = made
    session = _started(store)
    with cs.connect(settings, cs.app_credentials(settings), settings.cassandra_keyspace) as app:
        for question in (
            "SELECT state FROM session WHERE session_id = %s",
            "UPDATE session SET state = 'closed' WHERE session_id = %s",
            "DELETE FROM session WHERE session_id = %s",
        ):
            with pytest.raises(InvalidRequest):
                app.execute(question, (session.session_id,))
    assert store.load(session.owner_subject, session.session_id) is not None
    assert store.load("dev:someone-else", session.session_id) is None


# ---- 30 days (C8) ------------------------------------------------------------------------------------
THIRTY_DAYS = 30 * 24 * 3600


def _time_left(settings: Settings, session: StoredSession) -> list[tuple[str, int | None, int | None]]:
    """What the node says each row of a conversation has left, in seconds: the record's and the head's."""
    with cs.connect(settings, cs.owner_credentials(settings), settings.cassandra_keyspace) as node:
        return [
            (row.record_type, row.record_left, row.head_left)
            for row in node.execute(
                "SELECT record_type, TTL(body_enc) AS record_left, TTL(state) AS head_left FROM session "
                "WHERE owner_subject = %s AND session_id = %s",
                (session.owner_subject, session.session_id),
            )
        ]


def _begun(store: CassandraConversationStore, created_at: datetime) -> StoredSession:
    owner, key = f"dev:cassandra-{uuid.uuid4().hex[:12]}", uuid.uuid4().hex
    session = StoredSession(
        uuid.uuid4(), owner, "intake", 0, "consent-test", created_at, created_at + timedelta(days=1)
    )
    session.saved = True
    assert store.reserve(owner, key, "hash-start", "start_session", session.session_id, NOW, LATER) is None
    store.create(session, Replay(key, b"sealed-start", LATER))
    return session


def test_every_row_of_a_conversation_ends_thirty_days_after_its_start(made):
    settings, store = made
    # Started five days ago: whatever is written today has 25 days left, not 30.
    session = _begun(store, datetime.now(UTC) - timedelta(days=5))
    session.observation_version = 1
    key = uuid.uuid4().hex
    assert (
        store.reserve(session.owner_subject, key, "hash", "submit_observations", session.session_id, NOW, LATER) is None
    )
    assert store.commit(session, 0, Change(observations=[_observation(1)]), Replay(key, b"sealed-1", LATER))
    left = _time_left(settings, session)
    assert sorted(kind for kind, _, _ in left) == ["observation", "op", "op"]
    expected = THIRTY_DAYS - 5 * 24 * 3600
    for kind, record_left, head_left in left:
        assert record_left is not None and expected - 120 <= record_left <= expected, (kind, record_left)
        assert head_left is not None and expected - 120 <= head_left <= expected, (kind, head_left)
    # The receipt of a deletion does not outlast those 30 days either.
    delete_key = uuid.uuid4().hex
    assert (
        store.reserve(session.owner_subject, delete_key, "h", "delete_session", session.session_id, NOW, LATER) is None
    )
    assert store.delete(session.owner_subject, session.session_id, Replay(delete_key, b"sealed-receipt", LATER), NOW)
    ((kind, record_left, head_left),) = _time_left(settings, session)
    assert kind == "receipt" and head_left is None and expected - 120 <= (record_left or 0) <= expected


def test_a_conversation_past_its_thirty_days_is_gone_from_the_node_by_itself(made):
    settings, store = made
    # Three seconds short of 30 days old. Nothing deletes it below: the node does.
    session = _begun(store, datetime.now(UTC) - timedelta(days=30) + timedelta(seconds=3))
    owner = session.owner_subject
    session.observation_version = 1
    assert store.commit(session, 0, Change(observations=[_observation(1)]))
    assert store.load(owner, session.session_id) is not None
    assert [k.session.session_id for k in store.kept(owner, 10)] == [session.session_id]
    assert all(
        (record_left or 0) <= 3 and (head_left or 0) <= 3 for _, record_left, head_left in _time_left(settings, session)
    )
    deadline = time.monotonic() + 20
    while store.load(owner, session.session_id) is not None and time.monotonic() < deadline:
        time.sleep(0.5)
    time.sleep(1.5)  # the rows of one conversation end within the same second or the next
    assert store.load(owner, session.session_id) is None
    assert store.kept(owner, 10) == []
    session.observation_version = 2
    assert store.commit(session, 1, Change(observations=[_observation(2)])) is False  # nothing to change
    with cs.connect(settings, cs.owner_credentials(settings), settings.cassandra_keyspace) as node:
        address = (owner, session.session_id)
        assert list(node.execute("SELECT * FROM session WHERE owner_subject = %s AND session_id = %s", address)) == []
        assert list(node.execute("SELECT * FROM session_by_owner WHERE owner_subject = %s", (owner,))) == []


def test_the_tables_and_the_node_keep_nothing_for_longer_than_thirty_days(made):
    settings, _ = made
    with cs.connect(settings, cs.owner_credentials(settings)) as node:
        defaults = {
            row.table_name: row.default_time_to_live
            for row in node.execute(
                "SELECT table_name, default_time_to_live FROM system_schema.tables WHERE keyspace_name = %s",
                (settings.cassandra_keyspace,),
            )
        }
        kept = {
            row.name: row.value
            for row in node.execute(
                "SELECT name, value FROM system_views.settings WHERE name IN ('auto_snapshot', 'auto_snapshot_ttl')"
            )
        }
    # A row written without a time of its own is still removed.
    assert {name: defaults[name] for name in ("session", "session_by_owner", "idempotency")} == {
        "session": THIRTY_DAYS,
        "session_by_owner": THIRTY_DAYS,
        "idempotency": THIRTY_DAYS,
    }
    # The node copies a table that is dropped or emptied. The copy has an end too (`infra/cassandra/start.sh`).
    assert kept == {"auto_snapshot": "true", "auto_snapshot_ttl": "30d"}


# ---- BUG-044: a deletion the node finishes after it has been asked about ---------------------------------
class _SlowNode:
    """The store's connection, with the node not answering deletions in time. `lands` says when the node
    finishes the first deletion it was sent: "when asked to settle", "by itself, a moment later" (seen at the
    next ordinary reading of the head), or "never"."""

    def __init__(self, store: CassandraConversationStore, lands: str) -> None:
        self._store, self._real, self._lands = store, store._session.execute, lands
        self.unanswered, self._waiting = 0, None

    def _finish(self) -> None:
        if self._waiting is not None:
            statement, parameters = self._waiting
            self._waiting = None
            self._real(statement, parameters)

    def __enter__(self) -> _SlowNode:
        settle, read = self._store._settled["head"], self._store._q["head"]

        def execute(statement, parameters=None, *args, **kwargs):
            if isinstance(statement, BatchStatement):
                self.unanswered += 1
                if self._waiting is None and self.unanswered == 1:
                    self._waiting = (statement, parameters)
                raise OperationTimedOut()
            if statement is settle and self._lands == "when asked to settle":
                self._finish()
            if statement is read and self._lands == "by itself, a moment later" and self.unanswered:
                self._finish()
            return self._real(statement, parameters, *args, **kwargs)

        self._store._session.execute = execute
        return self

    def __exit__(self, *_: object) -> None:
        self._store._session.execute = self._real


def _kept_conversation_with_an_earlier_request(store: CassandraConversationStore) -> tuple[StoredSession, str, str]:
    session = _begun(store, datetime.now(UTC))
    owner, earlier_key, delete_key = session.owner_subject, uuid.uuid4().hex, uuid.uuid4().hex
    assert store.reserve(owner, earlier_key, "hash", "submit_observations", session.session_id, NOW, LATER) is None
    session.observation_version = 1
    assert store.commit(session, 0, Change(observations=[_observation(1)]), Replay(earlier_key, b"sealed-1", LATER))
    assert store.reserve(owner, delete_key, "hash-d", "delete_session", session.session_id, NOW, LATER) is None
    return session, earlier_key, delete_key


@pytest.mark.parametrize("lands", ["when asked to settle", "by itself, a moment later"])
def test_a_deletion_the_node_finishes_late_is_still_reported_as_made(made, lands):
    # BUG-044: the node did not answer the deletion in time, the store asked for the receipt before the node
    # had finished, took "not yet" for "no", and after three tries said there was nothing to delete. The person
    # was answered 404 for a conversation that had been deleted, and the earlier requests' keys stayed.
    _, store = made
    session, earlier_key, delete_key = _kept_conversation_with_an_earlier_request(store)
    owner = session.owner_subject
    with _SlowNode(store, lands) as node:
        assert store.delete(owner, session.session_id, Replay(delete_key, b"sealed-receipt", LATER), NOW) is True
    assert node.unanswered >= 1
    # It is deleted, it is out of the list, the receipt answers a retry, and the earlier key is free again.
    assert store.load(owner, session.session_id) is None and store.kept(owner, 10) == []
    receipt = store.reserve(owner, delete_key, "hash-d", "delete_session", session.session_id, NOW, LATER)
    assert receipt is not None and receipt.response == b"sealed-receipt"
    assert store.reserve(owner, earlier_key, "hash", "submit_observations", session.session_id, NOW, LATER) is None


def test_a_deletion_the_node_never_made_is_reported_as_not_made_and_nothing_is_gone(made):
    _, store = made
    session, earlier_key, delete_key = _kept_conversation_with_an_earlier_request(store)
    owner = session.owner_subject
    with _SlowNode(store, "never") as node:
        node._waiting = ("dropped", None)  # nothing is kept to be finished later
        assert store.delete(owner, session.session_id, Replay(delete_key, b"sealed-receipt", LATER), NOW) is False
    assert node.unanswered == 3  # three tries, each unanswered
    kept = store.load(owner, session.session_id)
    assert kept is not None and len(kept.observations) == 1  # the conversation is whole
    assert [k.session.session_id for k in store.kept(owner, 10)] == [session.session_id]
    still = store.reserve(owner, earlier_key, "hash", "submit_observations", session.session_id, NOW, LATER)
    assert still is not None and still.response == b"sealed-1"  # and so is the earlier answer
    # Asked again when the node answers, it is deleted.
    assert store.delete(owner, session.session_id, Replay(delete_key, b"sealed-receipt", LATER), NOW) is True


def test_a_conversation_someone_else_just_deleted_is_not_this_requests_deletion(made):
    _, store = made
    session, _, delete_key = _kept_conversation_with_an_earlier_request(store)
    owner, other_key = session.owner_subject, uuid.uuid4().hex
    assert store.reserve(owner, other_key, "hash-o", "delete_session", session.session_id, NOW, LATER) is None
    assert store.delete(owner, session.session_id, Replay(other_key, b"sealed-other-receipt", LATER), NOW) is True
    # The receipt that is there is another request's: this one deleted nothing and says so.
    assert store.delete(owner, session.session_id, Replay(delete_key, b"sealed-receipt", LATER), NOW) is False
