"""MedlinePlus as evidence for the proposed relationships between conditions (E2E1g3b; decisions E172 (3), E175).

The source is MedlinePlus's health topic XML file, the compressed one (`mplus_topics_compressed_<date>.zip`), read
locally. Only the topics' own summaries are read: MedlinePlus lists "Summaries on health topic pages" among the content
that is "not copyrighted under U.S. law" and asks for the credit "Source: MedlinePlus, National Library of Medicine";
content of other publishers it carries (A.D.A.M., drug monographs) is not read.

Nothing is sent unless the command runs with `--online` (decision E98), and then only two fixed addresses: the page
that lists the files and the newest file, when it is not cached. No condition name, no person's data and nothing of
the database is sent. Every request, failed ones included, is written to `requests.jsonl` beside the cached files in
`data/derived/medlineplus/` and counted.

    uv run python -m feeltriva_ingestion.medlineplus_evidence [--online]
"""

from __future__ import annotations

import html
import json
import re
import zipfile
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

from .archives import ROOT

CACHE = ROOT / "data" / "derived" / "medlineplus"
LISTING = "https://medlineplus.gov/xml.html"
SOURCE = "MedlinePlus"
LICENCE = (
    "Health topic summaries: not copyrighted under U.S. law (MedlinePlus, 'Using MedlinePlus content', "
    "https://medlineplus.gov/about/using/usingcontent/, read 2026-12-21)"
)
ATTRIBUTION = "Source: MedlinePlus, National Library of Medicine"
_FILE = re.compile(r"mplus_topics_compressed_(\d{4}-\d{2}-\d{2})\.zip")


class Fetcher:
    """Asks MedlinePlus only when made with `online=True`; every attempt is written down and counted."""

    def __init__(self, online: bool, cache: Path = CACHE) -> None:
        self.online, self.cache, self.sent, self.failed = online, cache, 0, 0

    def get(self, url: str) -> bytes:
        if not self.online:
            raise RuntimeError(f"not sent (offline): {url}")
        import httpx

        self.sent += 1
        entry: dict[str, Any] = {"at": datetime.now(UTC).isoformat(), "url": url}
        try:
            response = httpx.get(url, timeout=120, follow_redirects=True, headers={"User-Agent": "evidence-collection"})
            entry.update(status=response.status_code, bytes=len(response.content))
            response.raise_for_status()
            return response.content
        except httpx.HTTPError as error:
            self.failed += 1
            entry.setdefault("error", type(error).__name__)
            raise
        finally:
            self.cache.mkdir(parents=True, exist_ok=True)
            with (self.cache / "requests.jsonl").open("a", encoding="utf-8") as log:
                log.write(json.dumps(entry) + "\n")


def topics_file(fetcher: Fetcher) -> Path | None:
    """The newest health topic file: with `online`, the newest MedlinePlus lists (downloaded when not cached);
    otherwise the newest cached one, or None."""
    if fetcher.online:
        newest = max(_FILE.findall(fetcher.get(LISTING).decode("utf-8", "replace")))
        path = fetcher.cache / f"mplus_topics_compressed_{newest}.zip"
        if not path.exists():
            data = fetcher.get(f"https://medlineplus.gov/xml/{path.name}")
            path.write_bytes(data)
        return path
    cached = sorted(fetcher.cache.glob("mplus_topics_compressed_*.zip"))
    return cached[-1] if cached else None


@dataclass(frozen=True)
class Sentence:
    section: str  # the heading of its section, or ""
    lead: str  # in a list, the sentence that leads into it ("There are three types of angina:"), or ""
    text: str
    paragraph: int  # sentences of one paragraph or one list item share it


@dataclass(frozen=True)
class Topic:
    title: str
    url: str
    also_called: tuple[str, ...]
    sentences: tuple[Sentence, ...]
    # MedlinePlus's "see reference": a name that points to this page among others ("Pneumothorax" to "Collapsed Lung"
    # and to "Pleural Disorders"). A pointer, not another name: it never makes the page's names a condition's.
    pointed_from: tuple[str, ...] = ()


