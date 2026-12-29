"""E2E1g2 (E172 (2)): how each condition of the current releases is covered, one row per condition.

For every condition of the mapping release: who it is (its names in the sources, other names, merged names); whether it
is a possible explanation and, if not, why; its linked symptoms and their sources; its description, when it was
reviewed and where it comes from; whether the ordering classifier knows it (E171); which urgency rules its symptoms can
satisfy, or only share signs with; and how it is ranked when a person confirms every symptom linked to it: the urgent
message the check shows first, the possible explanations that match, its place in the order of E153 and E162, and its
place after the classifier's reordering.

Read from the database and the model file only; nothing is changed and nothing is sent. The rows hold the sources' text
(descriptions, names) and are written outside Git: `python -m feeltriva_api.coverage_audit` writes
`data/derived/coverage_audit/conditions.csv` and prints the totals. No score of the classifier is written; a place is.
"""

from __future__ import annotations

import argparse
import csv
import re
import uuid
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from feeltriva_clinical import ReleaseBundle
from feeltriva_clinical.engine import screen
from feeltriva_clinical.rules import Facts, evaluate, referenced_features
from feeltriva_inference import BundleCandidateProvider

from . import publishing
from .condition_names import expansion_pending, page_title, shown_name
from .conversations import StoredObservation
from .description_checks import problems, withheld_entries
from .models import PublishedKnowledge, PublishedMapping
from .ordering_model import OrderingModel
from .serving_bundle import MIN_DETAILS, _assemble

DEFAULT_PATH = Path(__file__).resolve().parents[3] / "data" / "derived" / "coverage_audit" / "conditions.csv"
NOT_CHECKED = "not checked (no model named)"
PLACE = "All its symptoms said: its place, urgency set aside"
PLACE_AFTER = "All its symptoms said: its place after the classifier, urgency set aside"


def _short(source_name: str) -> str:
    """'archive(12).zip/data.csv' as 'archive 12'; any other source by its name."""
    found = re.match(r"archive\((\d+)\)", source_name)
    return f"archive {found.group(1)}" if found else source_name


def _rule_name(rule: Any) -> str:
    return f"{rule.rule_id.split('.')[-1].replace('_', ' ')} ({rule.action.urgency})"


