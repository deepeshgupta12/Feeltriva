"""M4.2: the investigation of the supplied archive-11 baseline, on the real archives 11, 12 and 16 (marker
`archives`; about three minutes). The figures are those recorded in docs/MODEL_RECORDS.md."""

from __future__ import annotations

from pathlib import Path

import pytest
from feeltriva_training import archive11 as a11

pytestmark = pytest.mark.archives
ROOT = Path(__file__).resolve().parents[2]


def test_the_two_anomalies_and_the_labels_of_archive_11_measured():
    found = a11.investigate(ROOT / "data" / "raw")
    assert found["cases"] == {"rows": 100000, "labels": 46, "columns": 174}
    accuracy = found["test_accuracy"]
    # The supplied figures (M4.1), and a model that uses the columns better than the baseline does.
    assert round(accuracy["baseline"], 4) == 0.1571 and round(accuracy["always_the_most_common_label"], 4) == 0.2056
    assert accuracy["logistic_regression"] > 0.35
    assert max(accuracy["baseline_trained_on_shuffled_labels"]) < accuracy["always_the_most_common_label"]
    # Hiding columns: the baseline names the most common label more and more often, and gains accuracy so.
    hidden = found["columns_hidden"]
    named = [row["named_the_most_common_label"] for row in hidden]
    assert named == sorted(named) and named[-1] == 1.0
    assert [row["accuracy"] for row in hidden] == sorted(row["accuracy"] for row in hidden)
    # More training cases: the baseline falls, a logistic regression on the same cases does not.
    sizes = found["training_size"]
    assert sizes[0]["baseline_accuracy"] > sizes[-1]["baseline_accuracy"]
    assert sizes[-1]["logistic_regression_accuracy"] > sizes[0]["logistic_regression_accuracy"]
    # The labels: nowhere where the same names sit in archives 12 and 16, which agree with each other.
    same = found["same_names_elsewhere"]
    assert same["archive 11 against archive 16"]["same_name_closest"] == 0
    assert same["archive 11 against archive 12"]["same_name_closest"] == 0
    control = same["control, only the names archive 11 has"]
    assert control["same_name_closest"] >= control["names"] // 2 and control["lowest_similarity_to_the_same_name"] > 0.9
    # The record's example, in the columns' own words.
    assert [column for column, _ in found["most_frequent_columns"]["Asthma"][:4]] == [
        "symptom_headache",
        "symptom_numbness",
        "symptom_dysphagia",
        "symptom_melena",
    ]
    assert same["archive 11 against archive 16"]["matches"][0]["name"] == "asthma"
    assert same["archive 11 against archive 16"]["matches"][0]["rank_of_the_same_name"] == 485
    assert found["clinical_validation"] is False
