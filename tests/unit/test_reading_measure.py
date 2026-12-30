"""The owner's audits of cc8b383 and 9fed09d: reading what the person says is measured apart from the questions asked, by
what each named detail was read as (E213: a detail read as absent is not counted as read). Invented cases."""

from __future__ import annotations

from evaluations.consultation import _reading


def test_the_details_named_in_the_first_message_and_how_they_were_read_are_counted_by_kind():
    truth = ["a", "b", "c", "d"]
    assert _reading({"kind": "everyday names", "truth": truth}, {"a": "present", "x": "present"}) == {
        "said": 2, "read": 1, "read as absent": 0, "read as uncertain": 0, "missed": 1}  # fmt: skip
    assert _reading({"kind": "incomplete", "truth": truth}, {"a": "present"})["read"] == 1
    assert _reading({"kind": "natural complaint", "truth": ["a", "b"]}, {})["missed"] == 2
    assert _reading({"kind": "correction", "truth": truth}, {"a": "present"})["said"] == 0  # it takes a detail back


def test_a_detail_read_as_absent_is_not_counted_as_read():
    found = _reading({"kind": "everyday names", "truth": ["a", "b"]}, {"a": "present", "b": "absent"})
    assert (found["read"], found["read as absent"]) == (1, 1)


def test_the_second_message_is_measured_apart():
    case = {"kind": "history, one detail, then one more when invited", "truth": ["a", "b", "c"]}
    found = _reading(case, {"a": "present"}, {"b": "uncertain"})
    assert (found["said 2"], found["read 2"], found["read as uncertain 2"]) == (1, 0, 1)
    named = {"kind": "x", "truth": ["a", "b"], "named": [["b"], ["a"]]}  # the order comparison names each message
    assert _reading(named, {"b": "present"}, {"a": "present"})["read 2"] == 1
