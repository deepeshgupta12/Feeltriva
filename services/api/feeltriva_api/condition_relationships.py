"""Typed relationships between conditions, decided by a reviewer (E2E1g3a; decisions E172 (3), E174).

The owner's six relations: one condition is the same as, a subtype of, an acute worsening of, a stage of, associated
with, or broader than another. A relationship is proposed with its evidence (`python -m
feeltriva_ingestion.condition_relationships`) and stays pending until a reviewer decides. It is approved only with
its clinical implication stated: the one it was proposed with, or one the reviewer gives.

Nothing reads a relationship to give one condition anything of another: each keeps its own identity, links,
description, urgency, sources and classifier mapping (E172: "a relationship should never automatically grant
permission to inherit a description, urgency level or classifier score").

    uv run python -m feeltriva_api.condition_relationships [--status pending] [--q words]
    uv run python -m feeltriva_api.condition_relationships --approve ID --reviewer NAME --note "..." [--implication "..."]
    uv run python -m feeltriva_api.condition_relationships --reject ID --reviewer NAME --note "..."
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from typing import Any

from sqlalchemy import select

from .auth import Principal
from .db import Database
from .errors import ApiError
from .models import ConditionRelationship, RelationshipEvidence
from .review import _GUARDS, _TARGETS, decide_in

RELATIONS = {
    "exact_synonym": "is the same condition as",
    "subtype_of": "is a subtype of",
    "exacerbation_of": "is an acute worsening of",
    "stage_of": "is a stage of",
    "associated_with": "is associated with",
    "broader_than": "is broader than",
}


def _needs_implication(tx: Any, target: ConditionRelationship, status: str, principal: Principal) -> None:
    if status == "approved" and not (target.clinical_implication or "").strip():
        raise ApiError(422, "clinical_implication_required", "A relationship is approved only with its clinical implication.")  # fmt: skip


_TARGETS["condition_relationship"] = (ConditionRelationship, "relationship_id")
_GUARDS["condition_relationship"] = _needs_implication


def decide(
    db: Database, principal: Principal, relationship_id: str, status: str, note: str, implication: str | None = None
) -> dict[str, Any]:
    """Approve or reject one relationship, with the reviewer's note; a clinical implication given is stored first."""
    with db.transaction(principal.subject, role="reviewer") as tx:
        row = tx.get(ConditionRelationship, relationship_id)
        if row is not None and implication and implication.strip():
            row.clinical_implication = implication.strip()
        return decide_in(tx, principal, "condition_relationship", relationship_id, note, status)


def listed(db: Database, principal: Principal, status: str | None = None, q: str | None = None) -> list[dict[str, Any]]:
    """The relationships, the owner's proposals first, then those an outside source contradicts or leaves ambiguous
    (E175: for priority clinical review), each with what it rests on and its latest outside evidence."""
    with db.transaction(principal.subject, role="reviewer") as tx:
        rows = tx.scalars(select(ConditionRelationship)).all()
        outside: dict[str, RelationshipEvidence] = {}
        for row in tx.scalars(select(RelationshipEvidence).order_by(RelationshipEvidence.checked_at)):
            outside[row.relationship_id] = row  # the latest stays
        found = [
            {
                "id": r.relationship_id,
                "says": f"{r.left_label} {RELATIONS[r.relation]} {r.right_label}",
                "status": r.status,
                "evidence": [e["says"] for e in r.evidence],
                "clinical_implication": r.clinical_implication,
                "proposed_by": r.proposed_by,
                "outside": None
                if (e := outside.get(r.relationship_id)) is None
                else {
                    "source": f"{e.source} {e.source_version}",
                    "status": e.status,
                    "coverage": e.coverage,
                    "changes": e.changes,
                    "passages": [
                        f'{c["stance"]}: "{(c["lead"] + " ") if c["lead"] else ""}{c["passage"]}" ({c["url"]})'
                        for c in e.citations
                        if c["stance"] in ("supports", "contradicts", "connects", "compares")  # compares: E182
                    ],
                },
            }
            for r in rows
            if (status is None or r.status == status)
            and (not q or q.lower() in f"{r.left_label} {r.right_label}".lower())
        ]
    first = ("contradicted", "ambiguous")
    return sorted(
        found,
        key=lambda r: (
            not r["proposed_by"].startswith("the owner"),
            not (r["outside"] and r["outside"]["status"] in first),
            r["says"],
        ),
    )


def main() -> int:
    from .settings import get_settings

    parser = argparse.ArgumentParser(prog="feeltriva_api.condition_relationships")
    parser.add_argument("--status", default="pending", help="which to list: pending, approved, rejected or all")
    parser.add_argument("--q", help="list only those that name these words")
    parser.add_argument("--approve", metavar="ID", help="approve this relationship")
    parser.add_argument("--reject", metavar="ID", help="reject this relationship")
    parser.add_argument("--reviewer", help="the name the decision is recorded under")
    parser.add_argument("--note", help="the reviewer's note, recorded with the decision")
    parser.add_argument("--implication", help="the clinical implication, stored with an approval")
    args = parser.parse_args()
    db = Database(get_settings().database_url)
    if args.approve or args.reject:
        if not args.reviewer or not args.note or (args.approve and args.reject):
            print("one of --approve or --reject, with --reviewer and --note")
            return 2
        who = Principal(subject=f"dev-reviewer:{args.reviewer}", roles=frozenset({"reviewer"}))
        target, status = (args.approve, "approved") if args.approve else (args.reject, "rejected")
        try:
            print(json.dumps(decide(db, who, target, status, args.note, args.implication), indent=2))
        except ApiError as error:
            print(f"refused: {error.message}")
            return 1
        return 0
    who = Principal(subject="dev-reviewer:listing", roles=frozenset({"reviewer"}))
    everything = listed(db, who)
    print("stored:", dict(sorted(Counter(f"{r['status']}" for r in everything).items())))
    shown = listed(db, who, None if args.status == "all" else args.status, args.q)
    for r in shown:
        print(f"\n{r['id']}  [{r['status']}]  {r['says']}")
        print(f"    proposed by: {r['proposed_by']}")
        for says in r["evidence"]:
            print(f"    evidence: {says}")
        print(f"    clinical implication: {r['clinical_implication'] or 'none stated: give one with --implication'}")
        if (o := r["outside"]) is not None:
            print(f"    {o['source']}: {o['status'].replace('_', ' ')} ({o['coverage'].replace('_', ' ')})")
            for passage in o["passages"]:
                print(f"        {passage}")
            if o["changes"]:
                print(f"        {o['changes']}")
    print(f"\n{len(shown)} shown; nothing was changed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
