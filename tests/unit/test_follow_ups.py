"""Follow-up questions that narrow the possible explanations (decision E154). Invented details and conditions."""

from __future__ import annotations

from feeltriva_clinical.bundle import CandidateDef, Question
from feeltriva_clinical.engine import MAX_FOLLOW_UPS, next_question, question_order
from feeltriva_clinical.rules import Facts


def _condition(disease_id, *features):
    return CandidateDef(
        disease_id=disease_id,
        name=disease_id,
        explanation="Invented.",
        condition_ast={"op": "at_least", "n": 3, "features": sorted(features)},
        evidence_ids=[f"{disease_id}.text"],
        status="approved",
    )


def _follow_up(feature):
    return Question(
        question_id=f"follow-up.{feature}",
        feature_id=feature,
        wording=f"Have you noticed {feature}?",
        answer_schema={"type": "yes_no_unsure"},
        narrows=True,
        status="approved",
    )


class Bundle:
    def __init__(self, candidates, questions):
        self.candidates, self.questions, self.rules = candidates, questions, []


FOUR = [
    _condition("A", "a", "b", "c", "d"),
    _condition("B", "a", "b", "c", "e"),
    _condition("C", "a", "b", "c", "f"),
    _condition("D", "a", "b", "c", "d"),
]
ASKABLE = [_follow_up(f) for f in "abcdefg"]
THREE = {"a": "present", "b": "present", "c": "present"}


def test_the_detail_that_splits_the_leading_conditions_most_evenly_is_asked():
    bundle = Bundle(FOUR, ASKABLE)
    # Four conditions lead with three details each; d is linked to two of them, e and f to one each.
    assert next_question(bundle, Facts(THREE)).question_id == "follow-up.d"  # type: ignore[arg-type,union-attr]


def test_a_no_pushes_down_the_conditions_linked_to_it_and_then_the_questions_stop():
    bundle = Bundle(FOUR, ASKABLE)
    # d is not there: B and C lead, two conditions with three details each: narrowed, nothing more is asked.
    assert next_question(bundle, Facts({**THREE, "d": "absent"})) is None  # type: ignore[arg-type]


def test_a_yes_narrows_too_and_what_decides_the_third_shown_is_then_asked():
    """Milestone 4B (the owner's audit of 2026-12-24): d is there, A and D lead with four details; E154 stopped here. The
    third condition shown is still open between B and C, and a yes or no to e or f decides it: that is asked."""
    bundle = Bundle(FOUR, ASKABLE)
    assert next_question(bundle, Facts({**THREE, "d": "present"})).feature_id in {"e", "f"}  # type: ignore[arg-type,union-attr]


def test_while_the_leaders_have_too_few_details_a_detail_they_share_is_asked():
    bundle = Bundle(FOUR[:2], ASKABLE)
    # One detail known: A and B lead with one each; asking what splits them is no use yet, so a shared one is asked.
    assert next_question(bundle, Facts({"a": "present"})).question_id == "follow-up.b"  # type: ignore[arg-type,union-attr]


def test_nothing_is_asked_after_the_limit_or_when_nothing_said_is_linked():
    bundle = Bundle(FOUR, ASKABLE)
    assert next_question(bundle, Facts(THREE), asked=MAX_FOLLOW_UPS) is None  # type: ignore[arg-type]
    assert next_question(bundle, Facts({"z": "present"})) is None  # type: ignore[arg-type]


def test_reviewed_questions_come_first_and_follow_ups_are_never_among_them():
    reviewed = Question(
        question_id="q.reviewed", feature_id="g", wording="Invented?", answer_schema={"type": "yes_no_unsure"},
        status="approved",
    )  # fmt: skip
    bundle = Bundle(FOUR, [*ASKABLE, reviewed])
    assert [r.question.question_id for r in question_order(bundle, Facts(THREE))] == ["q.reviewed"]  # type: ignore[arg-type]
    assert next_question(bundle, Facts(THREE)).question_id == "q.reviewed"  # type: ignore[arg-type,union-attr]


