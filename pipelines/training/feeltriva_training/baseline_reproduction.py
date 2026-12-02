"""M4.1: the supplied baseline, run again in this repository's environment and compared with what was supplied.

The handoff delivered an experiment, `experiments/audit_and_baseline.py`, and its results in
`experiments/results/` and `data_audit/`: an audit of the six source archives and a Bernoulli Naive Bayes
model on archive 11 that does worse than always naming the most common label (15.71 % against 20.56 %). The
model is rejected. What M4.1 establishes is that the numbers are reproducible here, so that M4.2 onwards
start from results this repository has produced itself.

    uv run python -m feeltriva_training.baseline_reproduction            # needs the six archives in data/raw

How it is run. The supplied script is not edited and is not run in place: it writes its results beside
itself, and running it there would overwrite the supplied ones. It is loaded as it is and pointed at a
folder of its own, `data/derived/m4_1_baseline/` (outside Git). Every file it writes there is then compared
with the supplied file of the same name: text and counts exactly, numbers to within a tolerance, because
the last digits of a sum can differ between machines. The comparison is written to `comparison.json` in that
folder and printed; the command ends with an error if anything differs.

Nothing here is a clinical result. The model's "probabilities" are a normalised score of an experiment on
one archive whose zeros are only assumed to mean "absent"; they are never shown to a user.
"""

from __future__ import annotations

import argparse
import csv
import importlib.util
import io
import json
import platform
import sys
from contextlib import redirect_stdout
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

REPOSITORY = Path(__file__).resolve().parents[3]
SUPPLIED_SCRIPT = REPOSITORY / "experiments" / "audit_and_baseline.py"
OUTPUT = REPOSITORY / "data" / "derived" / "m4_1_baseline"
# The files the supplied script writes, where it writes them, relative to the folder it is pointed at.
WRITTEN = (
    "data_audit/audit.json",
    "data_audit/disease_mappings.csv",
    "data_audit/feature_column_mappings.csv",
    "data_audit/disease_overlap.csv",
    "data_audit/disease_candidate_catalog.csv",
    "data_audit/feature_candidate_catalog.csv",
    "experiments/results/metrics.json",
    "experiments/results/classes.json",
    "experiments/results/per_class.csv",
    "experiments/results/confusions.csv",
    "experiments/results/failure_examples.csv",
    "experiments/results/confusion_matrix.npy",
    "experiments/results/baseline_parameters.npz",
)
# How far two numbers may be apart and still be the same number: a difference in the last digits of a sum.
TOLERANCE = 1e-9
# The two numpy files among the supplied results are model files and are kept out of Git, as every model file
# is: a copy of the repository made from Git alone does not have them, and the comparison says so.
NOT_HERE = "the supplied file is not here to compare with (the supplied model files are kept outside Git)"
# What the plan row of M4.1 names, as the handoff states it (docs/02_MEASURED_RESULTS.md).
EXPECTED = {
    "split sizes (train, validation, test)": (70119, 14918, 14963),
    "test top-1 accuracy, per cent": 15.71,
    "test top-3 accuracy, per cent": 39.67,
    "test macro F1": 0.115,
    "test expected calibration error": 0.613,
    "majority comparator on the test split, per cent": 20.56,
    "labels present in the test split, of 46": 39,
}


@dataclass
class Comparison:
    """What the comparison of one run with the supplied results found."""

    same: list[str] = field(default_factory=list)
    different: dict[str, str] = field(default_factory=dict)
    largest_difference: float = 0.0  # between two numbers that were taken as the same

    def note(self, name: str, problem: str | None) -> None:
        if problem is None:
            self.same.append(name)
        else:
            self.different[name] = problem


def _number(text: str) -> float | None:
    try:
        return float(text)
    except ValueError:
        return None


