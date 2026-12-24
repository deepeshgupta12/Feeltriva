"""Milestone 4D: the consultation evaluation has at least 100 synthetic consultations, of every kind the owner listed, fixed
by its seed. Reads the serving bundle (outside Git); skipped without it."""

from __future__ import annotations

from collections import Counter

import pytest

from evaluations.consultation import SERVING, _bundle, cases, summarise


@pytest.mark.skipif(not SERVING.exists(), reason="the serving bundle is written outside Git (data/derived)")
def test_there_are_at_least_100_consultations_of_every_kind_and_the_same_each_time():
    bundle = _bundle()
    first, second = cases(bundle), cases(bundle)
    assert first == second and len(first) >= 100
    kinds = Counter(case["kind"] for case in first)
    assert {"everyday names", "other words", "incomplete", "model unavailable", "correction", "concepts asked alike",
            "duplicate questions", "emergency"} <= set(kinds)  # fmt: skip
    assert kinds["emergency"] == 16  # four sentences in four model modes


def test_the_summary_counts_what_it_says():
    done = {"refused": False, "kind": "everyday names", "questions": 2, "repeated": 1, "already_supplied": 0,
            "captured": 1, "truth": 2, "premature": True, "top3": ["a"], "state": "clarifying", "counted_twice": 0,
            "condition": "a", "seconds": 0.1, "requests": 1, "urgency": None}  # fmt: skip
    summary = summarise([done, {**done, "kind": "other words", "repeated": 0, "premature": False}])
    assert summary["with a repeated question"] == 1 and summary["premature stops"] == 1
    assert summary["the two wordings of a complaint giving the same outcome"] == "1 of 1"
