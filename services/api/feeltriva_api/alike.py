"""E200 (the owner's audit of 2026-12-24, P0): a concept the person is shown in exactly the same words as a sign an urgency
rule names is screened as that sign.

The knowledge base holds concepts from several sources; some are shown to the person with the same name and asked with the
same question ("trouble speaking", "Do you have trouble speaking?") while only one of them is named by a rule. The person
cannot tell them apart, so what they say or answer in those words is screened the same way. Only the rules are changed, and
only in the service's memory: each `present` of a sign becomes "the sign or its twin"; the stored rules, the release, the
matching of possible conditions and the question order stay as they are. Which twins are clinically the same concept stays
a reviewer's decision (`docs/review/concept_consistency.md`); this treats as alike only what is already shown alike.
"""

from __future__ import annotations

import re
from typing import Any

from feeltriva_clinical import ReleaseBundle
from feeltriva_clinical.rules import referenced_features


def _shown(text: str) -> str:
    return re.sub(r"[\s_]+", " ", text).strip().lower()


def twins(bundle: ReleaseBundle) -> dict[str, list[str]]:
    """For each sign an escalation rule names, the other concepts shown with the same name or asked with the same
    question, in the bundle's order."""
    signs = {f for r in bundle.rules if r.action.type == "escalate" for f in referenced_features(r.condition_ast)}
    asked: dict[str, set[str]] = {}
    for q in bundle.questions:
        asked.setdefault(q.feature_id, set()).add(_shown(q.wording))
    found: dict[str, list[str]] = {}
    for sign in sorted(signs):
        item = bundle.feature(sign)
        if item is None:
            continue
        same = [f.feature_id for f in bundle.features if f.feature_id != sign and f.feature_id not in signs
                and (_shown(f.preferred_name) == _shown(item.preferred_name)
                     or asked.get(f.feature_id, set()) & asked.get(sign, set()))]  # fmt: skip
        if same:
            found[sign] = same
    return found


def _rewritten(node: dict[str, Any], alike: dict[str, list[str]]) -> dict[str, Any]:
    op = node["op"]
    if op in ("and", "or"):
        return {**node, "args": [_rewritten(arg, alike) for arg in node["args"]]}
    if op == "not":
        return {**node, "arg": _rewritten(node["arg"], alike)}
    if op == "present" and node["feature"] in alike:
        return {"op": "or", "args": [node, *({"op": "present", "feature": f} for f in alike[node["feature"]])]}
    return node  # an absence, a missing detail or a count is left as written: no twin is counted twice


def with_twins(bundle: ReleaseBundle) -> ReleaseBundle:
    """The bundle with each escalation rule's signs also met by their twins."""
    alike = twins(bundle)
    if not alike:
        return bundle
    rules = [r.model_copy(update={"condition_ast": _rewritten(r.condition_ast, alike)}) if r.action.type == "escalate"
             else r for r in bundle.rules]  # fmt: skip
    return bundle.model_copy(update={"rules": rules})
