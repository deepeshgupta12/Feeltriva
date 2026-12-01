"""What every conversation store has to keep (C3), checked on each store through the interface alone.

The service's own tests prove the service on a store. These prove the stores: the same checks run on the
store in memory and on the Cassandra store when the node's address is given
(`TEST_CASSANDRA_CONTACT_POINT`, `TEST_CASSANDRA_PORT`).
All content here is invented (`fx.*` items of the test rule set).
"""

from __future__ import annotations

import os
import threading
import uuid
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import pytest
from feeltriva_api.conversations import (
    Change,
    ConversationStore,
    Replay,
    StoredAnswer,
    StoredAssessment,
    StoredMessage,
    StoredObservation,
    StoredSession,
)
from feeltriva_api.conversations_memory import MemoryConversationStore

NOW = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)
LATER = NOW + timedelta(hours=24)


@pytest.fixture(scope="module")
def on_cassandra() -> Iterator[ConversationStore]:
    """A store on the Cassandra node, in a keyspace and with an application role made for this run and removed
    after it. Only made when a test asks for it, which is only when the node's address is given."""
    from feeltriva_api import conversation_schema as cs
    from feeltriva_api.conversations_cassandra import CassandraConversationStore
    from feeltriva_api.crypto import FieldCipher
    from feeltriva_api.settings import Settings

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
    cs.apply(settings)
    made = CassandraConversationStore.open(settings, FieldCipher(settings))
    yield made
    made.close()
    with cs.connect(settings, cs.owner_credentials(settings)) as session:
        session.execute(f"DROP KEYSPACE IF EXISTS {settings.cassandra_keyspace}")
        session.execute(f"DROP ROLE IF EXISTS {settings.cassandra_username}")


@pytest.fixture(params=["memory", pytest.param("cassandra", marks=pytest.mark.cassandra)])
def store(request) -> ConversationStore:
    if request.param == "cassandra":
        return request.getfixturevalue("on_cassandra")
    return MemoryConversationStore()


def someone() -> str:
    return f"dev:store-{uuid.uuid4().hex[:12]}"


def a_session(owner: str, **changes) -> StoredSession:
    values = {
        "session_id": uuid.uuid4(),
        "owner_subject": owner,
        "state": "intake",
        "observation_version": 0,
        "consent_version": "consent-test",
        "created_at": NOW,
        "expires_at": LATER,
        "demographics": {"age_years": 30},
    }
    return StoredSession(**{**values, **changes})


def started(store: ConversationStore, owner: str, **changes) -> StoredSession:
    """A conversation as the service starts one: the key is taken, then the conversation and its answer stored."""
    session, key = a_session(owner, **changes), uuid.uuid4().hex
    assert store.reserve(owner, key, "hash-start", "start_session", session.session_id, NOW, LATER) is None
    store.create(session, Replay(key, b"sealed-start", LATER))
    return session


def an_observation(version: int, at: datetime = NOW, **changes) -> StoredObservation:
    values = {
        "observation_id": uuid.uuid4(),
        "feature_id": "fx.signal_alpha",
        "presence": "present",
        "observation_version": version,
        "created_at": at,
        "raw_phrase_encrypted": b"sealed-phrase",
        "modifiers": {"severity": "mild"},
    }
    return StoredObservation(**{**values, **changes})


def an_assessment(version: int, at: datetime = NOW) -> StoredAssessment:
    return StoredAssessment(
        assessment_id=uuid.uuid4(),
        observation_version=version,
        status="insufficient_information",
        urgency="not_assessed",
        next_action={"type": "show_summary", "text": "invented"},
        prompt_version="test",
        created_at=at,
        unknowns=["invented"],
    )


def test_a_conversation_comes_back_as_it_was_stored_and_only_to_its_owner(store: ConversationStore):
    owner = someone()
    session = started(store, owner, saved=True, title_encrypted=b"sealed-title", training_consent=True)
    loaded = store.load(owner, session.session_id)
    assert loaded is not None and loaded.session == session
    assert (loaded.observations, loaded.answers, loaded.assessments) == ([], [], [])
    # Someone else asking for the same number, or the owner for a number nobody has, finds nothing.
    assert store.load(someone(), session.session_id) is None
    assert store.load(owner, uuid.uuid4()) is None


