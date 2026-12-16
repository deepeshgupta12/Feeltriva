"""Provider boundary for structured extraction and explanation.

`MockExtractor` is deterministic and calls nothing. `anthropic_provider.AnthropicProvider` (M5.1) calls a real
model and is refused unless credentials, `ALLOW_EXTERNAL_HEALTH_DATA_PROCESSING` and a record of the provider's data
terms are all set. Every adapter returns exact text spans and concept IDs from the supplied vocabulary, and raises
`ExtractionError` or `ExplanationError` on timeout, malformed output or refusal (which the service turns into an
incomplete state).
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Protocol


class ExtractionError(RuntimeError):
    pass


@dataclass(frozen=True)
class VocabularyTerm:
    feature_id: str
    aliases: tuple[str, ...]


@dataclass(frozen=True)
class ExtractedObservation:
    feature_id: str | None
    start: int
    end: int
    text: str
    presence: str  # present | absent | uncertain
    experiencer: str = "self"
    time: str | None = None  # when, in the person's words ("since Monday"); None when not said (M5.1)
    qualifiers: tuple[str, ...] = ()  # how, in the person's words ("sharp", "at night") (M5.1)


@dataclass(frozen=True)
class ExtractionResult:
    observations: tuple[ExtractedObservation, ...]
    extractor_version: str
    reply: str | None = None  # M5.8: a reply to the person, as the model wrote it; checked before it is shown (E152)
    redacted: str | None = None  # L1b: the message with its identifiers replaced, for the learning copy (E156)


class Extractor(Protocol):
    version: str

    def extract(self, message: str, vocabulary: list[VocabularyTerm]) -> ExtractionResult: ...


_UNCERTAIN = re.compile(r"\b(maybe|might|possibly|perhaps|not sure|unsure)\b[^.;,!?]*$", re.I)
_NEGATED = re.compile(r"\b(no|not|without|never|don't have|do not have|didn't have)\b[^.;,!?]*$", re.I)


class MockExtractor:
    """Keyword matcher over the supplied vocabulary. Exercises workflow only.

    It never invents a negative: a term is 'absent' only when an explicit negation cue
    precedes it in the same clause. Text matching no vocabulary term is returned as a
    single unmapped, uncertain observation so nothing the user wrote is silently dropped.
    """

    version = "fixture-extractor-0"

    def extract(self, message: str, vocabulary: list[VocabularyTerm]) -> ExtractionResult:
        found: dict[str, ExtractedObservation] = {}
        for term in vocabulary:
            for alias in term.aliases:
                for m in re.finditer(rf"(?<![\w-]){re.escape(alias)}(?![\w-])", message, re.I):
                    clause = message[: m.start()]
                    if _UNCERTAIN.search(clause):
                        presence = "uncertain"
                    elif _NEGATED.search(clause):
                        presence = "absent"
                    else:
                        presence = "present"
                    prior = found.get(term.feature_id)
                    if prior is None or m.start() > prior.start:  # later mention wins
                        found[term.feature_id] = ExtractedObservation(
                            term.feature_id, m.start(), m.end(), message[m.start() : m.end()], presence
                        )
        observations = sorted(found.values(), key=lambda o: o.start)
        if not observations:
            stripped = message.strip()
            start = message.find(stripped) if stripped else 0
            observations = [ExtractedObservation(None, start, start + len(stripped), stripped, "uncertain")]
        return ExtractionResult(tuple(observations), self.version)

    def match_places(self, lines: Sequence[str], places: Sequence[Mapping[str, str]]) -> list[set[str]]:
        """E2E1f3b: the places of the list each line names, where a place's words are written in it (no model)."""
        return [
            {p["answer"] for p in places if re.search(rf"(?<![\w-]){re.escape(p['en'])}(?![\w-])", line, re.I)}
            for line in lines
        ]


class UnavailableExtractor:
    """Stands in for an unconfigured or failing provider."""

    version = "unavailable"

    def extract(self, message: str, vocabulary: list[VocabularyTerm]) -> ExtractionResult:
        raise ExtractionError("extraction provider is not available")

    def match_places(self, lines: Sequence[str], places: Sequence[Mapping[str, str]]) -> list[set[str]]:
        raise ExtractionError("extraction provider is not available")


# ---- explanation (M5.1) ---------------------------------------------------------------------------------------
class ExplanationError(RuntimeError):
    pass


@dataclass(frozen=True)
class EvidenceItem:
    """A reviewed piece of evidence an explanation may cite, by its ID."""

    evidence_id: str
    text: str


@dataclass(frozen=True)
class ExplainedSentence:
    text: str
    evidence_ids: tuple[str, ...]


@dataclass(frozen=True)
class ExplanationResult:
    sentences: tuple[ExplainedSentence, ...]
    explainer_version: str


class Explainer(Protocol):
    version: str

    def explain(self, assessment: Mapping[str, object], evidence: Sequence[EvidenceItem]) -> ExplanationResult: ...


def stated_absent(message: str, end: int) -> bool:
    """Whether the person's own words say "no" to what is quoted, ending at `end`: a negation in the quote or before
    it in the same clause ("no fever", "I do not have fever"). A model may only mark a detail absent on such words; a
    hidden instruction to mark everything absent cannot (M5.4, E149)."""
    return _NEGATED.search(message[:end]) is not None


class PlaceReader(Protocol):
    """E2E1f3b: reads where on the body each line says something is, from the places given."""

    def match_places(self, lines: Sequence[str], places: Sequence[Mapping[str, str]]) -> list[set[str]]: ...
