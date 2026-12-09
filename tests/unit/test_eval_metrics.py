"""M5.5: the measures of the evaluation, against values worked out by hand."""

from __future__ import annotations

import math

import pytest

from evaluations.metrics import ndcg_at, percentile, prf, score_extraction


def test_precision_recall_and_their_absence():
    assert prf(2, 1, 1) == {"precision": 2 / 3, "recall": 2 / 3, "f1": 2 / 3}
    assert prf(0, 0, 3) == {"precision": None, "recall": 0.0, "f1": None}
    assert prf(0, 2, 2) == {"precision": 0.0, "recall": 0.0, "f1": 0.0}  # all wrong: F1 is 0, not missing


def test_ndcg_rewards_a_right_passage_higher_up():
    assert ndcg_at([False, True, False], relevant_in_index=1, k=3) == pytest.approx(1 / math.log2(3))
    assert ndcg_at([True, True], relevant_in_index=3, k=2) == pytest.approx(1.0)
    assert ndcg_at([False, False], relevant_in_index=0, k=2) is None


def test_percentile_by_nearest_rank():
    assert (percentile([3, 1, 2, 4], 50), percentile([3, 1, 2, 4], 95), percentile([], 50)) == (2, 4, None)


def test_extraction_is_scored_by_item_then_by_presence_experiencer_and_time():
    def item(names, presence="present", experiencer="self", time=False):
        return {"names": names, "presence": presence, "experiencer": experiencer, "time": time}

    def said(name, presence="present", experiencer="self", time=False):
        return {"name": name, "presence": presence, "experiencer": experiencer, "time": time}

    cases = [
        {"gold": [item(["chest pain"], time=True)], "predicted": [said("chest pain", time=True)]},
        {
            "gold": [item(["cough", "dry cough"], "absent")],
            "predicted": [said("dry cough", "uncertain"), said("fever")],
        },
        {"gold": [item(["back pain"], experiencer="other")], "predicted": []},
        {"gold": [], "predicted": [said(None, "uncertain")]},  # words matched to nothing are not an item
    ]
    scored = score_extraction(cases)
    assert scored["items"] == {"tp": 2, "fp": 1, "fn": 1, "precision": 2 / 3, "recall": 2 / 3, "f1": 2 / 3}
    assert scored["presence"]["present"] == {"precision": 1.0, "recall": 1.0, "f1": 1.0}
    assert scored["presence"]["absent"] == {"precision": None, "recall": 0.0, "f1": None}
    assert scored["presence"]["uncertain"] == {"precision": 0.0, "recall": None, "f1": None}
    assert scored["experiencer_accuracy"] == 1.0
    assert scored["time"] == {"precision": 1.0, "recall": 1.0, "f1": 1.0}