def test_a_change_is_stored_whole_with_the_head(store: ConversationStore):
    owner = someone()
    session = started(store, owner)
    message = StoredMessage(uuid.uuid4(), "user", b"sealed-text", NOW)
    observation = an_observation(1, message_id=message.message_id)
    answer = StoredAnswer(uuid.uuid4(), "fx.q.beta", "yes", 1, NOW)
    session.observation_version, session.state = 1, "clarifying"
    session.demographics = {"age_years": 30, "noted": {"a": 1}}
    change = Change(messages=[message], observations=[observation], answers=[answer], assessments=[an_assessment(1)])
    assert store.commit(session, 0, change) is True
    loaded = store.load(owner, session.session_id)
    assert loaded is not None and loaded.session == session
    assert loaded.observations == [observation] and loaded.answers == [answer]
    assert [a.observation_version for a in loaded.assessments] == [1]
    assert loaded.assessments[0].unknowns == ["invented"]


def test_a_change_made_for_an_earlier_version_stores_nothing(store: ConversationStore):
    owner = someone()
    session = started(store, owner)
    session.observation_version = 1
    assert store.commit(session, 0, Change(observations=[an_observation(1)])) is True
    stale = store.load(owner, session.session_id)
    assert stale is not None
    stale.session.observation_version, stale.session.state = 1, "closed"
    key = uuid.uuid4().hex
    assert store.reserve(owner, key, "hash", "submit_observations", session.session_id, NOW, LATER) is None
    late = an_observation(1, feature_id="fx.signal_beta")
    assert store.commit(stale.session, 0, Change(observations=[late]), Replay(key, b"sealed", LATER)) is False
    after = store.load(owner, session.session_id)
    assert after is not None and after.session.state == "intake" and len(after.observations) == 1
    # Its answer was not kept either: the key is still only held, and can be given back.
    earlier = store.reserve(owner, key, "hash", "submit_observations", session.session_id, NOW, LATER)
    assert earlier is not None and earlier.response is None
    # A change for a conversation that is not there, or not this caller's, stores nothing as well.
    stranger = a_session(someone(), session_id=session.session_id, observation_version=2)
    assert store.commit(stranger, 1, Change()) is False


def test_a_correction_replaces_what_it_corrects_and_keeps_it_on_record(store: ConversationStore):
    owner = someone()
    session = started(store, owner)
    first = an_observation(1)
    session.observation_version = 1
    assert store.commit(session, 0, Change(observations=[first]))
    corrected = an_observation(2, NOW + timedelta(seconds=1), presence="absent", supersedes=first.observation_id)
    other = an_observation(2, NOW + timedelta(seconds=2), feature_id="fx.signal_beta", raw_phrase_encrypted=None)
    session.observation_version = 2
    assert store.commit(session, 1, Change(observations=[corrected, other]))
    loaded = store.load(owner, session.session_id)
    assert loaded is not None and len(loaded.observations) == 3  # nothing is overwritten
    assert loaded.current() == [corrected, other]


def test_a_store_lists_what_its_conversations_name_and_nothing_of_whose_they_are(store: ConversationStore):
    owner, tag = someone(), uuid.uuid4().hex[:10]
    session = started(store, owner)
    session.observation_version = 1
    assessed = an_assessment(1)
    assessed.candidates = [{"disease_id": f"fx.condition_{tag}", "name": "invented"}]
    assessed.rule_bundle_id, assessed.knowledge_release_id = f"rules-{tag}", f"knowledge-{tag}"
    change = Change(
        messages=[StoredMessage(uuid.uuid4(), "user", b"sealed-text", NOW)],
        observations=[
            an_observation(1, feature_id=f"fx.item_{tag}", rule_bundle_id=f"rules-{tag}"),
            an_observation(1, feature_id=None),
        ],
        answers=[StoredAnswer(uuid.uuid4(), f"fx.q.{tag}", "yes", 1, NOW, rule_bundle_id=f"rules-{tag}")],
        assessments=[assessed],
    )
    assert store.commit(session, 0, change)
    mine = sorted(pair for pair in store.references() if tag in pair[1])
    assert mine == [
        ("disease", f"fx.condition_{tag}"),
        ("feature", f"fx.item_{tag}"),
        ("knowledge_release", f"knowledge-{tag}"),
        ("question", f"fx.q.{tag}"),
        ("rule_bundle", f"rules-{tag}"),  # named by the observation,
        ("rule_bundle", f"rules-{tag}"),  # the answer
        ("rule_bundle", f"rules-{tag}"),  # and the assessment
    ]
    # Pairs of a kind and an identifier, and nothing else: no caller, no conversation number.
    everything = list(store.references())
    assert all(isinstance(kind, str) and isinstance(identifier, str) for kind, identifier in everything)
    assert not any(owner in identifier or str(session.session_id) in identifier for _, identifier in everything)
    # What it was written under comes back with the record.
    loaded = store.load(owner, session.session_id)
    assert loaded is not None and loaded.answers[0].rule_bundle_id == f"rules-{tag}"
    assert {o.rule_bundle_id for o in loaded.observations} == {f"rules-{tag}", None}