def audit(
    bundle: ReleaseBundle,
    mapping: dict[str, Any],
    knowledge: dict[str, Any],
    model: OrderingModel | None,
    now: datetime,
) -> list[dict[str, str]]:
    """One row per condition of the mapping release: the possible explanations first, each group by name."""
    source_names = {s["source_id"]: s["source_name"] for s in mapping["sources"]}
    source_names.update({s["source_id"]: s["source_name"] for s in knowledge.get("sources") or []})
    labels: dict[str, set[str]] = {}
    for row in mapping["disease_mappings"]:
        source = _short(source_names.get(row["source_id"], row["source_id"]))
        labels.setdefault(row["resolves_to"], set()).add(f"{source}: {row['original_label']}")
    statements = {st["statement_id"]: st for st in knowledge["statements"]}
    described = {
        st["resolves_to"]
        for st in knowledge["statements"]
        if st["statement_type"] == "description"
        and st["sources"]
        and not (st.get("expires_at") and datetime.fromisoformat(st["expires_at"]) <= now)
    }
    known = set(model.disease_of_label.values()) if model is not None else set()
    candidates = {c.disease_id: c for c in bundle.candidates}
    shown_as = {f.feature_id: f.preferred_name for f in bundle.features}  # the everyday words, when it has them
    provider = BundleCandidateProvider(bundle, clinical_mode=True)
    cited = {e.evidence_id: e for e in bundle.evidence}
    escalating = sorted((r for r in bundle.rules if r.action.type == "escalate"), key=lambda r: r.priority)
    rows = []
    for disease in mapping["diseases"]:
        did = disease["disease_id"]
        row = {
            "Condition": disease["preferred_name"],
            "Condition ID": did,
            "Possible explanation": "yes" if did in candidates else "no",
            "Why not": "",
            "Names in the sources": " | ".join(sorted(labels.get(did, set()))),
            "Other names": " | ".join(disease.get("synonyms") or []),
            "Merged names": " | ".join(disease.get("merged_labels") or []),
            "Classifier knows it": ("yes" if did in known else "no") if model is not None else NOT_CHECKED,
        }
        candidate = candidates.get(did)
        if candidate is None:
            row["Why not"] = (
                f"fewer than {MIN_DETAILS} linked symptoms" if did in described else "no reviewed description"
            )
            row.update(_shown(shown_name(disease["preferred_name"], None), "", None, row["Why not"]))
            rows.append(row)
            continue
        links = candidate.condition_ast["features"]
        # E208: a withheld description leaves the condition citing only its linked-details note
        statement = statements.get(candidate.description_evidence_id or candidate.evidence_ids[0]) or {
            "statement_id": "", "text": "", "sources": [{"source_id": ""}]}  # fmt: skip
        first = statement["sources"][0]
        review = next((e for e in withheld_entries() if e["disease_id"] == did), None)
        facts = Facts(presence={f: "present" for f in links})
        satisfied = [r for r in escalating if evaluate(r.condition_ast, facts) is True]
        sharing = [
            r for r in escalating if r not in satisfied and set(links) & set(referenced_features(r.condition_ast))
        ]
        matches = provider.candidates(facts)
        ordered = matches
        if model is not None:
            said = [
                StoredObservation(uuid.UUID(int=i), f, "present", 1, now, confirmed=True) for i, f in enumerate(links)
            ]
            ordered = model.order(matches, said, None)
        shown = screen(bundle, facts).escalation

        def place(order: list[Any], disease_id: str = did) -> str:
            return str(next(i for i, m in enumerate(order, 1) if m.disease_id == disease_id))

        row.update(
            {
                "Linked symptoms": str(len(links)),
                "Linked symptoms, with their sources": " | ".join(
                    f"{shown_as[f]} ({', '.join(sorted({_short(source_names.get(s, s)) for s in sources}))})"
                    for f, sources in ((f, candidate.link_sources.get(f, [])) for f in links)
                ),
                "Symptoms a no counts against": str(
                    len(links if candidate.counts_against is None else candidate.counts_against)
                ),
                "Description": statement["text"],
                "Description withheld": "" if statement["text"] else (
                    f"by the source review of 2026-12-29 ({review['review_code']}: {review['action']})" if review
                    else "by the description checks"),
                "Description checks": " | ".join(problems(candidate.name, statement["text"], first.get("source_url") or "")
                                                 ) if statement["text"] else "",
                "Description reviewed on": (statement.get("reviewed_at") or "")[:10],
                "Description source": first.get("source_url") or _short(source_names.get(first["source_id"], "")),
                "Urgency rules its symptoms can satisfy": " | ".join(_rule_name(r) for r in satisfied),
                "Urgency rules sharing some of its symptoms": " | ".join(_rule_name(r) for r in sharing),
                "All its symptoms said: urgent message shown": _rule_name(shown) if shown is not None else "none",
                "All its symptoms said: possible explanations that match": str(len(matches)),
                PLACE: place(matches),
                PLACE_AFTER: place(ordered) if model is not None else NOT_CHECKED,
                **_shown(candidate.name, getattr(cited.get(statement["statement_id"]), "source_title", ""), first.get("source_url"), "",
                         expansion_pending(disease["preferred_name"])),
            }
        )  # fmt: skip
        rows.append(row)
    _specificity(rows)
    return sorted(rows, key=lambda r: (r["Possible explanation"] != "yes", r["Condition"]))


