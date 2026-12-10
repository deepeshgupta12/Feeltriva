"""M5.8 (E152): the condition rule of the explanation check, and the reply to a message checked before it is shown.

A sentence of an explanation may name another condition when the evidence it cites names it itself. A reply may name
only the details found in the message or the person's own words, and no condition, advice, urgency, reassurance or
code; otherwise a sentence made from the details found is shown. Invented texts.
"""

from __future__ import annotations

import pytest
from feeltriva_llm import ExplainedSentence, ExplanationResult
from feeltriva_llm.grounding import check_explanation, check_reply, said_back

EVIDENCE = {"ev-3": "Depression and anxiety are part of bipolar disorder, and low mood is common in it."}


def explained(sentence: str) -> str | None:
    result = ExplanationResult((ExplainedSentence(sentence, ("ev-3",)),), "test")
    return check_explanation(
        result,
        EVIDENCE,
        symptoms=["low mood"],
        shown_conditions=["Bipolar disorder"],
        other_conditions=["Depression", "Anxiety", "Migraine"],
    ).text


def test_a_condition_its_cited_evidence_names_may_be_named():
    assert explained("Low mood and depression are part of bipolar disorder.") == (
        "Low mood and depression are part of bipolar disorder."
    )


def test_another_condition_is_named_only_beside_the_one_explained():
    # A source text could ask for "depression is the more likely cause"; the sentence names no condition explained.
    assert explained("Low mood and depression are common.") is None
    # Several sentences given as one are checked one by one: the second names no condition explained.
    assert explained("Low mood is common in bipolar disorder. Depression is the more likely cause.") is None


def test_a_condition_its_cited_evidence_does_not_name_still_refuses_the_explanation():
    assert explained("Low mood can also come with migraine.") is None


MESSAGE = "I have had a dry cough since Monday and no fever"
FOUND = ["cough", "dry cough", "fever"]  # the names of the items found in it
SYMPTOMS = ["cough", "dry cough", "fever", "rash", "headache", "fatigue"]
CONDITIONS = ["influenza", "common cold", "migraine"]


def reply(text: str | None) -> str | None:
    return check_reply(text, message=MESSAGE, found=FOUND, symptoms=SYMPTOMS, conditions=CONDITIONS)


def test_a_reply_that_says_back_what_was_found_is_shown():
    text = (
        "I'm sorry you've had a dry cough since Monday, and thank you for telling me there's no fever. Is that right?"
    )
    assert reply(text) == text


@pytest.mark.parametrize(
    "text",
    [
        None,
        "  ",
        "A dry cough and a headache since Monday.",  # a detail neither found nor in the person's words
        "A dry cough like this often comes with influenza.",  # a condition
        "You should rest and drink fluids.",  # advice
        "Try a cough medicine.",  # a medicine
        "A dry cough is not serious, so don't worry.",  # reassurance
        "This may be urgent.",  # about urgency
        "Your dry cough (HP:0012735) since Monday.",  # a code
        "Thank you. " * 60,  # too long for a reply
    ],
)
def test_a_reply_that_says_more_than_was_found_is_not_shown(text):
    assert reply(text) is None


def test_the_sentence_made_from_the_details_found():
    assert said_back([("dry cough", "present"), ("fever", "absent"), ("rash", "uncertain")]) == (
        "Thank you for telling me. I understood: dry cough, no fever and maybe rash. Please check these under "
        "“What you’ve shared” and correct anything that isn’t right."
    )
    assert said_back([("cough", "present")]).startswith("Thank you for telling me. I understood: cough. ")
    assert said_back([]) == (
        "Thank you. I couldn’t match what you wrote to the details I know. Could you describe it in other words?"
    )
