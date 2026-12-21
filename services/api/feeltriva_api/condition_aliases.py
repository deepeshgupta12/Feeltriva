"""Other names of conditions, proposed with their evidence and decided by a reviewer (E2E1g3c2; E176).

An other name ("acute HIV infection" for "hiv (initial infection)") is proposed with the passage that supports it and
its citation, and stays pending until a reviewer decides; it is approved only with its clinical implication stated.
Its one use is to find passages in outside sources (`feeltriva_ingestion.medlineplus_evidence`): it is never shown to
anyone, never merges two conditions and never gives one condition anything of another. The owner reviews terminology
and evidence for engineering purposes; medical equivalence and clinically consequential names need a qualified
clinician's approval before any patient-facing use (the owner, 2026-12-21), which none has.

    uv run python -m feeltriva_api.condition_aliases [--status pending] [--q words]
    uv run python -m feeltriva_api.condition_aliases --propose DISEASE_ID --alias "..." --relation exact_synonym \\
        --source "MedlinePlus 2026-12-19" --url URL --passage "..." --by NAME
    uv run python -m feeltriva_api.condition_aliases --approve ID --reviewer NAME --note "..." [--implication "..."]
    uv run python -m feeltriva_api.condition_aliases --reject ID --reviewer NAME --note "..."
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from typing import Any

from sqlalchemy import select

from .auth import Principal
from .db import Database
from .errors import ApiError
from .models import ConditionAlias, Disease
from .review import _GUARDS, _TARGETS, decide_in

RELATIONS = {
    "exact_synonym": "is another name for",
    "abbreviation": "is an abbreviation of",
    "narrower": "names a narrower form of",
    "broader": "names a broader form of",
    "related": "is a related name of",
}


def _needs_implication(tx: Any, target: ConditionAlias, status: str, principal: Principal) -> None:
    if status == "approved" and not (target.clinical_implication or "").strip():
        raise ApiError(422, "clinical_implication_required", "An other name is approved only with its clinical implication.")  # fmt: skip


_TARGETS["condition_alias"] = (ConditionAlias, "alias_id")
_GUARDS["condition_alias"] = _needs_implication


def alias_id(disease_id: str, alias: str) -> str:
    return "ali_" + hashlib.sha256(f"{disease_id}|{alias.strip().lower()}".encode()).hexdigest()[:20]


def propose(db: Database, disease_id: str, alias: str, relation: str, evidence: dict[str, str], by: str) -> str | None:
    """Store a proposal, pending, with the owner's role; None when the condition has it already (its decision stays)."""
    if relation not in RELATIONS:
        raise ValueError(f"relation must be one of {', '.join(RELATIONS)}")
    if not all((evidence.get("passage") or "").strip() and (evidence.get(k) or "").strip() for k in ("source", "url")):
        raise ValueError("an other name is proposed with its evidence: a source, an address and the passage")
    with db.transaction(None, role="migration") as tx:
        disease = tx.get(Disease, disease_id)
        if disease is None:
            raise ValueError(f"no condition {disease_id}")
        aid = alias_id(disease_id, alias)
        if tx.get(ConditionAlias, aid) is not None:
            return None
        tx.add(ConditionAlias(alias_id=aid, disease_id=disease_id, original_name=disease.preferred_name,
                              alias=alias.strip(), relation=relation, evidence=[evidence], proposed_by=by,
                              status="pending"))  # fmt: skip
    return aid


def decide(
    db: Database, principal: Principal, aid: str, status: str, note: str, implication: str | None = None
) -> dict[str, Any]:
    """Approve or reject one other name, with the reviewer's note; a clinical implication given is stored first."""
    with db.transaction(principal.subject, role="reviewer") as tx:
        row = tx.get(ConditionAlias, aid)
        if row is not None and implication and implication.strip():
            row.clinical_implication = implication.strip()
        return decide_in(tx, principal, "condition_alias", aid, note, status)


def listed(db: Database, principal: Principal, status: str | None = None, q: str | None = None) -> list[dict[str, Any]]:
    with db.transaction(principal.subject, role="reviewer") as tx:
        rows = tx.scalars(select(ConditionAlias)).all()
        return sorted(
            (
                {"id": r.alias_id, "says": f'"{r.alias}" {RELATIONS[r.relation]} {r.original_name}', "status": r.status,
                 "evidence": r.evidence, "clinical_implication": r.clinical_implication, "proposed_by": r.proposed_by}
                for r in rows
                if (status is None or r.status == status)
                and (not q or q.lower() in f"{r.alias} {r.original_name}".lower())
            ),
            key=lambda r: r["says"],
        )  # fmt: skip


def approved(db: Database) -> dict[str, list[str]]:
    """The approved other names by condition, for finding evidence (read with the owner's role)."""
    with db.transaction(None, role="migration") as tx:
        found: dict[str, list[str]] = {}
        for r in tx.scalars(select(ConditionAlias).where(ConditionAlias.status == "approved")):
            found.setdefault(r.disease_id, []).append(r.alias)
        return found


def main() -> int:
    from .settings import get_settings

    parser = argparse.ArgumentParser(prog="feeltriva_api.condition_aliases")
    parser.add_argument("--status", default="pending", help="which to list: pending, approved, rejected or all")
    parser.add_argument("--q", help="list only those that name these words")
    parser.add_argument("--propose", metavar="DISEASE_ID", help="propose an other name for this condition")
    parser.add_argument("--alias", help="the other name")
    parser.add_argument("--relation", default="exact_synonym", choices=list(RELATIONS))
    parser.add_argument("--source", help="the source of the evidence, with its version")
    parser.add_argument("--url", help="the address of the passage")
    parser.add_argument("--passage", help="the exact passage")
    parser.add_argument("--by", help="who proposes it")
    parser.add_argument("--approve", metavar="ID")
    parser.add_argument("--reject", metavar="ID")
    parser.add_argument("--reviewer")
    parser.add_argument("--note")
    parser.add_argument("--implication", help="the clinical implication, stored with an approval")
    args = parser.parse_args()
    settings = get_settings()
    if args.propose:
        if not (args.alias and args.by):
            print("--propose needs --alias, --source, --url, --passage and --by")
            return 2
        owner = Database(settings.migration_database_url or settings.database_url)
        evidence = {"source": args.source or "", "url": args.url or "", "passage": args.passage or ""}
        try:
            aid = propose(owner, args.propose, args.alias, args.relation, evidence, args.by)
        except ValueError as error:
            print(f"refused: {error}")
            return 1
        print(f"proposed, pending: {aid}" if aid else "already proposed: nothing was changed")
        return 0
    db = Database(settings.database_url)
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
    print("stored:", dict(sorted(Counter(r["status"] for r in listed(db, who)).items())))
    shown = listed(db, who, None if args.status == "all" else args.status, args.q)
    for r in shown:
        print(f"\n{r['id']}  [{r['status']}]  {r['says']}")
        print(f"    proposed by: {r['proposed_by']}")
        for e in r["evidence"]:
            print(f'    evidence: "{e["passage"]}" ({e["source"]}, {e["url"]})')
        print(f"    clinical implication: {r['clinical_implication'] or 'none stated: give one with --implication'}")
        print("    used for: finding evidence only; never shown, never merges conditions")
    print(f"\n{len(shown)} shown; nothing was changed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
