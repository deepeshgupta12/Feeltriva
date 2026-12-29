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
