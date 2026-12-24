"""The owner's audit of 2026-12-24: one expression must count once as evidence. "burning abdominal pain" is read as two
concepts (its words contain those of "abdominal pain"), "abdominal bloating" as two more; four supporting details from two
expressions met a condition's minimum and no follow-up was asked. Concepts read from words that lie inside another
concept's words, in the same message, now count once towards a condition and in the questions; urgency screening still
sees every concept (the rules rely on contained phrases); nothing is merged."""

from __future__ import annotations

import json
import uuid
from typing import Any

import pytest
from feeltriva_clinical import Facts, ReleaseBundle
from feeltriva_clinical.engine import standing_groups
from feeltriva_inference import BundleCandidateProvider
from feeltriva_llm import MockExtractor, VocabularyTerm

from tests.api.test_urgency_stands_alone import SERVING, _served
from tests.conftest import Api

SENTENCE = "I have burning abdominal pain and abdominal bloating."


class Names(MockExtractor):
    """The evaluation's stand-in: reads by the everyday names as well as by the aliases."""

    def __init__(self, bundle: ReleaseBundle) -> None:
        self._names = {f.feature_id: f.preferred_name for f in bundle.features}

    def extract(self, message: str, vocabulary: Any) -> Any:
        terms = [VocabularyTerm(t.feature_id, (*t.aliases, self._names.get(t.feature_id, ""))) for t in vocabulary]
        return super().extract(message, terms)


@pytest.mark.skipif(not SERVING.exists(), reason="the serving bundle is written outside Git (data/derived)")
def test_two_expressions_count_as_two_details_however_many_concepts_they_name(container, settings, api: Api):
    bundle = ReleaseBundle.model_validate(json.loads(SERVING.read_text(encoding="utf-8")))
    caller = Api(_served(container, settings, bundle, Names(bundle)), subject=api.subject)
    sid = caller.start({"age_years": 40}).json()["session_id"]
    session = caller.confirm_all(caller.text(sid, 0, SENTENCE).json())
    named = [o for o in session["observations"] if o["feature_id"] and o["presence"] == "present"]
    assert len(named) == 4  # read as four concepts, as the owner found
    stored = container.conversations.load(f"dev:{api.subject}", uuid.UUID(sid))
    service = caller.client.app.state.container.assessments
    facts: Facts = service._facts(stored.current(), {}, confirmed_only=True)  # the confirmed details the service uses
    assert len(facts.same_expression) == 2  # each contained concept points at the one whose words contain it
    leaders = BundleCandidateProvider(bundle, clinical_mode=True, alike=standing_groups(bundle)).candidates(facts)
    units = {facts.same_expression.get(f, f) for f in leaders[0].supporting_features} if leaders else set()
    assert len(units) <= 2  # never more than the two things the person said
    assert caller.next_question(sid, session["observation_version"]).status_code == 200  # a question is asked
