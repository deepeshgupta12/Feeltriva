"""E211 (the owner's audit of f6964ce): the offline tools — a complete history answered as it says, ways of choosing questions
tried in a process of their own, the alternatives of the urgency rules, and the reading-only plan that sends nothing without
--online. Invented data, or this machine's bundle when it is there."""

from __future__ import annotations

import pytest

from evaluations.consultation import _answer
from evaluations.selection_experiments import _patch_choose


def _yes_no(feature):
    return {"feature_id": feature, "answer_schema": {"type": "yes_no_unsure"}}


def test_a_complete_history_says_yes_no_or_not_sure_and_an_unlisted_detail_is_not_taken_as_absent():
    assert _answer(_yes_no("a"), {"a"}, {"b"}) == "yes"
    assert _answer(_yes_no("b"), {"a"}, {"b"}) == "no"
    assert _answer(_yes_no("z"), {"a"}, {"b"}) == "not_sure"
    assert _answer(_yes_no("z"), {"a"}) == "no"  # the 483 frozen cases: as before


def test_an_experiment_refuses_to_run_when_the_engine_no_longer_has_the_text_it_changes():
    with pytest.raises(SystemExit, match="the engine changed"):
        _patch_choose("text the engine does not have", "x")


def test_the_history_population_is_complete_and_reachable():
    q = pytest.importorskip("evaluations.consultation")
    if not q.SERVING.exists():
        pytest.skip("no serving bundle on this machine")
    from evaluations.histories import cases

    bundle = q._bundle()
    need = {c.disease_id: c.condition_ast["n"] for c in bundle.candidates}
    population = cases(bundle)
    assert len(population) == 200 and population == cases(bundle)  # seeded: the same every time
    for case in population:
        present, absent, unknown = set(case["truth"]), set(case["absent"]), set(case["unknown"])
        assert len(present) >= need[case["condition"]] and not (
            present & absent or present & unknown or absent & unknown
        )


def test_the_reading_plan_names_its_requests_model_and_what_is_sent_and_sends_nothing_offline(monkeypatch):
    q = pytest.importorskip("evaluations.consultation")
    if not (q.SERVING.exists() and (q.OUT / "withheld.json").exists()):
        pytest.skip("no serving bundle or kept run on this machine")
    from evaluations import extraction_online as e

    items = e.cases(q._bundle())
    assert sum(c["id"].startswith("natural-") for c in items) == 16
    plan = e.plan(type("S", (), {"llm_model_id": "a-model"})(), items, 2.0)
    assert plan["requests"] == len(items) and plan["retries"] == 0 and plan["spending cap (USD)"] == 2.0
    assert "no Voyage request" in plan["sent"] and "no explanation" in plan["sent"]
    with pytest.raises(SystemExit):
        e.main(["--online"])  # refused without --prices and --max-usd


def test_the_alternatives_of_the_urgency_rules_are_groups_of_single_details():
    from types import SimpleNamespace as NS

    from evaluations import selection_experiments as s

    s._CACHE.pop("alternatives", None)
    rule = NS(action=NS(type="escalate"), condition_ast={"op": "and", "args": [
        {"op": "or", "args": [{"op": "present", "feature": "a"}, {"op": "present", "feature": "b"}]},
        {"op": "present", "feature": "c"}]})  # fmt: skip
    try:
        assert s._alternatives(NS(rules=[rule])) == [{"a", "b"}]
    finally:
        s._CACHE.pop("alternatives", None)


def test_a_comparison_of_runs_that_measured_something_else_is_refused():
    from evaluations.selection_experiments import FINGERPRINTS, same_measure

    frozen = {k: "x" for k in FINGERPRINTS}
    same_measure({"frozen": frozen}, {"frozen": dict(frozen)}, "same")
    for key in FINGERPRINTS:
        with pytest.raises(SystemExit, match=key):
            same_measure({"frozen": frozen}, {"frozen": {**frozen, key: "y"}}, "other")
    with pytest.raises(SystemExit):
        same_measure({"frozen": frozen}, {}, "a run without its fingerprints")


def test_lost_and_gained_count_case_by_case_and_refuse_other_cases():
    from evaluations.selection_experiments import lost_and_gained

    base = [
        {"case_id": "a", "urgency": "emergency"},
        {"case_id": "b", "urgency": None},
        {"case_id": "c", "urgency": "urgent"},
    ]
    now = [
        {"case_id": "a", "urgency": "urgent"},
        {"case_id": "b", "urgency": "urgent"},
        {"case_id": "c", "urgency": "urgent"},
    ]
    assert lost_and_gained(now, base) == (1, 1)
    with pytest.raises(SystemExit, match="other cases"):
        lost_and_gained([{**now[0], "case_id": "z"}, *now[1:]], base)


def test_the_same_two_details_are_said_together_separately_and_in_reverse():
    from evaluations.message_order import said

    pair = {"case": {"kind": "everyday names", "truth": ["a", "b"], "messages": ["I have A and B."], "condition": "c"},
            "ids": ["a", "b"], "words": ["A", "B"]}  # fmt: skip
    assert said(pair, "together")["messages"] == ["I have A and B."]
    assert said(pair, "separately")["messages"] == ["I have A.", "I have also noticed B."]
    reverse = said(pair, "reverse")
    assert reverse["messages"] == ["I have B.", "I have also noticed A."] and reverse["named"] == [["b"], ["a"]]


def test_a_lower_urgency_when_said_apart_is_a_downgrade():
    from evaluations.message_order import compare

    frozen = {"bundle_sha256": "x", "classifier_sha256": None, "mapping_sha256": None, "code_sha256": "y", "config": {}}
    cases = [{"order_of": "c1", "kind": "k"}, {"order_of": "c2", "kind": "k"}]
    together = {"frozen": frozen, "cases": cases, "results": [{"urgency": "emergency"}, {"urgency": None}]}
    apart = {"frozen": frozen, "cases": cases, "results": [{"urgency": "urgent"}, {"urgency": "urgent"}]}
    found = compare({"together": together, "separately": apart, "reverse": together})
    assert [d["case"] for d in found["separately"]["downgrades"]] == ["c1"] and found["separately"]["upgrades"] == 1
    assert found["reverse"]["downgrades"] == []