def totals(rows: list[dict[str, str]], model: OrderingModel | None) -> list[str]:
    """The counts the report gives, as lines."""
    possible = [r for r in rows if r["Possible explanation"] == "yes"]
    excluded = [r for r in rows if r["Possible explanation"] == "no"]
    lines = [
        f"conditions of the mapping release: {len(rows)}",
        f"possible explanations: {len(possible)}",
        f"not possible explanations: {len(excluded)}",
    ]
    lines += [f"    {reason}: {n}" for reason, n in sorted(Counter(r["Why not"] for r in excluded).items())]
    lines.append(
        f"links between a possible explanation and a symptom: {sum(int(r['Linked symptoms']) for r in possible)}"
    )
    lines.append(f"possible explanations with fewer than {MIN_DETAILS} links: "
                 f"{sum(int(r['Linked symptoms']) < MIN_DETAILS for r in possible)}")  # fmt: skip
    if model is not None:
        knows = [r for r in rows if r["Classifier knows it"] == "yes"]
        lines.append(f"classifier {model.run_id}: {len(model.disease_of_label)} labels, {len(knows)} conditions")
        lines.append(f"    among the possible explanations: {sum(r in possible for r in knows)}")
        lines.append(f"    ordered without the classifier: {len(possible) - sum(r in possible for r in knows)}")
        for r in (r for r in knows if r in excluded):
            lines.append(f"    not a possible explanation: {r['Condition']} ({r['Why not']})")
    archives: Counter[str] = Counter()
    for r in possible:
        archives.update({name.split(":")[0] for name in r["Names in the sources"].split(" | ") if name})
    lines.append("possible explanations with a name in each source:")
    lines += [f"    {source}: {n}" for source, n in sorted(archives.items())]
    satisfy = sum(bool(r["Urgency rules its symptoms can satisfy"]) for r in possible)
    share = sum(not r["Urgency rules its symptoms can satisfy"] and bool(r["Urgency rules sharing some of its symptoms"])
                for r in possible)  # fmt: skip
    lines.append(f"urgency: its symptoms can satisfy a rule {satisfy}, share signs only {share}, "
                 f"no sign in common {len(possible) - satisfy - share}")  # fmt: skip
    places = Counter(r[PLACE] for r in possible)
    lines.append(f"all its symptoms said: first {places['1']}, second or third {places['2'] + places['3']}, "
                 f"lower {len(possible) - places['1'] - places['2'] - places['3']}")  # fmt: skip
    if model is not None:
        moved = sum(r[PLACE] != r[PLACE_AFTER]
                    for r in possible)  # fmt: skip
        lines.append(f"    the classifier changed the place of {moved}")
    # Milestone 5: what a person reads, what is missing, what review remains.
    lines.append(f"names shown with more than a capital first letter: "
                 f"{sum(r['Name shown'][1:] != r['Condition'][1:] for r in possible)}")  # fmt: skip
    lines.append(f"description sources shown as a file name: "
                 f"{sum(bool(re.search(r'[.]zip|[.]csv|[.]txt', r['Description source shown'])) for r in possible)}")  # fmt: skip
    lines.append("description citations of the possible explanations:")
    lines += [f"    {kind}: {n}" for kind, n in sorted(Counter(r[CITATION] for r in possible).items())]
    lines.append("description sources by specificity (by words only, to be reviewed):")
    lines += [f"    {kind}: {n}" for kind, n in sorted(Counter(r[SPECIFIC].split(" (")[0] for r in possible).items())]
    shared = {r["Description source"] for r in possible if r[SPECIFIC].startswith("a page shared")}
    lines.append(
        f"    pages shared: {len(shared)}, distinct pages cited: {len({r['Description source'] for r in possible})}"
    )
    lines.append("remaining review:")
    lines += [f"    {kind}: {n}" for kind, n in sorted(Counter(r["Remaining review"] for r in rows).items())]
    return lines


def read(tx: Any) -> tuple[ReleaseBundle, dict[str, Any], dict[str, Any], list[str]]:
    """The serving bundle the current releases give, the mapping and knowledge releases, and their names."""
    bundle, parts, problems = _assemble(tx)
    mapping, knowledge = publishing.current(tx, PublishedMapping), publishing.current(tx, PublishedKnowledge)
    if bundle is None or mapping is None or knowledge is None:
        raise SystemExit("the current releases give no serving bundle: " + "; ".join(problems or ["no knowledge"]))
    names = [f"{name}: {part['release_id'] if 'release_id' in part else part.get('set_id')}"
             for name, part in parts.items() if isinstance(part, dict) and ("release_id" in part or "set_id" in part)]  # fmt: skip
    return bundle, mapping.content, knowledge.content, names


