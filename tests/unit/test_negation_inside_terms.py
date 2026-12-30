"""The owner's audit of 9fed09d (E213): a word of negation or doubt inside a symptom's own name ("no monthly periods",
"leaking urine without meaning to", "weakness or no movement on one face side") does not deny or doubt what is said after it.
A denial the person writes still covers its clause. Invented vocabulary."""

from __future__ import annotations

import pytest
from feeltriva_llm import MockExtractor, VocabularyTerm

VOCABULARY = [
    VocabularyTerm("amen", ("no monthly periods",)),
    VocabularyTerm("itch", ("itching in the vagina",)),
    VocabularyTerm("leak", ("leaking urine without meaning to",)),
    VocabularyTerm("irreg", ("periods that come unpredictably",)),
    VocabularyTerm("face", ("weakness or no movement on one face side",)),
    VocabularyTerm("slur", ("slurring words",)),
    VocabularyTerm("chest", ("chest pain",)),
    VocabularyTerm("sweat", ("sweating",)),
    VocabularyTerm("fever", ("fever",)),
    VocabularyTerm("preg", ("being pregnant or possibly pregnant",)),
]


def _read(message: str) -> dict[str, str]:
    return {o.feature_id: o.presence for o in MockExtractor().extract(message, VOCABULARY).observations if o.feature_id}


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("I have no monthly periods and itching in the vagina.", {"amen": "present", "itch": "present"}),
        ("I have leaking urine without meaning to and periods that come unpredictably.",
         {"leak": "present", "irreg": "present"}),
        ("I have weakness or no movement on one face side and slurring words.", {"face": "present", "slur": "present"}),
        ("I am being pregnant or possibly pregnant and sweating.", {"preg": "present", "sweat": "present"}),
    ],
)  # fmt: skip
def test_a_word_inside_a_symptoms_name_does_not_deny_what_follows(message, expected):
    assert _read(message) == expected


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("I don't have chest pain and sweating.", {"chest": "absent", "sweat": "absent"}),
        ("I have no fever and sweating.", {"fever": "absent", "sweat": "absent"}),
        ("I have no monthly periods but no fever.", {"amen": "present", "fever": "absent"}),
        ("I have no monthly periods and maybe sweating.", {"amen": "present", "sweat": "uncertain"}),
    ],
)  # fmt: skip
def test_a_denial_or_doubt_the_person_writes_still_covers_its_clause(message, expected):
    assert _read(message) == expected