def test_a_store_says_whether_it_can_be_reached(store: ConversationStore):
    assert store.ready() is True


def test_what_is_loaded_is_a_copy(store: ConversationStore):
    owner = someone()
    session = started(store, owner)
    loaded = store.load(owner, session.session_id)
    assert loaded is not None
    loaded.session.state = "closed"
    loaded.session.demographics["age_years"] = 99
    loaded.observations.append(an_observation(1))
    again = store.load(owner, session.session_id)
    assert again is not None and again.session == session and again.observations == []


def test_a_key_is_held_by_one_request_and_answers_its_retries(store: ConversationStore):
    owner, key = someone(), uuid.uuid4().hex
    session = a_session(owner)
    assert store.reserve(owner, key, "hash-1", "start_session", session.session_id, NOW, LATER) is None
    held = store.reserve(owner, key, "hash-1", "start_session", session.session_id, NOW, LATER)
    assert held is not None and (held.request_hash, held.response) == ("hash-1", None)  # still being processed
    store.create(session, Replay(key, b"sealed-answer", LATER))
    done = store.reserve(owner, key, "hash-other", "start_session", uuid.uuid4(), NOW, LATER)
    assert done is not None and (done.request_hash, bytes(done.response or b"")) == ("hash-1", b"sealed-answer")
    # The same key of another caller is another key.
    assert store.reserve(someone(), key, "hash-1", "start_session", uuid.uuid4(), NOW, LATER) is None
    # A finished request keeps its answer when asked to give the key back; an unfinished one gives it back.
    store.release(owner, key)
    assert store.reserve(owner, key, "hash-1", "start_session", session.session_id, NOW, LATER) is not None
    failed = uuid.uuid4().hex
    assert store.reserve(owner, failed, "hash-2", "assess_session", session.session_id, NOW, LATER) is None
    store.release(owner, failed)
    assert store.reserve(owner, failed, "hash-3", "assess_session", session.session_id, NOW, LATER) is None


def test_a_key_that_has_expired_is_free_again(store: ConversationStore):
    owner, key = someone(), uuid.uuid4().hex
    session = a_session(owner)
    assert store.reserve(owner, key, "hash-1", "start_session", session.session_id, NOW, LATER) is None
    store.create(session, Replay(key, b"sealed-answer", LATER))
    assert store.reserve(owner, key, "hash-1", "start_session", session.session_id, LATER - timedelta(seconds=1), LATER)
    after = LATER + timedelta(seconds=1)
    assert (
        store.reserve(owner, key, "hash-9", "assess_session", session.session_id, after, after + timedelta(1)) is None
    )


def test_a_request_that_never_finished_stops_holding_its_key(store: ConversationStore):
    owner, key, session_id = someone(), uuid.uuid4().hex, uuid.uuid4()
    hold = NOW + timedelta(minutes=2)
    assert store.reserve(owner, key, "hash-1", "start_session", session_id, NOW, hold) is None
    assert store.reserve(owner, key, "hash-1", "start_session", session_id, hold - timedelta(seconds=1), hold)
    retry = hold + timedelta(seconds=1)
    assert store.reserve(owner, key, "hash-1", "start_session", session_id, retry, retry + timedelta(minutes=2)) is None
    # Once it has finished, its answer is kept for as long as the answer says, not for the short hold.
    store.create(a_session(owner, session_id=session_id), Replay(key, b"sealed-answer", LATER))
    long_after = retry + timedelta(hours=1)
    kept = store.reserve(owner, key, "hash-1", "start_session", session_id, long_after, long_after)
    assert kept is not None and bytes(kept.response or b"") == b"sealed-answer"


