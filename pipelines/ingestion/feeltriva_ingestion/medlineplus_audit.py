"""The MedlinePlus evidence stored per relationship, and its audit (E2E1g3b; decision E175).

`gather()` reads every proposed relationship (whatever proposed it: a new proposal needs no change here) against one
MedlinePlus file and stores one row each, never changing a stored one: the same file read by the same method again
adds nothing; a newer file adds a row naming what changed, so that a reviewer looks at it again. `audit()` gives the
breakdowns the owner asked for; the command writes them, with one row per relationship as CSV, and prints the counts.
No relationship is approved or rejected here, and no clinical implication is written.

    uv run python -m feeltriva_ingestion.medlineplus_evidence [--online] [--report docs/review/relationship_evidence.md]
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from feeltriva_api import publishing
from feeltriva_api.db import Database
from feeltriva_api.models import ConditionRelationship, PublishedMapping, RelationshipEvidence
from sqlalchemy import select

from .medlineplus_evidence import (
    ATTRIBUTION,
    CACHE,
    COVERAGE,
    LICENCE,
    SOURCE,
    STATUSES,
    Fetcher,
    Topic,
    read_topics,
    topics_file,
)
from .medlineplus_rules_three import FIXES_OF, classify3, parse

METHOD = "medlineplus-rules-3.1"  # a change of the rules is a new method: its rows are new, the old ones stay
PREVIOUS = "medlineplus-rules-3"  # the method before it, set beside it in the audit (E2E1g3d1.1)
FIRST = "medlineplus-rules-1"  # the first reading, kept as it was (E2E1g3b)
STRONG = ("supports", "contradicts")
RELATIONS = ("exact_synonym", "subtype_of", "exacerbation_of", "stage_of", "associated_with", "broader_than")
COVERED = {"topic_for_neither": "neither condition has a MedlinePlus page",
           "topic_for_one": "only one condition has a MedlinePlus page",
           "topics_for_both": "both have a page, but no relationship evidence",
           "evidence_found": "relationship evidence found", "extraction_failed": "reading the evidence failed"}  # fmt: skip
WORDS = {"directly_supported": "directly supported", "partially_supported": "partially supported",
         "contradicted": "contradicted", "ambiguous": "ambiguous", "no_evidence_found": "no evidence found"}  # fmt: skip


def evidence_id(relationship_id: str, version: str, method: str = METHOD, fingerprint: str = "", n: int = 0) -> str:
    """The row's identifier; the first reading of a relationship keeps the form it had before other names counted."""
    key = f"{relationship_id}|{SOURCE}|{version}|{method}" + (f"|{fingerprint}|{n}" if fingerprint or n else "")
    return "rev_" + hashlib.sha256(key.encode()).hexdigest()[:20]


def alias_fingerprint(left: list[str], right: list[str]) -> str:
    """The approved other names a relationship is read with: '' without any, otherwise a short digest of both sides'."""
    if not left and not right:
        return ""
    names = {"left": sorted({a.lower() for a in left}), "right": sorted({a.lower() for a in right})}
    return hashlib.sha256(json.dumps(names, sort_keys=True).encode()).hexdigest()[:16]


def _strong(citations: list[dict[str, str]]) -> set[tuple[str, str, str]]:
    return {(c["url"], c["passage"], c["stance"]) for c in citations if c["stance"] in STRONG}


def changes(before: RelationshipEvidence | None, status: str, citations: list[dict[str, str]]) -> str | None:
    """What differs from the evidence of the version before: a reviewer looks at the relationship again."""
    if before is None:
        return None
    gone, new = _strong(before.citations) - _strong(citations), _strong(citations) - _strong(before.citations)
    said = (
        [f"status {before.status} in {before.source_version} ({before.method}), now {status}"]
        if before.status != status
        else []
    )
    said += [f"{len(gone)} supporting or contradicting passage(s) no longer found"] if gone else []
    said += [f"{len(new)} new supporting or contradicting passage(s)"] if new else []
    return ("to be reviewed again: " + "; ".join(said)) if said else None


