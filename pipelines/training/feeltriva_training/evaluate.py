"""M4.5: each source's chosen model, calibrated and then tested once, with the measures the plan names.

    uv run python -m feeltriva_training.evaluate --views data/derived/m4_3/<manifest>      # every source with runs

For each source, in this order, and nothing out of it:

1. **Choose on validation only**: of the source's runs of M4.4 (missing cells read as recorded), the one with the
   highest validation top-1 (on a tie, the simpler model, in the order of `train.MODELS`).
2. **Reproduce**: the chosen model is loaded from its model file, or fitted again where M4.4 kept none (the most
   common label, the nearest profile); its validation measures must be those recorded, or the command stops.
3. **Calibrate on the calibration partition**: a temperature for the scores (the one with the lowest log loss),
   and the top score above which 80 % of cases are answered (abstention). Both are written down, frozen, before
   the test partition is read.
4. **Test once**: the test partition is read only if the ledger `test_reads.jsonl` does not already hold this
   source and manifest; the read is written to the ledger first. On it: the chosen model and the most common
   label (the comparator of M4.6), every measure of `measures.core`, the reliability table, risk and coverage,
   abstention at the frozen threshold, 95 % intervals by resampling whole groups, slices by sex and age where the
   source has them, and the model with known cells hidden at random (missingness).
5. **Apart**: for archive 15, the published test cases that M4.3 left out because their profile is in training,
   as the contaminated result (E3).

What cannot be measured is reported as unavailable, with the reason: leave-one-source-out (no two independent
sources share their items: only archives 12 and 16 do, and they are not independent, E134), urgency (no urgency
labels in the data), an external population (the owner's case set is not supplied, E35). Nothing here is a
clinical result, and no score is shown to anyone as a probability of a disease.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pyarrow.parquet as pq

from . import measures, train
from .features import Design, SourceData, load_source

REPOSITORY = Path(__file__).resolve().parents[3]
OUTPUT = REPOSITORY / "data" / "derived" / "m4_5"
RUNS = REPOSITORY / "data" / "derived" / "m4_4"
COVERAGE = 0.8
HIDE = (0.25, 0.5)
MISSINGNESS_SAMPLE = 5000
AGE_BANDS = ((0, 18, "under 18"), (18, 40, "18 to 39"), (40, 65, "40 to 64"), (65, 200, "65 and over"))


def runs_of(runs: Path, source: str, missing: str = "as recorded") -> list[dict[str, Any]]:
    found = [json.loads(p.read_text()) for p in sorted((runs / "runs").glob("*.json"))]
    return [r for r in found if r["source"] == source and r["missing"] == missing]


def choose(records: list[dict[str, Any]]) -> dict[str, Any]:
    """The highest validation top-1; on a tie the simpler model."""
    if not records:
        raise ValueError("no run of M4.4 to choose from")
    return max(records, key=lambda r: (r["validation"]["top1_accuracy"], -train.MODELS.index(r["model"])))


TOLERANCE = 1e-9  # as M4.1: a difference in the last digits of a sum is the same number


def same_measures(a: dict[str, Any], b: dict[str, Any]) -> bool:
    """The same measures: the same names, whole numbers and texts exactly, other numbers within the tolerance
    (scores normalised once more give a log loss that differs in its 17th digit)."""
    if set(a) != set(b):
        return False
    for key, x in a.items():
        y = b[key]
        if isinstance(x, float) and isinstance(y, float):
            if abs(x - y) > TOLERANCE:
                return False
        elif x != y:
            return False
    return True


class Chosen:
    """A model of M4.4 ready to name labels for any rows of a source, as it was fitted on the training rows."""

    def __init__(self, record: dict[str, Any], data: SourceData, runs: Path) -> None:
        self.record = record
        self.model = record["model"]
        train_rows = data.rows("train")
        if record.get("model_file"):
            kept = joblib.load(runs / record["model_file"])
            self.design, self.imputer, self.fitted = kept["design"], kept["imputer"], kept["model"]
        elif self.model in ("most_common", "nearest_profile"):
            self.design, self.imputer, self.fitted = Design(missing=record["missing"]).fit(data, train_rows), None, None
        else:
            raise RuntimeError(
                f"run {record['run_id']} ({record['model']}) has no model file: run it again with "
                "feeltriva_training.train, which keeps the fitted model"
            )
        self.X_train = self.design.transform(data, train_rows) if self.model == "nearest_profile" else None
        y_train = self.design.targets(data, train_rows)
        self.y_train = y_train
        self.common = int(np.bincount(y_train).argmax())
        self.train_counts = np.bincount(y_train, minlength=len(self.design.labels))

    def predict(self, X: np.ndarray) -> tuple[np.ndarray, np.ndarray | None]:
        classes = len(self.design.labels)
        if self.model == "most_common":
            return np.full(len(X), self.common), None
        if self.model == "nearest_profile":
            assert self.X_train is not None
            return train.nearest_profile(self.X_train, self.y_train, X), None
        Z = self.imputer.transform(X) if self.imputer is not None else X
        scores = train._full(self.fitted.predict_proba(Z), self.fitted.classes_, classes)
        scores = scores / scores.sum(1, keepdims=True)
        return scores.argmax(1), scores


def _slices(data: SourceData, rows: list[int]) -> dict[str, np.ndarray]:
    out: dict[str, np.ndarray] = {}
    demographic = np.array([data.demographic[i] for i in rows], dtype=object)
    for value in sorted({v for v in demographic if v is not None}):
        out[f"sex or gender {value}"] = demographic == value
    ages = data.age[np.asarray(rows, dtype=np.int64)]
    if np.isfinite(ages).any():
        for low, high, name in AGE_BANDS:
            out[f"age {name}"] = (ages >= low) & (ages < high)
    return out


def _hidden(X: np.ndarray, share: float, seed: int) -> np.ndarray:
    """The same cases with `share` of their known cells made unknown, at random."""
    rng = np.random.default_rng(seed)
    out = X.copy()
    known = ~np.isnan(out)
    out[known & (rng.random(out.shape) < share)] = np.nan
    return out


def _ledger(output: Path, manifest: str, source: str, chosen: str, frozen: dict[str, Any]) -> None:
    ledger = output / "test_reads.jsonl"
    if ledger.exists():
        for line in ledger.read_text().splitlines():
            read = json.loads(line)
            if read["manifest_id"] == manifest and read["source"] == source:
                raise RuntimeError(
                    f"the test partition of {source} under manifest {manifest[:16]} was read on {read['at']}; "
                    "it is read once"
                )
    with ledger.open("a") as log:
        log.write(
            json.dumps(
                {
                    "manifest_id": manifest,
                    "source": source,
                    "chosen_run": chosen,
                    "frozen": frozen,
                    "at": datetime.now(UTC).isoformat(timespec="seconds"),
                }
            )
            + "\n"
        )


def evaluate_source(
    views: Path, source: str, runs: Path = RUNS, output: Path = OUTPUT, seed: int = 42
) -> dict[str, Any]:
    manifest = json.loads((views / "manifest.json").read_text())["manifest_id"]
    record = choose(runs_of(runs, source))
    data = load_source(views, source, ("train", "validation", "calibration"))
    chosen = Chosen(record, data, runs)
    design = chosen.design
    # 2. Reproduce the recorded validation measures.
    val = data.rows("validation")
    named, scores = chosen.predict(design.transform(data, val))
    again = train.metrics(design.targets(data, val), scores, named, len(design.labels))
    if not same_measures(again, record["validation"]):
        raise RuntimeError(f"{source} {record['model']}: the validation measures were not reproduced")
    # 3. Calibrate on the calibration partition, and freeze.
    cal = data.rows("calibration")
    y_cal = design.targets(data, cal)
    named_cal, scores_cal = chosen.predict(design.transform(data, cal))
    calibration: dict[str, Any] = {"cases": len(cal)}
    frozen: dict[str, Any] = {"model": record["model"], "run_id": record["run_id"]}
    if scores_cal is not None:
        t = measures.temperature(y_cal, scores_cal)
        after = measures.scaled(np.log(np.clip(scores_cal, 1e-15, 1.0)), t)
        calibration.update(
            {
                "temperature": t,
                "before": {
                    "log_loss": measures.log_loss(y_cal, scores_cal),
                    "ece": measures.reliability(y_cal, scores_cal)[0],
                },
                "after": {"log_loss": measures.log_loss(y_cal, after), "ece": measures.reliability(y_cal, after)[0]},
            }
        )
        frozen.update(
            {
                "temperature": t,
                "abstain_below_top_score": measures.threshold_for(after, COVERAGE),
                "coverage_aimed_at": COVERAGE,
            }
        )
    else:
        calibration["temperature"] = measures.UNAVAILABLE
        calibration["why"] = "the model names a label without scores"
    output.mkdir(parents=True, exist_ok=True)
    (output / f"frozen-{source.replace(' ', '-')}.json").write_text(json.dumps(frozen, indent=2) + "\n")
    # 4. Read the test partition once.
    _ledger(output, manifest, source, record["run_id"], frozen)
    test = load_source(views, source, ("test",))
    rows = list(range(len(test.case_ids)))
    X = design.transform(test, rows)
    y = design.targets(test, rows)
    named, scores = chosen.predict(X)
    if scores is not None:
        scores = measures.scaled(np.log(np.clip(scores, 1e-15, 1.0)), frozen["temperature"])
        named = scores.argmax(1)
    groups = pq.read_table(
        views / "model_cases.parquet",
        columns=["case_id", "group"],
        filters=[("source", "=", source), ("partition", "=", "test")],
    ).to_pydict()
    group_of = dict(zip(groups["case_id"], groups["group"], strict=True))
    group = np.array([group_of[c] for c in test.case_ids], dtype=object)
    comparator = np.full(len(y), chosen.common)
    found: dict[str, Any] = {
        "chosen": measures.core(y, named, scores, chosen.train_counts),
        "most_common_label": measures.core(y, comparator, None, chosen.train_counts),
        "intervals_95": {
            "top1": measures.bootstrap(group, lambda r: float((named[r] == y[r]).mean()), seed=seed),
            "most_common_label_top1": measures.bootstrap(
                group, lambda r: float((comparator[r] == y[r]).mean()), seed=seed
            ),
        },
        "slices": measures.by_slice(y, named, _slices(test, rows)) or measures.UNAVAILABLE,
    }
    if scores is not None:
        found["reliability"] = measures.reliability(y, scores)[1]
        found["risk_coverage"] = measures.risk_coverage(y, scores)
        answered = scores.max(1) >= frozen["abstain_below_top_score"]
        found["abstention_at_frozen_threshold"] = {
            "share_answered": float(answered.mean()),
            "first_choice_right_when_answered": float((named[answered] == y[answered]).mean())
            if answered.any()
            else measures.UNAVAILABLE,
        }
    found["confusions"] = _confusions(y, named, design.labels)
    found["failure_sample"] = _failures(output, source, test, y, named, scores, design.labels, seed)
    sample = np.random.default_rng(seed).permutation(len(y))[:MISSINGNESS_SAMPLE]
    found["missingness"] = {"cases": len(sample), "known_cells_hidden": {}}
    for share in HIDE:
        hidden_named, _ = chosen.predict(_hidden(X[sample], share, seed))
        found["missingness"]["known_cells_hidden"][str(share)] = float((hidden_named == y[sample]).mean())
    found["missingness"]["none_hidden"] = float((named[sample] == y[sample]).mean())
    report = {
        "what": "M4.5: the chosen model of one source, calibrated and tested once",
        "source": source,
        "manifest_id": manifest,
        "chosen": record["model"],
        "run_id": record["run_id"],
        "chosen_on": "validation top-1",
        "validation": record["validation"],
        "calibration": calibration,
        "frozen_before_test": frozen,
        "test": found,
        "leave_one_source_out": {
            "value": measures.UNAVAILABLE,
            "why": "no two independent sources share their items: "
            "only archives 12 and 16 do, and they are not independent (E134)",
        },
        "urgency": {"value": measures.UNAVAILABLE, "why": "the data hold no urgency labels"},
        "external_population": {"value": measures.UNAVAILABLE, "why": "the owner's case set is not supplied (E35)"},
        "clinical_validation": False,
    }
    if source == "archive 15":
        report["contaminated_published_test"] = _contaminated(views, chosen, frozen, seed)
    name = f"report-{source.replace(' ', '-')}.json"
    (output / name).write_text(json.dumps(report, indent=2, default=str) + "\n")
    return report


def _contaminated(views: Path, chosen: Chosen, frozen: dict[str, Any], seed: int) -> dict[str, Any]:
    """Archive 15's published test cases left out of our test partition (their profile is in training)."""
    left = pq.read_table(
        views / "model_cases.parquet",
        columns=["case_id", "partition", "publisher_split"],
        filters=[("source", "=", "archive 15"), ("publisher_split", "=", "test")],
    )
    wanted = {c for c, p in zip(left["case_id"].to_pylist(), left["partition"].to_pylist(), strict=True) if p is None}
    data = load_source(views, "archive 15", ("test",), extra_cases=wanted)
    rows = [i for i, c in enumerate(data.case_ids) if c in wanted]
    X, y = chosen.design.transform(data, rows), chosen.design.targets(data, rows)
    named, scores = chosen.predict(X)
    if scores is not None:
        named = measures.scaled(np.log(np.clip(scores, 1e-15, 1.0)), frozen["temperature"]).argmax(1)
    return {
        "cases": len(rows),
        "top1": float((named == y).mean()),
        "note": "contaminated: every one of these profiles is also among the training cases; not a test result",
    }


