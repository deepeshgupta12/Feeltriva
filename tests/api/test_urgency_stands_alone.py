"""E2E1g1 (E172): urgency screening stands on its own. A sign an urgency rule names gets the rule's urgent message
whatever the possible explanations: here the parts that find, cite, explain and order them fail if they are called at
all, and the person's details are not even confirmed yet. On the fixture always; on the real serving bundle (outside
Git) for every one of its rules when the file is there. Nothing is sent anywhere: the extractor is the word matcher."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

import pytest
from feeltriva_api.main import create_app
from feeltriva_api.service import AssessmentService
from feeltriva_clinical import ReleaseBundle, load_fixture_bundle
from feeltriva_llm import ExtractionResult, MockExtractor
from starlette.testclient import TestClient

from tests.conftest import Api

SERVING = Path(__file__).resolve().parents[2] / "data" / "derived" / "serving_bundle.json"


class Untouchable:
    """Stands for every part after the urgency check: calling any of it fails the test."""

    run_id = "untouchable"

    def __getattr__(self, name: str) -> Any:
        if name.startswith("__"):
            raise AttributeError(name)

        def called(*args: Any, **kwargs: Any) -> Any:
            raise AssertionError(f"{name} was called: the urgency check depended on it")

        return called


class Blind:
    """A model that finds nothing in a message: the urgency check must not rest on it (E149)."""

    version = "blind"

    def extract(self, message: str, vocabulary: Any) -> ExtractionResult:
        return ExtractionResult((), self.version)


def _served(container: Any, settings: Any, bundle: ReleaseBundle, extractor: Any = None) -> TestClient:
    service = AssessmentService(
        db=container.db, store=container.conversations, settings=settings, cipher=container.assessments._cipher,
        bundle=bundle, extractor=extractor or MockExtractor(), candidates=Untouchable(), evidence=Untouchable(),
        explainer=Untouchable(), ordering=Untouchable(),  # type: ignore[arg-type]
    )  # fmt: skip
    served = dataclasses.replace(container, bundle=bundle, assessments=service)
    return TestClient(create_app(settings, served), raise_server_exceptions=False)


def _urgent_from_words(client: TestClient, api: Api, words: str) -> dict[str, Any]:
    caller = Api(client, subject=api.subject)
    session = caller.start({"age_years": 30}).json()
    session = caller.text(session["session_id"], 0, words).json()
    # Nothing confirmed: the check reads what was said, before any question, any condition or any explanation.
    assert caller.next_question(session["session_id"], session["observation_version"]).status_code == 204
    result = caller.assess(session["session_id"], session["observation_version"])
    assert result.status_code == 200, result.json()
    return result.json()


def test_an_urgent_sign_gets_the_urgent_message_when_nothing_after_the_check_can_run(container, settings, api: Api):
    bundle = load_fixture_bundle()
    result = _urgent_from_words(_served(container, settings, bundle), api, "I have the escalation marker")
    (rule,) = [r for r in bundle.rules if r.action.type == "escalate"]
    assert (result["status"], result["urgency"], result["candidates"]) == ("urgent_handoff", "urgent", [])
    assert result["next_action"] == {**result["next_action"], "type": "seek_care", "text": rule.action.text}


def test_a_sign_said_in_its_everyday_words_fires_when_the_model_finds_nothing(container, settings, api: Api):
    """BUG-058: the word matcher read only a detail's stored name and aliases. A sign an urgency rule names is now also
    read in its everyday words, those the app shows."""
    fixture = load_fixture_bundle()
    renamed = [f.model_copy(update={"preferred_name": "a plainly worded sign"}) if f.feature_id == "fx.escalation_marker"
               else f for f in fixture.features]  # fmt: skip
    bundle = fixture.model_copy(update={"features": renamed})
    result = _urgent_from_words(_served(container, settings, bundle, Blind()), api, "I have a plainly worded sign")
    assert (result["status"], result["urgency"]) == ("urgent_handoff", "urgent")


def words_that_fire(node: dict[str, Any]) -> list[str] | None:
    """The details that make a rule's condition true when said: for "or" the first way, for "and" every part; None for
    a condition that needs more than details said to be there (a "no", an age)."""
    if node["op"] == "present":
        return [node["feature"]]
    if node["op"] == "or":
        return words_that_fire(node["args"][0])
    if node["op"] == "and":
        parts = [words_that_fire(arg) for arg in node["args"]]
        return None if any(p is None for p in parts) else [f for p in parts for f in p or []]
    return None


@pytest.mark.skipif(not SERVING.exists(), reason="the serving bundle is written outside Git (data/derived)")
def test_every_rule_of_the_serving_bundle_fires_from_a_persons_words_alone(container, settings, api: Api):
    bundle = ReleaseBundle.model_validate(json.loads(SERVING.read_text(encoding="utf-8")))
    first = sorted(bundle.rules, key=lambda r: r.priority)
    # In a stored name, read by the word matcher and by the model; in the everyday words with a model that finds nothing.
    for client, name in ((_served(container, settings, bundle), lambda f: f.aliases[0]),
                         (_served(container, settings, bundle, Blind()), lambda f: f.preferred_name)):  # fmt: skip
        for rule in [r for r in first if r.action.type == "escalate"]:
            details = words_that_fire(rule.condition_ast)
            assert details is not None, rule.rule_id
            words = ". ".join(name(bundle.feature(f)) for f in details)
            result = _urgent_from_words(client, api, f"I have this. {words}.")
            # The rule fires, or one checked before it that the same words also make true: its text is shown.
            shown = next(r for r in first if r.action.text == result["next_action"]["text"])
            assert result["status"] == "urgent_handoff" and shown.priority <= rule.priority, (rule.rule_id, words)
            assert result["urgency"] == shown.action.urgency and result["candidates"] == [], rule.rule_id
