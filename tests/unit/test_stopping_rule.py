"""Milestone 4B (the owner's audit of 2026-12-24): when the follow-up questions end. Four decisions apart, each a reason to
ask: a safety question the person's details have opened, a question its source asks after a detail that is there, enough
details to rank the conditions at all, and an answer that could still change which conditions are shown. No compulsory
number of questions; the limit on the person's burden is kept. Concepts shown in the same words are counted once.
Invented details and conditions only."""

from __future__ import annotations

from feeltriva_clinical.bundle import CandidateDef, Feature, Question, Rule, RuleAction
from feeltriva_clinical.engine import MAX_FOLLOW_UPS, next_question, standing_groups
from feeltriva_clinical.rules import Facts
from feeltriva_inference import BundleCandidateProvider


def _condition(disease_id, *features, n=2):
    return CandidateDef(disease_id=disease_id, name=disease_id, explanation="Invented.",
                        condition_ast={"op": "at_least", "n": n, "features": sorted(features)},
                        evidence_ids=[f"{disease_id}.text"], status="approved")  # fmt: skip


def _ask(feature, wording=None):
    return Question(question_id=f"follow-up.{feature}", feature_id=feature, wording=wording or f"Have you {feature}?",
                    answer_schema={"type": "yes_no_unsure"}, narrows=True, status="approved")  # fmt: skip


def _feature(feature, name=None):
    return Feature(
        feature_id=feature, preferred_name=name or feature, aliases=[feature], kind="symptom", status="approved"
    )


class Bundle:
    def __init__(self, candidates, questions, rules=(), features=()):
        self.candidates, self.questions, self.rules, self.features = candidates, questions, list(rules), list(features)


def test_a_question_that_could_still_change_what_is_shown_is_asked_before_stopping():
    """E154 stopped once the leaders had their minimum (P and Q here). R is one detail short of being shown: a yes to z
    would show it. That answer could change the result, so it is asked."""
    bundle = Bundle([_condition("P", "a", "b", "x"), _condition("Q", "a", "b", "y"), _condition("R", "a", "z", "w")],
                    [_ask(f) for f in "abxyzw"])  # fmt: skip
    asked = next_question(bundle, Facts({"a": "present", "b": "present"}))  # type: ignore[arg-type]
    assert asked is not None and asked.feature_id in {"z", "w", "x", "y"}


def test_nothing_is_asked_when_no_answer_could_change_what_is_shown():
    bundle = Bundle([_condition("P", "a", "b"), _condition("Q", "a", "c")], [_ask(f) for f in "abc"])
    assert next_question(bundle, Facts({"a": "present", "b": "present", "c": "present"})) is None  # type: ignore[arg-type]


def test_a_safety_question_the_persons_details_opened_comes_first():
    """An urgency rule needs chest pain and sweating: chest pain is said, so sweating is asked before anything else."""
    rule = Rule(rule_id="r.invented", rule_type="urgency", priority=10, condition_ast={"op": "and", "args": [
        {"op": "present", "feature": "chest"}, {"op": "present", "feature": "sweat"}]},
        action=RuleAction(type="escalate", urgency="emergency", text="Invented."), status="approved")  # fmt: skip
    bundle = Bundle([_condition("P", "chest", "a"), _condition("Q", "chest", "b")],
                    [_ask(f) for f in ("a", "b", "sweat")], rules=[rule])  # fmt: skip
    assert next_question(bundle, Facts({"chest": "present"})).feature_id == "sweat"  # type: ignore[arg-type,union-attr]
    # A rule nothing said has opened asks nothing.
    other = next_question(bundle, Facts({"a": "present"}))  # type: ignore[arg-type]
    assert other is None or other.feature_id != "sweat"


def test_two_concepts_shown_in_the_same_words_are_counted_once():
    """The owner's bloating case: two concepts said at once must not meet a condition's minimum by themselves."""
    features = [_feature("burning"), _feature("bloat1", "bloating"), _feature("bloat2", "bloating"), _feature("c")]
    bundle = Bundle([_condition("P", "burning", "bloat1", "bloat2", "c", n=3)],
                    [_ask("burning"), _ask("bloat1", "Bloated?"), _ask("bloat2", "Bloated?"), _ask("c")],
                    features=features)  # fmt: skip
    facts = Facts({"burning": "present", "bloat1": "present", "bloat2": "present"})
    assert standing_groups(bundle)["bloat1"] == standing_groups(bundle)["bloat2"]  # type: ignore[arg-type]
    assert BundleCandidateProvider(bundle, clinical_mode=True, alike=standing_groups(bundle)).candidates(facts) == []  # type: ignore[arg-type]
    assert next_question(bundle, facts).feature_id == "c"  # type: ignore[arg-type,union-attr]


