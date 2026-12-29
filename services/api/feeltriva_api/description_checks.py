"""The owner's source review of 2026-12-29 (E208): descriptions withheld because their page does not describe the
condition. `texts/withheld_descriptions.json` names each condition and page (no source text); the serving bundle and the
condition page leave every passage of that page out for that condition. Nothing stored is changed."""

from __future__ import annotations

import json
import re
from collections import defaultdict
from functools import cache
from pathlib import Path

WITHHELD = Path(__file__).with_name("texts") / "withheld_descriptions.json"


@cache
def withheld_sources() -> dict[str, frozenset[str]]:
    """The pages withheld for each condition: {disease_id: {source_url, ...}}."""
    pages: dict[str, set[str]] = defaultdict(set)
    for entry in json.loads(WITHHELD.read_text(encoding="utf-8"))["withheld"]:
        pages[entry["disease_id"]].add(entry["source_url"])
    return {disease: frozenset(urls) for disease, urls in pages.items()}


def is_withheld(disease_id: str, sources: list[dict]) -> bool:
    """Whether a description of this condition cites a withheld page."""
    pages = withheld_sources().get(disease_id, frozenset())
    return any(source.get("source_url") in pages for source in sources)


# Item 9 of the owner's source review (E208): checks that a description describes the condition it is shown for. Words
# only, no judgement of medical content; what they find is withheld (WITHHOLD) or reported for a reviewer.
_PEOPLE = (
    r"player|singer|actor|actress|homemaker|politician|footballer|cricketer|athlete|musician|writer|author|businessman|"
    r"businesswoman|journalist|rapper|director|coach|wrestler|boxer"
)
_BIOGRAPHY = re.compile(
    rf"\b(is|was) an? [\w ,'-]{{0,60}}\b({_PEOPLE})\b|\b(born|died) (in|on) \d|"
    r"\bknown as the (mother|father|wife|husband|son|daughter) of\b",
    re.I,
)
_NONHUMAN = re.compile(r"\b(bark|trees?|fruits?|crops?|leaves|livestock|seedlings?)\b", re.I)
_HUMAN = re.compile(r"\b(human|people|person|body|patient|disease|medical|health|skin|blood|drug|stimulant)", re.I)
_MEDICINE = re.compile(
    r"^[^.]*\b(is|are) (an? )?([\w-]+ ){0,4}(class of )?"
    r"(medications?|drugs?|antibiotics?|antihypertensives?|vasodilators?|anti-inflammatory drug)\b",
    re.I,
)
_HARM = re.compile(r"poison|overdose|reaction|abuse|misuse|withdrawal|toxic", re.I)
_SEVERAL = re.compile(r"\bmay refer to:")  # with "(disambiguation)" in the address; "X refers to" is a definition

WITHHOLD = frozenset(
    {
        "a person's biography",
        "a subject that is not a person's health",
        "a medicine, not a condition",
        "a page listing several meanings",
    }
)


def problems(name: str, text: str, url: str) -> list[str]:
    """What is wrong with a description of this condition, in words a reviewer reads; [] when nothing is found. A
    qualifier the text contradicts ("says infectious, the name says noninfectious") is also withheld."""
    first = re.split(r"(?<=[.!?])\s+", text.strip(), maxsplit=1)[0]
    found = []
    if _BIOGRAPHY.search(first):
        found.append("a person's biography")
    if _NONHUMAN.search(first) and not _HUMAN.search(first):
        found.append("a subject that is not a person's health")
    if _MEDICINE.search(first) and not _HARM.search(first):
        found.append("a medicine, not a condition")
    for word in re.findall(r"\bnon-?(\w+)", name, re.I):
        if re.search(rf"(?<![\w-])(?<!non){word}\b", text, re.I) and not re.search(rf"\bnon-?{word}\b", text, re.I):
            found.append(f"says {word}, the name says non{word}")
    if text.rstrip().endswith(":"):
        found.append("ends before the list it introduces")
    if _SEVERAL.search(text) or "(disambiguation)" in url:
        found.append("a page listing several meanings")
    return found


def withholds(name: str, text: str, url: str) -> bool:
    """Whether the checks withhold this description (the condition keeps its place, E208)."""
    return any(p in WITHHOLD or p.startswith("says ") for p in problems(name, text, url))


@cache
def withheld_entries() -> tuple[dict[str, str], ...]:
    """The entries of the withheld list, as written (for the coverage audit)."""
    return tuple(json.loads(WITHHELD.read_text(encoding="utf-8"))["withheld"])
