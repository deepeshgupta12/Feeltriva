"""A model of M4.4 measured on validation cases of which only a few things are known (E2E1f3c1; decision E171).

A person says a handful of things, not the whole case a simulated patient carries. Before the archive-15 model orders
the possible explanations of a person (E2E1f3c2), it is measured on validation cases with only k of what each says kept:
k of its present items and answered questions, chosen at random (an answered question is kept whole or not at all).
Age is kept, as a person gives it; sex stays unknown, because the service never reads the self-described gender (M3.9).
Validation only: the test partition is not read (E141). Nothing is sent anywhere.

    uv run python -m feeltriva_training.few_details --views data/derived/m4_3/<manifest> --run <run_id>
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np

from .evaluate import RUNS, Chosen
from .features import Design, load_source

KEPT = (3, 5, 10)
SAMPLE = 5000
SEED = 42


def keep_only(X: np.ndarray, design: Design, k: int, seed: int) -> np.ndarray:
    """The same cases with only k of what each says kept (present items, answered questions); the rest unknown."""
    rng = np.random.default_rng(seed)
    out = X.copy()
    n_items = len(design.items)
    groups: dict[str, list[int]] = {}
    for j, (question, _) in enumerate(design.answer_columns):
        groups.setdefault(question, []).append(n_items + j)
    first_demographic = n_items + len(design.answer_columns) + int(design.has_age)
    out[:, first_demographic:] = np.nan  # the self-described gender is never read
    for row in out:
        said = [[j] for j in range(n_items) if row[j] == 1.0]
        said += [cols for cols in groups.values() if not np.isnan(row[cols]).all()]
        dropped = rng.permutation(len(said))[k:]
        for d in dropped:
            row[said[d]] = np.nan
        row[:n_items][row[:n_items] != 1.0] = np.nan  # an item not said stays unknown, never "no"
    return out


def measure(views: Path, run_id: str, runs: Path = RUNS, sample: int = SAMPLE, seed: int = SEED) -> dict[str, Any]:
    record = json.loads((runs / "runs" / f"{run_id}.json").read_text())
    data = load_source(views, record["source"])
    chosen = Chosen(record, data, runs)
    rows = data.rows("validation")
    picked = sorted(np.random.default_rng(seed).choice(len(rows), size=min(sample, len(rows)), replace=False))
    rows = [rows[i] for i in picked]
    X, y = chosen.design.transform(data, rows), chosen.design.targets(data, rows)
    found: dict[str, Any] = {
        "run_id": run_id,
        "source": record["source"],
        "cases": len(rows),
        "partition": "validation",
    }
    found["most_common_label_top1"] = float((y == chosen.common).mean())
    for k in (*KEPT, None):
        kept = keep_only(X, chosen.design, k if k is not None else X.shape[1], seed)
        _, scores = chosen.predict(kept)
        assert scores is not None
        order = np.argsort(-scores, axis=1)
        found[f"kept_{k if k is not None else 'all'}"] = {
            "top1": float((order[:, 0] == y).mean()),
            "top3": float((order[:, :3] == y[:, None]).any(axis=1).mean()),
        }
    return found


def main() -> int:
    parser = argparse.ArgumentParser(prog="feeltriva_training.few_details", description=__doc__.split("\n")[0])
    parser.add_argument("--views", type=Path, required=True)
    parser.add_argument("--run", required=True)
    parser.add_argument("--runs", type=Path, default=RUNS)
    args = parser.parse_args()
    found = measure(args.views, args.run, args.runs)
    (args.runs / f"few-details-{args.run}.json").write_text(json.dumps(found, indent=1) + "\n")
    print(json.dumps(found, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
