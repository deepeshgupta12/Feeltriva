"""Proposed typed relationships between conditions, each with its evidence, stored pending (E2E1g3a; E172 (3), E174).

Two kinds of proposal, both offline:

- **The owner's pairs** (the owner's table of 2026-12-16), with the owner's recommendation as evidence and, where the
  owner gave one, the owner's reason as the clinical implication. Where the table named no type, the type is the
  assistant's reading, which the owner chose to propose (E174); the reviewer decides it.
- **MONDO's hierarchy**: when the MONDO term one condition is linked to stands under the term another is linked to,
  the first is proposed as a subtype of the second. Only links that match a condition's own name exactly (a MONDO label
  or exact synonym, links already approved) are read: a looser link would make, for example, every infection a
  subtype of "yeast infection". No clinical implication is written for these: the reviewer states it.

Where MONDO also relates one of the owner's pairs, through any approved link, that is added to the pair's evidence,
naming the MONDO terms, so that a loose link shows. A stored row keeps whatever a reviewer decided; a second run adds
only what is new. Nothing is sent anywhere: `mondo.owl` is the registered file in `data/raw`.

    uv run python -m feeltriva_ingestion.condition_relationships
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

from feeltriva_api import publishing
from feeltriva_api.db import Database
from feeltriva_api.models import ConditionRelationship, PublishedMapping, TerminologyLink
from sqlalchemy import select

from .archives import RAW_DIR, ROOT

OWNER = "the owner's table of 2026-12-16"
OWNER_TYPE_READ = OWNER + "; the type is the assistant's reading, for the reviewer to decide (E174)"
EXACT = ("exact_label", "exact_synonym")
# The owner's pairs: left, relation, right, the owner's recommendation, the owner's reason (the clinical implication)
# or None, and whether the type is the assistant's reading. "Bronchospasm" and "acute asthma exacerbation" are one
# condition in the data, so the owner's two rows for them are one pair.
OWNER_PAIRS: tuple[tuple[str, str, str, str, str | None, bool], ...] = (
    ("spontaneous pneumothorax", "subtype_of", "pneumothorax", "Parent-child relationship", None, False),
    ("possible nstemi / stemi", "subtype_of", "myocardial infarction", "Preserve suspected status and subtype", None, True),
    ("unstable angina", "subtype_of", "angina", "Keep separate with emergency handling",
     "Unstable angina is a medical emergency. A generic angina description could understate its urgency. "
     "(The owner, citing the American Heart Association.)", True),
    ("stable angina", "subtype_of", "angina", "Parent-child relationship", None, False),
    ("viral pharyngitis", "subtype_of", "pharyngitis", "Parent-child relationship", None, False),
    ("urti", "broader_than", "common cold", "Reject direct mapping",
     "URTI encompasses multiple conditions, including the common cold and sinusitis. (The owner, citing the NHS.)",
     False),
    ("acute laryngitis", "subtype_of", "laryngitis", "Parent-child relationship", None, False),
    ("acute copd exacerbation / infection", "exacerbation_of", "chronic obstructive pulmonary disease",
     "Preserve acute exacerbation separately", None, False),
    ("bronchiolitis", "exact_synonym", "acute bronchiolitis", "Verify exact clinical equivalence", None, True),
    ("bronchospasm / acute asthma exacerbation", "exacerbation_of", "asthma",
     "Bronchospasm: reject direct mapping. Acute asthma exacerbation: preserve acute exacerbation separately",
     "Bronchospasm can occur for several reasons beyond asthma. (The owner, citing the Cleveland Clinic.)", True),
    ("pulmonary neoplasm", "broader_than", "lung cancer", "Reject direct mapping",
     "Neoplasms can be benign or malignant. Automatically mapping them to cancer could unnecessarily alarm users. "
     "(The owner, citing the NCI.)", True),
    ("pancreatic neoplasm", "broader_than", "pancreatic cancer", "Reject direct mapping",
     "Neoplasms can be benign or malignant. Automatically mapping them to cancer could unnecessarily alarm users. "
     "(The owner, citing the NCI.)", True),
    ("hiv (initial infection)", "stage_of", "hiv/aids", "Preserve infection stage separately",
     "Acute HIV infection and AIDS represent different stages of HIV infection. (The owner, citing HIV.gov.)", False),
    ("allergic sinusitis", "subtype_of", "sinusitis", "Validate terminology before linking", None, True),
)  # fmt: skip


def relationship_id(left: str, relation: str, right: str) -> str:
    return "rel_" + hashlib.sha256(f"{left}|{relation}|{right}".encode()).hexdigest()[:20]


def _above(code: str, terms: dict[str, tuple[str, tuple[str, ...]]]) -> dict[str, int]:
    """Every term above `code`, with the fewest steps up to it."""
    found: dict[str, int] = {}
    level, steps = [code], 0
    while level:
        steps += 1
        level = [p for c in level for p in (terms[c][1] if c in terms else ()) if p not in found]
        found.update({p: steps for p in level if p not in found})
    return found


def _mondo_says(a: str, b: str, links: dict[str, set[tuple[str, str]]], terms: dict[str, tuple[str, tuple[str, ...]]],
                names: dict[str, str], release: str, exact_only: bool) -> str | None:  # fmt: skip
    """What MONDO says of condition `a` against `b`, through the terms they are linked to; None when nothing."""
    for code_a, how_a in sorted(links.get(a, ())):
        for code_b, how_b in sorted(links.get(b, ())):
            if exact_only and (how_a not in EXACT or how_b not in EXACT):
                continue
            ours = (
                f"our '{names[a]}' is linked to its term '{terms[code_a][0]}', our '{names[b]}' to '{terms[code_b][0]}'"
            )
            if code_a == code_b and not exact_only:
                return f"MONDO {release}: {ours}, the same term"
            steps = _above(code_a, terms).get(code_b)
            if steps:
                return (
                    f"MONDO {release}: {ours}; '{terms[code_a][0]}' stands {steps} level(s) under '{terms[code_b][0]}'"
                )
    return None


def propose(
    names: dict[str, str],
    links: dict[str, set[tuple[str, str]]],
    terms: dict[str, tuple[str, tuple[str, ...]]],
    release: str,
    owner_pairs: tuple[tuple[str, str, str, str, str | None, bool], ...] = OWNER_PAIRS,
) -> tuple[list[dict[str, Any]], list[str]]:
    """The proposals, and the owner's names not found among the conditions. `names`: condition ID -> name; `links`:
    condition ID -> (MONDO code, how it was matched); `terms`: MONDO code -> (label, parents)."""
    by_name = {name.lower(): did for did, name in names.items()}
    proposals, missing, taken = [], [], set()
    for left, relation, right, says, implication, read in owner_pairs:
        if left not in by_name or right not in by_name:
            missing += [n for n in (left, right) if n not in by_name]
            continue
        a, b = by_name[left], by_name[right]
        evidence = [{"by": OWNER, "says": f"The owner: {says}."}]
        for x, y in ((a, b), (b, a)):
            if mondo := _mondo_says(x, y, links, terms, names, release, exact_only=False):
                evidence.append({"by": "MONDO", "says": mondo})
                break
        proposals.append({"left": a, "relation": relation, "right": b, "evidence": evidence,
                          "implication": implication, "by": OWNER_TYPE_READ if read else OWNER})  # fmt: skip
        taken.add(frozenset((a, b)))
    exact = {did: {link for link in found if link[1] in EXACT} for did, found in links.items()}
    for a in sorted(did for did in exact if exact[did] and did in names):
        above = {code: steps for code_a, _ in exact[a] for code, steps in _above(code_a, terms).items()}
        for b in sorted(did for did in exact if did != a and did in names and frozenset((a, did)) not in taken):
            if any(code_b in above for code_b, _ in exact[b]) and not exact[a] & exact[b]:
                mondo = _mondo_says(a, b, links, terms, names, release, exact_only=True) or ""  # found just above
                proposals.append({"left": a, "relation": "subtype_of", "right": b, "implication": None,
                                  "evidence": [{"by": "MONDO", "says": mondo}], "by": f"MONDO {release}"})  # fmt: skip
    return proposals, missing


def store(db: Database, proposals: list[dict[str, Any]], names: dict[str, str]) -> Counter[str]:
    """Add the proposals not stored yet, pending; a stored one keeps its decision."""
    added: Counter[str] = Counter()
    with db.transaction(None, role="migration") as tx:
        stored = set(tx.scalars(select(ConditionRelationship.relationship_id)))
        for p in proposals:
            rid = relationship_id(p["left"], p["relation"], p["right"])
            if rid in stored:
                continue
            tx.add(ConditionRelationship(
                relationship_id=rid, left_id=p["left"], relation=p["relation"], right_id=p["right"],
                left_label=names[p["left"]], right_label=names[p["right"]], evidence=p["evidence"],
                clinical_implication=p["implication"], proposed_by=p["by"], status="pending",
            ))  # fmt: skip
            stored.add(rid)
            added[p["by"].split(";")[0] if p["by"].startswith(OWNER) else "MONDO"] += 1
    return added


def main() -> int:
    from feeltriva_api.settings import get_settings

    from .ontologies import read_vocabulary

    settings = get_settings()
    db = Database(settings.migration_database_url or settings.database_url)
    with db.transaction(None, role="migration") as tx:
        mapping = publishing.current(tx, PublishedMapping)
        if mapping is None:
            raise SystemExit("no mapping release is current")
        redirect = mapping.content.get("redirects") or {}
        names = {d["disease_id"]: d["preferred_name"] for d in mapping.content["diseases"]}
        links: dict[str, set[tuple[str, str]]] = {}
        for link in tx.scalars(select(TerminologyLink).where(TerminologyLink.system == "MONDO",
                                                            TerminologyLink.status == "approved",
                                                            TerminologyLink.disease_id.is_not(None))):  # fmt: skip
            disease = redirect.get(link.disease_id, link.disease_id) or ""
            if disease in names:
                links.setdefault(disease, set()).add((link.code, link.match_method))
    entries = json.loads((ROOT / "specs" / "supplementary_sources.json").read_text(encoding="utf-8"))
    entries = entries["sources"] if isinstance(entries, dict) else entries
    vocabulary = read_vocabulary(Path(RAW_DIR), next(e for e in entries if e.get("name") == "mondo.owl"))
    terms = {code: (t.label, t.parents) for code, t in vocabulary.terms.items()}
    proposals, missing = propose(names, links, terms, vocabulary.version)
    for name in missing:
        print(f"not found among the conditions: {name}")
    print(f"proposed: {Counter(p['by'] if p['by'].startswith('MONDO') else 'the owner' for p in proposals)}")
    print(f"stored now: {dict(store(db, proposals, names))}; nothing was sent")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
