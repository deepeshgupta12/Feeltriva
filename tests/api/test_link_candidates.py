"""M5.7 (E153), through the running service: a possible explanation made from reviewed links is given only with its
citations from the knowledge release, and too few of its details give the "not enough information" text. Invented
names on the synthetic fixture's details; nothing is sent anywhere."""

from __future__ import annotations

from feeltriva_api.container import build_container
from feeltriva_api.main import create_app
from feeltriva_clinical.bundle import CandidateDef, EvidenceItem
from feeltriva_inference import BundleCandidateProvider
from feeltriva_retrieval import BundleEvidenceProvider
from starlette.testclient import TestClient

from tests.api.test_flow import _to_result
from tests.conftest import Api

LINKED = CandidateDef(
    disease_id="fx.linked",
    name="Illustrative linked possibility",
    explanation="Synthetic description used to test the layout. It is not medical content.",
    condition_ast={"op": "at_least", "n": 3, "features": ["fx.signal_alpha", "fx.signal_beta", "fx.signal_gamma"]},
    evidence_ids=["fx.linked.text", "fx.linked.links"],
    link_sources={"fx.signal_alpha": ["s1"], "fx.signal_beta": ["s1"], "fx.signal_gamma": ["s2"]},
    status="approved",
)
CITED = [
    EvidenceItem(evidence_id="fx.linked.text", source_title="Invented source", excerpt="Invented.", status="approved"),
    EvidenceItem(
        evidence_id="fx.linked.links",
        source_title="How these details are linked to this condition",
        excerpt="Invented note.",
        status="approved",
    ),
]


def _served(settings, db, api: Api) -> Api:
    container = build_container(settings, db)
    service = container.assessments
    bundle = service._bundle.model_copy(update={"candidates": [LINKED], "evidence": CITED})
    service._candidates = BundleCandidateProvider(bundle, clinical_mode=True)
    service._evidence = BundleEvidenceProvider(bundle, clinical_mode=True)
    return Api(TestClient(create_app(settings, container), raise_server_exceptions=False), subject=api.subject)


def test_three_linked_details_give_the_explanation_with_its_citations(settings, db, api: Api):
    _, result = _to_result(_served(settings, db, api), text="I have alpha and gamma")  # beta is answered yes
    assert result["status"] == "provisional"
    (candidate,) = result["candidates"]
    assert candidate["name"] == "Illustrative linked possibility"
    assert candidate["evidence_ids"] == ["fx.linked.text", "fx.linked.links"]
    assert {e["evidence_id"] for e in result["evidence"]} == {"fx.linked.text", "fx.linked.links"}
    assert len(candidate["supporting_observation_ids"]) == 3


def test_fewer_details_give_the_not_enough_information_text(settings, db, api: Api):
    served = _served(settings, db, api)
    _, result = _to_result(served, text="I have alpha")  # beta yes, gamma answered as not there: two of three
    assert (result["status"], result["candidates"]) == ("insufficient_information", [])
    assert result["next_action"]["text"] == build_container(settings, db).bundle.templates.insufficient_information
