"""The measures of the evaluations (M5.5): precision and recall, nDCG, percentiles, and extraction scored by item."""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any

PRESENCE = ("present", "absent", "uncertain")


def prf(tp: int, fp: int, fn: int) -> dict[str, float | None]:
    """Precision, recall and F1; None where a share has nothing to be a share of."""
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    if precision is None or recall is None:
        f1 = None
    else:
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"precision": precision, "recall": recall, "f1": f1}


def ndcg_at(ranked: Sequence[bool], *, relevant_in_index: int, k: int) -> float | None:
    """nDCG@k with yes/no relevance: the ideal puts min(relevant, k) right passages first."""
    ideal = sum(1 / math.log2(i + 2) for i in range(min(relevant_in_index, k)))
    if not ideal:
        return None
    return sum(1 / math.log2(i + 2) for i, right in enumerate(ranked[:k]) if right) / ideal


def percentile(values: Sequence[float], q: float) -> float | None:
    """Nearest rank: the smallest value with at least q % of the values at or below it."""
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(math.ceil(q / 100 * len(ordered)), 1) - 1]


def score_extraction(cases: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """Each case has `gold` items (`names` accepted for the item, `presence`, `experiencer`, `time`: whether a time is
    said) and `predicted` observations (`name` of the item chosen or None, the same three). A predicted observation
    matches a gold item when its name is one of the item's names; each is matched at most once. Words matched to no
    item are not counted. Presence, experiencer and time are scored on the matched pairs."""
    tp = fp = fn = 0
    pairs: list[tuple[dict[str, Any], dict[str, Any]]] = []
    for case in cases:
        left = [p for p in case["predicted"] if p["name"] is not None]
        for item in case["gold"]:
            hit = next((p for p in left if p["name"] in item["names"]), None)
            if hit is None:
                fn += 1
            else:
                left.remove(hit)
                pairs.append((item, hit))
                tp += 1
        fp += len(left)

    def per(value_of: str, value: Any) -> dict[str, float | None]:
        both = sum(1 for g, p in pairs if g[value_of] == value and p[value_of] == value)
        said = sum(1 for _, p in pairs if p[value_of] == value)
        meant = sum(1 for g, _ in pairs if g[value_of] == value)
        return prf(both, said - both, meant - both)

    return {
        "items": {"tp": tp, "fp": fp, "fn": fn, **prf(tp, fp, fn)},
        "presence": {value: per("presence", value) for value in PRESENCE},
        "experiencer_accuracy": sum(g["experiencer"] == p["experiencer"] for g, p in pairs) / len(pairs)
        if pairs
        else None,
        "experiencer_other": per("experiencer", "other"),
        "time": per("time", True),
    }
