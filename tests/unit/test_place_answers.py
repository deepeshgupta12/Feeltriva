"""E2E1f3b (E170): a place of the body said in a person's own words, read as the places a question lists. Invented
places; nothing is sent anywhere."""

from __future__ import annotations

import pytest
from feeltriva_api import place_answers
from feeltriva_api.errors import ApiError
from feeltriva_llm import ExtractionError, MockExtractor, UnavailableExtractor

SCHEMA = {
    "type": "free_text",
    "options": [
        {"value": "V_1", "label": "right knee"},
        {"value": "V_2", "label": "left knee"},
        {"value": "V_123", "label": "nowhere"},
    ],
}
NOWHERE = {"V_123": "absent"}


def test_only_a_free_text_question_with_places_is_read_as_places():
    assert place_answers.asks_where(SCHEMA)
    assert not place_answers.asks_where({"type": "free_text"})
    assert not place_answers.asks_where({**SCHEMA, "type": "multiple_choice"})


def test_the_stand_in_reads_a_place_only_when_its_words_are_written():
    places = [{"answer": o["value"], "en": o["label"]} for o in SCHEMA["options"]]
    assert MockExtractor().match_places(["It hurts at the Left Knee", "on my elbow"], places) == [{"V_2"}, set()]
    with pytest.raises(ExtractionError):
        UnavailableExtractor().match_places(["left knee"], places)


def test_the_places_said_are_kept_in_the_questions_order_with_the_persons_words():
    outcome = place_answers.read(MockExtractor(), SCHEMA, NOWHERE, " left knee and the right knee ")
    assert (outcome.presence, outcome.value, outcome.raw_phrase) == (
        "present",
        ["V_1", "V_2"],
        "left knee and the right knee",
    )
    nowhere = place_answers.read(MockExtractor(), SCHEMA, NOWHERE, "nowhere")
    assert (nowhere.presence, nowhere.value) == ("absent", ["V_123"])


@pytest.mark.parametrize(
    ("reader", "text", "status", "code"),
    [
        (MockExtractor(), "on my elbow", 422, "place_not_understood"),  # no place of the list: say it otherwise
        (MockExtractor(), "nowhere, only the left knee", 422, "invalid_answer"),  # a place and nowhere
        (UnavailableExtractor(), "left knee", 503, "place_reading_unavailable"),  # nothing stored; try again
    ],
)
def test_what_cannot_be_read_as_places_is_refused_and_nothing_is_guessed(reader, text, status, code):
    with pytest.raises(ApiError) as raised:
        place_answers.read(reader, SCHEMA, NOWHERE, text)
    assert (raised.value.status, raised.value.code) == (status, code)
