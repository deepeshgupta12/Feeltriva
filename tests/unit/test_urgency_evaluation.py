"""Milestones 1B and 1C (E195, E197): the urgency evaluation counts outcomes as the report says."""

from __future__ import annotations

from evaluations.urgency import summarise


def _r(expected, urgency, category="engineering", requests=0, **more):
    return {"dimension": "d", "model": "available", "expected": expected, "urgency": urgency, "category": category,
            "messages": [str(expected), str(urgency), category], "urgent_ms": 5.0 if urgency else None,
            "model_requests": requests, "refused": 0, "incomplete": False, **more}  # fmt: skip


def test_each_outcome_is_counted_in_its_column_and_the_totals_by_category():
    results = [_r("emergency", "emergency"), _r("emergency", "emergency", requests=1), _r("emergency", None),
               _r(None, "urgent"), _r("emergency", "urgent"), _r(None, None, "clinician"),
               _r("pending", "urgent", "vocabulary", sign="s"), _r("pending", None, "vocabulary", sign="s")]  # fmt: skip
    s = summarise(results)
    assert s["by"]["d / model available"] == {"cases": 8, "as expected": 3, "missed escalation": 1,
                                             "incorrect escalation": 1, "wrong level": 1, "for the clinician": 1,
                                             "recognised": 1, "not recognised yet": 1, "refused": 0, "incomplete": 0}  # fmt: skip
    assert s["executions"] == 8 and s["categories"] == {"engineering": 5, "clinician": 1, "vocabulary": 2}
    assert (s["expected emergencies"], s["detected emergencies"], s["missed emergencies"]) == (4, 2, 1)
    assert s["emergencies at the urgent level"] == 1 and s["detected emergencies without a model request"] == 1
