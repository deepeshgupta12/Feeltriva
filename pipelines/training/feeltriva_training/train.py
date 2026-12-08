"""M4.4: the first models, one per source, trained on the split of M4.3 and measured on its validation partition.

    uv run python -m feeltriva_training.train --views data/derived/m4_3/<manifest>        # every eligible source

Four models on the identical split, each source on its own (no pooled model yet):

- `most_common`: always the label most common in training (the comparator every model must beat);
- `nearest_profile`: the label of the training profile that disagrees with the case in the fewest cells known in
  both (cells unknown in either do not count);
- `logistic_regression`: multinomial, L2 penalty (`C=1`), on the features with unknown cells filled with the
  training mean and marked in a column of their own;
- `gradient_boosted_trees`: scikit-learn's histogram gradient boosting, which takes an unknown cell as unknown.

Fitted on the training partition only, measured on the validation partition only. The calibration and test
partitions are not read here: calibration is M4.5's, and the test partition is read once, in M4.5.

Every run is recorded as a JSON file under `data/derived/m4_4/runs/` and a line of `runs.jsonl`: the data hash
(the manifest's identity and the hashes of the three view files), the source, the model and its settings, the
seed, the library versions, what the features were, the time taken, and the validation metrics. The run's
identity is a hash of everything but the time, so the same data, settings and seed give the same identity, and
the command checks that they also gave the same metrics.

No result here is a clinical result, and no score is shown to anyone as a probability of a disease.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
import time
from collections import Counter
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import sklearn
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score, f1_score, log_loss

from . import eligibility
from .features import Design, Imputer, SourceData, describe, load_source

REPOSITORY = Path(__file__).resolve().parents[3]
OUTPUT = REPOSITORY / "data" / "derived" / "m4_4"
SOURCES = ("archive 12", "archive 14", "archive 15", "archive 16")
MODELS = ("most_common", "nearest_profile", "logistic_regression", "gradient_boosted_trees")
SEED = 42
SETTINGS: dict[str, dict[str, Any]] = {
    "most_common": {},
    "nearest_profile": {
        "distance": "cells that disagree among those known in both",
        "ties": "the first of the nearest profiles in the order of their bit patterns (known cells, then cells that are 1)",
        "shared_profile": "its most common training label; on a tie, the label first in alphabetical order",
    },
    "logistic_regression": {"C": 1.0, "l1_ratio": 0.0, "solver": "lbfgs", "max_iter": 300},
    # l2_regularization bounds each leaf's value: without it the fit diverged on archive 15, whose cases are almost
    # perfectly separable (training accuracy fell from 99.7 % to 56 % over the rounds; BUG-047).
    "gradient_boosted_trees": {
        "max_iter": 100,
        "learning_rate": 0.1,
        "max_leaf_nodes": 31,
        "l2_regularization": 1.0,
        "early_stopping": False,
    },
}
CHUNK = 4  # cases compared at once with every training profile, per thread (4 x profiles x bytes, a few times)
# Threads for the nearest profile. The trees (OpenMP) and logistic regression (the math library) use every core by
# themselves. Four threads of four cases hold about as much at once as one thread of sixteen.
THREADS = 4


def data_hash(views: Path) -> str:
    manifest = json.loads((views / "manifest.json").read_text())["manifest_id"]
    digest = hashlib.sha256(manifest.encode())
    for name in ("model_cases.parquet", "model_observations.parquet", "model_columns.parquet"):
        digest.update(hashlib.sha256((views / name).read_bytes()).hexdigest().encode())
    return digest.hexdigest()


def metrics(y: np.ndarray, scores: np.ndarray | None, named: np.ndarray, classes: int) -> dict[str, Any]:
    """Validation measures. A case whose label was not seen in training (-1) counts as wrong everywhere."""
    seen = y >= 0
    found: dict[str, Any] = {
        "cases": int(len(y)),
        "labels_not_seen_in_training": int((~seen).sum()),
        "top1_accuracy": float((named == y).mean()),
        "macro_f1": float(f1_score(y, named, labels=sorted(set(y[seen].tolist())), average="macro", zero_division=0)),
        "balanced_accuracy": float(balanced_accuracy_score(y[seen], named[seen])) if seen.any() else None,
    }
    if scores is not None:
        top3 = np.argsort(-scores, axis=1, kind="stable")[:, :3]
        found["top3_accuracy"] = float((top3 == y[:, None]).any(1).mean())
        # Each row made to sum to exactly one (the models' own sums differ from one in the last digits).
        probabilities = scores[seen] / scores[seen].sum(1, keepdims=True)
        found["log_loss_on_seen_labels"] = (
            float(log_loss(y[seen], probabilities, labels=list(range(classes)))) if seen.any() else None
        )
    return found


def nearest_profile(X_train: np.ndarray, y_train: np.ndarray, X_val: np.ndarray) -> np.ndarray:
    """For each case: the label of the nearest training profile, by the cells known in both.

    A profile is kept as two rows of bits, which cells are known and which are 1, so that archive 15's profiles
    take tens of megabytes and not gigabytes. Two cells disagree when both are known and one is 1 and the other
    not. A profile shared by several training cases names its most common label (on a tie, the label first in
    alphabetical order); profiles that are as near are taken in the order of their bit patterns."""
    known = np.packbits(~np.isnan(X_train), axis=1)
    ones = np.packbits(X_train == 1, axis=1)
    profiles, which = np.unique(np.hstack([known, ones]), axis=0, return_inverse=True)
    del known, ones
    which = which.ravel()
    half = profiles.shape[1] // 2
    P_known, P_one = np.ascontiguousarray(profiles[:, :half]), np.ascontiguousarray(profiles[:, half:])
    del profiles
    # The most common label of each profile, the lowest label number on a tie (labels are in alphabetical order).
    pairs, counts = np.unique(which.astype(np.int64) * (int(y_train.max()) + 1) + y_train, return_counts=True)
    profile_of, label_of = np.divmod(pairs, int(y_train.max()) + 1)
    order = np.lexsort((label_of, -counts, profile_of))
    first = np.r_[True, profile_of[order][1:] != profile_of[order][:-1]]
    labels = np.empty(len(P_known), dtype=np.int64)
    labels[profile_of[order][first]] = label_of[order][first]
    V_known = np.packbits(~np.isnan(X_val), axis=1)
    V_one = np.packbits(X_val == 1, axis=1)
    named = np.empty(len(X_val), dtype=np.int64)

    def block(start: int) -> None:
        # Each block writes only its own rows of `named`; NumPy releases Python's lock while it counts, so the
        # blocks run side by side on several cores, and the result is the same as one after the other.
        vk, vo = V_known[start : start + CHUNK, None, :], V_one[start : start + CHUNK, None, :]
        both = vk & P_known[None, :, :]
        disagree = np.bitwise_count((vo ^ P_one[None, :, :]) & both).sum(axis=2, dtype=np.int32)
        named[start : start + CHUNK] = labels[np.argmin(disagree, axis=1)]

    with ThreadPoolExecutor(max_workers=THREADS) as pool:
        list(pool.map(block, range(0, len(X_val), CHUNK)))
    return named


def train_one(
    data: SourceData,
    model: str,
    seed: int,
    missing: str = "as recorded",
    keep: dict[str, Any] | None = None,
    train_rows: list[int] | None = None,
    settings: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Fit one model on the training rows and measure it on the validation rows. With `keep`, the fitted design,
    imputer and model of logistic regression and the trees are put there, for M4.5 to test without refitting."""
    # `train_rows`: a part of the training rows (learning curves, M4.6); never rows of another partition.
    train = data.rows("train") if train_rows is None else train_rows
    if not set(train) <= set(data.rows("train")):
        raise ValueError("a model is fitted on training rows only")
    validation = data.rows("validation")
    design = Design(missing=missing).fit(data, train)  # type: ignore[arg-type]
    X_train, y_train = design.transform(data, train), design.targets(data, train)
    X_val, y_val = design.transform(data, validation), design.targets(data, validation)
    classes = len(design.labels)
    started = time.perf_counter()
    scores: np.ndarray | None = None
    notes: dict[str, Any] = {}
    if model == "most_common":
        named = np.full(len(y_val), Counter(y_train.tolist()).most_common(1)[0][0])
    elif model == "nearest_profile":
        named = nearest_profile(X_train, y_train, X_val)
    elif model == "logistic_regression":
        imputer = Imputer().fit(X_train)
        X_train = imputer.transform(X_train)  # the unfilled matrix is not kept beside the filled one
        fitted = LogisticRegression(**(settings or SETTINGS[model]), random_state=seed).fit(X_train, y_train)
        del X_train
        if keep is not None:
            keep.update(design=design, imputer=imputer, model=fitted)
        scores = _full(fitted.predict_proba(imputer.transform(X_val)), fitted.classes_, classes)
        named = np.argmax(scores, axis=1)
        limit = (settings or SETTINGS[model])["max_iter"]
        notes = {"iterations": int(np.max(fitted.n_iter_)), "converged": bool(np.max(fitted.n_iter_) < limit)}
    elif model == "gradient_boosted_trees":
        fitted = HistGradientBoostingClassifier(**(settings or SETTINGS[model]), random_state=seed).fit(
            X_train, y_train
        )
        if keep is not None:
            keep.update(design=design, imputer=None, model=fitted)
        scores = _full(fitted.predict_proba(X_val), fitted.classes_, classes)
        named = np.argmax(scores, axis=1)
    else:
        raise ValueError(f"unknown model {model!r}")
    return {
        "features": describe(design),
        "training_cases": len(train),
        "validation_cases": len(validation),
        "seconds": round(time.perf_counter() - started, 1),
        "notes": notes,
        "validation": metrics(y_val, scores, named, classes),
    }