def main() -> int:
    from .container import ordering_model
    from .db import Database
    from .settings import get_settings

    parser = argparse.ArgumentParser(description="How each condition of the current releases is covered (E2E1g2).")
    parser.add_argument("--out", type=Path, default=DEFAULT_PATH, help="where to write the rows (outside Git)")
    args = parser.parse_args()
    settings = get_settings()
    url = settings.migration_database_url or settings.database_url
    if not url:
        raise SystemExit("MIGRATION_DATABASE_URL or DATABASE_URL is required")
    db = Database(url)
    model = ordering_model(settings, db)  # None unless ORDERING_MODEL_PATH names the model file
    with db.transaction(None) as tx:
        bundle, mapping, knowledge, releases = read(tx)
    rows = audit(bundle, mapping, knowledge, model, datetime.now(UTC))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8-sig", newline="") as out:  # with a BOM, so a spreadsheet reads it right
        writer = csv.DictWriter(out, fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        writer.writeheader()
        writer.writerows(rows)
    for line in [*releases, *totals(rows, model)]:
        print(line)
    print(f"written to {args.out}; nothing was changed and nothing was sent")
    return 0


CITATION = "Description citation"


def _shown(name: str, source: str, url: str | None, why_not: str, cased: bool = False) -> dict[str, str]:
    """Milestone 5 (the owner's audit of 2026-12-28): what a person reads of a condition, what is missing, what review
    remains."""
    title = page_title(url)
    if not url:
        citation = "no link" if not why_not else ""
    elif title and "(disambiguation)" in title:
        citation = "a disambiguation page, not a specific page"
    else:
        citation = "a specific page"
    missing = why_not or ("the citation is not a specific page" if citation != "a specific page" else "")
    if why_not == "no reviewed description":
        remaining = "a sourced description to be prepared and reviewed before it can be shown"
    elif why_not:
        remaining = f"links to at least {MIN_DETAILS} symptoms to be reviewed before it can be shown"
    else:
        remaining = "description approved with its whole list at once (E102), not yet reviewed one by one"
        if cased:
            remaining += "; a plain-language expansion of its name prepared, pending review"
        if missing:
            remaining += "; a specific page to be cited"
    return {"Name shown": name, "Description source shown": source, CITATION: citation,
            "Missing information": missing, "Remaining review": remaining}  # fmt: skip


SPECIFIC = "Description source specificity"


def _specificity(rows: list[dict[str, str]]) -> None:
    """The owner's audit of 2026-12-28: a page cited for a description is condition-specific when no other condition cites
    it and its title is one of the condition's names; otherwise it is a broader page, a page shared with other conditions,
    or a disambiguation page. Decided by words only: every case but the first is to be reviewed, and the first is not
    reviewed either."""
    possible = [r for r in rows if r["Possible explanation"] == "yes"]
    cited = Counter(r["Description source"] for r in possible)
    for r in rows:
        if r["Possible explanation"] != "yes":
            r[SPECIFIC] = ""
            continue
        if r.get("Description") == "":  # E208: withheld; no page is cited
            r[SPECIFIC] = "no description shown"
            continue
        url = r["Description source"]
        title = (page_title(url) or "").lower()
        names = {r["Condition"].lower(), *(n.lower() for n in r["Other names"].split(" | ") if n)}
        names |= {n.split(": ", 1)[-1].lower() for n in r["Names in the sources"].split(" | ") if n}
        if "(disambiguation)" in title:
            r[SPECIFIC] = "a disambiguation page"
        elif cited[url] > 1:
            r[SPECIFIC] = f"a page shared with other conditions ({cited[url]} cite it)"
        elif title in names:
            r[SPECIFIC] = "condition-specific"
        else:
            r[SPECIFIC] = "a broader page"
        if r[SPECIFIC] != "condition-specific":
            r["Remaining review"] += "; whether the source is specific to this condition"


if __name__ == "__main__":
    raise SystemExit(main())
