"""A reference sample of the relationships for an independent review of the MedlinePlus evidence (E2E1g3c1; E176).

The owner's design: 120 relationships drawn by stratum of the first reading (rules-1): all 27 directly supported, all
9 partially supported, 40 of those without evidence whose pages name both conditions, 44 of the other ones without
evidence; the owner's relationships not drawn as a supplementary set; the owner's four known misses as a regression
set, kept out of the draw. The review file is blinded: it holds the two conditions, the proposal and its direction,
the MedlinePlus pages of each condition with their whole text, and the pages that name both, but nothing the
extractor concluded (no status, no passage it chose, no recommendation). Which stratum a row was drawn from is
written to a separate key file, for the measurement after the labels are frozen (E2E1g3c4). The whole cached source
is written out as text, so that a reviewer can look beyond the pages listed. Nothing is sent anywhere.

    uv run python -m feeltriva_ingestion.medlineplus_review sample
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .medlineplus_evidence import CACHE, Topic, _pattern, names_of

SEED = 20261221
SIZES = {"directly supported": 27, "partially supported": 9, "no evidence, pages name both": 40,
         "no evidence, other": 44}  # fmt: skip
# The owner's known misses (2026-12-21): regression cases, never in the evaluation sample.
REGRESSION = {
    ("cervical cancer", "subtype_of", "cancer"),
    ("colorectal cancer", "subtype_of", "cancer"),
    ("thyroid cancer", "subtype_of", "cancer"),
    ("hiv (initial infection)", "stage_of", "hiv/aids"),
}
LABELS = ("Directly supported", "Partially supported", "Contradicted", "Ambiguous", "No evidence found",
          "Unable to determine")  # fmt: skip
READS = {"exact_synonym": "is another name for", "subtype_of": "is a subtype of",
         "exacerbation_of": "is an acute worsening of", "stage_of": "is a stage of",
         "associated_with": "is associated with", "broader_than": "is broader than"}  # fmt: skip
CELL = 32000  # a spreadsheet cell holds 32,767 characters


def stratum(status: str, citations: list[dict[str, str]]) -> str:
    """The stratum of a relationship by its first reading."""
    if status == "directly_supported":
        return "directly supported"
    if status == "partially_supported":
        return "partially supported"
    if any(c["stance"] == "names both, states no relation" for c in citations):
        return "no evidence, pages name both"
    return "no evidence, other"


def draw(entries: list[dict[str, Any]], seed: int = SEED, sizes: dict[str, int] = SIZES) -> list[dict[str, Any]]:
    """Each entry ({"id", "stratum", "key": (left, relation, right), "owner": bool}) with the set it falls in:
    "regression", "evaluation" (drawn by stratum, without replacement, from the entries in sorted order) or "owner
    supplement"; entries in no set are left out. Then the rows in a shuffled order, numbered."""
    chosen: list[dict[str, Any]] = [{**e, "set": "regression"} for e in entries if e["key"] in REGRESSION]
    rng = random.Random(seed)
    frame = sorted((e for e in entries if e["key"] not in REGRESSION), key=lambda e: e["id"])
    for name, n in sizes.items():
        pool = [e for e in frame if e["stratum"] == name]
        chosen += [{**e, "set": "evaluation"} for e in rng.sample(pool, min(n, len(pool)))]
    taken = {e["id"] for e in chosen}
    chosen += [{**e, "set": "owner supplement"} for e in frame if e["owner"] and e["id"] not in taken]
    chosen.sort(key=lambda e: e["id"])
    rng.shuffle(chosen)
    return [{**e, "review_id": f"R{i:03d}"} for i, e in enumerate(chosen, 1)]


def page_text(t: Topic) -> str:
    """A MedlinePlus page as text: its title, address, other names and summary by section."""
    out = [f"{t.title} ({t.url})"]
    out += [f"Also called: {'; '.join(t.also_called)}"] if t.also_called else []
    section, lead = "", ""
    for s in t.sentences:
        if s.section != section:
            section = s.section
            out.append(f"[{section}]")
        if s.lead and s.lead != lead:
            out.append(s.lead)
        lead = s.lead
        out.append(("  - " if s.lead else "") + s.text)
    return "\n".join(out)


def _cell(texts: list[str]) -> str:
    joined = "\n\n".join(texts)
    return joined if len(joined) <= CELL else joined[: CELL - 80] + "\n[... continues in the full source file]"


def review_rows(chosen: list[dict[str, Any]], names: dict[str, list[str]], topics: list[Topic]) -> list[dict[str, str]]:
    """The blinded rows: what a reviewer needs, nothing the extractor concluded."""
    rows, texts = [], {t.url: page_text(t) for t in topics}
    for e in sorted(chosen, key=lambda e: e["review_id"]):
        left, relation, right = e["key"]
        names_a, own_a, near_a = names_of(names[e["left_id"]], topics)
        names_b, own_b, near_b = names_of(names[e["right_id"]], topics)
        a, b = _pattern(names_a - names_b), _pattern(names_b - names_a)
        listed = {t.url for t in own_a + near_a + own_b + near_b}
        both = [
            t for t in topics if t.url not in listed and a and b and a.search(texts[t.url]) and b.search(texts[t.url])
        ]
        rows.append({
            "Review ID": e["review_id"], "Set": e["set"], "Left condition": left, "Left ID": e["left_id"],
            "Proposed relation": relation.replace("_", " "), "Right condition": right, "Right ID": e["right_id"],
            "The proposal reads": f"{left} {READS[relation]} {right}",
            "MedlinePlus pages of the left condition": " | ".join(
                [f"{t.title} — {t.url}" for t in own_a] + [f"{t.title} — {t.url} (a page MedlinePlus points the name to)"
                                                          for t in near_a]) or "none",
            "MedlinePlus pages of the right condition": " | ".join(
                [f"{t.title} — {t.url}" for t in own_b] + [f"{t.title} — {t.url} (a page MedlinePlus points the name to)"
                                                          for t in near_b]) or "none",
            "Text of the left condition's pages": _cell([texts[t.url] for t in own_a + near_a]),
            "Text of the right condition's pages": _cell([texts[t.url] for t in own_b + near_b]),
            "Other pages that name both (a plain name search)": " | ".join(f"{t.title} — {t.url}" for t in both),
            "Your label": "", "The passage your label rests on": "", "Its page": "", "Notes": "", "Reviewer": "",
            "Reviewed on": "",
        })  # fmt: skip
    return rows


