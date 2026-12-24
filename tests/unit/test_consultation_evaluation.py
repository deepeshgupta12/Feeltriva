"""Milestone 4D: the consultation evaluation has its frozen cases of every kind the owner listed (more than 100 conditions'
worth, natural complaints written by hand, emergencies in four model modes), the same on every run; the summary counts what
it says, with routine, urgent and refused consultations apart. Reads the serving bundle (outside Git); skipped without it."""

from __future__ import annotations

from collections import Counter

import pytest

from evaluations.consultation import NATURAL, SERVING, _bundle, cases, summarise


@pytest.mark.skipif(not SERVING.exists(), reason="the serving bundle is written outside Git (data/derived)")
def test_the_frozen_cases_are_of_every_kind_and_the_same_each_time():
    bundle = _bundle()
    first, second = cases(bundle), cases(bundle)
    assert first == second and len(first) >= 400
    kinds = Counter(case["kind"] for case in first)
    assert {"everyday names", "other words", "incomplete", "model unavailable", "correction", "concepts asked alike",
            "duplicate questions", "natural complaint", "emergency"} <= set(kinds)  # fmt: skip
    assert kinds["emergency"] == 16 and kinds["natural complaint"] == len(NATURAL)
    assert len({case["condition"] for case in first if case["kind"] == "everyday names"}) == 100


def test_the_summary_keeps_routine_urgent_and_refused_apart_and_counts_by_step():
    question = {"wording": "q?", "feature": "f", "reason": "safety", "linked": True, "has": False, "sign": True}
    routine = {"kind": "everyday names", "path": "routine", "questions": [question, {**question, "reason": "change what is shown",
               "wording": "r?", "has": True}], "stopped": "question limit", "repeated": 0, "already_supplied": 0,
               "captured": 1, "truth": 2, "expected": None, "says_when": None, "kept_when": False, "lost_context": 0,
               "premature": True, "top3": ["a"], "explained": 0, "urgency": None, "expect": None, "counted_twice": 0,
               "condition": "a", "seconds": 0.1, "requests": 1}  # fmt: skip
    refused = {"kind": "model unavailable", "path": "refused", "questions": [], "seconds": 0.1, "requests": 1}
    summary = summarise([routine, {**routine, "kind": "other words", "premature": False}, refused])
    assert (summary["routine"], summary["refused"], summary["urgent or emergency handoff"]) == (2, 1, 0)
    assert summary["safety questions: about a detail of the case's condition"] == "2 of 2 (100.0 %)"
    assert summary["routine: why the questions ended"] == {"question limit": 2}
    assert summary["routine: premature stops (condition not shown, a detail of it unknown)"] == "1 of 2 (50.0 %)"
    assert summary["two wordings of a complaint, same result"] == "1 of 1"
