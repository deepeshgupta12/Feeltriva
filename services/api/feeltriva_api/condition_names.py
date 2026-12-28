"""Milestone 5 (the owner's audit of 2026-12-28; E194 (3)): a condition's name and its description's source as a person reads
them. The stored names are lowercase ("irritable bowel syndrome") and a stored source is often the name of a data file
("archive(16).zip/symptom_Description_820_verified_v5.csv"); neither is changed. Shown instead:

- the name with a capital first letter; a word inside it written as the cited page's title writes it when the title gives
  that word a capital other than its first letter's ("von Willebrand", "hepatitis B"); a name of one word in capitals
  when its letters are the initials of the title's words ("ards": Acute respiratory distress syndrome), with a plural "s"
  kept small ("PVCs"); any other casing from `texts/condition_casing.json` (casing only, pinned by a test). Nothing is
  expanded, renamed or merged;
- the source as "Wikipedia: <title of the cited page>" for a page of Wikipedia; otherwise its stored name, unless that is
  the name of a file, when it is the cited page's host ("example.org") or, without an address, "The source data set".
  Never a file name.
"""

from __future__ import annotations

import json
import re
from functools import cache
from pathlib import Path
from urllib.parse import unquote, urlparse

CASING = Path(__file__).with_name("texts") / "condition_casing.json"
SMALL = {"a", "an", "and", "due", "for", "from", "in", "of", "on", "or", "the", "to", "with"}
WORD = re.compile(r"[\w'’-]+")


@cache
def casing() -> dict[str, str]:
    return {name: entry["shown"] for name, entry in json.loads(CASING.read_text(encoding="utf-8"))["names"].items()}


def page_title(url: str | None) -> str | None:
    """The title of a cited page of Wikipedia, from its address ("…/wiki/Irritable_bowel_syndrome"); None for another."""
    parsed = urlparse(url or "")
    if parsed.scheme != "https" or not parsed.netloc.endswith(".wikipedia.org") or not parsed.path.startswith("/wiki/"):
        return None
    return unquote(parsed.path.removeprefix("/wiki/")).replace("_", " ") or None


def shown_name(name: str, cited_url: str | None) -> str:
    if name in casing():
        return casing()[name]
    title = page_title(cited_url) or ""
    if re.fullmatch(r"[a-z]{3,}", name):
        initials = "".join(w[0] for w in re.findall(r"[A-Za-z]+", title) if w.lower() not in SMALL).lower()
        if initials in (name, name.removesuffix("s")):
            return initials.upper() + name[len(initials) :]
    words = WORD.findall(title)
    cased = {
        w.lower(): w
        for i, w in enumerate(words)
        if (i > 0 and any(c.isupper() for c in w)) or (len(w) > 1 and w.isupper())
    }
    text = WORD.sub(lambda m: cased.get(m.group(0), m.group(0)), name)
    return text[:1].upper() + text[1:]


def source_title(stored_name: str | None, cited_url: str | None) -> str:
    title = page_title(cited_url)
    if title:
        return f"Wikipedia: {title}"
    if stored_name and not re.search(r"\.(zip|csv|txt|json|xlsx?)\b|/", stored_name, re.I):
        return stored_name
    return urlparse(cited_url or "").netloc.removeprefix("www.") or "The source data set"


def expansion_pending(name: str) -> bool:
    """Whether a plain-language expansion of the stored name is prepared and waiting for review (never shown until then)."""
    entries = json.loads(CASING.read_text(encoding="utf-8"))["names"]
    return entries.get(name, {}).get("expansion", {}).get("status") == "pending"
