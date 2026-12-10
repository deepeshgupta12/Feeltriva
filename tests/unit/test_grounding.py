"""M5.3: a generated explanation checked sentence by sentence against the reviewed evidence it cites.

Checked: a sentence is kept only when every evidence ID it cites is one of the reviewed items given, and every symptom
it names is named by its cited evidence; other sentences are withheld. The whole explanation is refused, and the
reviewed text shown instead, when a sentence names a condition that is not shown, reassures about urgency, or names
a code of an outside vocabulary, and when no sentence is left.
"""

from __future__ import annotations

import pytest
from feeltriva_llm import ExplainedSentence, ExplanationResult
from feeltriva_llm.grounding import check_explanation

EVIDENCE = {
    "ev-1": "A stiff neck and fever are often seen together in meningitis.",
    "ev-2": "Light sensitivity is reported in many cases.",
}
SYMPTOMS = ["stiff neck", "fever", "light sensitivity", "rash"]
SHOWN = ["Meningitis"]
OTHERS = ["Migraine", "Viral meningitis"]


def check(*sentences: tuple[str, tuple[str, ...]]):
    result = ExplanationResult(tuple(ExplainedSentence(t, ids) for t, ids in sentences), "test")
    return check_explanation(result, EVIDENCE, symptoms=SYMPTOMS, shown_conditions=SHOWN, other_conditions=OTHERS)


def test_supported_sentences_are_kept_and_joined():
    checked = check(
        ("A stiff neck with fever is often seen in meningitis.", ("ev-1",)),
        ("Light sensitivity is also reported.", ("ev-2",)),
    )
    assert checked.text == "A stiff neck with fever is often seen in meningitis. Light sensitivity is also reported."
    assert (checked.kept, checked.withheld, checked.rejected) == (2, 0, None)


@pytest.mark.parametrize(
    "sentence",
    [
        ("A rash is common too.", ("ev-1",)),  # names a symptom its evidence does not name
        ("Fever is common.", ("ev-9",)),  # cites evidence that was not given
        ("Fever is common.", ()),  # cites nothing
        ("This fits the details you gave.", ("ev-1",)),  # names no symptom: nothing to check it against
    ],
)
def test_a_sentence_without_support_is_withheld_and_the_rest_kept(sentence):
    checked = check(("Fever and a stiff neck are seen together.", ("ev-1",)), sentence)
    assert (checked.text, checked.kept, checked.withheld) == ("Fever and a stiff neck are seen together.", 1, 1)


@pytest.mark.parametrize(
    ("sentence", "reason"),
    [
        ("Fever and a stiff neck can also mean migraine.", "condition"),
        (
            "A stiff neck is seen in viral meningitis.",
            "condition",
        ),  # another condition, though it contains the shown name
        ("Fever is common, so there is no need to see a doctor.", "urgency"),
        ("Fever is common and nothing to worry about.", "urgency"),
        ("Fever isn’t serious here, don’t worry.", "urgency"),
        ("Fever is coded HP:0001945.", "code"),
    ],
)
def test_a_contradicting_sentence_refuses_the_whole_explanation(sentence, reason):
    checked = check(("Fever and a stiff neck are seen together.", ("ev-1",)), (sentence, ("ev-1",)))
    assert checked.text is None and reason in checked.rejected


def test_an_explanation_with_no_supported_sentence_is_refused():
    checked = check(("This fits the details you gave.", ("ev-1",)))
    assert (checked.text, checked.kept, checked.withheld) == (None, 0, 1)
    assert "no sentence" in checked.rejected


def test_the_shown_condition_may_be_named():
    assert check(("Meningitis often comes with fever.", ("ev-1",))).text == "Meningitis often comes with fever."


def test_little_words_do_not_decide_whether_a_symptom_is_named():
    """M5.8b: "the", "a" and "an" are not read when symptoms are matched, in the sentence, its evidence and the names."""

    def kept(sentence: str, evidence: str) -> str | None:
        result = ExplanationResult((ExplainedSentence(sentence, ("ev-7",)),), "test")
        return check_explanation(
            result, {"ev-7": evidence}, symptoms=["blood in stool", "diarrhea"], shown_conditions=SHOWN,
            other_conditions=OTHERS,
        ).text  # fmt: skip

    assert kept("Blood in stool is a classic sign.", "Blood in the stool is a classic sign.") == (
        "Blood in stool is a classic sign."
    )
    # The evidence speaks of bleeding in the feces, not of blood in the stool: the sentence is no longer kept on the
    # strength of the diarrhea it also names.
    assert kept("Diarrhea is common, and blood in the stool is not unusual.", "Diarrhea is common. Visible bleeding in "
                "the feces is less common.") is None  # fmt: skip
