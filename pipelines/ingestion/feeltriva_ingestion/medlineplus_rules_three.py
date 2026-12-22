"""Rules version 3 of the MedlinePlus evidence (E2E1g3d1, decision E182), beside versions 1 and 2, which stay as they
are (`medlineplus_evidence.classify` and its tables; the measurement's check re-reads both on every run, E181).

What version 3 adds, each from a miss of version 2 against the frozen labels (E2E1g3c4):
- a list nested in a list item is led by that item, and the items after it keep their own list's lead (128 topics
  have nested lists; version 1 and 2 run an item into its first nested item and lose the lead after it);
- a section heading "types of y" leads the sentences under it, as a lead does, read at most as partial support;
- a pronoun sentence anywhere in a paragraph or item whose first sentence opens with the condition ("Intracerebral
  hemorrhage. Bleeding occurs ... This is the most common type of ..."), read at most as partial support;
- a name both conditions reach through MedlinePlus belongs to the one whose own name it is ("Endometrial cancer" is
  also a name of the page "Uterine Cancer"; versions 1 and 2 drop it for both);
- further sentence forms: "a type of y called x", "x, a type of y", "types of y, including x", "kinds of y: ... such
  as x", "x or other y", "other y ..., such as x", "x is the name for y", "y, including: x";
- comparisons ("x is like y", "similar to y is x", "its symptoms are like those of y", "not the same as y"): beside a
  statement that supports the proposal, they make it ambiguous, both passages cited (R069, R129).
Terminology is never equated in the rules: a word for one condition ("skin disease" for "skin disorder") is a
reviewed other name of that condition (E2E1g3c2), used once approved, and only for that condition.
"""

from __future__ import annotations

import html
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

from .medlineplus_evidence import (
    _KIND,
    _PRONOUN,
    _SAYS,
    _SAYS_OF_PAGE,
    _STANCE,
    Sentence,
    Topic,
    _marked,
    _norm,
    names_of,
)
from .medlineplus_evidence import _kinds as _kinds_3
from .medlineplus_evidence import _pattern as _pattern_3

METHOD = "medlineplus-rules-3"
METHOD_31 = "medlineplus-rules-3.1"  # E2E1g3d1.1 (E183): version 3 with the corrections of `FIXES`
FIXES = frozenset({"negation", "pronoun", "plural"})
FIXES_OF = {METHOD: frozenset(), METHOD_31: FIXES}  # what each method of this module reads with
_TAG = re.compile(r"<(/?)(h\d|p|li|ul|ol)\b([^>]*)>", flags=re.I)
_ITEMS = r"(?:[a-z'-]+\s*,?\s+(?:and\s+|or\s+)?){{0,6}}?"  # the names listed before x ("hepatitis a, ")
_AFFIRMED = r"(?<!\bnot\s)(?<!\bnot\sa\s)(?<!\bnot\san\s)(?<!\bno\s)"  # "is not a type of y called x" says nothing
# x opens its clause or follows a verb or preposition: "wheat allergy, a type of food allergy" is not "allergy, a type of
# food allergy", and "these two cancers are like ovarian cancer" is not "cancer is like ovarian cancer".
_OPENS = (
    r"(?:^|[:;.!?][\"\u201d']?\s+|,\s*|\(\s*|\b(?:have|has|had|develop|develops|developing|get|gets|with|called|of|"
    r"include|includes|including|as|or|and)\s+)(?:the\s+|an?\s+)?"
)
_STARTS = r"(?:^|[:;.!?][\"\u201d']?\s+)(?:the\s+|an?\s+)?"
NEW: dict[str, tuple[str, ...]] = {  # name: (kind, pattern), each named so that its share can be measured
    "a type of y called x": ("type", _AFFIRMED + r"\b" + _KIND + r"\s+of\s+(?:[a-z-]+\s+)?{y}\s+(?:is\s+)?called\s+{x}"),
    "x, a type of y": ("type", _OPENS + r"{x}\s*(?:\([^)]*\)\s*)?,\s*(?:a|an|one|the)\s+(?:[a-z-]+\s+){{0,3}}" + _KIND
                       + r"\s+of\s+(?:[a-z-]+\s+)?{y}"),
    "types of y, including x": ("type", _AFFIRMED + r"\b" + _KIND + r"s\s+of\s+(?:[a-z-]+\s+)?{y}\s*,?\s*including\s*:?\s*"
                                r"(?:the\s+|an?\s+)?{x}"),
    "kinds of y: such as x": ("type", _AFFIRMED + r"\b" + _KIND + r"s\s+of\s+(?:[a-z-]+\s+)?{y}\s*:\s*[^.;:]*?\b(?:such\s+as|"
                              r"examples\s+include|including)\s+" + _ITEMS + r"{x}"),
    "x or other y": ("type", _OPENS + r"{x}\s+or\s+other\s+(?:(?:types|kinds|forms)\s+of\s+)?{y}"),
    "other y, such as x": ("type", r"\bother\s+{y}[^.;:]{{0,80}}?,\s*such\s+as\s+" + _ITEMS + r"{x}"),
    "x is the name for y": ("type", r"(?:^|[:;]\s*)(?:the\s+)?{x}\s+(?:is|are)\s+(?:the|a)\s+(?:general\s+)?"
                            r"(?:name|term)\s+for\s+(?:[a-z-]+\s+){{0,2}}{y}"),
    "y, including: x": ("type", r"(?<!of\s){y}\s*,?\s+(?:such\s+as|including)\s*:\s*(?:the\s+|an?\s+)?{x}"),
    "x is like y": ("compare", _STARTS + r"{x}\s+(?:is|are)\s+(?:(?:a|an|the)\s+)?(?:[a-z-]+\s+){{0,2}}?(?:like|similar\s+to)"
                    r"\s+(?:(?:a|an|the)\s+)?{y}"),
    "similar to y is x": ("compare", r"similar\s+to\s+(?:(?:a|an|the)\s+)?{y}\s+(?:is|are)\s+(?:(?:a|an|the)\s+)?{x}"),
    "x is not the same as y": ("compare", r"{x}[^.;]*?\bnot\s+the\s+same\s+(?:thing\s+)?as\s+(?:(?:a|an|the)\s+)?{y}"),
}  # fmt: skip
# On x's own page, y named: "Its symptoms are like those of other mental disorders, such as anxiety disorders."
_COMPARE_OF_PAGE = (
    r"\b(?:its|their)\s+symptoms\s+(?:are|can\s+be)\s+(?:like|similar\s+to)\s+those\s+of\s+[^.;]{{0,60}}?{x}"
)
_HEADING = re.compile(r"\b(?:types|kinds|forms)\s+of\s+(.+?)\??$", flags=re.I)


