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


# Milestone 1A (E195): equivalent characters read alike, one for one, so that every position stays that of the
# person's own text: curly and straight apostrophes and quotes, dashes, unusual spaces, tabs and line breaks.
_SAME = str.maketrans({**dict.fromkeys("\u2019\u2018\u02bc\u2032\u00b4\u0060", "'"),
                       **dict.fromkeys("\u201c\u201d\u201e\u2033", '"'),
                       **dict.fromkeys("\u2010\u2011\u2212", "-"),
                       # E197: a dash between words separates clauses as a comma does; a line break stays one.
                       **dict.fromkeys("\u2012\u2013\u2014\u2015", ","),
                       "\r": "\n",
                       **dict.fromkeys("\u00a0\u2007\u2009\u200a\u202f\u3000\t\f\v", " ")})  # fmt: skip


def normalise(text: str) -> str:
    """The text with equivalent characters made the same, of the same length."""
    return text.translate(_SAME)


# A "no" or an "I'm not sure" covers what follows it in its clause, up to a full stop, a comma or similar, or a word that
# turns the sentence ("I have no fever but I have chest pain": the chest pain is not denied).
_TURN = r"(?:but|however|although|though|yet|whereas|except)"
# E197: a line break ends a clause when the next line starts a new sentence (a capital letter); a sentence wrapped onto
# the next line ("I don't have" / "chest pain") goes on.
# The owner's audit of 2026-12-24: "and", "so" or "then" starting a clause of its own, with its own subject ("I have no
# fever and I have chest pain"), ends it too; "I don't have chest pain and sweating" stays one denial.
_NEW_CLAUSE = r"(?:and|so|then)\s+(?:i|i'm|i've|i'd|my|we|he|she|they|there)\b"
_SCOPE = rf"(?:(?!\b{_TURN}\b)(?!\b{_NEW_CLAUSE})(?!\n\s*(?-i:[A-Z]))[^.;,!?])*$"
_UNCERTAIN = re.compile(rf"\b(maybe|might|possibly|perhaps|not\s+sure|unsure)\b{_SCOPE}", re.I)
_NEGATED = re.compile(rf"\b(no|not|without|never|don't\s+have|do\s+not\s+have|didn't\s+have)\b{_SCOPE}", re.I)


class MockExtractor:
    """Keyword matcher over the supplied vocabulary. Exercises workflow only.

    It never invents a negative: a term is 'absent' only when an explicit negation cue
    precedes it in the same clause. Text matching no vocabulary term is returned as a
    single unmapped, uncertain observation so nothing the user wrote is silently dropped.
    """

    version = "fixture-extractor-0"

    def extract(self, message: str, vocabulary: list[VocabularyTerm]) -> ExtractionResult:
        found: dict[str, ExtractedObservation] = {}
        text = normalise(message)  # read normalised; quoted from the person's own words at the same positions
        matches = []
        for term in vocabulary:
            for alias in term.aliases:
                words = re.escape(normalise(alias)).replace(r"\ ", r"\s+")  # E197: any spacing between its words
                matches += [(term, m) for m in re.finditer(rf"(?<![\w-]){words}(?![\w-])", text, re.I)]
        for term, m in matches:
            # E213: a word of a symptom's own name ("no monthly periods") denies or doubts nothing after it.
            chars = list(text[: m.start()])
            for _, other in matches:
                if other.end() <= m.start():
                    chars[other.start() : other.end()] = "x" * (other.end() - other.start())
            clause = "".join(chars)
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
    return _NEGATED.search(normalise(message)[:end]) is not None


class PlaceReader(Protocol):
    """E2E1f3b: reads where on the body each line says something is, from the places given."""

    def match_places(self, lines: Sequence[str], places: Sequence[Mapping[str, str]]) -> list[set[str]]: ...