def gather(
    db: Database,
    names: dict[str, list[str]],
    topics: list[Topic],
    version: str,
    sha256: str,
    retrieved: datetime,
    aliases: dict[str, list[str]] | None = None,
    parsed: dict[str, Any] | None = None,
) -> Counter[str]:
    """Read every relationship whose latest row was not read with this file, these rules and its conditions' current
    approved other names (`aliases`), and store the reading as a new row; nothing stored is changed (E2E1g3c3b)."""
    aliases = aliases or {}
    added: Counter[str] = Counter()
    with db.transaction(None, role="migration") as tx:
        history: dict[str, list[RelationshipEvidence]] = {}
        for row in tx.scalars(select(RelationshipEvidence).order_by(RelationshipEvidence.checked_at)):
            history.setdefault(row.relationship_id, []).append(row)
        for r in tx.scalars(select(ConditionRelationship).order_by(ConditionRelationship.relationship_id)):
            left, right = aliases.get(r.left_id, []), aliases.get(r.right_id, [])
            fingerprint = alias_fingerprint(left, right)
            rows = history.get(r.relationship_id, [])
            last = rows[-1] if rows else None
            if last is not None and (last.source, last.source_version, last.method, last.alias_fingerprint) == (
                SOURCE, version, METHOD, fingerprint):  # fmt: skip
                added["already stored"] += 1
                continue
            eid = evidence_id(r.relationship_id, version, METHOD, fingerprint, len(rows))
            try:
                found = classify3(r.relation, names[r.left_id] + left, names[r.right_id] + right, topics, parsed=parsed,
                                  fixes=FIXES_OF.get(METHOD, frozenset()))  # fmt: skip
                error = None
            except Exception as failure:  # noqa: BLE001 - one relationship's failure is recorded, the rest go on
                found = {"status": "no_evidence_found", "coverage": "extraction_failed", "citations": [], "topics": {}}
                error = f"{type(failure).__name__}: {failure}"
            tx.add(RelationshipEvidence(
                evidence_id=eid, relationship_id=r.relationship_id, source=SOURCE, source_version=version,
                method=METHOD, file_sha256=sha256, retrieved_at=retrieved, status=found["status"],
                coverage=found["coverage"], citations=found["citations"], topics=found["topics"], licence=LICENCE,
                attribution=ATTRIBUTION, error=error, alias_fingerprint=fingerprint, checked_at=datetime.now(UTC),
                changes=changes(last, found["status"], found["citations"]),
            ))  # fmt: skip
            added["stored"] += 1
    return added


def latest(db: Database) -> list[tuple[ConditionRelationship, RelationshipEvidence | None]]:
    """Every relationship with its latest MedlinePlus evidence, the owner's first."""
    with db.transaction(None, role="migration") as tx:
        evidence: dict[str, RelationshipEvidence] = {}
        for row in tx.scalars(select(RelationshipEvidence).order_by(RelationshipEvidence.checked_at)):
            evidence[row.relationship_id] = row
        rows = list(tx.scalars(select(ConditionRelationship)))
        tx.expunge_all()
    rows.sort(key=lambda r: (not r.proposed_by.startswith("the owner"), r.left_label, r.right_label))
    return [(r, evidence.get(r.relationship_id)) for r in rows]


def advice(e: RelationshipEvidence | None, r: ConditionRelationship) -> str:
    """What the evidence leaves to a person; it decides nothing."""
    if e is None:
        return "not read yet"
    if e.status in ("contradicted", "ambiguous"):
        return "priority clinical review: MedlinePlus states something that conflicts with the proposal"
    if e.status == "directly_supported":
        return "MedlinePlus states it; a reviewer still decides and states the clinical implication"
    if e.status == "partially_supported":
        if any(c["stance"] == "supports" for c in e.citations):
            return (
                "clinical judgement: MedlinePlus states it only one step away (through its other name for a "
                "condition, or across two sentences)"
            )
        return "clinical judgement: MedlinePlus links the two, but not as proposed (another type or direction)"
    missing = [n for n, side in ((r.left_label, "left"), (r.right_label, "right"))
               if not e.topics.get(side) and not e.topics.get(f"{side}_pointed_to")]  # fmt: skip
    if missing:
        return "another authoritative source: MedlinePlus has no page for " + " and ".join(missing)
    return "another authoritative source or clinical judgement: MedlinePlus covers both but states no relation"


def _passages(e: RelationshipEvidence | None, stances: tuple[str, ...] = (*STRONG, "connects")) -> list[str]:
    return [f'"{(c["lead"] + " " if c["lead"] else "") + c["passage"]}" ({c["title"]}, {c["url"]}; {c["stance"]}, '
            f'{c["level"]})' for c in (e.citations if e else []) if c["stance"] in stances]  # fmt: skip


