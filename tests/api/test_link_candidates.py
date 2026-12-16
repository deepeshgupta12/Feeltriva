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
from tests.conftest import DEFAULT_ANSWERS, Api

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


def _condition(disease_id: str, *features: str) -> CandidateDef:
    return LINKED.model_copy(
        update={
            "disease_id": disease_id,
            "name": disease_id,
            "condition_ast": {"op": "at_least", "n": 3, "features": sorted(features)},
        }
    )


def test_a_follow_up_narrows_the_possible_explanations(settings, db, api: Api):
    """E154: four conditions lead with alpha, beta and gamma; epsilon is linked to two of them, so it is asked; a
    "no" leaves the two without it in front."""
    from feeltriva_clinical.bundle import Question

    container = build_container(settings, db)
    service = container.assessments
    four = [
        _condition("with epsilon one", "fx.signal_alpha", "fx.signal_beta", "fx.signal_gamma", "fx.signal_epsilon"),
        _condition("with epsilon two", "fx.signal_alpha", "fx.signal_beta", "fx.signal_gamma", "fx.signal_epsilon"),
        _condition("without one", "fx.signal_alpha", "fx.signal_beta", "fx.signal_gamma"),
        _condition("without two", "fx.signal_alpha", "fx.signal_beta", "fx.signal_gamma"),
    ]
    follow_up = Question(
        question_id="follow-up.fx.signal_epsilon",
        feature_id="fx.signal_epsilon",
        wording="Have you noticed epsilon?",
        answer_schema={"type": "yes_no_unsure"},
        narrows=True,
        status="approved",
    )
    bundle = service._bundle.model_copy(
        update={"candidates": four, "evidence": CITED, "questions": [*service._bundle.questions, follow_up]}
    )
    service._bundle = bundle
    service._candidates = BundleCandidateProvider(bundle, clinical_mode=True)
    service._evidence = BundleEvidenceProvider(bundle, clinical_mode=True)
    served = Api(TestClient(create_app(settings, container), raise_server_exceptions=False), subject=api.subject)
    answers = {**DEFAULT_ANSWERS, "follow-up.fx.signal_epsilon": "no"}
    session, result = _to_result(served, text="I have alpha and gamma", answers=answers)
    asked = [o for o in session["observations"] if o["feature_id"] == "fx.signal_epsilon"]
    assert [o["presence"] for o in asked] == ["absent"]  # it was asked, and the answer is kept
    assert [c["name"] for c in result["candidates"]] == ["without one", "without two", "with epsilon one"]


def test_a_question_with_several_answers_follows_its_detail_and_its_answer_is_kept_in_words(settings, db, api: Api):
    """E2E1f3a (E169): once alpha is there, the question its source asks after alpha is asked with its choices; the
    answer is kept with its words and changes no condition by itself (only reviewed answer facts will, E2E1f3c)."""
    from feeltriva_clinical.bundle import Question

    container = build_container(settings, db)
    service = container.assessments
    choice = Question(
        question_id="choice.fx.signal_epsilon", feature_id="fx.signal_epsilon", wording="How does alpha feel?",
        answer_schema={"type": "multiple_choice", "allow_not_sure": True, "options": [
            {"value": "V_1", "label": "none of these"}, {"value": "V_2", "label": "tearing"},
            {"value": "V_3", "label": "burning"}]},
        option_presence={"V_1": "absent"}, applicability={"op": "present", "feature": "fx.signal_alpha"},
        narrows=True, status="approved",
    )  # fmt: skip
    bundle = service._bundle.model_copy(
        update={"candidates": [LINKED], "evidence": CITED, "questions": [*service._bundle.questions, choice]}
    )
    service._bundle = bundle
    service._candidates = BundleCandidateProvider(bundle, clinical_mode=True)
    service._evidence = BundleEvidenceProvider(bundle, clinical_mode=True)
    served = Api(TestClient(create_app(settings, container), raise_server_exceptions=False), subject=api.subject)
    session = served.start({"age_years": 30}).json()
    session = served.confirm_all(served.text(session["session_id"], 0, "I have alpha and gamma").json())
    # The reviewed questions come first; then the question with several answers.
    while (asked := served.next_question(session["session_id"], session["observation_version"]).json())[
        "question_id"
    ] in DEFAULT_ANSWERS:
        answer = DEFAULT_ANSWERS[asked["question_id"]]
        session = served.answer(session["session_id"], session["observation_version"], asked["question_id"], answer)
        session = session.json()
    assert (asked["question_id"], [o["label"] for o in asked["answer_schema"]["options"]]) == (
        "choice.fx.signal_epsilon", ["none of these", "tearing", "burning"])  # fmt: skip
    refused = served.answer(session["session_id"], session["observation_version"], asked["question_id"], ["V_1", "V_2"])
    assert refused.status_code == 422  # "none of these" with "tearing": they contradict each other
    session = served.answer(session["session_id"], session["observation_version"], asked["question_id"], ["V_3", "V_2"])
    session = session.json()
    (kept,) = [o for o in session["observations"] if o["feature_id"] == "fx.signal_epsilon"]
    assert (kept["presence"], kept["value"], kept["value_label"]) == ("present", ["V_3", "V_2"], "burning, tearing")
    # Now epsilon is there, the fixture's reviewed question that applies after it is asked; then nothing more.
    sid = session["session_id"]
    assert served.next_question(sid, session["observation_version"]).json()["question_id"] == "fx.q.context"
    session = served.answer(sid, session["observation_version"], "fx.q.context", "prefer_not_to_answer").json()
    assert served.next_question(sid, session["observation_version"]).status_code == 204
    result = served.assess(session["session_id"], session["observation_version"]).json()
    assert [c["name"] for c in result["candidates"]] == ["Illustrative linked possibility"]


