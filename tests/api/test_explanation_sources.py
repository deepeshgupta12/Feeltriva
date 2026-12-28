"""The owner's audit of 2026-12-28 on 8aa8aee: a supported explanation written by the model replaced the reviewed
description, and the web found the description's source by comparing texts, so a paraphrase lost its source. The reviewed
description, the evidence that is its source, and the written explanation with the evidence it cites are now given apart;
nothing is attributed by comparing texts. Stand-in writer; nothing is sent anywhere."""

from __future__ import annotations

import pytest
from feeltriva_api.container import build_container
from feeltriva_api.main import create_app
from feeltriva_inference import BundleCandidateProvider
from feeltriva_llm import ExplanationError
from feeltriva_retrieval import BundleEvidenceProvider
from starlette.testclient import TestClient

from tests.api.test_explanations import EXCERPT, REVIEWED, Writer
from tests.api.test_flow import _to_result
from tests.conftest import Api

SECOND = "Fixture signal alpha is listed in a second sample source."


def _served(settings, db, api: Api, writer: Writer, described: bool = True) -> Api:
    container = build_container(settings, db)
    service = container.assessments
    bundle = service._bundle
    extra = bundle.evidence[0].model_copy(update={"evidence_id": "fx.ev.second", "excerpt": SECOND})
    bundle = bundle.model_copy(update={
        "evidence": [e.model_copy(update={"excerpt": EXCERPT}) for e in bundle.evidence] + [extra],
        "candidates": [c.model_copy(update={"evidence_ids": [*c.evidence_ids, "fx.ev.second"],
                                            "description_evidence_id": "fx.ev.1" if described else None})
                       for c in bundle.candidates],
    })  # fmt: skip
    service._bundle = bundle
    service._evidence = BundleEvidenceProvider(bundle, clinical_mode=False)
    service._candidates = BundleCandidateProvider(bundle, clinical_mode=False)
    service._explainer = writer
    return Api(TestClient(create_app(settings, container), raise_server_exceptions=False), subject=api.subject)


def test_a_paraphrase_keeps_the_description_and_its_source_apart(settings, db, api: Api, validate_contract):
    writer = Writer([("Alpha and beta are seen together in this sample.", ("fx.ev.1",)),
                     ("Alpha is listed in a second sample source.", ("fx.ev.second",))])  # fmt: skip
    _, result = _to_result(_served(settings, db, api, writer), text="I have alpha")
    validate_contract("Assessment", result)
    candidate = result["candidates"][0]
    assert (candidate["description"], candidate["description_evidence_id"]) == (REVIEWED, "fx.ev.1")
    assert candidate["generated_explanation"] == {
        "text": "Alpha and beta are seen together in this sample. Alpha is listed in a second sample source.",
        "evidence_ids": ["fx.ev.1", "fx.ev.second"],
    }
    assert {"fx.ev.1", "fx.ev.second"} <= {e["evidence_id"] for e in result["evidence"]}


@pytest.mark.parametrize(
    "outcome",
    [
        pytest.param([("Alpha points to illustrative possibility B.", ("fx.ev.1",))], id="rejected"),
        pytest.param([("This fits the details.", ("fx.ev.1",))], id="no support"),
        pytest.param(ExplanationError("the provider did not answer in time"), id="outage"),
    ],
)
def test_without_a_supported_explanation_only_the_description_is_given(settings, db, api: Api, outcome):
    _, result = _to_result(_served(settings, db, api, Writer(outcome)), text="I have alpha")
    candidate = result["candidates"][0]
    assert "generated_explanation" not in candidate
    assert (candidate["description"], candidate["description_evidence_id"]) == (REVIEWED, "fx.ev.1")
    assert candidate["explanation"] == REVIEWED


def test_a_description_without_a_named_source_names_none(settings, db, api: Api):
    _, result = _to_result(
        _served(settings, db, api, Writer(ExplanationError("x")), described=False), text="I have alpha"
    )
    candidate = result["candidates"][0]
    assert candidate["description"] == REVIEWED and "description_evidence_id" not in candidate