def _sentences(summary: str) -> list[Sentence]:
    """The summary's sentences. The summary is HTML; its line naming the institute is not read."""
    out: list[Sentence] = []
    section, lead, paragraph = "", "", 0
    pattern = r"<(h\d)[^>]*>(.*?)</\1>|<p(?![^>]*attribution)[^>]*>(.*?)</p>|<li[^>]*>(.*?)</li>|(</ul>|</ol>)"
    for m in re.finditer(pattern, summary, flags=re.S):
        if m.group(5):
            lead = ""
            continue
        inner = next((g for g in (m.group(2), m.group(3), m.group(4)) if g is not None), "")
        plain = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", inner)))
        plain = re.sub(r"\s+([.,;:)])", r"\1", plain).strip()
        if m.group(1):
            section, lead = plain, ""
            continue
        paragraph += 1
        found = [x for x in re.split(r"(?<=[.!?])\s+(?=[A-Z])", plain) if x]  # an empty paragraph gives none
        out += [Sentence(section, lead if m.group(4) else "", x, paragraph) for x in found]
        if m.group(3):
            lead = found[-1] if found and found[-1].endswith(":") else ""
    return out


def read_topics(path: Path) -> tuple[str, list[Topic]]:
    """The file's date and its English health topics."""
    with zipfile.ZipFile(path) as archive:
        root = ET.fromstring(archive.read(archive.namelist()[0]))
    topics = [
        Topic(
            title=t.get("title", ""),
            url=t.get("url", ""),
            also_called=tuple(a.text or "" for a in t.findall("also-called")),
            sentences=tuple(_sentences(t.findtext("full-summary") or "")),
            pointed_from=tuple(r.text or "" for r in t.findall("see-reference")),
        )
        for t in root.findall("health-topic")
        if t.get("language") == "English"
    ]
    dated = _FILE.search(path.name)
    return (dated.group(1) if dated else path.name), topics