def test_a_place_said_in_the_persons_own_words_is_kept_as_the_places_it_names(settings, db, api: Api):
    """E2E1f3b (E170): a question asking where is answered in the person's words, read as the places it lists (here by
    the stand-in reader, which sends nothing); words naming no place are refused with nothing stored."""
    from feeltriva_clinical.bundle import Question

    container = build_container(settings, db)
    service = container.assessments
    where = Question(
        question_id="choice.fx.signal_epsilon", feature_id="fx.signal_epsilon", wording="Where is alpha?",
        answer_schema={"type": "free_text", "allow_not_sure": True, "options": [
            {"value": "V_1", "label": "right knee"}, {"value": "V_2", "label": "left knee"},
            {"value": "V_123", "label": "nowhere"}]},
        option_presence={"V_123": "absent"}, applicability={"op": "present", "feature": "fx.signal_alpha"},
        narrows=True, status="approved",
    )  # fmt: skip
    service._bundle = service._bundle.model_copy(update={"questions": [*service._bundle.questions, where]})
    served = Api(TestClient(create_app(settings, container), raise_server_exceptions=False), subject=api.subject)
    session = served.start({"age_years": 30}).json()
    session = served.confirm_all(served.text(session["session_id"], 0, "I have alpha").json())
    sid = session["session_id"]
    while (asked := served.next_question(sid, session["observation_version"]).json())["question_id"] in DEFAULT_ANSWERS:
        answer = DEFAULT_ANSWERS[asked["question_id"]]
        session = served.answer(sid, session["observation_version"], asked["question_id"], answer).json()
    assert asked["question_id"] == "choice.fx.signal_epsilon"
    refused = served.answer(sid, session["observation_version"], asked["question_id"], "on my elbow")
    assert (refused.status_code, refused.json()["code"]) == (422, "place_not_understood")
    answered = served.answer(sid, session["observation_version"], asked["question_id"], "the left knee, mostly")
    (kept,) = [o for o in answered.json()["observations"] if o["feature_id"] == "fx.signal_epsilon"]
    assert (kept["presence"], kept["value"], kept["value_label"], kept["raw_phrase"]) == (
        "present", ["V_2"], "left knee", "the left knee, mostly")  # fmt: skip


def test_the_classifier_reorders_the_conditions_it_knows_among_those_tied_and_is_named(settings, db, api: Api):
    """E2E1f3c2 (E171): two possible explanations match the same details; the stand-in classifier prefers the second,
    so it is given first; the result names the model's run and shows no score."""
    import numpy as np
    from feeltriva_api.ordering_model import OrderingModel

    class StandIn:
        classes_ = np.arange(2)

        def predict_proba(self, X):
            return np.array([[0.2, 0.8]])

    container = build_container(settings, db)
    service = container.assessments
    tied = [
        _condition("first by name", "fx.signal_alpha", "fx.signal_beta", "fx.signal_gamma"),
        _condition("second by name", "fx.signal_alpha", "fx.signal_beta", "fx.signal_gamma"),
    ]
    bundle = service._bundle.model_copy(update={"candidates": tied, "evidence": CITED})
    service._bundle = bundle
    service._candidates = BundleCandidateProvider(bundle, clinical_mode=True)
    service._evidence = BundleEvidenceProvider(bundle, clinical_mode=True)
    served = Api(TestClient(create_app(settings, container), raise_server_exceptions=False), subject=api.subject)
    _, before = _to_result(served, text="I have alpha and gamma")
    assert [c["name"] for c in before["candidates"]] == ["first by name", "second by name"]
    assert before["versions"]["model"] is None
    service._ordering = OrderingModel(
        run_id="run-stand-in", model=StandIn(), items=["fx.signal_alpha"], answer_columns=[], has_age=False, width=1,
        disease_of_label={0: "first by name", 1: "second by name"},
    )  # fmt: skip
    _, after = _to_result(served, text="I have alpha and gamma")
    assert [c["name"] for c in after["candidates"]] == ["second by name", "first by name"]
    assert after["versions"]["model"] == "run-stand-in"
    assert "0.8" not in str(after) and "score" not in str(after)  # no score is shown
