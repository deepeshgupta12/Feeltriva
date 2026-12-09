"""M5.3: the explanation of a possible explanation written by the model and checked, through the running service.

With a stand-in writer: a supported explanation replaces the reviewed text and is asked for with the reviewed
evidence and the names of the confirmed details, never the person's own words; one that names another condition,
speaks about urgency or cannot be written leaves the reviewed text, and the result is still given. With the mock
provider nothing is written. Nothing is sent anywhere.
"""

from __future__ import annotations

import pytest
from feeltriva_api.container import build_container
from feeltriva_api.main import create_app
from feeltriva_llm import ExplainedSentence, ExplanationError, ExplanationResult
from feeltriva_llm import anthropic_provider as ap
from feeltriva_retrieval import BundleEvidenceProvider
from starlette.testclient import TestClient

from tests.api.test_flow import _to_result
from tests.conftest import Api

REVIEWED = "Synthetic fixture explanation used to exercise the result layout. It is not medical content."
EXCERPT = "Fixture signal alpha and fixture signal beta are seen together in this sample."
GOOD = [("Alpha and beta are seen together in this sample.", ("fx.ev.1",))]


class Writer:
    """Stands in for the model: gives back one prepared explanation, or raises, and keeps what it was asked."""

    def __init__(self, outcome):
        self.outcome, self.asked = outcome, []

    def explain(self, assessment, evidence):
        self.asked.append((dict(assessment), [(item.evidence_id, item.text) for item in evidence]))
        if isinstance(self.outcome, Exception):
            raise self.outcome
        return ExplanationResult(tuple(ExplainedSentence(t, ids) for t, ids in self.outcome), "stand-in")


def _served(settings, db, api: Api, writer: Writer | None, excerpt: str = EXCERPT) -> Api:
    container = build_container(settings, db)
    service = container.assessments
    bundle = service._bundle.model_copy(
        update={"evidence": [e.model_copy(update={"excerpt": excerpt}) for e in service._bundle.evidence]}
    )
    service._evidence = BundleEvidenceProvider(bundle, clinical_mode=False)
    service._explainer = writer
    return Api(TestClient(create_app(settings, container), raise_server_exceptions=False), subject=api.subject)


def test_a_supported_explanation_replaces_the_reviewed_text(settings, db, api: Api):
    writer = Writer(GOOD)
    _, result = _to_result(_served(settings, db, api, writer), text="I have alpha")
    assert result["status"] == "provisional"
    (candidate,) = result["candidates"]
    assert candidate["explanation"] == GOOD[0][0]
    ((assessment, evidence),) = writer.asked
    assert assessment["possible_explanation"] == "Illustrative possibility A"
    assert evidence == [("fx.ev.1", EXCERPT)]
    assert "I have alpha" not in str(writer.asked)  # the person's words are not sent to write an explanation


@pytest.mark.parametrize(
    "outcome",
    [
        pytest.param([("Alpha points to illustrative possibility B.", ("fx.ev.1",))], id="another condition"),
        pytest.param([("Alpha and beta are not serious.", ("fx.ev.1",))], id="urgency"),
        pytest.param([("This fits the details.", ("fx.ev.1",))], id="no support"),
        pytest.param(ExplanationError("the provider did not answer in time"), id="outage"),
    ],
)
def test_otherwise_the_reviewed_text_stays_and_the_result_is_given(settings, db, api: Api, outcome):
    _, result = _to_result(_served(settings, db, api, Writer(outcome)), text="I have alpha")
    assert result["status"] == "provisional"
    assert [c["explanation"] for c in result["candidates"]] == [REVIEWED]


def test_with_the_mock_nothing_is_written_and_with_the_provider_it_is_the_writer(settings, db):
    assert build_container(settings, db).assessments._explainer is None
    allowed = settings.model_copy(
        update={
            "llm_provider": "anthropic",
            "llm_api_key": "test-key",
            "llm_model_id": "claude-opus-5-5",
            "allow_external_health_data_processing": True,
            "llm_data_terms_record": "test record",
        }
    )
    service = build_container(allowed, db).assessments  # makes a client; asks it nothing
    assert isinstance(service._explainer, ap.AnthropicProvider) and service._explainer is service._extractor
