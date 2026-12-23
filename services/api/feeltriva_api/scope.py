"""The intended use's exclusions as scope rules of the service (milestone 2, E196).

Someone under 18, someone answering for another person, and someone pregnant are excluded from routine assessment
(the owner's decision of 2026-12-23, E194). The service adds these three rules to the rules it serves; they name no
symptom, so they change no question and no urgency rule: urgency screening is checked before scope, and a warning sign
an excluded person describes still gets its urgent message. The wording is a draft pending the owner's approval.
"""

from __future__ import annotations

import json
from pathlib import Path

from feeltriva_clinical import ReleaseBundle
from feeltriva_clinical.bundle import Rule

DRAFT = Path(__file__).parent / "texts" / "scope" / "scope-in-en-draft-1.json"
TEXTS: dict[str, str] = json.loads(DRAFT.read_text(encoding="utf-8"))["texts"]


def _rule(name: str, priority: int, condition: dict) -> Rule:
    return Rule.model_validate({"rule_id": f"scope.{name}", "rule_type": "scope", "priority": priority,
                                "condition_ast": condition, "status": "approved",
                                "action": {"type": "exclude_from_scope", "text": TEXTS[name]}})  # fmt: skip


SCOPE_RULES = (
    _rule(
        "under_18",
        900,
        {
            "op": "or",
            "args": [
                {"op": "compare", "field": "demographics.age_years", "cmp": "lt", "value": 18},
                {"op": "compare", "field": "demographics.under_18", "cmp": "eq", "value": 1},
            ],
        },
    ),  # fmt: skip
    _rule("someone_else", 901, {"op": "compare", "field": "demographics.for_someone_else", "cmp": "eq", "value": 1}),
    _rule("pregnancy", 902, {"op": "compare", "field": "demographics.pregnant", "cmp": "eq", "value": 1}),
)


def with_scope(bundle: ReleaseBundle) -> ReleaseBundle:
    """The bundle with the three scope rules added, unless it already has them."""
    have = {r.rule_id for r in bundle.rules}
    return bundle.model_copy(update={"rules": [*bundle.rules, *(r for r in SCOPE_RULES if r.rule_id not in have)]})


def fields(demographics: dict) -> dict[str, int]:
    """What the scope rules read from the context the person gave: 1 for yes, 0 otherwise."""
    return {"demographics.under_18": int(demographics.get("under_18") is True),
            "demographics.for_someone_else": int(demographics.get("for_someone_else") is True),
            "demographics.pregnant": int(demographics.get("pregnant") == "yes")}  # fmt: skip
