"""M4.1: the supplied baseline run again on the six archives, in this repository's environment.

Needs the archives in `data/raw` (marker `archives`); takes about a minute. It writes into a temporary folder.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest
from feeltriva_training import baseline_reproduction as m41

pytestmark = pytest.mark.archives
ROOT = Path(__file__).resolve().parents[2]


def _fingerprints() -> dict[str, str]:
    return {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in m41.WRITTEN}


def test_the_supplied_baseline_is_reproduced_here_and_the_supplied_files_are_not_touched(tmp_path: Path):
    supplied_before = _fingerprints()
    script_before = hashlib.sha256(m41.SUPPLIED_SCRIPT.read_bytes()).hexdigest()
    m41.run_supplied(ROOT / "data" / "raw", tmp_path)

    found = m41.compare(tmp_path)
    assert found.different == {}, found.different
    assert found.same == list(m41.WRITTEN) and found.largest_difference <= m41.TOLERANCE
    figures = m41.stated(json.loads((tmp_path / "experiments/results/metrics.json").read_text()))
    assert {name: reproduced for name, (_, reproduced, _) in figures.items()} == m41.EXPECTED
    # Masking and the learning curve, which the plan row names, are in the metrics file that was compared whole.
    metrics = json.loads((tmp_path / "experiments/results/metrics.json").read_text())
    supplied = json.loads((ROOT / "experiments/results/metrics.json").read_text())
    assert len(metrics["missing_feature_experiment"]) == 4 and len(metrics["learning_curve"]) == 4
    assert metrics["missing_feature_experiment"] == supplied["missing_feature_experiment"]
    assert metrics["learning_curve"] == supplied["learning_curve"]
    assert metrics["clinical_validation"] is False

    # The run wrote beside nothing that was supplied.
    assert _fingerprints() == supplied_before
    assert hashlib.sha256(m41.SUPPLIED_SCRIPT.read_bytes()).hexdigest() == script_before
