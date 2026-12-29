"""The owner's audit of cc8b383: reading what the person says is measured apart from the questions asked. Invented cases."""

from __future__ import annotations

from evaluations.consultation import _reading


def test_the_details_named_in_the_first_message_and_those_read_are_counted_by_kind():
    truth = ["a", "b", "c", "d"]
    assert _reading({"kind": "everyday names", "truth": truth}, {"a", "x"}) == {"said": 2, "read": 1}
    assert _reading({"kind": "incomplete", "truth": truth}, {"a"}) == {"said": 1, "read": 1}
    assert _reading({"kind": "natural complaint", "truth": ["a", "b"]}, set()) == {"said": 2, "read": 0}
    assert _reading({"kind": "correction", "truth": truth}, {"a"}) == {"said": 0, "read": 0}  # it takes a detail back
