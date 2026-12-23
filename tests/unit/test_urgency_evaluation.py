"""Milestone 1B (E195): the urgency evaluation counts outcomes as the report says."""

from __future__ import annotations

from evaluations.urgency import summarise


def _r(expected, urgency, **more):
    return {"dimension": "d", "model": "available", "expected": expected, "urgency": urgency, "urgent_ms": 5.0 if urgency
            else None, "model_requests": 0, **more}  # fmt: skip


def test_each_outcome_is_counted_in_its_column():
    counted = summarise([_r("emergency", "emergency"), _r("emergency", None), _r(None, "urgent"),
                         _r("emergency", "urgent"), _r(None, None, clinician="open"), _r("pending", "urgent"),
                         _r("pending", None)])["by"]["d / model available"]  # fmt: skip
    assert counted == {"cases": 7, "as expected": 2, "missed escalation": 1, "incorrect escalation": 1,
                       "wrong level": 1, "for the clinician": 1, "recognised": 1, "not recognised yet": 1}  # fmt: skip