def tables(*without: str) -> dict[str, tuple[str, ...]]:
    """The sentence patterns of version 3: those of version 2 and the new ones (without the named, to measure them)."""
    out = {k: tuple(v) for k, v in _SAYS.items()} | {"compare": ()}
    for name, (kind, pattern) in NEW.items():
        if name not in without:
            out[kind] = (*out[kind], pattern)
    return out


def _plain(fragment: str) -> str:
    plain = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fragment)))
    return re.sub(r"\s+([.,;:)])", r"\1", plain).strip()


def sentences(summary: str) -> list[Sentence]:
    """The summary's sentences as version 3 reads them: as versions 1 and 2 (heading, lead, paragraph), except that a
    list nested in an item is led by that item's text and the items after it keep their list's lead."""
    out: list[Sentence] = []
    section, lead, paragraph = "", "", 0
    leads: list[str] = []  # one for each open list: what leads its items
    items: list[list[str]] = []  # the text of each open item, innermost last
    block: list[str] | None = None  # the text of an open heading or paragraph
    kind = ""

    def emit(text: str, led: str) -> list[str]:
        nonlocal paragraph
        found = [x for x in re.split(r"(?<=[.!?])\s+(?=[A-Z])", _plain(text)) if x]
        if found:
            paragraph += 1
            out.extend(Sentence(section, led, x, paragraph) for x in found)
        return found

    parts = _TAG.split(summary)  # text, then (closing, tag, attributes) for each tag
    for i in range(0, len(parts), 4):
        (items[-1] if items else block if block is not None else []).append(parts[i])
        if i + 3 >= len(parts):
            break
        closing, tag, attributes = parts[i + 1], parts[i + 2].lower(), parts[i + 3]
        if tag in ("ul", "ol"):
            if not closing:
                if items:  # a list inside an item: the item so far leads it
                    said = emit("".join(items[-1]), leads[-1] if leads else "")
                    items[-1].clear()
                    leads.append(" ".join(said))
                else:
                    leads.append(lead)
            elif leads:
                leads.pop()
                if not leads:
                    lead = ""
        elif tag == "li":
            if not closing:
                items.append([])
            elif items:
                emit("".join(items.pop()), leads[-1] if leads else "")
        elif items:  # a heading or paragraph inside an item is part of the item
            continue
        elif not closing:
            block, kind = ([] if "attribution" not in attributes else None), tag
        elif block is not None:
            if kind.startswith("h"):
                section, lead = _plain("".join(block)), ""
            else:
                found = emit("".join(block), "")
                lead = found[-1] if found and found[-1].endswith(":") else ""
            block = None
    return out


