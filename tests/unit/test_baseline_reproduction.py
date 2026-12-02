"""M4.1: the comparison that decides whether a re-run of the supplied baseline reproduces the supplied results.

These need no archive: they compare the supplied results with themselves and with copies that were changed.
The re-run itself is in `tests/ingestion/test_baseline_reproduction_run.py` and needs the six archives.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from feeltriva_training import baseline_reproduction as m41

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def copy(tmp_path: Path) -> Path:
    """The supplied results, copied to where a run would have written them."""
    for name in m41.WRITTEN:
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, tmp_path / name)
    return tmp_path


def test_the_supplied_results_are_the_same_as_themselves(copy: Path):
    found = m41.compare(copy)
    assert found.different == {} and found.same == list(m41.WRITTEN) and found.largest_difference == 0


def test_the_figures_the_handoff_states_are_what_its_metrics_file_holds():
    figures = m41.stated(json.loads((ROOT / "experiments/results/metrics.json").read_text()))
    assert set(figures) == set(m41.EXPECTED) and all(same for _, _, same in figures.values()), figures
    # The model does worse than always naming the most common label: that is the result on record.
    top1, majority = (
        figures["test top-1 accuracy, per cent"][1],
        figures["majority comparator on the test split, per cent"][1],
    )
    assert (top1, majority) == (15.71, 20.56) and top1 < majority


def test_a_number_that_moved_is_found_and_a_difference_in_the_last_digits_is_not(copy: Path):
    metrics = copy / "experiments/results/metrics.json"
    held = json.loads(metrics.read_text())
    exact = held["splits"]["test"]["top1_accuracy"]
    held["splits"]["test"]["top1_accuracy"] = exact + 1e-13  # the last digits of a sum
    metrics.write_text(json.dumps(held))
    found = m41.compare(copy)
    assert found.different == {} and 0 < found.largest_difference <= m41.TOLERANCE
    held["splits"]["test"]["top1_accuracy"] = exact + 0.0001  # one case more or fewer
    metrics.write_text(json.dumps(held))
    found = m41.compare(copy)
    assert list(found.different) == ["experiments/results/metrics.json"]
    assert "splits.test.top1_accuracy" in found.different["experiments/results/metrics.json"]


def test_counts_text_and_structure_have_to_be_exactly_the_same():
    c = m41.Comparison()
    assert m41.same_values({"n": 5, "name": "a"}, {"n": 5, "name": "a"}, c) is None
    assert "n: 5 against 6" in (m41.same_values({"n": 5}, {"n": 6}, c) or "")  # a count is never "close"
    assert m41.same_values({"n": 5}, {"m": 5}, c) and m41.same_values([1, 2], [1], c)
    assert m41.same_values("Flu", "flu", c) and m41.same_values(True, 1, c) and m41.same_values(None, 0, c)
    assert m41.same_values(1.0, 1.0 + 1e-12, c) is None and m41.same_values(1.0, 1.001, c)
    assert m41.same_values({"a": [1, {"b": 2.5}]}, {"a": [1, {"b": 2.5}]}, c) is None


def test_tables_are_compared_cell_by_cell(copy: Path):
    per_class = copy / "experiments/results/per_class.csv"
    lines = per_class.read_text().splitlines()
    assert (
        m41.same_table(
            per_class.read_text(), (ROOT / "experiments/results/per_class.csv").read_text(), m41.Comparison()
        )
        is None
    )
    # A name that changed, a line that is missing, and a number that moved are each found.
    cells = lines[1].split(",")
    renamed = "\n".join([lines[0], ",".join(["Another name", *cells[1:]]), *lines[2:]]) + "\n"
    assert "line 2, cell 1" in (m41.same_table(renamed, per_class.read_text(), m41.Comparison()) or "")
    assert "lines against" in (
        m41.same_table("\n".join(lines[:-1]) + "\n", per_class.read_text(), m41.Comparison()) or ""
    )
    per_class.write_text("\n".join([lines[0], ",".join([*cells[:-1], str(float(cells[-1]) + 0.5)]), *lines[2:]]) + "\n")
    assert list(m41.compare(copy).different) == ["experiments/results/per_class.csv"]


def test_the_confusion_matrix_and_the_model_are_compared_number_by_number(copy: Path):
    matrix = copy / "experiments/results/confusion_matrix.npy"
    held = np.load(matrix)
    held[0, 0] += 1  # one case counted elsewhere
    np.save(matrix, held)
    assert "1 of 2116 whole numbers differ" in m41.compare(copy).different["experiments/results/confusion_matrix.npy"]
    np.save(matrix, np.load(ROOT / "experiments/results/confusion_matrix.npy"))
    model = copy / "experiments/results/baseline_parameters.npz"
    with np.load(ROOT / "experiments/results/baseline_parameters.npz") as supplied:
        arrays = {name: supplied[name].copy() for name in supplied.files}
    arrays["log_prior"][0] += 0.01
    np.savez_compressed(model, **arrays)
    assert "log_prior" in m41.compare(copy).different["experiments/results/baseline_parameters.npz"]


def test_a_file_the_run_did_not_write_is_said_to_be_missing(copy: Path):
    (copy / "experiments/results/classes.json").unlink()
    assert m41.compare(copy).different == {"experiments/results/classes.json": "the run did not write it"}


def test_the_command_compares_an_earlier_run_and_refuses_to_run_without_the_archives(
    copy: Path, tmp_path, monkeypatch, capsys
):
    monkeypatch.setattr(sys, "argv", ["baseline_reproduction", "--compare-only", "--output", str(copy)])
    assert m41.main() == 0
    said = capsys.readouterr().out
    assert (
        "13 of 13 files are the same as supplied" in said
        and "The baseline stays rejected: 15.71 % against 20.56 %" in said
    )
    report = json.loads((copy / "comparison.json").read_text())
    assert report["clinical_validation"] is False and report["files_different"] == {}
    assert report["environment"]["numpy"] == np.__version__
    # A result that differs ends the command with an error.
    (copy / "experiments/results/classes.json").write_text(json.dumps(["only one label"]))
    assert m41.main() == 1 and "different: experiments/results/classes.json" in capsys.readouterr().out
    # Without the archives nothing is run and nothing is written.
    empty = tmp_path / "no-archives"
    empty.mkdir()
    monkeypatch.setattr(
        sys, "argv", ["baseline_reproduction", "--sources", str(empty), "--output", str(tmp_path / "out")]
    )
    assert m41.main() == 2 and not (tmp_path / "out").exists()
    assert "archive(11).zip" in capsys.readouterr().err


def test_the_supplied_checks_of_the_experiments_arithmetic_pass_here():
    # The plan row's own command, in this repository's environment.
    ran = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "experiments", "-p", "test_*.py"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert ran.returncode == 0 and "Ran 4 tests" in ran.stderr and "OK" in ran.stderr, ran.stderr[-400:]


def test_the_environment_is_the_one_the_handoff_measured_with():
    wanted = dict(line.split("==") for line in (ROOT / "experiments/requirements.txt").read_text().split())
    assert np.__version__ == wanted["numpy"]
