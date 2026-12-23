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