def parse(path: Path) -> dict[str, tuple[Sentence, ...]]:
    """Each English topic's sentences as version 3 reads them, by address, from the cached file (read only)."""
    with zipfile.ZipFile(path) as archive:
        root = ET.fromstring(archive.read(archive.namelist()[0]))
    return {t.get("url", ""): tuple(sentences(t.findtext("full-summary") or ""))
            for t in root.findall("health-topic") if t.get("language") == "English"}  # fmt: skip


def _stance(said: set[tuple[str, str, str]], relation: str) -> str | None:
    supports, contradicts = _STANCE[relation]
    if said & set(supports):
        return "supports"
    if said & set(contradicts):
        return "contradicts"
    if any(k == "compare" for k, _, _ in said):
        return "compares"
    return "connects" if said else None


def classify3(
    relation: str,
    left: list[str],
    right: list[str],
    topics: list[Topic],
    longer: frozenset[str] | None = None,
    says: dict[str, tuple[str, ...]] | None = None,
    parsed: dict[str, tuple[Sentence, ...]] | None = None,
    fixes: frozenset[str] = frozenset(),
) -> dict[str, Any]:
    """The MedlinePlus evidence for "left <relation> right" by rules version 3, in the form of version 2's; `parsed`
    holds the topics' sentences as version 3 reads them (`parse`), a topic without them is read as it is given.
    `fixes` are the corrections of version 3.1 to apply (`FIXES`; none: version 3 exactly as frozen)."""
    says = says if says is not None else tables()
    _kinds, _pattern = (_affirmed if "negation" in fixes else _kinds_3), (_plural if "plural" in fixes else _pattern_3)
    pairs = (("A", "B"), ("B", "A"))
    names_a, topics_a, near_a = names_of(left, topics)
    names_b, topics_b, near_b = names_of(right, topics)
    if longer is None:
        longer = frozenset(_norm(n) for t in topics for n in (t.title, *t.also_called))
    if "plural" in fixes:  # "food allergies" is the page "Food Allergy" too
        longer = longer | {n[:-1] + "ie" for n in longer if re.search(r"[^aeiou]y$", n)}
    own_a, own_b = {_norm(n) for n in left}, {_norm(n) for n in right}
    shared = {_norm(n) for n in names_a} & {_norm(n) for n in names_b}
    keep_a = {k for k in shared if k in own_a and k not in own_b}  # one condition's own name stays its own
    keep_b = {k for k in shared if k in own_b and k not in own_a}

    def usable(names: set[str] | list[str], keep: set[str]) -> re.Pattern[str] | None:
        return _pattern({n for n in names if _norm(n) not in shared or _norm(n) in keep})

    a, b = usable(names_a, keep_a), usable(names_b, keep_b)
    mine_a, mine_b = usable(left, keep_a), usable(right, keep_b)
    page_of = {t.url: "A" for t in topics_a} | {t.url: "B" for t in topics_b}
    page_of.update({url: "" for url in {t.url for t in topics_a} & {t.url for t in topics_b}})
    cited: list[dict[str, str]] = []

    def cite(t: Topic, sentences: list[Sentence], stance: str, level: str) -> None:
        cited.append({"title": t.title, "url": t.url, "section": sentences[0].section, "lead": sentences[0].lead,
                      "passage": " ".join(s.text for s in sentences), "stance": stance, "level": level})  # fmt: skip

    for t in (t for t in topics if t.url in {x.url for x in topics_a} & {x.url for x in topics_b}):
        named = "supports" if relation == "exact_synonym" else "connects"
        cite(t, [Sentence("also called", "", f"{t.title}, also called: {'; '.join(t.also_called)}", 0)], named, "topic")
    for t in topics if a and b else []:
        opener: dict[int, tuple[str, list[Sentence]]] = {}  # paragraph: the condition its sentences are about, and them
        for s in (parsed or {}).get(t.url, t.sentences):
            text = f"{s.lead} {s.text}".strip()
            marked, seen = _marked(text, a, b, longer)  # type: ignore[arg-type]
            if seen == {"A", "B"}:
                own, own_seen = _marked(text, mine_a, mine_b, longer) if mine_a and mine_b else ("", set())
                stance = _stance(_kinds(own, says, pairs), relation) if own_seen == {"A", "B"} else None
                if stance is not None:
                    cite(t, [s], stance, "sentence")
                elif (stance := _stance(_kinds(marked, says, pairs), relation)) is not None:
                    cite(t, [s], stance, "sentence, through MedlinePlus's other name for a condition")
                else:
                    cite(t, [s], "names both, states no relation", "sentence")
            elif len(seen) == 1 and page_of.get(t.url) in {"A", "B"} - seen:
                x, y = next(iter(seen)), page_of[t.url]
                said = {(k, x, y) for k, _, _ in _kinds(marked, _SAYS_OF_PAGE, ((x, "-"),))}
                if re.search(_COMPARE_OF_PAGE.format(x=f"<{x}>"), marked):
                    said.add(("compare", x, y))
                if (stance := _stance(said, relation)) is not None:
                    cite(t, [s], stance, "page")
            if len(seen) == 1 and (heading := _HEADING.search(s.section)):  # "What are the types of y?"
                x = next(iter(seen))
                head, also = _marked(heading.group(1), a, b, longer)  # type: ignore[arg-type]
                if also == {"A", "B"} - {x} and marked.startswith(f"<{x}>"):
                    stance = _stance(_kinds(f"types of {head}: {marked}", says, pairs), relation)
                    if stance is not None:
                        cite(t, [Sentence(s.section, "", s.section, 0), s], stance, "heading")
            x, chain = opener.get(s.paragraph, ("", [s]))
            pronoun = bool(_PRONOUN.match(s.text))
            if x and pronoun:  # "This is the most common type of y." after a sentence opened by x
                joined, also = _marked(_PRONOUN.sub("", s.text), a, b, longer)  # type: ignore[arg-type]
                if also == {"A", "B"} - {x}:
                    if (stance := _stance(_kinds(f"<{x}> {joined}", says, pairs), relation)) is not None:
                        cite(t, [*chain, s] if "pronoun" in fixes else [chain[0], s], stance, "consecutive sentences")
            own_text = _marked(s.text, a, b, longer)[0]  # type: ignore[arg-type]
            if opening := next((y for y in "AB" if own_text.startswith(f"<{y}>")), ""):
                opener[s.paragraph] = (opening, [s])
            elif (
                "pronoun" in fixes and x
            ):  # version 3.1: a pronoun goes on with the subject; any other sentence ends it
                if pronoun:
                    chain.append(s)
                else:
                    del opener[s.paragraph]
    direct = {c["stance"] for c in cited if c["level"] in ("sentence", "page", "topic")}
    across = {c["stance"] for c in cited if c["level"] not in ("sentence", "page", "topic")}
    every = direct | across
    status = (
        "ambiguous" if {"supports", "contradicts"} <= every
        or ("supports" in every and "compares" in every and relation != "associated_with")
        else "directly_supported" if "supports" in direct
        else "contradicted" if "contradicts" in every
        else "partially_supported" if "supports" in across or "connects" in every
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


# Rules version 3.1 (E2E1g3d1.1, decision E183): three corrections, each switched by its name in `fixes`.
_NEGATION = re.compile(r"\b(?:no|not|never|none|neither|nor|without|cannot|can't|isn't|aren't|doesn't|don't|unlike)\b")


def _affirmed(
    marked: str, table: dict[str, tuple[str, ...]], pairs: tuple[tuple[str, str], ...]
) -> set[tuple[str, str, str]]:
    """As version 3 reads (kind, x, y), except a statement with a denial before it in its clause ("There is no known
    type of y called x"): a comparison is kept, since its words of difference are what it says."""
    found = set()
    for kind, patterns in table.items():
        for x, y in pairs:
            for p in patterns:
                for m in re.finditer(p.format(x=f"<{x}>", y=f"<{y}>"), marked):
                    start = max(marked.rfind(c, 0, m.start()) for c in ".;:") + 1
                    if kind == "compare" or not _NEGATION.search(marked[start : m.end()]):
                        found.add((kind, x, y))
                        break
    return found


def _plural(names: set[str]) -> re.Pattern[str] | None:
    """As version 3 matches names, and a last word in a consonant and "y" also as "ies" ("allergy", "allergies";
    "kidney" stays "kidneys"); a short name in capitals still only as written."""
    exact = sorted({n for n in names if n.isupper() and len(n) <= 6}, key=len, reverse=True)
    loose = sorted({n for n in names if n not in exact and _norm(n)}, key=len, reverse=True)
    parts = [r"(?-i:\b" + re.escape(n) + r"\b)" for n in exact]
    for n in loose:
        words = [re.escape(w) for w in _norm(n).split()]
        if re.search(r"[^aeiou]y$", words[-1]):
            words[-1] = words[-1][:-1] + "(?:y|ies)"
        else:
            words[-1] += "(?:s|es)?"
        parts.append(r"\b" + r"\W+".join(words) + r"\b")
    return re.compile("|".join(parts), flags=re.I) if parts else None
