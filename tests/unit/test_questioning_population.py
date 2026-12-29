"""The owner's audit of 006e065 (E209): which conditions the follow-up questions are chosen over is kept apart from which
conditions may be ranked and shown, and from which have a description. Taking a condition off what is shown, or
withholding its description, never changes the questions asked. Invented conditions and details first; the last tests
replay frozen consultation 398 on this machine's serving bundle when it is there."""

from __future__ import annotations

from pathlib import Path

import pytest
from feeltriva_clinical.bundle import (
    BundleError,
    CandidateDef,
    Question,
    QuestioningDef,
    load_fixture_bundle,
    validate_bundle,
)
from feeltriva_clinical.engine import follow_up_reason, next_question
from feeltriva_clinical.rules import Facts

ROOT = Path(__file__).resolve().parents[2]
W264 = "dis_4bea97c033239cb3"  # poisoning due to anticonvulsants: its links lead consultation 398 to "trouble speaking"


def _condition(disease_id, *features, n=2):
    return CandidateDef(disease_id=disease_id, name=disease_id, explanation="Invented.",
                        condition_ast={"op": "at_least", "n": n, "features": sorted(features)},
                        evidence_ids=[f"{disease_id}.text"], status="approved")  # fmt: skip


def _asked(c):
    return QuestioningDef(disease_id=c.disease_id, condition_ast=c.condition_ast, status="approved")


def _ask(feature):
    return Question(question_id=f"follow-up.{feature}", feature_id=feature, wording=f"Have you {feature}?",
                    answer_schema={"type": "yes_no_unsure"}, narrows=True, status="approved")  # fmt: skip


class Bundle:
    def __init__(self, candidates, questions, questioning=None):
        self.candidates, self.questions, self.rules, self.features = candidates, questions, [], []
        self.questioning = questioning


def test_a_condition_taken_off_what_is_shown_still_chooses_the_questions():
    """R alone links z. Shown or not, the questions are chosen over P, Q and R alike."""
    every = [_condition("P", "a", "b", "x"), _condition("Q", "a", "b", "y"), _condition("R", "a", "z", "w")]
    questions = [_ask(f) for f in "abxyzw"]
    facts = Facts({"a": "present", "b": "present"})
    shown_all = Bundle(every, questions, [_asked(c) for c in every])
    without_r = Bundle(every[:2], questions, [_asked(c) for c in every])
    assert next_question(without_r, facts) == next_question(shown_all, facts)  # type: ignore[arg-type]
    assert follow_up_reason(without_r, facts, 0) == follow_up_reason(shown_all, facts, 0)  # type: ignore[arg-type]


def test_without_a_questioning_list_the_shown_conditions_choose_the_questions():
    """A bundle written before E209 (and the fixture) has none: the candidates are used, as before."""
    every = [_condition("P", "a", "b"), _condition("Q", "a", "c")]
    facts = Facts({"a": "present"})
    assert next_question(Bundle(every, [_ask(f) for f in "abc"]), facts) == next_question(
        Bundle(every, [_ask(f) for f in "abc"], [_asked(c) for c in every]), facts
    )  # type: ignore[arg-type]


def test_the_questioning_list_is_checked_like_the_candidates():
    fixture = load_fixture_bundle()
    feature = next(iter(fixture.feature_ids()))
    entry = QuestioningDef(disease_id="dis.x", condition_ast={"op": "present", "feature": feature})
    validate_bundle(fixture.model_copy(update={"questioning": [entry]}), clinical_mode=False)
    with pytest.raises(BundleError, match="duplicate questioning id"):
        validate_bundle(fixture.model_copy(update={"questioning": [entry, entry]}), clinical_mode=False)
    unknown = QuestioningDef(disease_id="dis.y", condition_ast={"op": "present", "feature": "fx.not_there"})
    with pytest.raises(BundleError):
        validate_bundle(fixture.model_copy(update={"questioning": [unknown]}), clinical_mode=False)


# Frozen consultation 398 (dizziness): its emergency is found through "trouble speaking", a detail that only the links of
# W264 bring into the follow-up questions. Before E209, removing W264 from what is shown lost the emergency.


def _replay(change):
    q = pytest.importorskip("evaluations.consultation")
    pairs = pytest.importorskip("evaluations.consultation_pairs")
    if not (q.SERVING.exists() and (q.OUT / "withheld.json").exists()):
        pytest.skip("no serving bundle or frozen run on this machine")
    bundle = q._bundle()
    case = pairs.kept_cases(q.OUT, "withheld")[398]
    assert pairs.case_id(case) == "4f6feb2bcd349743"
    return q.evaluate(change(bundle), "current", False, [case])["results"][0]["urgency"]


def test_398_keeps_its_emergency_with_all_93_withheld_conditions_off_what_is_shown():
    def without_93(bundle):
        assert sum(not c.description_evidence_id for c in bundle.candidates) == 93
        return bundle.model_copy(update={"candidates": [c for c in bundle.candidates if c.description_evidence_id]})

    assert _replay(without_93) == "emergency"


def test_398_keeps_its_emergency_with_only_w264_restored_among_the_93():
    def only_w264(bundle):
        keep = [c for c in bundle.candidates if c.description_evidence_id or c.disease_id == W264]
        return bundle.model_copy(update={"candidates": keep})

    assert _replay(only_w264) == "emergency"


@pytest.mark.xfail(
    strict=True,
    reason="E209: measured dependency. Without the links of W264 nothing asks 'trouble speaking' after dizziness; "
    "a safety question independent of the conditions needs a clinician's mapping (docs/review/safety_question_proposals.md)",
)
def test_398_keeps_its_emergency_without_the_links_of_w264():
    def no_links(bundle):
        return bundle.model_copy(
            update={
                "candidates": [c for c in bundle.candidates if c.disease_id != W264],
                "questioning": [c for c in bundle.questioning or bundle.candidates if c.disease_id != W264],
            }
        )

    assert _replay(no_links) == "emergency"
