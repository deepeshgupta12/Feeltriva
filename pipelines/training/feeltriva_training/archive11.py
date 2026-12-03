"""M4.2: why the supplied baseline on archive 11 does better with fewer columns and worse with more cases.

The baseline (a Bernoulli Naive Bayes, `experiments/audit_and_baseline.py`, reproduced in M4.1) is right for
15.71 % of the test cases, where always naming the most common label is right for 20.56 %. Its accuracy rises
when columns are hidden and falls as it is given more training cases. This command measures why, on the same
rows and the same split:

1. Hiding columns, and fewer training cases, both weaken what the columns contribute, so that the prior (how
   common each label is) weighs more, and the prior's best guess is the most common label. The share of cases
   the model gives to the most common label is measured with the accuracy.
2. Whether the columns carry information about the labels at all: a plain logistic regression on the same
   split, and the baseline trained on labels shuffled at random.
3. Whether the labels sit where the same condition names sit in other sources: each label's pattern over the
   columns archive 11 shares with archives 12 and 16 is compared with every label's pattern there. Archives 12
   and 16, compared with each other on the same columns, are the control.

    uv run python -m feeltriva_training.archive11            # needs archives 11, 12 and 16 in data/raw; about 2 minutes

It writes `data/derived/m4_2/archive11.json` (outside Git). Counts and shares only; no case row is written.
Nothing here is a clinical result.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import sys
import zipfile
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

REPOSITORY = Path(__file__).resolve().parents[3]
OUTPUT = REPOSITORY / "data" / "derived" / "m4_2" / "archive11.json"
OTHERS = {"archive 12": ("archive(12).zip", "data.csv"), "archive 16": ("archive(16).zip", None)}
FRACTIONS = (1.0, 0.75, 0.5, 0.25, 0.0)
SIZES = (0.1, 0.25, 0.5, 1.0)
MIN_ROWS = 30  # a label needs this many rows in both sources for its pattern to be compared
SEED = 42


@dataclass
class Cases:
    labels: list[str]
    y: np.ndarray
    X: np.ndarray  # 0/1
    headers: list[str]  # the column headings, without the label's


def term(heading: str) -> str:
    """A column heading as a term that can be compared across sources (as the handoff's crosswalk does, and
    also without archive 11's trailing 'symptom' and 'rare')."""
    value = re.sub(r"^(rare_symptom_|symptom_)", "", heading)
    value = " ".join(value.replace("_", " ").casefold().split())
    return re.sub(r"( symptom| rare)+$", "", value)


def label_name(label: str) -> str:
    return " ".join(label.replace("_", " ").casefold().split())


def _member(archive: Path, member: str | None) -> str:
    if member:
        return member
    with zipfile.ZipFile(archive) as z:
        files = [info for info in z.infolist() if info.filename.endswith(".csv")]
    # The larger file is the case matrix (archive 16 also holds a file of descriptions).
    return max(files, key=lambda info: info.file_size).filename


def read_archive11(archive: Path) -> Cases:
    with zipfile.ZipFile(archive) as z, z.open(_member(archive, None)) as raw:
        reader = csv.reader(io.TextIOWrapper(raw, encoding="utf-8-sig"))
        headers = next(reader)
        rows = sorted({tuple(row) for row in reader if len(row) == len(headers)})  # exact duplicates once, as supplied
    labels = sorted({row[0] for row in rows})
    index = {name: i for i, name in enumerate(labels)}
    X = np.asarray([[int(v) for v in row[1:]] for row in rows], dtype=np.float64)
    if not set(np.unique(X)) <= {0.0, 1.0}:
        raise ValueError("archive 11 holds a value other than 0 and 1")
    return Cases(labels, np.asarray([index[row[0]] for row in rows]), X, list(headers[1:]))


def supplied_split(X: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The supplied script's split: the first 8 hex digits of the SHA-256 of the row's values, mod 100."""
    part = np.asarray([int(hashlib.sha256(bytes(int(v) for v in row)).hexdigest()[:8], 16) % 100 for row in X])
    return np.where(part < 70)[0], np.where((part >= 70) & (part < 85))[0], np.where(part >= 85)[0]


def fit_naive_bayes(X: np.ndarray, y: np.ndarray, classes: int, ids: np.ndarray) -> tuple[np.ndarray, ...]:
    """As the supplied script fits it: alpha 1, smoothed priors. The last item is the count per label."""
    counts = np.bincount(y[ids], minlength=classes).astype(float)
    present = np.array([X[ids][y[ids] == c].sum(0) for c in range(classes)])
    p = (present + 1) / (counts[:, None] + 2)
    return np.log(p), np.log1p(-p), np.log((counts + 1) / (len(ids) + classes)), counts


def naive_bayes_scores(model: tuple[np.ndarray, ...], X: np.ndarray, mask: np.ndarray | None = None) -> np.ndarray:
    positive, negative, prior = model[0], model[1], model[2]
    seen = np.ones_like(X) if mask is None else mask
    scores: np.ndarray = (X * seen) @ positive.T + ((1 - X) * seen) @ negative.T + prior
    return scores


def fit_logistic(
    X: np.ndarray, y: np.ndarray, classes: int, ids: np.ndarray, rounds: int = 300, step: float = 0.5
) -> tuple[np.ndarray, np.ndarray]:
    """Multinomial logistic regression, whole-batch gradient steps, a small L2 penalty. Deterministic."""
    Xs, onehot = X[ids], np.eye(classes)[y[ids]]
    weights = np.zeros((X.shape[1], classes))
    bias = np.log((np.bincount(y[ids], minlength=classes) + 1) / (len(ids) + classes))
    for _ in range(rounds):
        score = Xs @ weights + bias
        score -= score.max(1, keepdims=True)
        p = np.exp(score)
        p /= p.sum(1, keepdims=True)
        gradient = (p - onehot) / len(ids)
        weights -= step * (Xs.T @ gradient + 1e-4 * weights)
        bias -= step * gradient.sum(0)
    return weights, bias


def most_frequent_columns(cases: Cases, labels: int = 3, columns: int = 6) -> dict[str, list[list[Any]]]:
    """For the most common labels: the columns most often 1 in their rows, with that share."""
    counts = np.bincount(cases.y, minlength=len(cases.labels))
    found = {}
    for label in np.argsort(-counts, kind="stable")[:labels]:
        share = cases.X[cases.y == label].mean(0)
        top = np.argsort(-share, kind="stable")[:columns]
        found[cases.labels[label]] = [[cases.headers[j], round(float(share[j]), 3)] for j in top]
    return found


def towards_the_prior(cases: Cases, train: np.ndarray, test: np.ndarray, seed: int = SEED) -> list[dict[str, float]]:
    """Accuracy, and how often the most common label is named, as columns are hidden at random."""
    X, y, k = cases.X, cases.y, len(cases.labels)
    model = fit_naive_bayes(X, y, k, train)
    common = int(np.argmax(model[3]))
    rng = np.random.default_rng(seed)
    found = []
    for fraction in FRACTIONS:
        mask = (rng.random((len(test), X.shape[1])) < fraction).astype(float)
        named = naive_bayes_scores(model, X[test], mask).argmax(1)
        found.append(
            {
                "columns_seen": fraction,
                "accuracy": float((named == y[test]).mean()),
                "named_the_most_common_label": float((named == common).mean()),
            }
        )
    return found


def by_training_size(
    cases: Cases, train: np.ndarray, validation: np.ndarray, seed: int = SEED
) -> list[dict[str, float]]:
    """The baseline and a logistic regression trained on more and more cases, measured on the validation split."""
    X, y, k = cases.X, cases.y, len(cases.labels)
    common = int(np.argmax(np.bincount(y[train], minlength=k)))
    rng = np.random.default_rng(seed)
    found = []
    for size in SIZES:
        ids = train if size == 1.0 else rng.choice(train, int(len(train) * size), replace=False)
        named = naive_bayes_scores(fit_naive_bayes(X, y, k, ids), X[validation]).argmax(1)
        weights, bias = fit_logistic(X, y, k, ids)
        regression = (X[validation] @ weights + bias).argmax(1)
        found.append(
            {
                "training_cases": int(len(ids)),
                "baseline_accuracy": float((named == y[validation]).mean()),
                "baseline_named_the_most_common_label": float((named == common).mean()),
                "logistic_regression_accuracy": float((regression == y[validation]).mean()),
            }
        )
    return found


def shuffled_labels(
    cases: Cases, train: np.ndarray, test: np.ndarray, seeds: tuple[int, ...] = (1, 2, 3)
) -> list[float]:
    """The baseline trained on the training labels in a random order: what it does with no link to the columns."""
    found = []
    for seed in seeds:
        y = cases.y.copy()
        y[train] = np.random.default_rng(seed).permutation(y[train])
        model = fit_naive_bayes(cases.X, y, len(cases.labels), train)
        found.append(float((naive_bayes_scores(model, cases.X[test]).argmax(1) == cases.y[test]).mean()))
    return found


Profiles = tuple[dict[str, dict[str, float]], Counter[str], set[str]]


def label_profiles(archive: Path, member: str | None = None) -> Profiles:
    """For each label: the share of its rows with each column term present. A term made of repeated headings
    counts as present when any of them is 1."""
    shares: dict[str, Counter[str]] = defaultdict(Counter)
    rows: Counter[str] = Counter()
    with zipfile.ZipFile(archive) as z, z.open(_member(archive, member)) as raw:
        reader = csv.reader(io.TextIOWrapper(raw, encoding="utf-8-sig"))
        headers = next(reader)
        at = next(i for i, h in enumerate(headers) if h.lower() in ("disease", "diseases"))
        terms: dict[str, list[int]] = defaultdict(list)
        for i, heading in enumerate(headers):
            if i != at:
                terms[term(heading)].append(i)
        for row in reader:
            if len(row) != len(headers):
                continue
            name = label_name(row[at])
            rows[name] += 1
            shares[name].update(t for t, cols in terms.items() if any(row[i] == "1" for i in cols))
    return {name: {t: shares[name][t] / rows[name] for t in terms} for name in rows}, rows, set(terms)


def name_matches(a: Profiles, b: Profiles, terms: set[str], min_rows: int = MIN_ROWS) -> list[dict[str, Any]]:
    """For each label of source a that source b has too: is b's pattern for the same name the closest to a's,
    over the given terms? Patterns are compared by correlation."""
    (pa, na, _), (pb, nb, _) = a, b
    shared = sorted(terms)
    candidates = sorted(name for name in pb if nb[name] >= min_rows)

    def unit(values: list[float]) -> np.ndarray:
        v = np.asarray(values, dtype=float)
        v = v - v.mean()
        result: np.ndarray = v / (np.linalg.norm(v) + 1e-12)
        return result

    matrix = np.array([unit([pb[name][t] for t in shared]) for name in candidates])
    found = []
    for name in sorted(n for n in set(pa) & set(pb) if na[n] >= min_rows and nb[n] >= min_rows):
        similar = matrix @ unit([pa[name][t] for t in shared])
        order = [candidates[i] for i in np.argsort(-similar, kind="stable")]
        found.append(
            {
                "name": name,
                "rank_of_the_same_name": order.index(name) + 1,
                "similarity_to_the_same_name": round(float(similar[candidates.index(name)]), 4),
                "closest": order[0],
                "of": len(candidates),
            }
        )
    return found


def summary(matches: list[dict[str, Any]]) -> dict[str, Any]:
    ranks = [m["rank_of_the_same_name"] for m in matches]
    similarity = [m["similarity_to_the_same_name"] for m in matches]
    return {
        "names": len(matches),
        "same_name_closest": sum(1 for r in ranks if r == 1),
        "median_rank_of_the_same_name": float(np.median(ranks)) if ranks else None,
        "lowest_similarity_to_the_same_name": min(similarity, default=None),
        "highest_similarity_to_the_same_name": max(similarity, default=None),
        "matches": matches,
    }


def investigate(sources: Path) -> dict[str, Any]:
    cases = read_archive11(sources / "archive(11).zip")
    train, validation, test = supplied_split(cases.X)
    k = len(cases.labels)
    model = fit_naive_bayes(cases.X, cases.y, k, train)
    weights, bias = fit_logistic(cases.X, cases.y, k, train)
    common = int(np.argmax(model[3]))
    profiles = {"archive 11": label_profiles(sources / "archive(11).zip")}
    for name, (file, member) in OTHERS.items():
        profiles[name] = label_profiles(sources / file, member)
    in_all = profiles["archive 11"][2] & profiles["archive 12"][2] & profiles["archive 16"][2]

    def compared(a: str, b: str) -> dict[str, Any]:
        return summary(name_matches(profiles[a], profiles[b], in_all))

    return {
        "what": "M4.2: the two anomalies of the supplied archive-11 baseline, measured",
        "cases": {"rows": int(len(cases.y)), "labels": k, "columns": int(cases.X.shape[1])},
        "split": {"train": int(len(train)), "validation": int(len(validation)), "test": int(len(test))},
        "test_accuracy": {
            "baseline": float((naive_bayes_scores(model, cases.X[test]).argmax(1) == cases.y[test]).mean()),
            "always_the_most_common_label": float((cases.y[test] == common).mean()),
            "logistic_regression": float(((cases.X[test] @ weights + bias).argmax(1) == cases.y[test]).mean()),
            "baseline_trained_on_shuffled_labels": shuffled_labels(cases, train, test),
        },
        "most_frequent_columns": most_frequent_columns(cases),
        "columns_hidden": towards_the_prior(cases, train, test),
        "training_size": by_training_size(cases, train, validation),
        "same_names_elsewhere": {
            "columns_compared": len(in_all),
            "archive 11 against archive 16": compared("archive 11", "archive 16"),
            "archive 11 against archive 12": compared("archive 11", "archive 12"),
            "control: archive 12 against archive 16": compared("archive 12", "archive 16"),
            "control, only the names archive 11 has": summary(
                [
                    m
                    for m in name_matches(profiles["archive 12"], profiles["archive 16"], in_all)
                    if m["name"] in profiles["archive 11"][0]
                ]
            ),
        },
        "clinical_validation": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(prog="feeltriva_training.archive11")
    parser.add_argument("--sources", type=Path, default=REPOSITORY / "data" / "raw")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    needed = ("archive(11).zip", "archive(12).zip", "archive(16).zip")
    missing = [file for file in needed if not (args.sources / file).is_file()]
    if missing:
        print(f"not run: {', '.join(missing)} not in {args.sources}", file=sys.stderr)
        return 2
    found = investigate(args.sources)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(found, indent=2) + "\n")
    accuracy = found["test_accuracy"]
    shuffled = ", ".join(f"{v:.4f}" for v in accuracy["baseline_trained_on_shuffled_labels"])
    print(
        f"test: baseline {accuracy['baseline']:.4f}, the most common label "
        f"{accuracy['always_the_most_common_label']:.4f}, logistic regression "
        f"{accuracy['logistic_regression']:.4f}, baseline on shuffled labels {shuffled}"
    )
    for row in found["columns_hidden"]:
        print(
            f"  columns seen {row['columns_seen']:.2f}: accuracy {row['accuracy']:.4f}, "
            f"named the most common label {row['named_the_most_common_label']:.3f}"
        )
    for row in found["training_size"]:
        print(
            f"  {row['training_cases']:>6} training cases: baseline {row['baseline_accuracy']:.4f} "
            f"(named the most common label {row['baseline_named_the_most_common_label']:.3f}), "
            f"logistic regression {row['logistic_regression_accuracy']:.4f}"
        )
    same = found["same_names_elsewhere"]
    print(f"same names elsewhere, over the {same['columns_compared']} columns all three share:")
    for pair in (
        "archive 11 against archive 16",
        "archive 11 against archive 12",
        "control: archive 12 against archive 16",
        "control, only the names archive 11 has",
    ):
        s = same[pair]
        print(
            f"  {pair}: the same name is the closest for {s['same_name_closest']} of {s['names']}; "
            f"median rank {s['median_rank_of_the_same_name']}; similarity to the same name "
            f"{s['lowest_similarity_to_the_same_name']} to {s['highest_similarity_to_the_same_name']}"
        )
    print(f"written: {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
