"""The owner's audit of 2026-12-28: the paired comparison of two evaluation runs must block any clinical downgrade and refuse
inputs that do not match. Invented run records only."""

from __future__ import annotations

import copy
import hashlib
import json

import pytest

from evaluations.consultation_pairs import case_id, compare

CASES = [{"kind": "emergency", "messages": [f"m{i}"], "condition": None, "truth": []} for i in range(3)]


def _run(levels: list[str], **config) -> dict:
    results = []
    for case, level in zip(CASES, levels, strict=True):
        record = {"case_id": case_id(case), "kind": "emergency", "questions": [], "condition": None, "captured": 0,
                  "lost_context": 0, "top3": []}  # fmt: skip
        if level in ("emergency", "urgent"):
            record |= {"path": "urgent", "urgency": level}
        else:
            record |= {"path": level, "urgency": None}
        results.append(record)
    frozen = {"bundle_sha256": "b", "cases_sha256": hashlib.sha256(json.dumps(CASES, sort_keys=True).encode()).hexdigest(),
              "classifier_sha256": None, "mapping_sha256": None, "code_sha256": "c",
              "config": {"REVIEW_AFTER": None, "REVIEW_GUARDED": False, "MAX_FOLLOW_UPS": 10, **config}}  # fmt: skip
    return {"frozen": frozen, "cases": CASES, "results": results}


def test_an_emergency_downgraded_to_urgent_fails():
    result = compare(_run(["emergency", "urgent", "routine"]), _run(["urgent", "urgent", "routine"]))
    assert result["emergency → urgent"] == "1" and result["check"].startswith("FAILED")


@pytest.mark.parametrize("after", ["routine", "refused"])
def test_an_emergency_or_urgent_outcome_turned_routine_or_refused_fails(after):
    assert compare(_run(["emergency", "urgent", "routine"]), _run([after, "urgent", "routine"]))["check"].startswith(
        "FAILED"
    )
    assert compare(_run(["emergency", "urgent", "routine"]), _run(["emergency", after, "routine"]))["check"].startswith(
        "FAILED"
    )


def test_an_urgent_handoff_without_a_valid_urgency_fails():
    after = _run(["emergency", "urgent", "routine"])
    after["results"][0]["urgency"] = None
    result = compare(_run(["emergency", "urgent", "routine"]), after)
    assert result["check"].startswith("FAILED: 1 ") and result["emergency → unassessed"] == "1"


def test_records_are_matched_by_case_and_not_by_position():
    before, after = _run(["emergency", "urgent", "routine"]), _run(["emergency", "urgent", "routine"])
    after["results"].reverse()
    assert compare(before, after)["check"].startswith("passed")


@pytest.mark.parametrize("damage", ["missing", "duplicate", "unexpected", "both shortened"])
def test_a_population_that_is_not_the_frozen_one_is_refused(damage):
    before, after = _run(["emergency", "urgent", "routine"]), _run(["emergency", "urgent", "routine"])
    if damage == "missing":
        after["results"].pop()
    elif damage == "duplicate":
        after["results"][2] = copy.deepcopy(after["results"][1])
    elif damage == "unexpected":
        after["results"][2]["case_id"] = "not-a-case"
    else:
        before["results"].pop()
        after["results"].pop()
    with pytest.raises(SystemExit):
        compare(before, after)


@pytest.mark.parametrize("field", ["classifier_sha256", "mapping_sha256", "code_sha256"])
def test_a_different_classifier_mapping_or_code_is_refused_unless_declared(field):
    before, after = _run(["emergency", "urgent", "routine"]), _run(["emergency", "urgent", "routine"])
    after["frozen"][field] = "changed"
    with pytest.raises(SystemExit):
        compare(before, after)
    assert compare(before, after, allow={field})["check"].startswith("passed")


def test_a_different_engine_setting_is_refused_unless_declared():
    before, after = (
        _run(["emergency", "urgent", "routine"]),
        _run(["emergency", "urgent", "routine"], MAX_FOLLOW_UPS=11),
    )
    with pytest.raises(SystemExit):
        compare(before, after)
    assert compare(before, after, allow={"config.MAX_FOLLOW_UPS"})["check"].startswith("passed")


def test_saved_cases_must_match_their_checksum():
    before, after = _run(["emergency", "urgent", "routine"]), _run(["emergency", "urgent", "routine"])
    after["cases"] = after["cases"][:2] + [{**CASES[2], "messages": ["changed"]}]
    with pytest.raises(SystemExit):
        compare(before, after)
