"""Milestone 2 (E196): the intended use's exclusions enforced by the service. Someone under 18, someone answering for
another person, and someone pregnant are not given a routine assessment: the conversation is out of scope, no routine
question is asked, and the result is the explanation for their situation; urgency screening still runs, so a warning
sign they describe gets the urgent message. The wording is a draft pending the owner's approval."""

from __future__ import annotations

import pytest
from feeltriva_api.scope import SCOPE_RULES, TEXTS

from tests.conftest import Api


@pytest.mark.parametrize(
    ("demographics", "reason"),
    [
        ({"for_someone_else": True, "age_years": 40}, "someone_else"),
        ({"under_18": True}, "under_18"),
        ({"age_years": 16}, "under_18"),
        ({"age_years": 30, "pregnant": "yes"}, "pregnancy"),
    ],  # fmt: skip
)
def test_an_excluded_person_gets_the_explanation_and_no_routine_assessment(api: Api, demographics, reason):
    session = api.start(demographics).json()
    assert session["state"] == "out_of_scope"
    sid = session["session_id"]
    plain = api.text(sid, 0, "I have alpha").json()
    assert plain["state"] == "out_of_scope"
    assert api.next_question(sid, plain["observation_version"]).status_code == 204
    result = api.assess(sid, plain["observation_version"]).json()
    assert result["status"] == "out_of_scope" and result["candidates"] == []
    if reason != "under_18" or "under_18" in demographics:  # the fixture's own age rule may speak first for an age
        assert result["next_action"]["text"] == TEXTS[reason]


@pytest.mark.parametrize("demographics", [{"for_someone_else": True}, {"age_years": 30, "pregnant": "yes"}])
def test_an_excluded_person_still_gets_the_urgent_message_for_a_warning_sign(api: Api, demographics):
    sid = api.start(demographics).json()["session_id"]
    session = api.text(sid, 0, "I have the escalation marker").json()
    assert session["state"] == "urgent_handoff"
    assert api.assess(sid, session["observation_version"]).json()["urgency"] == "urgent"


@pytest.mark.parametrize("pregnant", ["no", "prefer_not_to_answer", None])
def test_only_a_yes_to_pregnancy_excludes(api: Api, pregnant):
    demographics = {"age_years": 30, **({"pregnant": pregnant} if pregnant else {})}
    assert api.start(demographics).json()["state"] == "intake"


def test_every_explanation_keeps_the_emergency_guidance():
    assert {r.rule_id for r in SCOPE_RULES} == {"scope.under_18", "scope.someone_else", "scope.pregnancy"}
    for text in TEXTS.values():
        assert "112" in text and "14416" in text


def test_an_excluded_persons_words_reach_no_model_and_no_learning_copy(container, settings, api: Api, owner_db):
    """E197, the owner's finding: excluded people produced learning records and their messages reached the extractor."""
    import dataclasses
    import uuid

    from feeltriva_api.main import create_app
    from feeltriva_api.models import LearningEvent
    from feeltriva_api.service import AssessmentService
    from sqlalchemy import func, select
    from starlette.testclient import TestClient

    from tests.api.test_urgency_without_model import NotAsked

    service = AssessmentService(db=container.db, store=container.conversations, settings=settings,
                                cipher=container.assessments._cipher, bundle=container.bundle, extractor=NotAsked(),
                                candidates=container.assessments._candidates, evidence=container.assessments._evidence,
                                explainer=None, ordering=None)  # fmt: skip
    caller = Api(TestClient(create_app(settings, dataclasses.replace(container, assessments=service)),
                            raise_server_exceptions=False), subject=api.subject)  # fmt: skip

    def learned() -> int:
        with owner_db.transaction(None, role="migration") as tx:  # the application may only add to it
            return tx.scalar(select(func.count()).select_from(LearningEvent)) or 0

    before = learned()
    sid = caller.start({"for_someone_else": True}).json()["session_id"]
    plain = caller.text(sid, 0, "My mother has had a cough for a week.")
    assert plain.status_code == 200 and plain.json()["state"] == "out_of_scope"  # the model was not asked
    urgent = caller.text(sid, plain.json()["observation_version"], "I have the escalation marker")
    assert urgent.json()["state"] == "urgent_handoff"
    assert learned() == before
    kept = container.conversations.transcript(f"dev:{api.subject}", uuid.UUID(sid))
    assert [m for m in kept if m.role == "user"] == []  # their words are not kept, only what screening needs
