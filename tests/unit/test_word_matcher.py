"""Milestone 1A (E195): the word matcher reads equivalent wording the same way. Its text is normalised first (curly and
straight apostrophes and quotes, dashes, unusual spaces and line breaks), keeping every position; a "no" or an "I'm not
sure" stops at a word that turns the sentence ("but", "however", ...), as it stops at a comma. The owner's cases of
2026-12-23 are kept here for good. No clinical policy is decided: where the right response is open (someone else, the
past), the reading is pinned and the question is listed for the clinician (docs/review/clinical_review_package.md)."""

from __future__ import annotations

import pytest
from feeltriva_llm import MockExtractor, VocabularyTerm, normalise, stated_absent

VOCAB = [VocabularyTerm("chest_pain", ("chest pain",)), VocabularyTerm("sweating", ("sweating",)),
         VocabularyTerm("fever", ("fever",))]  # fmt: skip


def read(text: str) -> dict[str, str]:
    return {o.feature_id: o.presence for o in MockExtractor().extract(text, VOCAB).observations if o.feature_id}


def test_normalising_keeps_every_position_and_makes_equivalent_characters_equal():
    text = "I don’t have “chest pain” — or\tsweating\r\n"
    out = normalise(text)
    # A dash between words ends a clause (a comma); a line break stays a line break, which also ends a clause (E197).
    assert len(out) == len(text) and out == 'I don\'t have "chest pain" , or sweating\n\n'


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # Milestone 1A follow-up (E197), the owner's cases with the model unavailable:
        ("I have chest  pain and sweating.", {"chest_pain": "present", "sweating": "present"}),
        ("I have chest\r\npain and sweating.", {"chest_pain": "present", "sweating": "present"}),
        ("I have chest pain—I'm sweating.", {"chest_pain": "present", "sweating": "present"}),
        ("I have chest pain — I'm sweating.", {"chest_pain": "present", "sweating": "present"}),
        (
            "No fever\nI have chest pain and sweating.",
            {"fever": "absent", "chest_pain": "present", "sweating": "present"},
        ),
        (
            "No fever\r\nI have chest pain and sweating.",
            {"fever": "absent", "chest_pain": "present", "sweating": "present"},
        ),
        # Negative controls: what is denied stays denied however it is written.
        ("I don't have chest  pain and sweating.", {"chest_pain": "absent", "sweating": "absent"}),
        ("I don't have chest\r\npain or sweating.", {"chest_pain": "absent", "sweating": "absent"}),
        ("No chest pain — and no sweating.", {"chest_pain": "absent", "sweating": "absent"}),
        ("I have a chest\n\nThe pain is in my leg", {}),  # two lines, not the phrase "chest pain"
        # The owner's audit of 2026-12-24: a "no" stops where "and" begins a clause of its own ("and I have ...").
        (
            "I have no fever and I have chest pain and sweating.",
            {"fever": "absent", "chest_pain": "present", "sweating": "present"},
        ),
        ("I have no fever and I'm sweating.", {"fever": "absent", "sweating": "present"}),
        ("No fever and I am sweating with chest pain", {"fever": "absent", "sweating": "present", "chest_pain": "present"}),
        ("I'm not sure about fever and I have chest pain.", {"fever": "uncertain", "chest_pain": "present"}),
        # Negative controls: a denial that goes on, or a new clause with its own "no", stays a denial.
        ("I don't have fever and I don't have chest pain.", {"fever": "absent", "chest_pain": "absent"}),
        ("No fever and no chest pain and I am not sweating.",
         {"fever": "absent", "chest_pain": "absent", "sweating": "absent"}),  # fmt: skip
        ("I don't have chest pain and sweating and fever.",
         {"chest_pain": "absent", "sweating": "absent", "fever": "absent"}),  # fmt: skip
    ],
)
def test_spacing_dashes_and_line_breaks_read_as_the_person_meant(text, expected):
    assert read(text) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("I don't have chest pain and sweating.", {"chest_pain": "absent", "sweating": "absent"}),
        ("I don’t have chest pain and sweating.", {"chest_pain": "absent", "sweating": "absent"}),
        ("I DON’T HAVE CHEST PAIN AND SWEATING.", {"chest_pain": "absent", "sweating": "absent"}),
        ("I don't  have\nchest pain and sweating.", {"chest_pain": "absent", "sweating": "absent"}),
        (
            "I have no fever but I have chest pain and sweating.",
            {"fever": "absent", "chest_pain": "present", "sweating": "present"},
        ),
        (
            "I have no fever, but I have chest pain and sweating.",
            {"fever": "absent", "chest_pain": "present", "sweating": "present"},
        ),
        (
            "I have no fever; however I have chest pain and sweating.",
            {"fever": "absent", "chest_pain": "present", "sweating": "present"},
        ),
        ("I have chest pain but I am not sweating.", {"chest_pain": "present", "sweating": "absent"}),
        ("I'm not sure if I have chest pain, but I have sweating.", {"chest_pain": "uncertain", "sweating": "present"}),
        ("I’m not sure if I have chest pain but I have sweating.", {"chest_pain": "uncertain", "sweating": "present"}),
        # Read as present today; whether that is the right response is for the clinician (someone else; the past).
        ("My father has chest pain and sweating.", {"chest_pain": "present", "sweating": "present"}),
        ("I had chest pain yesterday but I do not have it now.", {"chest_pain": "present"}),
    ],
)
def test_the_owners_cases_and_their_equivalents_read_alike(text, expected):
    assert read(text) == expected


def test_the_persons_own_no_is_read_through_the_same_normalising():
    text = "I don’t have fever"
    assert stated_absent(text, len(text))
    assert not stated_absent("I have no cough but fever", len("I have no cough but fever"))