def test_deleting_removes_the_content_and_the_earlier_answers_and_keeps_the_receipt(store: ConversationStore):
    owner = someone()
    session = started(store, owner, saved=True)
    earlier_key, delete_key = uuid.uuid4().hex, uuid.uuid4().hex
    assert store.reserve(owner, earlier_key, "hash-a", "submit_observations", session.session_id, NOW, LATER) is None
    session.observation_version = 1
    change = Change(
        messages=[StoredMessage(uuid.uuid4(), "user", b"sealed-text", NOW)],
        observations=[an_observation(1)],
        answers=[StoredAnswer(uuid.uuid4(), "fx.q.beta", "yes", 1, NOW)],
        assessments=[an_assessment(1)],
    )
    assert store.commit(session, 0, change, Replay(earlier_key, b"sealed-health-content", LATER))
    assert store.reserve(owner, delete_key, "hash-d", "delete_session", session.session_id, NOW, LATER) is None
    assert (
        store.delete(someone(), session.session_id, Replay(uuid.uuid4().hex, b"x", LATER), NOW) is False
    )  # not theirs
    assert store.delete(owner, session.session_id, Replay(delete_key, b"sealed-receipt", LATER), NOW) is True
    assert store.load(owner, session.session_id) is None
    assert store.kept(owner, 10) == []
    assert store.commit(session, 1, Change()) is False
    # The answer kept for the earlier request held what the person was told. It is gone: the key is free.
    assert store.reserve(owner, earlier_key, "hash-a", "submit_observations", session.session_id, NOW, LATER) is None
    receipt = store.reserve(owner, delete_key, "hash-d", "delete_session", session.session_id, NOW, LATER)
    assert receipt is not None and bytes(receipt.response or b"") == b"sealed-receipt"
    assert store.delete(owner, session.session_id, Replay(uuid.uuid4().hex, b"x", LATER), NOW) is False  # nothing left


def test_the_list_holds_only_what_was_kept_newest_first_and_says_whether_a_result_stands(store: ConversationStore):
    owner = someone()
    old = started(store, owner, saved=True, created_at=NOW - timedelta(days=2))
    new = started(store, owner, saved=True, created_at=NOW - timedelta(days=1), title_encrypted=b"sealed-title")
    started(store, owner, saved=False)
    started(store, someone(), saved=True)
    assert [k.session.session_id for k in store.kept(owner, 10)] == [new.session_id, old.session_id]
    assert [k.assessed for k in store.kept(owner, 10)] == [False, False]
    assert store.kept(owner, 10)[0].session == new
    assert [k.session.session_id for k in store.kept(owner, 1)] == [new.session_id]
    # A result for the details as they stand shows; once the details move on, it no longer stands.
    assert store.commit(old, 0, Change(assessments=[an_assessment(0)]))
    assert [k.assessed for k in store.kept(owner, 10)] == [False, True]
    old.observation_version = 1
    assert store.commit(old, 0, Change(observations=[an_observation(1)]))
    assert [k.assessed for k in store.kept(owner, 10)] == [False, False]
    # Taken out of the list, it is still there to be read.
    new.saved = False
    assert store.commit(new, 0, Change())
    assert [k.session.session_id for k in store.kept(owner, 10)] == [old.session_id]
    assert store.load(owner, new.session_id) is not None


def test_of_changes_that_arrive_together_for_one_version_one_is_stored(store: ConversationStore):
    owner = someone()
    session = started(store, owner)
    barrier, outcomes = threading.Barrier(6), []

    def write(position: int) -> None:
        mine = store.load(owner, session.session_id)
        assert mine is not None
        mine.session.observation_version = 1
        barrier.wait()
        added = an_observation(1, feature_id=None, raw_phrase_encrypted=f"sealed-{position}".encode())
        outcomes.append(store.commit(mine.session, 0, Change(observations=[added])))

    threads = [threading.Thread(target=write, args=(i,)) for i in range(6)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert sorted(outcomes) == [False, False, False, False, False, True]
    after = store.load(owner, session.session_id)
    assert after is not None and after.session.observation_version == 1 and len(after.observations) == 1


def test_of_requests_that_arrive_together_with_one_key_one_holds_it(store: ConversationStore):
    owner, key, session_id = someone(), uuid.uuid4().hex, uuid.uuid4()
    barrier, outcomes = threading.Barrier(5), []

    def ask() -> None:
        barrier.wait()
        outcomes.append(store.reserve(owner, key, "hash", "start_session", session_id, NOW, LATER))

    threads = [threading.Thread(target=ask) for _ in range(5)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert sum(1 for outcome in outcomes if outcome is None) == 1
    assert all(o.response is None and o.request_hash == "hash" for o in outcomes if o is not None)