def write_csv(path: Path, rows: list[tuple[ConditionRelationship, RelationshipEvidence | None]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as out:
        w = csv.writer(out)
        w.writerow(["Relationship", "Left condition", "Left ID", "Relation", "Right condition", "Right ID", "Proposed by",
                    "Review status", "MedlinePlus status", "Coverage", "Left: MedlinePlus pages",
                    "Right: MedlinePlus pages", "Passages", "Passages naming both without a relation", "What it needs",
                    "Changes", "Source version", "File SHA-256", "Retrieved", "Method", "Licence", "Credit"])  # fmt: skip
        for r, e in rows:
            t = e.topics if e else {}
            w.writerow([r.relationship_id, r.left_label, r.left_id, r.relation, r.right_label, r.right_id,
                        r.proposed_by, r.status, WORDS[e.status] if e else "", e.coverage if e else "",
                        " | ".join(t.get("left", []) + [f"(points to) {x}" for x in t.get("left_pointed_to", [])]),
                        " | ".join(t.get("right", []) + [f"(points to) {x}" for x in t.get("right_pointed_to", [])]),
                        " || ".join(_passages(e)), " || ".join(_passages(e, ("names both, states no relation",))),
                        advice(e, r), e.changes if e else "", e.source_version if e else "", e.file_sha256 if e else "",
                        e.retrieved_at.isoformat() if e else "", e.method if e else "", LICENCE, ATTRIBUTION])  # fmt: skip


def compared(
    db: Database, version: str
) -> list[tuple[ConditionRelationship, RelationshipEvidence | None, RelationshipEvidence | None]]:
    """Every relationship with its reading by the previous rules and by these, each with the approved other names of
    now, from the same file (E2E1g3d1; the choice of reading is `readings()`, E2E1g3c4)."""
    before = {
        r.relationship_id: found[CONFIGURATIONS[2]] for r, found in readings(db, version, methods=(FIRST, PREVIOUS))
    }
    return [(r, before[r.relationship_id], found[CONFIGURATIONS[2]]) for r, found in readings(db, version)]


def before_after(
    pairs: list[tuple[ConditionRelationship, RelationshipEvidence | None, RelationshipEvidence | None]],
) -> list[str]:
    """The section of the audit that sets the two readings side by side: every changed status with what it rests on."""

    def counts(readings: list[RelationshipEvidence | None]) -> str:
        found = Counter(e.status for e in readings if e is not None)
        return ", ".join(f"{WORDS[k]} {found[k]}" for k in STATUSES)

    changed = [(r, a, b) for r, a, b in pairs if a is not None and b is not None and a.status != b.status]
    owner = [(r, a, b) for r, a, b in pairs if r.proposed_by.startswith("the owner")]
    lines = ["## Rules version 3 and version 3.1, on the same file", "",
             f"- Version 3 (`{PREVIOUS}`): {counts([a for _, a, _ in pairs])}",
             f"- Version 3.1 (`{METHOD}`): {counts([b for _, _, b in pairs])}",
             f"- Statuses changed: {len(changed)}. These are readings by rules, not measurements: the development "
             f"results against the frozen reference labels are in `relationship_evidence_rules_three_one.md` "
             f"(E2E1g3d1.1).", "",
             "### The owner's 14", "", "| Relationship | Version 3 | Version 3.1 |", "|---|---|---|"]  # fmt: skip
    lines += [f"| {r.left_label} — {r.relation.replace('_', ' ')} — {r.right_label} | {WORDS[a.status] if a else ''} "
              f"| {WORDS[b.status] if b else ''} |" for r, a, b in owner]  # fmt: skip
    lines += ["", "### Every changed status", ""]
    for r, a, b in changed:
        lines.append(f"- {r.left_label} — {r.relation.replace('_', ' ')} — {r.right_label}: {WORDS[a.status]} → "  # type: ignore[union-attr]
                     f"**{WORDS[b.status]}**")  # fmt: skip
        lines += [f"  - {p}" for p in _passages(b, (*STRONG, "compares"))]  # a comparison makes it ambiguous (E182)
    return [*lines, ""]


def audit(rows: list[tuple[ConditionRelationship, RelationshipEvidence | None]], requests: dict[str, Any]) -> str:
    """The audit in Markdown: the breakdowns the owner asked for (E175)."""
    owner = [(r, e) for r, e in rows if r.proposed_by.startswith("the owner")]
    mondo = [(r, e) for r, e in rows if r.proposed_by.startswith("MONDO")]

    def statuses(group: list[Any]) -> str:
        found = Counter(e.status for _, e in group if e)
        return ", ".join(f"{WORDS[k]} {found[k]}" for k in STATUSES)

    def coverage(group: list[Any]) -> list[str]:
        found = Counter(e.coverage for _, e in group if e)
        return [f"  - {COVERED[k]}: {found[k]}" for k in COVERAGE]

    def pages(e: RelationshipEvidence | None, side: str) -> str:
        t = e.topics if e else {}
        found = t.get(side, []) + [f"{x} (MedlinePlus points the name there)" for x in t.get(f"{side}_pointed_to", [])]
        return ", ".join(found) or "none"

    def table(group: list[Any]) -> list[str]:
        out = ["| Relationship | MedlinePlus | What it needs |", "|---|---|---|"]
        out += [f"| {r.left_label} — {r.relation.replace('_', ' ')} — {r.right_label} | {WORDS[e.status] if e else ''} "
                f"| {advice(e, r)} |" for r, e in group]  # fmt: skip
        return out

    e0 = next((e for _, e in rows if e), None)
    judged = [(r, e) for r, e in rows if e and e.status in ("contradicted", "ambiguous", "partially_supported")]
    lines = ["# What MedlinePlus says of the proposed relationships between conditions", "",
             f"> Written by `python -m feeltriva_ingestion.medlineplus_evidence --report` (E2E1g3b, decision E175) from "
             f"the MedlinePlus health topic file of {e0.source_version if e0 else '?'} (SHA-256 "
             f"`{e0.file_sha256 if e0 else '?'}`), read by the method `{METHOD}`. {ATTRIBUTION}. A status is what the "
             f"source states, not a decision: no relationship was approved or rejected, and no clinical implication "
             f"was written. One row per relationship, with every passage: `data/derived/medlineplus/` (CSV).", "",
             "## All relationships", "", f"- {len(rows)} relationships: {statuses(rows)}", "- Coverage:",
             *coverage(rows),
             f"- Changed against an earlier reading (an earlier file or earlier rules), to be reviewed again: "
             f"{sum(bool(e and e.changes) for _, e in rows)}", "", "## By relation type", ""]  # fmt: skip
    for relation in RELATIONS:
        group = [(r, e) for r, e in rows if r.relation == relation]
        lines += [f"- **{relation.replace('_', ' ')}** ({len(group)} proposed): {statuses(group)}", *coverage(group)]
    lines += [
        "",
        "## The owner's 14 relationships",
        "",
        f"- {statuses(owner)}",
        *coverage(owner),
        "",
        *table(owner),
        "",
    ]
    for r, e in owner:
        lines += [f"### {r.left_label} — {r.relation.replace('_', ' ')} — {r.right_label}", "",
                  f"- MedlinePlus: **{WORDS[e.status] if e else 'not read'}**; {COVERED[e.coverage] if e else ''}",
                  f"- MedlinePlus pages for {r.left_label}: {pages(e, 'left')}",
                  f"- MedlinePlus pages for {r.right_label}: {pages(e, 'right')}",
                  *[f"- {p}" for p in _passages(e)], f"- What it needs: {advice(e, r)}", ""]  # fmt: skip
    lines += ["## MONDO's relationships", "",
              f"- Corroborated by MedlinePlus (directly supported): {sum(bool(e and e.status == 'directly_supported') for _, e in mondo)} of {len(mondo)}",
              f"- Partially supported: {sum(bool(e and e.status == 'partially_supported') for _, e in mondo)}",
              f"- Contradicted: {sum(bool(e and e.status == 'contradicted') for _, e in mondo)}; "
              f"ambiguous: {sum(bool(e and e.status == 'ambiguous') for _, e in mondo)}",
              "", "## Needing clinical judgement (contradicted, ambiguous, partially supported)", "",
              "Every relationship also needs a reviewer's clinical implication before it can be approved.", "",
              *table(judged), ""]  # fmt: skip
    for r, e in judged:
        lines += [f"- {r.left_label} — {r.relation.replace('_', ' ')} — {r.right_label}: {p}" for p in _passages(e)]
    lines += ["", "## Needing another authoritative source (no evidence found)", "",
              f"- {sum(bool(e and e.status == 'no_evidence_found') for _, e in rows)} relationships:",
              *coverage([(r, e) for r, e in rows if e and e.status == "no_evidence_found"]),
              "", "## Requests to MedlinePlus by this command", "",
              f"- This run: {requests['sent']} sent, {requests['failed']} failed; the file was "
              f"{'downloaded' if requests['downloaded'] else 'read from the cache'}",
              f"- All runs, from `requests.jsonl`: {requests['all']} sent, {requests['all_failed']} failed", ""]  # fmt: skip
    return "\n".join(lines)


def main() -> int:
    from feeltriva_api.settings import get_settings

    parser = argparse.ArgumentParser(prog="feeltriva_ingestion.medlineplus_evidence")
    parser.add_argument("--online", action="store_true", help="ask MedlinePlus for its newest health topic file")
    parser.add_argument("--report", type=Path, help="also write the audit in Markdown here")
    args = parser.parse_args()
    fetcher = Fetcher(online=args.online)
    cached = set(CACHE.glob("mplus_topics_compressed_*.zip"))
    path = topics_file(fetcher)
    if path is None:
        print("no MedlinePlus file is cached; run with --online (nothing was sent)")
        return 1
    version, topics = read_topics(path)
    settings = get_settings()
    db = Database(settings.migration_database_url or settings.database_url)
    with db.transaction(None, role="migration") as tx:
        mapping = publishing.current(tx, PublishedMapping)
        if mapping is None:
            raise SystemExit("no mapping release is current")
        names = {d["disease_id"]: [d["preferred_name"], *(d.get("synonyms") or []), *(d.get("merged_labels") or [])]
                 for d in mapping.content["diseases"]}  # fmt: skip
    from feeltriva_api.condition_aliases import approved  # E2E1g3c2: reviewed other names, for finding passages only

    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    retrieved = datetime.fromtimestamp(path.stat().st_mtime, UTC)
    added = gather(db, names, topics, version, sha, retrieved, aliases=approved(db), parsed=parse(path))
    rows = latest(db)
    log = [json.loads(x) for x in (CACHE / "requests.jsonl").read_text().splitlines()] if (CACHE / "requests.jsonl").exists() else []  # fmt: skip
    requests = {"sent": fetcher.sent, "failed": fetcher.failed, "downloaded": path not in cached, "all": len(log),
                "all_failed": sum(1 for x in log if "error" in x or x.get("status", 200) >= 400)}  # fmt: skip
    write_csv(CACHE / f"relationship_evidence_{version}.csv", rows)
    if args.report:
        args.report.write_text(audit(rows, requests) + "\n" + "\n".join(before_after(compared(db, version))),
                               encoding="utf-8")  # fmt: skip
    print(f"MedlinePlus {version}: {len(topics)} English topics; {dict(added)}")
    print("status:", dict(Counter(e.status for _, e in rows if e)))
    print("coverage:", dict(Counter(e.coverage for _, e in rows if e)))
    print(f"requests this run: {fetcher.sent} sent, {fetcher.failed} failed; all runs: {requests['all']}")
    print(f"written: {CACHE / f'relationship_evidence_{version}.csv'}" + (f", {args.report}" if args.report else ""))
    print("no relationship was approved or rejected; nothing but the two MedlinePlus addresses is ever sent")
    assert set(STATUSES) >= {e.status for _, e in rows if e}
    return 0


# E2E1g3c4: the three configurations measured, and the one choice of reading for each (decision E179).
CONFIGURATIONS = ("rules-1", "rules-2 without other names", "rules-2 with approved other names")


def readings(
    db: Database, version: str, aliases: dict[str, list[str]] | None = None, methods: tuple[str, str] = (FIRST, METHOD)
) -> list[tuple[ConditionRelationship, dict[str, RelationshipEvidence | None]]]:
    """Every relationship, the owner's first, with its reading in each configuration, from the file `version`:
    the two `methods` without other names, their first reading with no other name; the second with the other names
    `aliases` (by default those approved now), its latest reading with them. Readings are ordered by their time and
    then their identifier, so the choice is the same on every run."""
    from feeltriva_api.condition_aliases import approved

    aliases = approved(db) if aliases is None else aliases
    first_method, method = methods
    with db.transaction(None, role="migration") as tx:
        history: dict[str, list[RelationshipEvidence]] = {}
        query = select(RelationshipEvidence).where(RelationshipEvidence.source_version == version)
        for e in tx.scalars(query.order_by(RelationshipEvidence.checked_at, RelationshipEvidence.evidence_id)):
            history.setdefault(e.relationship_id, []).append(e)
        relationships = list(tx.scalars(select(ConditionRelationship)))
        tx.expunge_all()
    relationships.sort(key=lambda r: (not r.proposed_by.startswith("the owner"), r.left_label, r.right_label))
    out = []
    for r in relationships:
        found = history.get(r.relationship_id, [])
        now = alias_fingerprint(aliases.get(r.left_id, []), aliases.get(r.right_id, []))
        first = next((e for e in found if e.method == first_method and not e.alias_fingerprint), None)
        plain = next((e for e in found if e.method == method and not e.alias_fingerprint), None)
        current = next((e for e in reversed(found) if e.method == method and e.alias_fingerprint == now), None)
        out.append((r, dict(zip(CONFIGURATIONS, (first, plain, current), strict=True))))
    return out
