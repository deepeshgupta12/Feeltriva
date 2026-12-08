"""M4.5: the measures, and the evaluation run end to end on invented model views in a temporary folder (never on
the real ones: their test partitions are read once, at the end of M4)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from feeltriva_training import evaluate, measures, train


def test_the_measures_on_numbers_worked_out_by_hand():
    y = np.array([0, 1, 1, -1])
    scores = np.array([[0.7, 0.3], [0.4, 0.6], [0.9, 0.1], [0.5, 0.5]])
    assert measures.top_k(y, scores, 1) == 0.5 and measures.top_k(y, scores, 2) == 0.75
    # Brier: (0.09 + 0.09) + (0.16 + 0.16) + (0.81 + 0.81) + (0.25 + 0.25) = 2.62, over 4 cases.
    assert measures.brier(y, scores) == pytest.approx(2.62 / 4)
    assert measures.log_loss(y, scores) == pytest.approx(-(np.log(0.7) + np.log(0.6) + np.log(0.1)) / 3)
    ece, table = measures.reliability(np.array([0, 0]), np.array([[0.9, 0.1], [0.9, 0.1]]))
    assert ece == pytest.approx(0.1) and table[0]["cases"] == 2
    # Without scores, what needs them is unavailable, not zero.
    found = measures.core(np.array([0, 1]), np.array([0, 0]), None, np.array([5, 1]))
    assert found["top1"] == 0.5 and found["brier"] == measures.UNAVAILABLE and found["top3"] == measures.UNAVAILABLE
    # A slice with fewer than 30 cases is inconclusive.
    sliced = measures.by_slice(np.array([0, 1]), np.array([0, 1]), {"small": np.array([True, False])})
    assert sliced["small"] == {"cases": 1, "top1": 1.0, "inconclusive": True}


def test_temperature_and_abstention_are_chosen_on_their_own_cases():
    rng = np.random.default_rng(1)
    y = rng.integers(0, 3, 500)
    sharp = np.full((500, 3), 0.01)
    sharp[np.arange(500), np.where(rng.random(500) < 0.6, y, (y + 1) % 3)] = 0.98  # right 60 %, very sure always
    sharp /= sharp.sum(1, keepdims=True)
    t = measures.temperature(y, sharp)
    assert t > 1  # over-confident scores are softened
    softened = measures.scaled(np.log(sharp), t)
    assert measures.log_loss(y, softened) < measures.log_loss(y, sharp)
    threshold = measures.threshold_for(softened, 0.8)
    assert 0.75 <= float((softened.max(1) >= threshold).mean()) <= 1.0
    rows = measures.risk_coverage(y, softened)
    assert [r["coverage"] for r in rows][:2] == [1.0, 0.9]


def test_resampling_whole_groups_gives_an_interval_around_the_value():
    groups = np.repeat(np.arange(200), 3)
    right = np.repeat(np.arange(200) % 2 == 0, 3)
    interval = measures.bootstrap(groups, lambda r: float(right[r].mean()), rounds=100)
    assert interval["low"] < 0.5 < interval["high"] and interval["groups"] == 200


def _views(folder: Path) -> None:
    """Invented model views of one source with all four partitions: a label made likely by one item."""
    rng = np.random.default_rng(7)
    cases, observations = [], []
    for i in range(600):
        label = ("Alpha", "Beta", "Gamma")[i % 3]
        part = "train" if i < 360 else "validation" if i < 440 else "calibration" if i < 500 else "test"
        cases.append(
            {
                "case_id": f"c{i:04d}",
                "source": "archive 14",
                "labels": [label],
                "partition": part,
                "age_value": float(20 + i % 50),
                "demographic_value": ("F", "M")[i % 2],
                "group": f"g{i}",
            }
        )
        for j, item in enumerate(("cough", "fever", "rash")):
            if rng.random() < (0.85 if i % 3 == j else 0.1):
                observations.append({"case_id": f"c{i:04d}", "item": item, "kind": "listed_term", "value": "present"})
    pq.write_table(pa.Table.from_pylist(cases), folder / "model_cases.parquet")
    pq.write_table(pa.Table.from_pylist(observations), folder / "model_observations.parquet")
    columns = [
        {
            "mapping_id": f"m{item}",
            "source": "archive 14",
            "file": "f",
            "column_index": None,
            "original_term": item,
            "item": item,
            "kind": "listed_term",
            "missing_row_means": "no",
            "basis": "invented",
        }
        for item in ("cough", "fever", "rash")
    ]
    pq.write_table(pa.Table.from_pylist(columns), folder / "model_columns.parquet")
    (folder / "manifest.json").write_text(json.dumps({"manifest_id": "invented-manifest"}))


def test_the_evaluation_chooses_on_validation_reproduces_freezes_then_reads_the_test_partition_once(tmp_path):
    views, runs, out = tmp_path / "views", tmp_path / "runs", tmp_path / "out"
    views.mkdir()
    _views(views)
    records = train.run(views, sources=["archive 14"], output=runs, say=lambda _: None)
    assert {r["model"] for r in records} == set(train.MODELS)
    report = evaluate.evaluate_source(views, "archive 14", runs=runs, output=out)
    best = max(records, key=lambda r: (r["validation"]["top1_accuracy"], -train.MODELS.index(r["model"])))
    assert report["chosen"] == best["model"] and report["chosen_on"] == "validation top-1"
    assert report["test"]["chosen"]["cases"] == 100 and report["test"]["chosen"]["top1"] > 0.5
    assert report["test"]["most_common_label"]["top1"] < report["test"]["chosen"]["top1"]
    assert report["leave_one_source_out"]["value"] == measures.UNAVAILABLE
    assert report["external_population"]["value"] == measures.UNAVAILABLE
    assert set(report["test"]["missingness"]["known_cells_hidden"]) == {"0.25", "0.5"}
    # What was chosen was written down before the test partition was read, and the read is in the ledger.
    frozen = json.loads((out / "frozen-archive-14.json").read_text())
    ledger = [json.loads(line) for line in (out / "test_reads.jsonl").read_text().splitlines()]
    assert len(ledger) == 1 and ledger[0]["frozen"] == frozen and ledger[0]["source"] == "archive 14"
    # A second read of the same test partition is refused.
    with pytest.raises(RuntimeError, match="it is read once"):
        evaluate.evaluate_source(views, "archive 14", runs=runs, output=out)


def test_a_chosen_model_that_does_not_reproduce_its_validation_measures_stops_the_evaluation(tmp_path):
    views, runs, out = tmp_path / "views", tmp_path / "runs", tmp_path / "out"
    views.mkdir()
    _views(views)
    train.run(views, sources=["archive 14"], models=["most_common"], output=runs, say=lambda _: None)
    (path,) = (runs / "runs").glob("*.json")
    record = json.loads(path.read_text())
    record["validation"]["top1_accuracy"] += 0.1
    path.write_text(json.dumps(record))
    with pytest.raises(RuntimeError, match="not reproduced"):
        evaluate.evaluate_source(views, "archive 14", runs=runs, output=out)
    assert not (out / "test_reads.jsonl").exists()  # the test partition was not read


def test_measures_are_the_same_up_to_the_last_digits_and_not_beyond():
    recorded = {"cases": 10, "top1_accuracy": 0.5, "log_loss_on_seen_labels": 0.01014075632819373}
    assert evaluate.same_measures(recorded, {**recorded, "log_loss_on_seen_labels": 0.010140756328193718})
    assert not evaluate.same_measures(recorded, {**recorded, "top1_accuracy": 0.5001})
    assert not evaluate.same_measures(recorded, {**recorded, "cases": 11})
    assert not evaluate.same_measures(recorded, {k: v for k, v in recorded.items() if k != "cases"})