INSTRUCTIONS = """# Reviewing the reference sample of relationships (E2E1g3c1)

For each row, read the proposal ("The proposal reads") and decide what MedlinePlus says of it, from the pages listed,
the other pages that name both, or anywhere in the full source file beside this one. Write one label in "Your label":

- **Directly supported**: MedlinePlus explicitly states this relationship, in this direction.
- **Partially supported**: MedlinePlus states a connection between the two, but not this type or not this direction.
- **Contradicted**: MedlinePlus explicitly states something that conflicts with the proposal.
- **Ambiguous**: MedlinePlus can be read more than one way, or its pages disagree.
- **No evidence found**: nothing in MedlinePlus states a relation between the two.
- **Unable to determine**: you cannot tell (say why in Notes).

Two conditions on the same page, sharing symptoms or under related topics establish nothing. Copy the passage your
label rests on and its page. Do not open the key file beside this one until the labels are frozen: it says how each
row was drawn.

This is an engineering review of what a source states. It is not a clinical validation: a relationship used for
patients still needs a qualified clinician's approval. The labels are frozen when returned and never changed to
improve a measurement.

The set column: "evaluation" rows were drawn at random and are measured; "owner supplement" rows complete the owner's
14 relationships; "regression" rows are the owner's four known misses, measured apart.
"""


def main() -> int:
    from feeltriva_api import publishing
    from feeltriva_api.db import Database
    from feeltriva_api.models import PublishedMapping
    from feeltriva_api.settings import get_settings

    from .medlineplus_audit import latest
    from .medlineplus_evidence import Fetcher, read_topics, topics_file

    parser = argparse.ArgumentParser(prog="feeltriva_ingestion.medlineplus_review")
    parser.add_argument("command", choices=["sample"])
    parser.add_argument("--out", type=Path, default=CACHE / "review")
    args = parser.parse_args()
    path = topics_file(Fetcher(online=False))
    if path is None:
        raise SystemExit("no MedlinePlus file is cached (nothing was sent)")
    version, topics = read_topics(path)
    settings = get_settings()
    db = Database(settings.migration_database_url or settings.database_url)
    with db.transaction(None, role="migration") as tx:
        mapping = publishing.current(tx, PublishedMapping)
        if mapping is None:
            raise SystemExit("no mapping release is current")
        names = {d["disease_id"]: [d["preferred_name"], *(d.get("synonyms") or []), *(d.get("merged_labels") or [])]
                 for d in mapping.content["diseases"]}  # fmt: skip
    entries = [{"id": r.relationship_id, "left_id": r.left_id, "right_id": r.right_id,
                "key": (r.left_label, r.relation, r.right_label), "owner": r.proposed_by.startswith("the owner"),
                "stratum": stratum(e.status, e.citations)} for r, e in latest(db) if e is not None]  # fmt: skip
    chosen = draw(entries)
    args.out.mkdir(parents=True, exist_ok=True)
    sheet = args.out / f"reference_sample_{version}.csv"
    rows = review_rows(chosen, names, topics)
    with sheet.open("w", encoding="utf-8-sig", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    source = args.out / f"mplus_topics_{version}.txt"
    source.write_text("\n\n\n".join(page_text(t) for t in sorted(topics, key=lambda t: t.title)), encoding="utf-8")
    (args.out / "REVIEW_INSTRUCTIONS.md").write_text(INSTRUCTIONS, encoding="utf-8")
    population = {
        name: sum(1 for e in entries if e["stratum"] == name and e["key"] not in REGRESSION) for name in SIZES
    }
    drawn = {name: sum(1 for e in chosen if e["set"] == "evaluation" and e["stratum"] == name) for name in SIZES}
    key = {"seed": SEED, "source_version": version, "method_of_first_reading": "medlineplus-rules-1",
           "written_at": datetime.now(UTC).isoformat(), "sheet": sheet.name,
           "sheet_sha256": hashlib.sha256(sheet.read_bytes()).hexdigest(),
           "strata": {n: {"population": population[n], "drawn": drawn[n],
                          "weight": population[n] / drawn[n] if drawn[n] else None} for n in SIZES},
           "rows": [{"review_id": e["review_id"], "relationship_id": e["id"], "set": e["set"], "stratum": e["stratum"],
                     "owner": e["owner"]} for e in sorted(chosen, key=lambda e: e["review_id"])]}  # fmt: skip
    (args.out / f"reference_sample_{version}.key.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
    sets = {s: sum(1 for e in chosen if e["set"] == s) for s in ("evaluation", "owner supplement", "regression")}
    print(f"drawn: {sets}; by stratum: {drawn}; population: {population}")
    print(
        f"the owner's relationships covered: {sum(1 for e in chosen if e['owner'])} of {sum(1 for e in entries if e['owner'])}"
    )
    print(f"written: {sheet}, {source}, {args.out / 'REVIEW_INSTRUCTIONS.md'}, and the key file (not for the reviewer)")
    print("nothing was sent")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