def _full(scores: np.ndarray, present: np.ndarray, classes: int) -> np.ndarray:
    """Scores for every label of the design, also those a model was not shown (zero there)."""
    out = np.zeros((len(scores), classes), dtype=np.float64)
    out[:, present] = scores
    return out


def run(
    views: Path,
    sources: Sequence[str] = SOURCES,
    models: Sequence[str] = MODELS,
    seed: int = SEED,
    output: Path = OUTPUT,
    missing: str = "as recorded",
    say: Callable[[str], None] = print,
    overrides: dict[str, dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """`overrides`: settings of a model to use instead of its defaults, e.g. another `C` for logistic regression,
    chosen among on validation (M4.4). They are part of the run's identity."""
    eligibility.check_training_sources(sources)
    hashed = data_hash(views)
    versions = {
        "python": platform.python_version(),
        "numpy": np.__version__,
        "scikit-learn": sklearn.__version__,
    }
    (output / "runs").mkdir(parents=True, exist_ok=True)
    records = []
    for source in sources:
        data = load_source(views, source)
        for model in models:
            effective: dict[str, Any] = {**SETTINGS[model], **(overrides or {}).get(model, {})}
            identity = {
                "data_hash": hashed,
                "source": source,
                "model": model,
                "settings": effective,
                "missing": missing,
                "seed": seed,
                "versions": versions,
                "fitted_on": "train",
                "measured_on": "validation",
            }
            run_id = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()[:16]
            kept: dict[str, Any] = {}
            result = train_one(data, model, seed, missing, keep=kept, settings=effective)
            record = {"run_id": run_id, **identity, **result, "clinical_validation": False}
            if kept:
                # The fitted model, outside Git like every model file; M4.5 tests it without fitting it again.
                (output / "models").mkdir(parents=True, exist_ok=True)
                joblib.dump({**kept, "run_id": run_id}, output / "models" / f"{run_id}.joblib", compress=3)
                record["model_file"] = f"models/{run_id}.joblib"
            path = output / "runs" / f"{run_id}.json"
            if path.exists():
                earlier = json.loads(path.read_text())
                if earlier["validation"] != record["validation"]:
                    raise RuntimeError(f"run {run_id}: the same data, settings and seed gave other metrics")
                record["repeated"] = True
            path.write_text(json.dumps(record, indent=2) + "\n")
            with (output / "runs.jsonl").open("a") as log:
                log.write(json.dumps(record) + "\n")
            v = record["validation"]
            say(
                f"{source} {model}: top-1 {v['top1_accuracy']:.4f}"
                + (f", top-3 {v['top3_accuracy']:.4f}" if "top3_accuracy" in v else "")
                + f", macro F1 {v['macro_f1']:.4f} ({record['seconds']} s, run {run_id}"
                + (", the same as before" if record.get("repeated") else "")
                + ")"
            )
            records.append(record)
    return records


def main() -> int:
    parser = argparse.ArgumentParser(prog="feeltriva_training.train")
    parser.add_argument("--views", type=Path, required=True, help="a folder written by feeltriva_training.model_views")
    parser.add_argument("--sources", nargs="+", default=list(SOURCES))
    parser.add_argument("--models", nargs="+", default=list(MODELS), choices=MODELS)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--missing", choices=("as recorded", "unknown"), default="as recorded")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--lr-c", type=float, help="logistic regression's C instead of 1 (chosen among on validation)")
    parser.add_argument("--lr-max-iter", type=int, help="logistic regression's iteration limit instead of 300")
    args = parser.parse_args()
    if not (args.views / "manifest.json").is_file():
        print(f"not run: {args.views} is not a folder of model views (no manifest.json)", file=sys.stderr)
        return 2
    lr: dict[str, Any] = {}
    if args.lr_c is not None:
        lr["C"] = args.lr_c
    if args.lr_max_iter is not None:
        lr["max_iter"] = args.lr_max_iter
    overrides = {"logistic_regression": lr} if lr else None
    run(args.views, args.sources, args.models, args.seed, args.output, args.missing, overrides=overrides)
    return 0


if __name__ == "__main__":
    sys.exit(main())