def same_values(mine: Any, theirs: Any, comparison: Comparison, where: str = "") -> str | None:
    """None when two JSON values are the same: structure, text and whole numbers exactly, other numbers to
    within the tolerance. Otherwise where they first differ, and how."""
    if isinstance(mine, bool) or isinstance(theirs, bool) or mine is None or theirs is None:
        return (
            None
            if mine == theirs and type(mine) is type(theirs)
            else f"{where or 'value'}: {mine!r} against {theirs!r}"
        )
    if isinstance(mine, (int, float)) and isinstance(theirs, (int, float)):
        if isinstance(mine, int) and isinstance(theirs, int):
            return None if mine == theirs else f"{where}: {mine} against {theirs}"
        apart = abs(float(mine) - float(theirs))
        if apart > TOLERANCE:
            return f"{where}: {mine!r} against {theirs!r}"
        comparison.largest_difference = max(comparison.largest_difference, apart)
        return None
    if type(mine) is not type(theirs):
        return f"{where or 'value'}: a {type(mine).__name__} against a {type(theirs).__name__}"
    if isinstance(mine, dict):
        if set(mine) != set(theirs):
            return f"{where or 'object'}: different keys ({sorted(set(mine) ^ set(theirs))[:5]})"
        for key in mine:
            problem = same_values(mine[key], theirs[key], comparison, f"{where}.{key}" if where else str(key))
            if problem:
                return problem
        return None
    if isinstance(mine, list):
        if len(mine) != len(theirs):
            return f"{where or 'list'}: {len(mine)} entries against {len(theirs)}"
        for index, (a, b) in enumerate(zip(mine, theirs, strict=True)):
            problem = same_values(a, b, comparison, f"{where}[{index}]")
            if problem:
                return problem
        return None
    return None if mine == theirs else f"{where or 'value'}: {mine!r} against {theirs!r}"


def same_table(mine: str, theirs: str, comparison: Comparison) -> str | None:
    """None when two CSV texts are the same: the same header, the same rows in the same order, every cell the
    same text, or the same number to within the tolerance."""
    rows_mine, rows_theirs = list(csv.reader(io.StringIO(mine))), list(csv.reader(io.StringIO(theirs)))
    if len(rows_mine) != len(rows_theirs):
        return f"{len(rows_mine)} lines against {len(rows_theirs)}"
    for line, (a, b) in enumerate(zip(rows_mine, rows_theirs, strict=True), start=1):
        if len(a) != len(b):
            return f"line {line}: {len(a)} cells against {len(b)}"
        for cell, (x, y) in enumerate(zip(a, b, strict=True), start=1):
            if x == y:
                continue
            nx, ny = _number(x), _number(y)
            if nx is None or ny is None or abs(nx - ny) > TOLERANCE:
                return f"line {line}, cell {cell}: {x!r} against {y!r}"
            comparison.largest_difference = max(comparison.largest_difference, abs(nx - ny))
    return None


def same_arrays(mine: Path, theirs: Path, comparison: Comparison) -> str | None:
    """None when two numpy files hold the same arrays: whole numbers exactly, others to within the tolerance.
    A file of one array (`.npy`) or of several by name (`.npz`)."""

    def arrays(path: Path) -> dict[str, Any]:
        if path.suffix == ".npy":
            return {"array": np.load(path)}
        with np.load(path) as held:
            return {name: held[name] for name in held.files}

    first, second = arrays(mine), arrays(theirs)
    if set(first) != set(second):
        return f"different arrays ({sorted(set(first) ^ set(second))})"
    for name in first:
        x, y = first[name], second[name]
        if x.shape != y.shape:
            return f"{name}: shape {x.shape} against {y.shape}"
        if np.issubdtype(x.dtype, np.integer) and np.issubdtype(y.dtype, np.integer):
            if not np.array_equal(x, y):
                return f"{name}: {int((x != y).sum())} of {x.size} whole numbers differ"
            continue
        apart = float(np.max(np.abs(x.astype(float) - y.astype(float)))) if x.size else 0.0
        if apart > TOLERANCE:
            return f"{name}: numbers up to {apart:.3g} apart"
        comparison.largest_difference = max(comparison.largest_difference, apart)
    return None


def compare(produced: Path, supplied: Path = REPOSITORY) -> Comparison:
    """Compare every file a run wrote under `produced` with the supplied file of the same name."""
    comparison = Comparison()
    for name in WRITTEN:
        mine, theirs = produced / name, supplied / name
        if not mine.is_file():
            comparison.note(name, "the run did not write it")
        elif not theirs.is_file():
            comparison.note(name, NOT_HERE)
        elif name.endswith(".json"):
            problem = same_values(json.loads(mine.read_text()), json.loads(theirs.read_text()), comparison)
            comparison.note(name, problem)
        elif name.endswith(".csv"):
            comparison.note(
                name, same_table(mine.read_text(encoding="utf-8"), theirs.read_text(encoding="utf-8"), comparison)
            )
        else:
            comparison.note(name, same_arrays(mine, theirs, comparison))
    return comparison


