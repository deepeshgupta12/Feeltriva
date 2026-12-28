"""The owner's audit of 2026-12-28: "For three days I have had burning abdominal pain, worse after eating" is read as two
concepts from one expression (belly pain inside burning belly pain), each with the words "for three days". After the
person changed the duration of the burning pain to two weeks, the summary said "belly pain: for three days" beside
"burning pain: two weeks". What one concept of an expression now states explicitly is no longer contradicted by words read
for another concept of the same expression: those words are not shown (they stay stored). Nothing is copied from one
concept to another and nothing is merged; a symptom said in other words of the same sentence keeps its own words.

Invented fixture details; the stand-in reads "burning alpha" as one concept and the "alpha" inside it as another."""

from __future__ import annotations

import uuid
from dataclasses import replace
from typing import Any

import pytest
from feeltriva_clinical import load_fixture_bundle
from feeltriva_llm import MockExtractor, VocabularyTerm

from tests.api.test_urgency_stands_alone import _served
from tests.conftest import Api

SENTENCE = "For three days I've had a burning alpha, worse after eating, and a gamma."
READS = {"fx.signal_alpha": ("burning alpha",), "fx.signal_beta": ("alpha",), "fx.signal_gamma": ("gamma",)}


class Nested(MockExtractor):
    def extract(self, message: str, vocabulary: Any) -> Any:
        terms = [VocabularyTerm(t.feature_id, READS[t.feature_id]) for t in vocabulary if t.feature_id in READS]
        found = super().extract(message, terms)
        return replace(found, observations=tuple(
            replace(o, time="for three days", qualifiers=("worse after eating",)) for o in found.observations))  # fmt: skip


def _by(session: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {o["feature_id"]: o for o in session["observations"] if o["feature_id"]}


@pytest.mark.parametrize(("corrected", "overlapping"), [("fx.signal_alpha", "fx.signal_beta"),
                                                        ("fx.signal_beta", "fx.signal_alpha")])  # fmt: skip
def test_a_correction_is_not_contradicted_by_the_same_expression(container, settings, api: Api, corrected, overlapping):
    caller = Api(_served(container, settings, load_fixture_bundle(), Nested()), subject=api.subject)
    sid = caller.start({"age_years": 30}).json()["session_id"]
    confirmed = caller.confirm_all(caller.text(sid, 0, SENTENCE).json())
    seen = _by(confirmed)
    assert {f: seen[f]["said_when"] for f in READS} == dict.fromkeys(READS, "for three days")  # confirmed: all agree

    edited = caller.observe(sid, confirmed["observation_version"], [{"feature_id": corrected, "presence": "present",
                            "confirmed": True, "supersedes": seen[corrected]["observation_id"],
                            "duration": "two weeks"}]).json()  # fmt: skip
    for view in (edited, caller.get(sid).json()):  # as answered, and reopened
        now = _by(view)
        assert now[corrected]["duration"] == "two weeks" and "said_when" not in now[corrected]
        assert "said_when" not in now[overlapping]  # the same expression's "for three days" is not shown beside it
        assert now[overlapping].get("duration") is None  # and the correction is not copied to it
        assert now[overlapping]["said_how"] == ["worse after eating"]  # what was not corrected still shows
        assert (
            now["fx.signal_gamma"]["said_when"] == "for three days"
        )  # another symptom of the sentence keeps its words
        assert all(o["presence"] == "present" for o in now.values())  # nothing merged or taken away

    stored = container.conversations.load(f"dev:{api.subject}", uuid.UUID(sid))
    kept = {o.feature_id: o.modifiers for o in stored.current()}
    assert kept[overlapping]["said_when"] == "for three days"  # stored as read; only not shown

    version = edited["observation_version"]
    assert caller.assess(sid, version).status_code == 200  # the assessment runs on the same details
    text = caller.summary(sid, version).json()["summary_text"]
    assert "two weeks" in text
    assert text.count('when: "for three days"') == 1  # the other symptom's only
