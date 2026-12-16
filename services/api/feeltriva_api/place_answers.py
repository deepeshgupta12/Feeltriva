"""A place of the body said in a person's own words (E2E1f3b; decision E170).

A question that asks where ("Where is the pain?") is a free-text question carrying the places it may name, each by the
source's code and its everyday words (the serving bundle, `_choice_questions`). The person's words are read as one or
more of those places by the configured reader: the model (`AnthropicProvider.match_places`, one request) or, without
one, the stand-in that finds a place only where its words are written. What names no place of the list is refused and
nothing is stored: the person says it another way. Nothing is guessed.
"""

from __future__ import annotations

from typing import Any, cast

from feeltriva_clinical import AnswerOutcome
from feeltriva_llm import PlaceReader

from .errors import ApiError


def asks_where(schema: dict[str, Any]) -> bool:
    """A free-text question with places listed: the answer is read as those places."""
    return schema.get("type") == "free_text" and bool(schema.get("options"))


def read(reader: object, schema: dict[str, Any], option_presence: dict[str, str], text: str) -> AnswerOutcome:
    """The places the person's words name, in the question's order, with their words; the source's default answer
    ("nowhere") means the detail is not there."""
    options = schema["options"]
    try:
        (named,) = cast(PlaceReader, reader).match_places(
            [text], [{"answer": o["value"], "en": o["label"]} for o in options]
        )
    except RuntimeError as exc:  # a timeout, a refusal or a malformed reading: nothing is stored
        raise ApiError(
            503,
            "place_reading_unavailable",
            "We couldn't read your answer just now. Nothing was saved; please try again.",
            retryable=True,
        ) from exc
    codes = [o["value"] for o in options if o["value"] in named]
    if not codes:
        raise ApiError(
            422,
            "place_not_understood",
            "We couldn't tell which part of the body you mean. Please say it another way, for example "
            "“the right side of my chest”.",
        )
    presences = {option_presence.get(code, "present") for code in codes}
    if len(presences) > 1:
        raise ApiError(
            422, "invalid_answer", "The answer is not valid for this question: it names a place and nowhere."
        )
    return AnswerOutcome(presences.pop(), value=codes, raw_phrase=text.strip())