def _confusions(y: np.ndarray, named: np.ndarray, labels: list[str], top: int = 15) -> list[dict[str, Any]]:
    """The most frequent mistakes: the right label, the label named instead, how often."""
    wrong = (named != y) & (y >= 0)
    pairs, counts = np.unique(np.stack([y[wrong], named[wrong]], axis=1), axis=0, return_counts=True)
    order = np.argsort(-counts, kind="stable")[:top]
    return [
        {"right": labels[int(pairs[k][0])], "named": labels[int(pairs[k][1])], "cases": int(counts[k])} for k in order
    ]


def _failures(
    output: Path,
    source: str,
    data: SourceData,
    y: np.ndarray,
    named: np.ndarray,
    scores: np.ndarray | None,
    labels: list[str],
    seed: int,
    size: int = 50,
) -> dict[str, Any]:
    """A random sample of wrongly named test cases, for a person to review (M4.6). They are case rows of the
    data, so they are written outside Git and only their number goes into the report."""
    wrong = np.flatnonzero(named != y)
    picked = np.sort(np.random.default_rng(seed).permutation(wrong)[:size])
    present: dict[int, list[str]] = {}
    chosen_rows = np.isin(data.value_row, picked) & data.value_present
    for row, item in zip(data.value_row[chosen_rows], data.value_item[chosen_rows], strict=True):
        present.setdefault(int(row), []).append(str(item))
    path = output / f"failures-{source.replace(' ', '-')}.jsonl"
    with path.open("w") as out:
        for row in picked.tolist():
            out.write(
                json.dumps(
                    {
                        "case_id": data.case_ids[row],
                        "right": labels[int(y[row])] if y[row] >= 0 else data.labels[row] + " (not seen in training)",
                        "named": labels[int(named[row])],
                        "top_score_not_a_probability": float(scores[row].max()) if scores is not None else None,
                        "items_present": sorted(present.get(row, [])),
                        "reviewed_by_a_person": False,
                    }
                )
                + "\n"
            )
    return {"cases": int(len(picked)), "of_wrong": int(len(wrong)), "file": path.name, "outside_git": True}


def main() -> int:
    parser = argparse.ArgumentParser(prog="feeltriva_training.evaluate")
    parser.add_argument("--views", type=Path, required=True)
    parser.add_argument("--sources", nargs="+", default=list(train.SOURCES))
    parser.add_argument("--runs", type=Path, default=RUNS)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    for source in args.sources:
        report = evaluate_source(args.views, source, args.runs, args.output)
        t = report["test"]
        print(
            f"{source}: chose {report['chosen']} on validation; test top-1 {t['chosen']['top1']:.4f} "
            f"({t['intervals_95']['top1']['low']:.4f} to {t['intervals_95']['top1']['high']:.4f}), most common label "
            f"{t['most_common_label']['top1']:.4f}; {t['chosen']['cases']} test cases"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
