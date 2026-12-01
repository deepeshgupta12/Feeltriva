"""References from conversations to the data in PostgreSQL (C12).

A conversation names an item, a question, a condition and the releases it was written under by identifier.
Cassandra cannot check an identifier against PostgreSQL. So the service writes only identifiers of the
release it has loaded and says which rule set that was, and a check reads every identifier the conversations
name and reports any that is not in PostgreSQL or was taken out of use. Nothing is dropped.

All content is invented (`fx.*`).
"""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime, timedelta

from feeltriva_api import conversation_references as references
from feeltriva_api.conversations import (
    Change,
    Replay,
    StoredAnswer,
    StoredAssessment,
    StoredObservation,
    StoredSession,
)
from feeltriva_api.models import Feature
from sqlalchemy import delete

from tests.conftest import DEFAULT_ANSWERS, Api, stored


def _conversation_naming(container, *, feature: str, question: str, disease: str, bundle: str) -> tuple[str, uuid.UUID]:
    """A conversation written beside the service, so that it can name what the service would never write."""
    store, now = container.conversations, datetime.now(UTC)
    owner, key = f"dev:references-{uuid.uuid4().hex[:12]}", uuid.uuid4().hex
    session = StoredSession(uuid.uuid4(), owner, "intake", 0, "consent-test", now, now + timedelta(days=1))
    later = now + timedelta(hours=1)
    assert store.reserve(owner, key, "hash", "start_session", session.session_id, now, later) is None
    store.create(session, Replay(key, b"sealed", later))
    session.observation_version = 1
    change = Change(
        observations=[StoredObservation(uuid.uuid4(), feature, "present", 1, now, rule_bundle_id=bundle)],
        answers=[StoredAnswer(uuid.uuid4(), question, "yes", 1, now, rule_bundle_id=bundle)],
        assessments=[
            StoredAssessment(
                assessment_id=uuid.uuid4(),
                observation_version=1,
                status="provisional",
                urgency="not_assessed",
                next_action={"type": "show_summary", "text": "invented"},
                prompt_version="test",
                created_at=now,
                candidates=[{"disease_id": disease, "name": "invented"}],
                rule_bundle_id=bundle,
            )
        ],
    )
    assert store.commit(session, 0, change)
    return owner, session.session_id


def test_what_the_service_writes_names_the_rule_set_in_force(api: Api, container):
    session = api.confirm_all(api.text(api.start({"age_years": 30}).json()["session_id"], 0, "I have alpha").json())
    session = api.answer_all(session, DEFAULT_ANSWERS)
    assert api.assess(session["session_id"], session["observation_version"]).status_code == 200
    kept = stored(container, api, session["session_id"])
    in_force = container.bundle.bundle_id
    assert kept.observations and kept.answers and kept.assessments
    # Found in text, confirmed by the person, answered to a question: each says which rule set its item is of.
    assert {o.rule_bundle_id for o in kept.observations} == {in_force}
    assert {a.rule_bundle_id for a in kept.answers} == {in_force}
    assert {a.rule_bundle_id for a in kept.assessments} == {in_force}
    # And the service wrote nothing that the check reports as missing or out of use.
    samples = references.samples_of(container.bundle)
    report = references.check(container.db, container.conversations, samples)
    named = set(references_of(kept))
    assert named and not named & (set(report.missing) | set(report.out_of_use))


def test_the_invented_conditions_of_the_test_rule_set_are_counted_apart(api: Api, container):
    # Found by the check on its first run: the synthetic test rule set's conditions are not in PostgreSQL (its
    # items are, as samples). A result of fixture mode names one. It is said for what it is, not hidden and
    # not called missing; and only the synthetic release in force is taken on trust like this.
    session = api.answer_all(
        api.confirm_all(api.text(api.start({"age_years": 30}).json()["session_id"], 0, "I have alpha").json()),
        DEFAULT_ANSWERS,
    )
    result = api.assess(session["session_id"], session["observation_version"]).json()
    conditions = {("disease", candidate["disease_id"]) for candidate in result["candidates"]}
    assert conditions, "the fixture gives a provisional result for these details"
    assert container.bundle.synthetic and conditions <= references.samples_of(container.bundle)

    taken_on_trust = references.check(container.db, container.conversations, references.samples_of(container.bundle))
    assert conditions <= set(taken_on_trust.samples) and not conditions & set(taken_on_trust.missing)
    assert taken_on_trust.numbers()["samples"] >= len(conditions)
    # Without that release named, they are what they look like from PostgreSQL alone: not there.
    assert conditions <= set(references.check(container.db, container.conversations).missing)
    # A release that is not synthetic has no samples: everything it names has to be in PostgreSQL.
    real = container.bundle.model_copy(update={"synthetic": False})
    assert references.samples_of(real) == frozenset()


