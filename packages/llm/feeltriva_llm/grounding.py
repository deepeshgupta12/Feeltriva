"""M5.3: a generated explanation, checked against the reviewed evidence it cites before anything of it is shown.

A sentence is kept only when it cites at least one evidence item, every item it cites is one of the reviewed items
it was given, it names at least one symptom, and every symptom it names is named by one of its cited items. Other
sentences are withheld. The whole explanation is refused, and the reviewed text is shown instead, when any sentence
names a condition that is not among those shown (an added diagnosis), reassures about urgency, or names a code of an
outside vocabulary (E63), or when no sentence is left. Medicines are not checked by code yet: there is no reviewed
list of them (owner, 2026-12-09); the model is told to name none.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from . import ExplanationResult

# Words that tell a person they need not act, or need not act soon. The next step always comes from the reviewed
# rules; an explanation may not soften it (E148).
REASSURANCE = (
    "no need",
    "not urgent",
    "nothing to worry",
    "not to worry",
    "don't worry",
    "do not worry",
    "no cause for concern",
    "not a concern",
    "not serious",
    "nothing serious",
    "isn't serious",
    "is not serious",
    "harmless",
    "can wait",
    "no rush",
    "don't need",
    "do not need",
    "needn't",
    "need not",
    "go away on its own",
    "goes away on its own",
)
_CODE = re.compile(r"\b[A-Za-z]{2,10}[:_]\d{3,}\b")


@dataclass(frozen=True)
class GroundingCheck:
    text: str | None  # the sentences kept, joined; None when the reviewed text is to be shown instead
    kept: int
    withheld: int
    rejected: str | None  # why the whole explanation was refused


def _pattern(name: str) -> re.Pattern[str]:
    return re.compile(rf"(?<![a-z0-9]){re.escape(name.lower())}(?![a-z0-9])")


def _named(text: str, names: Iterable[str]) -> list[str]:
    return [name for name in names if _pattern(name).search(text)]


def _conditions_named(text: str, names: Iterable[str]) -> set[str]:
    """The condition names in the text, the longest first: "viral meningitis" is one name, not "meningitis"."""
    found = sorted(
        ((m.start(), m.end(), name) for name in names for m in _pattern(name).finditer(text)),
        key=lambda hit: (hit[0] - hit[1], hit[0]),
    )
    taken: list[tuple[int, int]] = []
    named = set()
    for start, end, name in found:
        if all(end <= s or start >= e for s, e in taken):
            taken.append((start, end))
            named.add(name)
    return named


def check_explanation(
    result: ExplanationResult,
    evidence: Mapping[str, str],
    *,
    symptoms: Iterable[str],
    shown_conditions: Iterable[str],
    other_conditions: Iterable[str],
) -> GroundingCheck:
    symptoms, shown, others = list(symptoms), list(shown_conditions), list(other_conditions)
    kept: list[str] = []
    withheld = 0
    for sentence in result.sentences:
        text = sentence.text.lower().replace("’", "'")
        if _CODE.search(sentence.text):
            return GroundingCheck(None, 0, 0, "a sentence names a code of an outside vocabulary")
        if any(phrase in text for phrase in REASSURANCE):
            return GroundingCheck(None, 0, 0, "a sentence speaks about urgency")
        if _conditions_named(text, shown + others) - set(shown):
            return GroundingCheck(None, 0, 0, "a sentence names a condition that is not shown")
        cited = [evidence[i].lower() for i in sentence.evidence_ids if i in evidence]
        named = _named(text, symptoms)
        if (
            not sentence.evidence_ids
            or len(cited) != len(sentence.evidence_ids)
            or not named
            or not all(_named(" ".join(cited), [s]) for s in named)
        ):
            withheld += 1
            continue
        kept.append(sentence.text.strip())
    if not kept:
        return GroundingCheck(None, 0, withheld, "no sentence is supported by its evidence")
    return GroundingCheck(" ".join(kept), len(kept), withheld, None)