def test_a_no_to_a_detail_only_archives_11_and_14_link_does_not_push_a_condition_down():
    """E160: the leaders are counted with the same rule as the order of explanations."""
    common = _condition("common", "a", "b", "c", "x", "d").model_copy(update={"counts_against": ["a", "b", "c", "d"]})
    others = [
        _condition(name, "a", "b", "c", "x", extra) for name, extra in (("one", "e"), ("two", "f"), ("three", "g"))
    ]
    facts = Facts({**THREE, "x": "absent"})
    # Every one counted alike, the four would still lead and d, e, f or g would be asked to tell them apart.
    alike = Bundle([common.model_copy(update={"counts_against": None}), *others], ASKABLE)
    assert next_question(alike, facts) is not None  # type: ignore[arg-type]
    # x is linked to 'common' only by archive 11 or 14: the "no" does not push it down; it leads alone. Milestone 4B: which
    # two of the others are shown beside it is still open, and e, f or g decides it, so one is asked (E154 stopped here).
    assert next_question(Bundle([common, *others], ASKABLE), facts).feature_id in {"e", "f", "g"}  # type: ignore[arg-type,union-attr]


def test_only_a_detail_whose_no_also_counts_is_asked():
    """E2E1e (BUG-055, E162): a follow-up is chosen by the links a "no" counts on. A detail that only archives 11 and 14
    link to the leaders is not asked: its "no" pushes nothing down, so it cannot tell them apart."""

    def broad(disease_id, counted):
        return _condition(disease_id, "a", "x", "y", counted).model_copy(update={"counts_against": ["a", counted]})

    # Two conditions lead with "a"; x and y are linked to both by archives 11 and 14 only; b and c by another source.
    bundle = Bundle([broad("P", "b"), broad("Q", "c")], ASKABLE + [_follow_up("x"), _follow_up("y")])
    assert next_question(bundle, Facts({"a": "present"})).question_id == "follow-up.b"  # type: ignore[arg-type,union-attr]
    # Nothing left that a "no" counts on: nothing more is asked.
    assert next_question(bundle, Facts({"a": "present", "b": "absent", "c": "absent"})) is None  # type: ignore[arg-type]


def test_the_conditions_a_reliable_source_links_to_what_was_said_lead_the_questions():
    """E2E1e (E162): "a" is linked to P, Q and R, to R by a reliable source only; R leads, so R's detail is asked."""
    only_archives = {"counts_against": ["b", "c", "d"]}
    bundle = Bundle(
        [
            _condition("P", "a", "b", "c").model_copy(update=only_archives),
            _condition("Q", "a", "b", "d").model_copy(update=only_archives),
            _condition("R", "a", "e", "f"),
        ],
        ASKABLE,
    )
    assert next_question(bundle, Facts({"a": "present"})).question_id == "follow-up.e"  # type: ignore[arg-type,union-attr]


def _asked_after(feature, parent, priority):
    return Question(
        question_id=f"choice.{feature}", feature_id=feature, wording=f"How is {feature}?",
        answer_schema={"type": "number", "min": 0, "max": 10}, applicability={"op": "present", "feature": parent},
        priority=priority, narrows=True, status="approved",
    )  # fmt: skip


def test_a_question_its_source_asks_after_a_detail_is_asked_first_once_that_detail_is_there():
    """E2E1f3a (E169): a question with several answers follows the detail its source asks it after ("a pain is followed
    by how strong it is"), in the source's order, before the follow-ups that split the leaders; once only, and among
    the follow-ups a conversation is limited to."""
    choices = [_asked_after("y", "a", 59), _asked_after("x", "a", 54), _asked_after("w", "z", 1)]
    bundle = Bundle(FOUR, ASKABLE + choices)
    assert next_question(bundle, Facts(THREE)).question_id == "choice.x"  # type: ignore[arg-type,union-attr]
    assert next_question(bundle, Facts({**THREE, "x": "present"})).question_id == "choice.y"  # type: ignore[arg-type,union-attr]
    # Answered ("not sure" too): never asked again; then the follow-up that splits the leaders, as before.
    answered = Facts({**THREE, "x": "present", "y": "uncertain"})
    assert next_question(bundle, answered).question_id == "follow-up.d"  # type: ignore[arg-type,union-attr]
    # w follows z, which nobody said: not asked. Nothing follows a detail that is not there.
    assert next_question(bundle, Facts({**THREE, "a": "absent"})).question_id != "choice.w"  # type: ignore[arg-type,union-attr]
    assert next_question(bundle, Facts(THREE), asked=MAX_FOLLOW_UPS) is None  # type: ignore[arg-type]
