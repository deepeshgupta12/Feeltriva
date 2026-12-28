"""M5.3: a generated explanation, checked against the reviewed evidence it cites before anything of it is shown.

A sentence is kept only when it cites at least one evidence item, every item it cites is one of the reviewed items
it was given, it names at least one symptom, and every symptom it names is named by one of its cited items. Other
sentences are withheld. The whole explanation is refused, and the reviewed text is shown instead, when any sentence
names a condition that is not among those shown, unless its cited evidence names it and the sentence also names the
condition shown (an added diagnosis; owner, E152), reassures about urgency, or names a code of an outside vocabulary (E63), or when no sentence is left. Medicines are not checked by code yet: there is no reviewed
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
_SENTENCE_END = re.compile(r"(?<=[.!?;:])\s+")
_LITTLE = re.compile(r"\b(?:the|a|an)\s+")


def _plain(text: str) -> str:
    """Lower case, without "the", "a" and "an": how symptoms are matched (M5.8b; "blood in the stool")."""
    return _LITTLE.sub("", text.lower())


@dataclass(frozen=True)
class GroundingCheck:
    text: str | None  # the sentences kept, joined; None when the reviewed text is to be shown instead
    kept: int
    withheld: int
    rejected: str | None  # why the whole explanation was refused
    evidence_ids: tuple[
        str, ...
    ] = ()  # the evidence the kept sentences cite, in order (the owner's audit of 2026-12-28)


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
    symptoms, shown, others = [_plain(s) for s in symptoms], list(shown_conditions), list(other_conditions)
    kept: list[str] = []
    cited_ids: list[str] = []
    withheld = 0
    for sentence in result.sentences:
        text = sentence.text.lower().replace("’", "'")
        if _CODE.search(sentence.text):
            return GroundingCheck(None, 0, 0, "a sentence names a code of an outside vocabulary")
        if any(phrase in text for phrase in REASSURANCE):
            return GroundingCheck(None, 0, 0, "a sentence speaks about urgency")
        cited = [evidence[i].lower() for i in sentence.evidence_ids if i in evidence]
        # E152: another condition may be named when the cited evidence names it and the sentence names the one shown
        # (so that an instruction hidden in a source text cannot put another condition forward on its own). Several
        # sentences given as one are checked one by one.
        for part in _SENTENCE_END.split(text):
            added = _conditions_named(part, shown + others) - set(shown)
            if added and (not _named(part, shown) or any(not _named(" ".join(cited), [name]) for name in added)):
                return GroundingCheck(None, 0, 0, "a sentence names a condition that is not shown")
        named = _named(_plain(text), symptoms)
        if (
            not sentence.evidence_ids
            or len(cited) != len(sentence.evidence_ids)
            or not named
            or not all(_named(_plain(" ".join(cited)), [s]) for s in named)
        ):
            withheld += 1
            continue
        kept.append(sentence.text.strip())
        cited_ids += [i for i in sentence.evidence_ids if i not in cited_ids]
    if not kept:
        return GroundingCheck(None, 0, withheld, "no sentence is supported by its evidence")
    return GroundingCheck(" ".join(kept), len(kept), withheld, None, tuple(cited_ids))


# M5.8 (E152): the reply to a message. It says back what was found and asks the person to check it; it gives no
# advice and says nothing about urgency: the next step always comes from the reviewed rules.
ADVICE = (
    "you should",
    "recommend",
    "medicine",
    "medication",
    "treatment",
    "dose",
    "see a doctor",
    "see your doctor",
    "hospital",
    "urgent",
    "emergency",
)
LONGEST_REPLY = 500


def check_reply(
    reply: str | None, *, message: str, found: Iterable[str], symptoms: Iterable[str], conditions: Iterable[str]
) -> str | None:
    """The reply as it may be shown, or None. Refused when it is empty or long, names a code, gives advice or speaks
    about urgency or reassures, names a condition that is not the name of a detail found, or names a symptom that is
    neither a detail found in the message nor in the person's own words."""
    if reply is None or not reply.strip() or len(reply) > LONGEST_REPLY or _CODE.search(reply):
        return None
    text = reply.lower().replace("’", "'")
    if any(phrase in text for phrase in (*REASSURANCE, *ADVICE)):
        return None
    found = {name.lower() for name in found}
    if _conditions_named(text, [c.lower() for c in conditions]) - found:
        return None
    said = message.lower()
    if any(name not in found and not _named(said, [name]) for name in _named(text, [s.lower() for s in symptoms])):
        return None
    return reply.strip()


def said_back(found: list[tuple[str, str]]) -> str:
    """The reply made from the details found, (name, presence) in the order of the message, when the model's reply is
    not shown."""
    if not found:
        return "Thank you. I couldn\u2019t match what you wrote to the details I know. Could you describe it in other words?"
    words = [
        name if presence == "present" else f"{'no' if presence == 'absent' else 'maybe'} {name}"
        for name, presence in found
    ]
    listed = words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]
    return (
        f"Thank you for telling me. I understood: {listed}. Please check these under \u201cWhat you\u2019ve shared\u201d "
        "and correct anything that isn\u2019t right."
    )