# What a text must say of the two conditions, marked "<A>" and "<B>" (x and y below): x is a type of y, x is another
# name for y, x is a stage of y, x is an acute worsening of y, or x and y are linked. Only words that state the
# relation count: two conditions named together, on one page or with shared symptoms establish nothing (E175).
_GAP = r"[^.;]*?"
_KIND = r"(?:type|form|kind|subtype|variety)"
_WORSE = r"(?:flare-ups?|flares?|exacerbations?|attacks?|worsening)"
_LISTED = r"\s*(?::|\binclude\b|\bincludes\b|\bare\b|\bsuch\s+as\b)\s*:?\s*(?:the\s+|an?\s+)?"  # x opens the list
# Rules version 2 (E2E1g3c3): words that may describe y in a definition ("a chronic skin disease"): never a word that
# makes y the object of something else ("a symptom of y"), denies it ("not y"), names it ("is called y") or compares
# ("is like y"). The definition's x opens the sentence or the list item: "the most common type of y is x" is not "y is x".
_MODS = r"(?:(?!(?:of|for|from|with|to|in|on|by|at|and|or|not|no|never|called|named|known|like|similar|as|than)\b)[a-z'-]+\s+){{0,3}}"
_SUBJECT = r"(?<!of\s)(?<!for\s)(?<!with\s)(?<!to\s)(?<!from\s)"  # y is the subject ("complications of y include")
_SAYS: dict[str, tuple[str, ...]] = {
    "type": (
        _GAP.join(("{x}", r"\b(?:is|are)\s+(?:a|an|one|the)\b", rf"\b{_KIND}s?\s+of\b", "{y}")),
        rf"\b{_KIND}s\s+of\s+(?:\w+\s+)?{{y}}{_LISTED}{{x}}",
        rf"{{y}}\s+(?:includes?|has)\b[^.:]*?\b{_KIND}s\s*:\s*(?:the\s+|an?\s+)?{{x}}",
        # Rules version 2: a definition ("x is cancer that starts in ..."), "x and other y", "y include: x", "y such
        # as x", "y like x", "y, including x".
        r"(?:^|[:;]\s*)(?:the\s+|an?\s+)?{x}(?:\s*\([^)]*\))?\s+(?:is|are)\s+(?:(?:a|an|the)\s+)?" + _MODS
        + r"{y}(?:\s+(?:that|which|where|in\s+which)\b|\s*[.,;:(]|$)",
        r"{x}\s+and\s+other\s+(?:(?:types|kinds|forms)\s+of\s+)?{y}",
        _SUBJECT + r"{y}\s+(?:can\s+|may\s+)?includes?\s*:?\s*(?:the\s+|an?\s+)?{x}",
        _SUBJECT + r"{y}\s*,?\s+(?:such\s+as|like|including)\s+(?:[a-z'-]+\s*,?\s+(?:and\s+|or\s+)?){{0,4}}?{x}",
    ),
    "same": (
        r"{x}\s*,?\s*(?:also\s+called|also\s+known\s+as|or\s+simply)\s+(?:an?\s+|the\s+)?{y}",
        r"{x}\s*\(\s*{y}\s*\)",
    ),
    "stage": (
        _GAP.join(("{x}", r"\b(?:is|are)\b", r"\b(?:stage|phase)s?\s+of\b", "{y}")),
        rf"\b(?:stage|phase)s\s+of\s+(?:\w+\s+)?{{y}}{_LISTED}{{x}}",
    ),
    "worsening": (
        _GAP.join(("{x}", r"\b(?:is|are|means)\b", rf"\b{_WORSE}\s+of\b", "{y}")),
        rf"\b{_WORSE}\s+of\s+(?:\w+\s+)?{{y}}{_LISTED}{{x}}",
    ),
    "link": (  # x is the subject of an affirmed verb ("can", "may" between them at most), y follows it closely
        r"{x}\s+(?:(?:can|may|might|often|usually|sometimes|also|will|does|do|could)\s+){{0,2}}(?<!not\s)"
        r"(?:causes?(?!\s+of)|triggers?(?!\s+of)|leads?\s+to|is\s+linked\s+to|"
        r"is\s+associated\s+with|is\s+related\s+to|is\s+a\s+risk\s+factor\s+for|is\s+a\s+complication\s+of|"
        r"is\s+a\s+symptom\s+of|is\s+a\s+sign\s+of)\s+(?:[a-z-]+\s+){{0,2}}?{y}",
    ),
}  # fmt: skip
# The same with y left unsaid, on y's own page: "Stable angina is the most common type." on the page "Angina". The
# word must end the clause, so that a verb ("... and form a tumor") is not read as one.
_END = r"\s*(?:[.,;:]|$)"
_SAYS_OF_PAGE: dict[str, tuple[str, ...]] = {
    "type": (
        rf"{{x}}\s+(?:is|are)\s+(?:a|an|one|the)\s+(?:[a-z-]+\s+){{{{0,3}}}}{_KIND}s?{_END}",
        rf"\b{_KIND}s\s*:\s*(?:the\s+|an?\s+)?{{x}}",
    ),
    "stage": (
        rf"{{x}}\s+(?:is|are)\s+(?:a|an|one|the)\s+(?:[a-z-]+\s+){{{{0,3}}}}(?:stage|phase){_END}",
        r"\b(?:this|that)\s+(?:stage|phase)\s+is\s+called\s+{x}",  # rules version 2
    ),
    "worsening": (rf"{{x}}\s+(?:is|are|means)\s+(?:a|an|the)\s+(?:[a-z-]+\s+){{{{0,3}}}}{_WORSE}{_END}",),
}  # fmt: skip
# For each proposed relation of A to B: what supports it and what contradicts it, as (kind, x, y).
_STANCE: dict[str, tuple[tuple[tuple[str, str, str], ...], tuple[tuple[str, str, str], ...]]] = {
    "subtype_of": ((("type", "A", "B"),), (("type", "B", "A"),)),
    "broader_than": ((("type", "B", "A"),), (("type", "A", "B"),)),
    "exact_synonym": ((("same", "A", "B"), ("same", "B", "A")),
                      (("type", "A", "B"), ("type", "B", "A"), ("stage", "A", "B"), ("stage", "B", "A"))),
    "stage_of": ((("stage", "A", "B"),), (("stage", "B", "A"),)),
    "exacerbation_of": ((("worsening", "A", "B"),), (("worsening", "B", "A"),)),
    "associated_with": ((("link", "A", "B"), ("link", "B", "A")), ()),
}  # fmt: skip
STATUSES = ("directly_supported", "partially_supported", "contradicted", "ambiguous", "no_evidence_found")
COVERAGE = ("evidence_found", "topics_for_both", "topic_for_one", "topic_for_neither", "extraction_failed")
_PRONOUN = re.compile(r"^(?:it|this|they|these|this condition|this disease)\b\s*", flags=re.I)


