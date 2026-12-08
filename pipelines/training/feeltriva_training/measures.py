"""M4.5: the measures of a model on one partition. Pure functions: labels and scores in, numbers out.

Conventions. `y` holds label numbers, -1 for a label the model was never shown (it counts as wrong). `scores` are a
model's scores per label, rows summing to one (`None` for a model that names a label without scores: then the
measures that need scores are reported as unavailable, not as zero). Nothing here is a clinical measure, and no
score is a probability of a disease.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

import numpy as np
from sklearn.metrics import balanced_accuracy_score, f1_score

UNAVAILABLE = "unavailable"
SPARSE = 30  # fewer cases than this in a slice: the slice is inconclusive


def top_k(y: np.ndarray, scores: np.ndarray, k: int) -> float:
    best = np.argsort(-scores, axis=1, kind="stable")[:, :k]
    return float((best == y[:, None]).any(1).mean())


def brier(y: np.ndarray, scores: np.ndarray) -> float:
    """Mean over cases of the squared distance between the scores and the right answer (a label not shown to the
    model counts as all scores wrong)."""
    truth = np.zeros_like(scores)
    seen = y >= 0
    truth[np.flatnonzero(seen), y[seen]] = 1.0
    return float(((scores - truth) ** 2).sum(1).mean())


def log_loss(y: np.ndarray, scores: np.ndarray, floor: float = 1e-15) -> float:
    """On cases whose label the model was shown."""
    seen = y >= 0
    if not seen.any():
        return float("nan")
    return float(-np.log(np.clip(scores[np.flatnonzero(seen), y[seen]], floor, 1.0)).mean())


def reliability(y: np.ndarray, scores: np.ndarray, bins: int = 10) -> tuple[float, list[dict[str, float]]]:
    """Expected calibration error of the first choice, and the reliability table it comes from: per bin of the
    top score, the number of cases, the mean top score and how often the first choice was right."""
    top = scores.max(1)
    right = scores.argmax(1) == y
    edges = np.linspace(0.0, 1.0, bins + 1)
    table, error = [], 0.0
    for b in range(bins):
        inside = (top > edges[b]) & (top <= edges[b + 1]) if b else (top >= edges[0]) & (top <= edges[1])
        n = int(inside.sum())
        if n:
            confidence, accuracy = float(top[inside].mean()), float(right[inside].mean())
            error += n / len(y) * abs(confidence - accuracy)
            table.append(
                {
                    "from": float(edges[b]),
                    "to": float(edges[b + 1]),
                    "cases": n,
                    "mean_top_score": confidence,
                    "first_choice_right": accuracy,
                }
            )
    return float(error), table


def temperature(y: np.ndarray, scores: np.ndarray) -> float:
    """The temperature that minimises the log loss of `scores ** (1/T)` renormalised, found on a grid (fitted on
    the calibration partition only)."""
    logs = np.log(np.clip(scores, 1e-15, 1.0))
    best, best_loss = 1.0, float("inf")
    for t in np.exp(np.linspace(np.log(0.25), np.log(8.0), 61)):
        loss = log_loss(y, scaled(logs, float(t)))
        if loss < best_loss:
            best, best_loss = float(t), loss
    return best


def scaled(logs: np.ndarray, t: float) -> np.ndarray:
    z = logs / t
    z -= z.max(1, keepdims=True)
    out: np.ndarray = np.exp(z)
    return out / out.sum(1, keepdims=True)


def risk_coverage(
    y: np.ndarray, scores: np.ndarray, points: Sequence[float] = (1.0, 0.9, 0.8, 0.7, 0.5, 0.3)
) -> list[dict[str, float]]:
    """If the model answered only for the cases where its top score is highest (abstaining on the others): how
    often it would be right, at each share of cases answered."""
    order = np.argsort(-scores.max(1), kind="stable")
    right = (scores.argmax(1) == y)[order]
    rows = []
    for coverage in points:
        n = max(1, int(round(coverage * len(y))))
        rows.append(
            {
                "coverage": float(coverage),
                "cases_answered": n,
                "first_choice_right": float(right[:n].mean()),
                "lowest_top_score_answered": float(scores.max(1)[order][n - 1]),
            }
        )
    return rows


def threshold_for(scores: np.ndarray, coverage: float) -> float:
    """The top score above which `coverage` of the cases fall (chosen on the calibration partition)."""
    return float(np.quantile(scores.max(1), 1.0 - coverage))


def rare_recall(y: np.ndarray, named: np.ndarray, train_counts: np.ndarray, share: float = 0.2) -> dict[str, Any]:
    """Recall over the cases whose label is among the rarest `share` of the labels in training (by count)."""
    if not len(train_counts):
        return {"value": UNAVAILABLE}
    cut = np.quantile(train_counts, share)
    rare = np.flatnonzero(train_counts <= cut)
    inside = np.isin(y, rare)
    if not inside.any():
        return {"value": UNAVAILABLE, "why": "no case of a rare label in this partition"}
    return {
        "value": float((named[inside] == y[inside]).mean()),
        "cases": int(inside.sum()),
        "labels": len(rare),
        "rule": f"labels with at most {int(cut)} training cases (the rarest {int(share * 100)} %)",
    }


def core(y: np.ndarray, named: np.ndarray, scores: np.ndarray | None, train_counts: np.ndarray) -> dict[str, Any]:
    seen = y >= 0
    found: dict[str, Any] = {
        "cases": int(len(y)),
        "labels_not_shown_to_the_model": int((~seen).sum()),
        "top1": float((named == y).mean()),
        "macro_f1": float(f1_score(y, named, labels=sorted(set(y[seen].tolist())), average="macro", zero_division=0)),
        "balanced_accuracy": float(balanced_accuracy_score(y[seen], named[seen])) if seen.any() else UNAVAILABLE,
        "rare_label_recall": rare_recall(y, named, train_counts),
    }
    if scores is None:
        why = "the model names a label without scores"
        found.update({k: UNAVAILABLE for k in ("top3", "top5", "brier", "log_loss", "expected_calibration_error")})
        found["why_unavailable"] = why
    else:
        ece, _ = reliability(y, scores)
        found.update(
            {
                "top3": top_k(y, scores, 3),
                "top5": top_k(y, scores, 5),
                "brier": brier(y, scores),
                "log_loss": log_loss(y, scores),
                "expected_calibration_error": ece,
            }
        )
    return found


def bootstrap(
    groups: np.ndarray, measure: Callable[[np.ndarray], float], rounds: int = 200, seed: int = 42
) -> dict[str, float]:
    """A 95 % interval by resampling whole groups (the M4.3 groups: identical profiles stay together)."""
    unique, inverse = np.unique(groups, return_inverse=True)
    members = [np.flatnonzero(inverse == g) for g in range(len(unique))] if len(unique) < 5000 else None
    rng = np.random.default_rng(seed)
    values = []
    for _ in range(rounds):
        drawn = rng.integers(0, len(unique), len(unique))
        if members is not None:
            rows = np.concatenate([members[g] for g in drawn])
        else:
            weight = np.bincount(drawn, minlength=len(unique))[inverse]
            rows = np.repeat(np.arange(len(groups)), weight)
        values.append(measure(rows))
    low, high = np.percentile(values, [2.5, 97.5])
    return {"low": float(low), "high": float(high), "rounds": rounds, "groups": int(len(unique))}


def by_slice(y: np.ndarray, named: np.ndarray, slices: dict[str, np.ndarray]) -> dict[str, Any]:
    """First-choice accuracy per slice; fewer than SPARSE cases is inconclusive."""
    out: dict[str, Any] = {}
    for name, inside in slices.items():
        n = int(inside.sum())
        out[name] = {"cases": n, "top1": float((named[inside] == y[inside]).mean()) if n else UNAVAILABLE}
        if n < SPARSE:
            out[name]["inconclusive"] = True
    return out
