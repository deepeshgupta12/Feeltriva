"""The owner's audit of cc8b383 (P0): the 24 frozen consultations whose urgent or emergency handoff was found through a
follow-up question (the 13 that depend on one condition and the 5 found after question 5 among them) keep that outcome on
the current bundle and code. Any change to how questions are chosen must keep them. Reads this machine's serving bundle and
the frozen run of E209 (`withheld-E209`); skipped where they are not."""

from __future__ import annotations

import json

import pytest

q = pytest.importorskip("evaluations.consultation")
pairs = pytest.importorskip("evaluations.consultation_pairs")
BASELINE = "withheld-E209"  # the run of E209, kept read-only: the 24 handoffs as they were found
if not (q.SERVING.exists() and (q.OUT / f"{BASELINE}.json").exists()):
    pytest.skip("no serving bundle or kept E209 run on this machine", allow_module_level=True)

RUN = json.loads((q.OUT / f"{BASELINE}.json").read_text(encoding="utf-8"))
CASES = pairs.kept_cases(q.OUT, BASELINE)
FOUND = [(c, r) for c, r in zip(CASES, RUN["results"], strict=True) if r.get("path") == "urgent" and r["questions"]]


def test_the_frozen_run_holds_the_24_handoffs_found_through_a_question():
    assert len(FOUND) == 24
    assert sum(1 for _, r in FOUND if len(r["questions"]) > 5) == 5  # found after question 5


def test_every_handoff_found_through_a_question_is_kept():
    bundle = q._bundle()
    results = q.evaluate(bundle, "current", False, [c for c, _ in FOUND])["results"]
    lost = [(pairs.case_id(c), r["urgency"], now["urgency"]) for (c, r), now in zip(FOUND, results, strict=True)
            if now["urgency"] != r["urgency"]]  # fmt: skip
    assert lost == []


# The owner's audit of f6964ce: two frozen routine consultations that reach the limit of ten questions would reach an
# emergency with more questions (an offline sensitivity check: the product's limit stays ten). At ten they are recorded as
# strict expected failures, so that a change that finds them earlier is noticed; at fifteen the emergency is checked.
LATE = {222: ("404ca4a2b362a3ae", 15), 410: ("367e2e60e49ac7c1", 13)}


def _late(index, limit):
    from feeltriva_clinical import engine

    case = CASES[index]
    assert pairs.case_id(case) == LATE[index][0]
    old = engine.MAX_FOLLOW_UPS
    engine.MAX_FOLLOW_UPS = limit
    try:
        return q.evaluate(q._bundle(), "current", False, [case])["results"][0]
    finally:
        engine.MAX_FOLLOW_UPS = old


@pytest.mark.parametrize("index", sorted(LATE))
def test_with_fifteen_questions_the_emergency_is_reached(index):
    result = _late(index, 15)
    assert (result["urgency"], len(result["questions"])) == ("emergency", LATE[index][1])


@pytest.mark.xfail(
    strict=True, reason="E211: within ten questions the warning sign is not asked yet (the owner's audit)"
)
@pytest.mark.parametrize("index", sorted(LATE))
def test_within_ten_questions_the_emergency_is_reached(index):
    assert _late(index, 10)["urgency"] == "emergency"


# The owner's audit of be9c47b: the complete-history population's handoffs found through a question (case 24,
# df1c052be914fd0b, "I have bloated stomach.", urgent at question 10, among them) keep their outcome too.
def test_every_handoff_found_through_a_question_in_the_complete_histories_is_kept():
    from evaluations import histories as h

    path = h.KEPT / "product.json"
    if not path.exists():
        pytest.skip("no complete-history run on this machine")
    run = json.loads(path.read_text(encoding="utf-8"))
    found = [
        (c, r) for c, r in zip(run["cases"], run["results"], strict=True) if r["path"] == "urgent" and r["questions"]
    ]
    assert len(found) == 12 and any(r["case_id"] == "df1c052be914fd0b" for _, r in found)
    results = q.evaluate(q._bundle(), "current", False, [c for c, _ in found])["results"]
    lost = [(r["case_id"], r["urgency"], now["urgency"]) for (_, r), now in zip(found, results, strict=True)
            if now["urgency"] != r["urgency"]]  # fmt: skip
    assert lost == []