def _norm(text: str) -> str:
    words = re.sub(r"[^a-z0-9]+", " ", text.lower()).split()
    if words and len(words[-1]) > 3 and words[-1].endswith("s") and not words[-1].endswith(("ss", "us", "is")):
        words[-1] = words[-1][:-1]  # "ear infections" and "ear infection" are one name
    return " ".join(words)


def names_of(own: list[str], topics: list[Topic]) -> tuple[set[str], list[Topic], list[Topic]]:
    """A condition's names; the topics whose title or "also called" is one of them, whose names join the condition's
    (MedlinePlus says they are one); and the topics a "see reference" of that name points to (they cover the name,
    and nothing more). A part of a name around "/" ("hiv/aids") only helps find a topic: the topic's own names, in
    their own capitals, are matched, so "AIDS" does not match "hearing aids"."""
    named: dict[str, list[Topic]] = {}
    pointed: dict[str, list[Topic]] = {}
    for t in topics:
        for n in (t.title, *t.also_called):
            named.setdefault(_norm(n), []).append(t)
        for n in t.pointed_from:
            pointed.setdefault(_norm(n), []).append(t)
    names = {n.strip() for n in own if n.strip()}
    keys = {_norm(n) for n in names} | {_norm(p) for n in own if "/" in n for p in n.split("/")}
    found = list({t.url: t for k in sorted(keys) for t in named.get(k, [])}.values())
    seen = {t.url for t in found}
    near = list({t.url: t for k in sorted(keys) for t in pointed.get(k, []) if t.url not in seen}.values())
    return names | {n for t in found for n in (t.title, *t.also_called)}, found, near


def _pattern(names: set[str]) -> re.Pattern[str] | None:
    """One expression for any of the names, longest first; a short name in capitals (an abbreviation) only so."""
    exact = sorted({n for n in names if n.isupper() and len(n) <= 6}, key=len, reverse=True)
    loose = sorted({n for n in names if n not in exact and _norm(n)}, key=len, reverse=True)
    parts = [r"(?-i:\b" + re.escape(n) + r"\b)" for n in exact]
    parts += [r"\b" + r"\W+".join(re.escape(w) for w in _norm(n).split()) + r"(?:s|es)?\b" for n in loose]
    return re.compile("|".join(parts), flags=re.I) if parts else None


def _inside(text: str, start: int, longer: frozenset[str]) -> bool:
    """Whether the name starting here ends a longer name MedlinePlus has a page for ("throat cancer" or "salivary gland
    cancer" in "... is a type of head and neck cancer"): then it is that other condition."""
    before = re.findall(r"[A-Za-z-]+", text[:start])[-3:]
    after = re.findall(r"[A-Za-z-]+", text[start:])[:4]
    return any(_norm(" ".join([*before[-k:], *after[:n]])) in longer
               for k in range(1, len(before) + 1) for n in range(1, len(after) + 1))  # fmt: skip


