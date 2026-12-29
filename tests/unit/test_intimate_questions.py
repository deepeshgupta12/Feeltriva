"""The owner's audit of cc8b383 (P1): an intimate question (genitals, sex, pregnancy and periods, urine, breasts, the bottom)
is not asked in the ordinary follow-up steps until the person has said something of that kind or about the lower belly,
pelvis, groin or stool. Nothing is inferred about sex or pregnancy. A warning-sign question is never held back, an
intimate detail every leading condition lists is still asked, and the questions never end because of it. Invented
conditions and details only."""

from __future__ import annotations

from feeltriva_clinical.bundle import CandidateDef, Feature, Question, Rule, RuleAction
from feeltriva_clinical.engine import follow_up_reason, intimate, next_question
from feeltriva_clinical.rules import Facts


def _condition(disease_id, *features, n=3):
    return CandidateDef(disease_id=disease_id, name=disease_id, explanation="Invented.",
                        condition_ast={"op": "at_least", "n": n, "features": sorted(features)},
                        evidence_ids=[f"{disease_id}.text"], status="approved")  # fmt: skip


WORDS = {"vag": "do you have invented itching in your vagina?", "sex": "do you have pain during sex?",
         "low": "do you have pain in the lower belly?"}  # fmt: skip


def _ask(feature):
    return Question(question_id=f"follow-up.{feature}", feature_id=feature, wording=WORDS.get(feature, f"have you {feature}?"),
                    answer_schema={"type": "yes_no_unsure"}, narrows=True, status="approved")  # fmt: skip


class Bundle:
    def __init__(self, candidates, questions, rules=()):
        self.candidates, self.questions, self.rules, self.questioning = candidates, questions, list(rules), None
        self.features = [Feature(feature_id=f, preferred_name=WORDS.get(f, f), status="approved")
                         for f in {q.feature_id for q in questions} | {"a"}]  # fmt: skip


THREE = [_condition("P", "a", "vag", "x"), _condition("Q", "a", "vag", "y"), _condition("R", "a", "z", "w")]


def test_the_words_that_make_a_question_intimate():
    assert intimate("Do you have itching in your vagina?") and intimate("Does it hurt when you pee?")
    assert not intimate("Is your skin dry, peeling, scaly or rough?") and not intimate("Do you have a headache?")


def test_an_intimate_question_two_of_three_leaders_share_waits_while_nothing_intimate_was_said():
    bundle = Bundle(THREE, [_ask(f) for f in ("a", "vag", "x", "y", "z", "w")])
    asked = next_question(bundle, Facts({"a": "present"}))  # type: ignore[arg-type]
    assert asked is not None and asked.feature_id != "vag"


def test_it_is_asked_once_the_person_has_said_something_intimate_or_about_the_lower_belly():
    for said in ("sex", "low"):
        conditions = [_condition(c.disease_id, *c.condition_ast["features"], said) for c in THREE]
        bundle = Bundle(conditions, [_ask(f) for f in ("a", "vag", "x", "y", "z", "w", said)])
        assert next_question(bundle, Facts({"a": "present", said: "present"})).feature_id == "vag"  # type: ignore[arg-type,union-attr]


def test_a_warning_sign_is_never_held_back():
    rule = Rule(rule_id="r.invented", rule_type="urgency", priority=10, condition_ast={"op": "and", "args": [
        {"op": "present", "feature": "vag"}, {"op": "present", "feature": "b"}]},
        action=RuleAction(type="escalate", urgency="urgent", text="Invented."), status="approved")  # fmt: skip
    bundle = Bundle(THREE, [_ask(f) for f in ("a", "vag", "x", "y", "z", "w")], rules=[rule])
    assert next_question(bundle, Facts({"a": "present"})).feature_id == "vag"  # type: ignore[arg-type,union-attr]


def test_an_intimate_detail_every_leader_lists_is_asked():
    bundle = Bundle(THREE[:2], [_ask(f) for f in ("a", "vag", "x", "y")])
    assert next_question(bundle, Facts({"a": "present"})).feature_id == "vag"  # type: ignore[arg-type,union-attr]


def test_the_questions_do_not_end_because_only_intimate_ones_are_left():
    bundle = Bundle([_condition("P", "a", "vag", "x"), _condition("Q", "a", "y")], [_ask("a"), _ask("vag")])
    facts = Facts({"a": "present"})
    assert next_question(bundle, facts).feature_id == "vag"  # type: ignore[arg-type,union-attr]
    assert follow_up_reason(bundle, facts, 0) == "details the leaders share"  # type: ignore[arg-type]


def test_the_evaluation_counts_intimate_questions_and_those_asked_again_in_other_words():
    from evaluations.consultation_report import _relevance

    def q(wording, linked=False):
        return {"wording": wording, "linked": linked}

    routine = [{"questions": [q("have the whites of your eyes turned yellow?"), q("are your eyes turning yellow?"),
                              q("does it hurt when you pee?", linked=True), q("do you have itching in your vagina?")],
                "top3": [], "kind": "incomplete", "said": 1, "read": 1}]  # fmt: skip
    found = _relevance(routine, [])
    assert found["intimate questions (E210 words)"] == "2 of 4 (50.0 %)"
    assert found["intimate questions not about the case's condition"] == 1
    assert found["questions asked again in other words"] == 1
    assert found["routine: no condition shown"] == "1 of 1 (100.0 %)"
    assert found["reading the first message (stand-in reader), details read of those named, by kind"] == {
        "incomplete": "1 of 1"
    }
