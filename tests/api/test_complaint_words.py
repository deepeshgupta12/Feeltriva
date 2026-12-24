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