def _marked(
    text: str, a: re.Pattern[str], b: re.Pattern[str], longer: frozenset[str] = frozenset()
) -> tuple[str, set[str]]:
    """The text, lower case, with each condition's names replaced by <A> or <B> (the longer where two overlap), and
    which of the two it names."""
    spans = sorted([(m.start(), m.end(), "<A>") for m in a.finditer(text) if not _inside(text, m.start(), longer)] +
                   [(m.start(), m.end(), "<B>") for m in b.finditer(text) if not _inside(text, m.start(), longer)],
                   key=lambda s: (s[0], s[0] - s[1]))  # fmt: skip
    out, at, seen = [], 0, set()
    for start, end, mark in spans:
        if start >= at:
            out += [text[at:start].lower(), mark]
            at = end
            seen.add(mark[1])
    return "".join([*out, text[at:].lower()]), seen


def _kinds(
    marked: str, table: dict[str, tuple[str, ...]], pairs: tuple[tuple[str, str], ...]
) -> set[tuple[str, str, str]]:
    """What the text says, as (kind, x, y), for the given orders of the two conditions."""
    return {(kind, x, y) for kind, patterns in table.items() for x, y in pairs
            if any(re.search(p.format(x=f"<{x}>", y=f"<{y}>"), marked) for p in patterns)}  # fmt: skip


def _stance(said: set[tuple[str, str, str]], relation: str) -> str | None:
    supports, contradicts = _STANCE[relation]
    if said & set(supports):
        return "supports"
    if said & set(contradicts):
        return "contradicts"
    return "connects" if said else None