def stated(metrics: dict[str, Any]) -> dict[str, tuple[Any, Any, bool]]:
    """Each figure the handoff states of the baseline: what it states, what these metrics hold, and whether the
    second, rounded as the first is written, is the first."""
    splits = metrics["splits"]
    test = splits["test"]
    found = {
        "split sizes (train, validation, test)": tuple(splits[name]["n"] for name in ("train", "validation", "test")),
        "test top-1 accuracy, per cent": round(100 * test["top1_accuracy"], 2),
        "test top-3 accuracy, per cent": round(100 * test["top3_accuracy"], 2),
        "test macro F1": round(test["macro_f1"], 3),
        "test expected calibration error": round(test["ece_10_bins"], 3),
        "majority comparator on the test split, per cent": round(100 * metrics["majority_test_accuracy"], 2),
        "labels present in the test split, of 46": test["classes_present"],
    }
    return {name: (EXPECTED[name], found[name], found[name] == EXPECTED[name]) for name in EXPECTED}


def run_supplied(sources: Path, output: Path) -> None:
    """Run the supplied script as it is, with `output` in place of the repository's root, so that it writes
    its results there and overwrites nothing that was supplied."""
    for folder in ("data_audit", "experiments/results"):
        (output / folder).mkdir(parents=True, exist_ok=True)
    spec = importlib.util.spec_from_file_location("supplied_audit_and_baseline", SUPPLIED_SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"the supplied script cannot be loaded: {SUPPLIED_SCRIPT}")
    supplied = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(supplied)
    supplied.ROOT = output  # type: ignore[attr-defined]  # the one thing changed: where it writes
    argv = sys.argv
    sys.argv = [str(SUPPLIED_SCRIPT), "--sources", str(sources)]
    try:
        with redirect_stdout(io.StringIO()):  # it prints every file's audit and all metrics; they are in its files
            supplied.main()
    finally:
        sys.argv = argv


def main() -> int:
    parser = argparse.ArgumentParser(prog="feeltriva_training.baseline_reproduction")
    parser.add_argument(
        "--sources", type=Path, default=REPOSITORY / "data" / "raw", help="the folder with the six archives"
    )
    parser.add_argument("--output", type=Path, default=OUTPUT, help="where the run writes (outside Git)")
    parser.add_argument("--compare-only", action="store_true", help="compare what an earlier run wrote; run nothing")
    parser.add_argument(
        "--supplied", type=Path, default=REPOSITORY, help="the folder that holds the supplied results (the repository)"
    )
    args = parser.parse_args()
    missing = [f"archive({i}).zip" for i in range(11, 17) if not (args.sources / f"archive({i}).zip").is_file()]
    if missing and not args.compare_only:
        print(f"not run: {', '.join(missing)} not in {args.sources}", file=sys.stderr)
        return 2
    if not args.compare_only:
        run_supplied(args.sources, args.output)
    comparison = compare(args.output, args.supplied)
    metrics_file = args.output / "experiments/results/metrics.json"
    figures = stated(json.loads(metrics_file.read_text())) if metrics_file.is_file() else {}
    report = {
        "what": "M4.1: the supplied baseline run again and compared with the supplied results",
        "environment": {"python": platform.python_version(), "numpy": np.__version__, "machine": platform.machine()},
        "tolerance": TOLERANCE,
        "files_the_same": comparison.same,
        "files_different": comparison.different,
        "largest_difference_between_numbers_taken_as_the_same": comparison.largest_difference,
        "figures_the_handoff_states": {
            name: {"stated": a, "reproduced": b, "same": ok} for name, (a, b, ok) in figures.items()
        },
        "clinical_validation": False,
    }
    (args.output / "comparison.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"{len(comparison.same)} of {len(WRITTEN)} files are the same as supplied")
    for name, problem in comparison.different.items():
        print(f"  different: {name}: {problem}")
    print(f"largest difference between two numbers taken as the same: {comparison.largest_difference:.3g}")
    for name, (a, b, ok) in figures.items():
        print(f"  {'same     ' if ok else 'DIFFERENT'} {name}: stated {a}, reproduced {b}")
    reproduced = not comparison.different and bool(figures) and all(ok for _, _, ok in figures.values())
    if reproduced:
        top1, majority = (
            figures["test top-1 accuracy, per cent"][1],
            figures["majority comparator on the test split, per cent"][1],
        )
        print(
            f"reproduced. The baseline stays rejected: {top1} % against {majority} % for always naming the most common label"
        )
    return 0 if reproduced else 1


if __name__ == "__main__":
    sys.exit(main())