def test_the_limit_on_the_persons_burden_is_kept():
    bundle = Bundle([_condition("P", "a", "b", "x"), _condition("Q", "a", "b", "y"), _condition("R", "a", "z", "w")],
                    [_ask(f) for f in "abxyzw"])  # fmt: skip
    assert next_question(bundle, Facts({"a": "present", "b": "present"}), asked=MAX_FOLLOW_UPS) is None  # type: ignore[arg-type]


def test_a_concept_shown_like_one_already_recorded_is_not_asked_about():
    """The person said "bloating" (one concept); another concept shown with the same name, asked in other words, would be
    asked next. It is not: that would ask again what they said. It stays unknown; nothing is inferred for it."""
    features = [_feature("burning"), _feature("bloat1", "bloating"), _feature("bloat2", "bloating"), _feature("x")]
    bundle = Bundle([_condition("P", "burning", "bloat2", "x", n=2)],
                    [_ask("bloat2", "Is your belly bloated?"), _ask("x")], features=features)  # fmt: skip
    asked = next_question(bundle, Facts({"burning": "present", "bloat1": "present"}))  # type: ignore[arg-type]
    assert asked is not None and asked.feature_id == "x"


def test_the_review_after_five_is_off_in_the_product_and_does_what_it_says_when_evaluated(monkeypatch):
    """The review after five questions (the owner's decision of 2026-12-24) was switched off on 2026-12-28: it lost five
    urgent handoffs found by ordinary questions 6 to 10. It stays for offline evaluation, where it does what it says: the step
    that asks the detail most tied leaders share stops; a safety question still comes first."""
    from feeltriva_clinical import engine
    from feeltriva_clinical.engine import stop_reason

    assert engine.REVIEW_AFTER is None  # the product: no review
    monkeypatch.setattr(engine, "REVIEW_AFTER", 5)
    REVIEW_AFTER = 5

    # Many conditions tied on "a" alone, each lacking its minimum: the "shared detail" step would go on asking.
    conditions = [_condition(f"C{i}", "a", f"x{i}", "s", n=3) for i in range(8)]
    bundle = Bundle(conditions, [_ask("s"), *(_ask(f"x{i}") for i in range(8))])
    facts = Facts({"a": "present"})
    assert next_question(bundle, facts, asked=REVIEW_AFTER - 1) is not None  # before the review: asked
    assert next_question(bundle, facts, asked=REVIEW_AFTER) is None  # after it: no useful question by the review's test
    assert stop_reason(bundle, facts, REVIEW_AFTER) == "review after five: nothing useful left"
    assert stop_reason(bundle, facts, MAX_FOLLOW_UPS) == "question limit"
    rule = Rule(rule_id="r.invented", rule_type="urgency", priority=1, condition_ast={"op": "and", "args": [
        {"op": "present", "feature": "a"}, {"op": "present", "feature": "x1"}]},
        action=RuleAction(type="escalate", urgency="emergency", text="Invented."), status="approved")  # fmt: skip
    with_rule = Bundle(conditions, bundle.questions, rules=[rule])
    assert next_question(with_rule, facts, asked=REVIEW_AFTER + 2).feature_id == "x1"  # type: ignore[arg-type,union-attr]


def test_the_guarded_review_does_not_end_while_no_condition_meets_its_minimum(monkeypatch):
    """The owner's proposal of 2026-12-28, for offline evaluation only: the review after five may not end the questions only
    because no condition meets its minimum yet; the questions then go on as before the review."""
    from feeltriva_clinical import engine

    conditions = [_condition(f"C{i}", "a", f"x{i}", "s", n=3) for i in range(8)]
    bundle = Bundle(conditions, [_ask("s"), *(_ask(f"x{i}") for i in range(8))])
    facts = Facts({"a": "present"})
    monkeypatch.setattr(engine, "REVIEW_AFTER", 5)
    assert next_question(bundle, facts, asked=5) is None  # the plain review ends here: nothing meets its minimum
    monkeypatch.setattr(engine, "REVIEW_GUARDED", True)
    assert next_question(bundle, facts, asked=5) is not None  # the guarded one goes on
    met = Facts({"a": "present", "s": "present", "x0": "present"})  # C0 meets its minimum: the review may end
    assert engine.stop_reason(bundle, met, 5) in ("review after five: nothing useful left", "not stopped")