def classify(
    relation: str,
    left: list[str],
    right: list[str],
    topics: list[Topic],
    longer: frozenset[str] | None = None,
    tables: tuple[dict[str, tuple[str, ...]], dict[str, tuple[str, ...]]] | None = None,
) -> dict[str, Any]:
    """The MedlinePlus evidence for "left <relation> right": its status, its coverage, every passage cited with
    what it says of the proposal and on what level, and the topics found for each condition."""
    says, says_of_page = tables or (_SAYS, _SAYS_OF_PAGE)  # E2E1g3c4: other tables only to measure a rule's share
    names_a, topics_a, near_a = names_of(left, topics)
    names_b, topics_b, near_b = names_of(right, topics)
    if longer is None:  # the names MedlinePlus has a page for, to tell "throat cancer" from "cancer"
        longer = frozenset(_norm(n) for t in topics for n in (t.title, *t.also_called))
    shared = {_norm(n) for n in names_a} & {_norm(n) for n in names_b}
    a = _pattern({n for n in names_a if _norm(n) not in shared})
    b = _pattern({n for n in names_b if _norm(n) not in shared})
    # The conditions' own names: a statement in them is direct; one only in MedlinePlus's other names is one step away.
    own_a = _pattern({n for n in left if _norm(n) not in shared})
    own_b = _pattern({n for n in right if _norm(n) not in shared})
    page_of = {t.url: "A" for t in topics_a} | {t.url: "B" for t in topics_b}
    page_of.update({url: "" for url in {t.url for t in topics_a} & {t.url for t in topics_b}})  # names both: unclear
    cited: list[dict[str, str]] = []

    def cite(t: Topic, sentences: list[Sentence], stance: str, level: str) -> None:
        cited.append({"title": t.title, "url": t.url, "section": sentences[0].section, "lead": sentences[0].lead,
                      "passage": " ".join(s.text for s in sentences), "stance": stance, "level": level})  # fmt: skip

    for t in (t for t in topics if t.url in {x.url for x in topics_a} & {x.url for x in topics_b}):
        named = "supports" if relation == "exact_synonym" else "connects"  # one topic is named by both
        cite(t, [Sentence("also called", "", f"{t.title}, also called: {'; '.join(t.also_called)}", 0)], named, "topic")
    for t in topics if a and b else []:
        for i, s in enumerate(t.sentences):
            text = f"{s.lead} {s.text}".strip()
            marked, seen = _marked(text, a, b, longer)  # type: ignore[arg-type]
            if seen == {"A", "B"}:
                own, own_seen = _marked(text, own_a, own_b, longer) if own_a and own_b else ("", set())
                stance = (
                    _stance(_kinds(own, says, (("A", "B"), ("B", "A"))), relation) if own_seen == {"A", "B"} else None
                )
                if stance is not None:
                    cite(t, [s], stance, "sentence")
                elif (stance := _stance(_kinds(marked, says, (("A", "B"), ("B", "A"))), relation)) is not None:
                    cite(t, [s], stance, "sentence, through MedlinePlus's other name for a condition")
                else:
                    cite(t, [s], "names both, states no relation", "sentence")
            elif len(seen) == 1 and page_of.get(t.url) in {"A", "B"} - seen:  # one named, the page is the other's
                x, y = next(iter(seen)), page_of[t.url]
                said = {(k, x, y) for k, _, _ in _kinds(marked, says_of_page, ((x, "-"),))}
                if (stance := _stance(said, relation)) is not None:
                    cite(t, [s], stance, "page")
            following = t.sentences[i + 1] if i + 1 < len(t.sentences) else None
            if len(seen) == 1 and following and following.paragraph == s.paragraph and _PRONOUN.match(following.text):
                # "AIDS stands for ... It is the final stage of infection with HIV.": read only to point a reviewer to
                # it; the pronoun is taken for the condition the first sentence starts with, never quoted so.
                x = next(iter(seen))
                if marked.startswith(f"<{x}>"):
                    joined, also = _marked(_PRONOUN.sub("", following.text), a, b, longer)  # type: ignore[arg-type]
                    if also == {"A", "B"} - {x}:
                        stance = _stance(_kinds(f"<{x}> {joined}", says, (("A", "B"), ("B", "A"))), relation)
                        if stance is not None:
                            cite(t, [s, following], stance, "consecutive sentences")
    direct = {c["stance"] for c in cited if c["level"] in ("sentence", "page", "topic")}
    across = {c["stance"] for c in cited if c["level"] not in ("sentence", "page", "topic")}  # one step away
    status = (
        "ambiguous" if {"supports", "contradicts"} <= direct | across
        else "directly_supported" if "supports" in direct
        else "contradicted" if "contradicts" in direct | across
        else "partially_supported" if "supports" in across or "connects" in direct | across
        else "no_evidence_found"
    )  # fmt: skip
    coverage = (
        "evidence_found" if status != "no_evidence_found"
        else "topics_for_both" if (topics_a or near_a) and (topics_b or near_b)
        else "topic_for_one" if topics_a or near_a or topics_b or near_b
        else "topic_for_neither"
    )  # fmt: skip
    return {"status": status, "coverage": coverage, "citations": cited,
            "topics": {"left": sorted(t.title for t in topics_a), "right": sorted(t.title for t in topics_b),
                       "left_pointed_to": sorted(t.title for t in near_a),
                       "right_pointed_to": sorted(t.title for t in near_b)}}  # fmt: skip


# E2E1g3c4: the patterns rules version 2 added, by name, so that the share of each can be measured in memory.
RULES_TWO: dict[str, tuple[str, str]] = {  # name: (table, pattern)
    "a definition": ("says", _SAYS["type"][3]),
    "x and other y": ("says", _SAYS["type"][4]),
    "y include x": ("says", _SAYS["type"][5]),
    "y such as, like, including x": ("says", _SAYS["type"][6]),
    "this stage is called x": ("page", _SAYS_OF_PAGE["stage"][1]),
}


def tables_without(*names: str) -> tuple[dict[str, tuple[str, ...]], dict[str, tuple[str, ...]]]:
    """The pattern tables with the named rules-2 patterns taken out (all of them: rules version 1)."""
    gone = {RULES_TWO[n] for n in names}
    says = {k: tuple(p for p in v if ("says", p) not in gone) for k, v in _SAYS.items()}
    page = {k: tuple(p for p in v if ("page", p) not in gone) for k, v in _SAYS_OF_PAGE.items()}
    return says, page


if __name__ == "__main__":
    from .medlineplus_audit import main

    raise SystemExit(main())
