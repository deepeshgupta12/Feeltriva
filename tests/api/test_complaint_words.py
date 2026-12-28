"""Milestone 4C (the owner's audit of 2026-12-24): what the complaint said about a symptom, when ("for three days") and
how ("burning", "worse after eating"), in the person's words, is kept with the symptom, given back with it and put in the
summary. Before, the model returned these words and the service dropped them. Invented fixture details; a stand-in model."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from feeltriva_clinical import load_fixture_bundle
from feeltriva_llm import MockExtractor

from tests.api.test_urgency_stands_alone import _served
from tests.conftest import Api


class Tells(MockExtractor):
    """Reads as the word matcher does, and says when and how, as the model does (M5.1)."""

    def extract(self, message: str, vocabulary: Any) -> Any:
        found = super().extract(message, vocabulary)
        return replace(found, observations=tuple(
            replace(o, time="for three days", qualifiers=("burning", "worse after eating")) for o in found.observations))  # fmt: skip


def test_when_and_how_the_person_said_it_are_kept_and_given_back(container, settings, api: Api, validate_contract):
    caller = Api(_served(container, settings, load_fixture_bundle(), Tells()), subject=api.subject)
    sid = caller.start({"age_years": 30}).json()["session_id"]
    body = caller.text(sid, 0, "For three days I've had a burning alpha, worse after eating.").json()
    validate_contract("Session", body)
    (alpha,) = [o for o in body["observations"] if o["feature_id"] == "fx.signal_alpha"]
    assert (alpha["said_when"], alpha["said_how"]) == ("for three days", ["burning", "worse after eating"])
    assert caller.get(sid).json()["observations"][0]["said_when"] == "for three days"  # kept, not only answered
    text = caller.summary(sid, body["observation_version"]).json()["summary_text"]
    assert 'when: "for three days"' in text and 'how: "burning", "worse after eating"' in text


def test_confirming_keeps_when_and_how_and_a_correction_to_absent_drops_them(container, settings, api: Api):
    """The owner's audit of 2026-12-24: confirming a symptom unchanged made a new record without its context. Confirmed, it
    keeps when and how (and where it was said); corrected to "not there", what described it no longer applies."""
    caller = Api(_served(container, settings, load_fixture_bundle(), Tells()), subject=api.subject)
    sid = caller.start({"age_years": 30}).json()["session_id"]
    body = caller.confirm_all(caller.text(sid, 0, "For three days I've had a burning alpha, worse after eating.").json())
    (alpha,) = [o for o in body["observations"] if o["feature_id"] == "fx.signal_alpha"]
    assert alpha["confirmed"] and (alpha["said_when"], alpha["said_how"]) == ("for three days", ["burning", "worse after eating"])
    reopened = caller.get(sid).json()
    assert next(o for o in reopened["observations"] if o["feature_id"] == "fx.signal_alpha")["said_when"] == "for three days"
    text = caller.summary(sid, body["observation_version"]).json()["summary_text"]
    assert 'when: "for three days"' in text
    corrected = caller.observe(sid, body["observation_version"], [{"feature_id": "fx.signal_alpha", "presence": "absent",
                               "confirmed": True, "supersedes": alpha["observation_id"]}]).json()  # fmt: skip
    (gone,) = [o for o in corrected["observations"] if o["feature_id"] == "fx.signal_alpha"]
    assert gone["presence"] == "absent" and "said_when" not in gone and "said_how" not in gone


import pytest  # noqa: E402

FIELDS = [("duration", "two weeks", "said_when"), ("onset", "last Monday", "said_when"), ("severity", "7 of 10", "said_how"),
          ("triggers", "lying down", "said_how"), ("relieving_factors", "antacids", "said_how"),
          ("location", "upper belly", "said_how"), ("pattern", "comes and goes", "said_how")]  # fmt: skip


@pytest.mark.parametrize(("field", "value", "replaced"), FIELDS)
def test_an_explicit_correction_replaces_the_words_read_from_the_complaint(container, settings, api: Api, field, value,
                                                                           replaced):  # fmt: skip
    """The owner's audit of 2026-12-28: after "for three days" was corrected to two weeks, the summary said both. What the
    person states explicitly now takes the place of what was read from their words (kept in the record's history, not shown);
    the words of the other kind stay."""
    caller = Api(_served(container, settings, load_fixture_bundle(), Tells()), subject=api.subject)
    sid = caller.start({"age_years": 30}).json()["session_id"]
    body = caller.confirm_all(caller.text(sid, 0, "For three days I've had a burning alpha, worse after eating.").json())
    (alpha,) = [o for o in body["observations"] if o["feature_id"] == "fx.signal_alpha"]
    edited = caller.observe(sid, body["observation_version"], [{"feature_id": "fx.signal_alpha", "presence": "present",
                            "confirmed": True, "supersedes": alpha["observation_id"], field: value}]).json()  # fmt: skip
    (now,) = [o for o in edited["observations"] if o["feature_id"] == "fx.signal_alpha"]
    assert now[field] == value and replaced not in now
    other = "said_how" if replaced == "said_when" else "said_when"
    assert other in now  # the other kind of words still applies
    text = caller.summary(sid, edited["observation_version"]).json()["summary_text"]
    assert value in text and ('"for three days"' not in text if replaced == "said_when" else '"burning"' not in text)
    reopened = next(o for o in caller.get(sid).json()["observations"] if o["feature_id"] == "fx.signal_alpha")
    assert replaced not in reopened