def references_of(conversation) -> list[tuple[str, str]]:
    from feeltriva_api.conversations import references as named

    return list(named(conversation))


def test_the_service_takes_no_identifier_from_outside_the_release_it_has_loaded(api: Api):
    sid = api.start({"age_years": 30}).json()["session_id"]
    unknown_item = api.observe(sid, 0, [{"feature_id": "not.in.vocabulary", "presence": "present", "confirmed": True}])
    assert (unknown_item.status_code, unknown_item.json()["code"]) == (422, "unknown_feature")
    session = api.confirm_all(api.text(sid, 0, "I have alpha").json())
    unknown_question = api.answer(sid, session["observation_version"], "fx.q.never_asked", "yes")
    assert (unknown_question.status_code, unknown_question.json()["code"]) == (422, "unknown_question")
    assert api.get(sid).json()["observation_version"] == session["observation_version"]  # nothing was written


def test_the_check_finds_what_is_not_in_postgresql_and_says_how_often_it_is_named(container):
    tag = uuid.uuid4().hex[:10]
    orphans = {
        "feature": f"fx.orphan_{tag}",
        "question": f"fx.q.orphan_{tag}",
        "disease": f"fx.disease_orphan_{tag}",
        "rule_bundle": f"fixture-orphan-{tag}",
    }
    for _ in range(2):  # two conversations name each of them
        owner, number = _conversation_naming(
            container,
            feature=orphans["feature"],
            question=orphans["question"],
            disease=orphans["disease"],
            bundle=orphans["rule_bundle"],
        )
    report = references.check(container.db, container.conversations)
    for kind, identifier in orphans.items():
        # The rule set is named by the observation, the answer and the assessment of each conversation.
        assert report.missing.get((kind, identifier)) == (6 if kind == "rule_bundle" else 2), kind
    assert report.records >= 12 and report.distinct >= 4
    # What exists is not reported, however often it is named.
    assert ("feature", "fx.signal_alpha") not in report.missing
    # The report names identifiers and counts. Not whose conversation, and not which.
    said = "\n".join(report.lines())
    assert orphans["feature"] in said and "named 2 times" in said
    assert owner not in said and str(number) not in said and "references-" not in said


def test_an_entry_taken_out_of_use_is_reported_and_the_conversation_is_left_as_it_is(container, owner_db):
    tag = uuid.uuid4().hex[:10]
    retired = f"fx.retired_{tag}"
    with owner_db.transaction(None, role="migration") as tx:
        tx.add(
            Feature(
                feature_id=retired,
                preferred_name="Invented, retired",
                kind="symptom",
                value_type="boolean",
                status="retired",
            )
        )
    try:
        owner, number = _conversation_naming(
            container,
            feature=retired,
            question="fx.q.beta",
            disease=f"fx.disease_orphan_{tag}",
            bundle=container.bundle.bundle_id,
        )
        report = references.check(container.db, container.conversations)
        assert report.out_of_use.get(("feature", retired)) == 1
        assert ("feature", retired) not in report.missing  # it is there; it is no longer in use
        assert ("question", "fx.q.beta") not in report.out_of_use and ("question", "fx.q.beta") not in report.missing
        # Nothing was dropped: the conversation still holds the record that names it.
        kept = container.conversations.load(owner, number)
        assert kept is not None and [o.feature_id for o in kept.observations] == [retired]
    finally:
        with owner_db.transaction(None, role="migration") as tx:
            tx.execute(delete(Feature).where(Feature.feature_id == retired))


def test_the_daily_run_logs_what_it_found_by_name_and_returns_numbers(container, caplog):
    tag = uuid.uuid4().hex[:10]
    _conversation_naming(
        container,
        feature=f"fx.orphan_{tag}",
        question="fx.q.beta",
        disease=f"fx.disease_orphan_{tag}",
        bundle=container.bundle.bundle_id,
    )
    with caplog.at_level(logging.WARNING, logger="feeltriva_api.conversation_references"):
        numbers = references.daily_numbers(container.db, container.conversations)
    assert set(numbers) == {"references", "different", "missing", "out_of_use", "samples"} and numbers["missing"] >= 2
    assert f"fx.orphan_{tag}" in caplog.text and "references-" not in caplog.text
