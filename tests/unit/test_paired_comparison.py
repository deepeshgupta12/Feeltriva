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
        record = {"case_id": case_id(case), "kind": case["kind"], "questions": [], "condition": case["condition"],
                  "message": case["messages"][0], "captured": 0, "lost_context": 0, "top3": []}  # fmt: skip
        if level in ("emergency", "urgent"):
            record |= {"path": "urgent", "urgency": level}
        elif level == "routine":
            record |= {"path": "routine", "urgency": "not_assessed"}
        else:
            record |= {"path": level}
        results.append(record)
    frozen = {"bundle_sha256": "b", "cases_sha256": hashlib.sha256(json.dumps(CASES, sort_keys=True).encode()).hexdigest(),
              "classifier_sha256": None, "mapping_sha256": None, "code_sha256": "c",
              "config": {"REVIEW_AFTER": None, "REVIEW_GUARDED": False, "MAX_FOLLOW_UPS": 10, "SEED": 1, "CONDITIONS": 3,
                         **config}}  # fmt: skip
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


# The owner's audit of 2026-12-28 on 8aa8aee: the comparison passed with an emergency turned into an unknown outcome, and with
# the code checksum missing from both runs.
def test_an_emergency_turned_into_an_unknown_outcome_fails():
    after = _run(["emergency", "urgent", "routine"])
    after["results"][0] |= {"path": "error", "urgency": None}
    result = compare(_run(["emergency", "urgent", "routine"]), after)
    assert result["check"].startswith("FAILED: 1 ") and result["emergency → invalid"] == "1"


@pytest.mark.parametrize(("path", "urgency"), [("routine", "emergency"), ("refused", "urgent"), ("urgent", "routine"),
                                               ("routine", None), (None, None)])  # fmt: skip
def test_an_inconsistent_path_and_urgency_is_invalid_in_either_run(path, urgency):
    before = _run(["emergency", "urgent", "routine"])
    before["results"][2] |= {"path": path, "urgency": urgency}
    result = compare(before, _run(["emergency", "urgent", "routine"]))
    assert result["check"].startswith("FAILED") and result["invalid outcomes (either run)"] == "1"


@pytest.mark.parametrize("key", ["bundle_sha256", "cases_sha256", "code_sha256", "classifier_sha256", "mapping_sha256",
                                 "config", "config.MAX_FOLLOW_UPS", "config.REVIEW_AFTER", "config.SEED"])  # fmt: skip
def test_frozen_metadata_missing_from_both_runs_is_refused(key):
    before, after = _run(["emergency", "urgent", "routine"]), _run(["emergency", "urgent", "routine"])
    for run in (before, after):
        if key.startswith("config."):
            del run["frozen"]["config"][key.split(".", 1)[1]]
        else:
            del run["frozen"][key]
    with pytest.raises(SystemExit):
        compare(before, after)


@pytest.mark.parametrize("damage", ["no questions", "no path", "other kind", "other condition", "other message"])
def test_a_record_without_its_fields_or_of_another_case_is_refused(damage):
    after = _run(["emergency", "urgent", "routine"])
    record = after["results"][1]
    if damage == "no questions":
        del record["questions"]
    elif damage == "no path":
        del record["path"]
    elif damage == "other kind":
        record["kind"] = "another kind"
    elif damage == "other condition":
        record["condition"] = "another condition"
    else:
        record["message"] = "another message"
    with pytest.raises(SystemExit):
        compare(_run(["emergency", "urgent", "routine"]), after)


def test_a_run_whose_code_changed_while_it_ran_is_not_kept(monkeypatch):
    from evaluations import consultation_pairs

    monkeypatch.setattr(consultation_pairs, "code_sha256", lambda: "changed")
    with pytest.raises(SystemExit):
        consultation_pairs.same_code("started")
    monkeypatch.setattr(consultation_pairs, "code_sha256", lambda: "started")
    assert consultation_pairs.same_code("started") == "started"


def test_a_different_bundle_is_refused_unless_declared_but_other_cases_never():
    before, after = _run(["emergency", "urgent", "routine"]), _run(["emergency", "urgent", "routine"])
    after["frozen"]["bundle_sha256"] = "another bundle"
    with pytest.raises(SystemExit):
        compare(before, after)
    assert compare(before, after, allow={"bundle_sha256"})["declared differences"] == ["bundle_sha256"]
    after["frozen"]["cases_sha256"] = "other cases"
    with pytest.raises(SystemExit):
        compare(before, after, allow={"bundle_sha256", "cases_sha256"})


def test_the_cases_of_a_kept_run_are_run_again_only_when_they_match_their_checksum(tmp_path):
    """E208: a bundle with fewer conditions would draw other cases; the cases saved in a kept run are run again instead,
    so that the comparison stays on the same frozen population. Saved cases that do not match their checksum are refused."""
    from evaluations.consultation_pairs import kept_cases

    run = copy.deepcopy(_run(["routine", "urgent", "emergency"]))  # CASES is shared with the other tests
    (tmp_path / "kept.json").write_text(json.dumps(run), encoding="utf-8")
    assert kept_cases(tmp_path, "kept") == run["cases"]
    run["cases"][0]["messages"] = ["Something else."]
    (tmp_path / "kept.json").write_text(json.dumps(run), encoding="utf-8")
    with pytest.raises(SystemExit, match="checksum"):
        kept_cases(tmp_path, "kept")
