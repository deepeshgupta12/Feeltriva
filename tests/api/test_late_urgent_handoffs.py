"""P0 of the owner's audit of 2026-12-28: the review after five questions lost five urgent handoffs that ordinary follow-up
questions (not those of an urgency rule already opened) found at questions 6 to 10. The five cases, pinned here as the
evaluation had them (records 49, 162, 186, 214 and 398 of the frozen cases), must reach their handoff whatever stopping rule is
in force. Synthetic cases; whether each disposition is clinically right is for the clinician."""

from __future__ import annotations

import json
from typing import Any

import pytest
from feeltriva_clinical import ReleaseBundle
from feeltriva_clinical.answers import NOT_SURE

from tests.api.test_overlapping_evidence import Names
from tests.api.test_urgency_stands_alone import SERVING, _served
from tests.conftest import Api

CASES = [  # message, the person's details (the truth), a detail they correct to "not there", the expected urgency
    pytest.param("I have stomach pain and dizziness.", ["feat_4efc08c64cf20ab5", "feat_776ca07cbcfabc51",
                 "feat_47df24df96cfdb19", "feat_b1511bcdaa7a911e"], "feat_35be0fa611e43c36", "emergency", id="49-throat"),  # fmt: skip
    pytest.param("I have reduced eyesight.", ["feat_bfbb297ec50471a3", "feat_72389d820e0e6a53", "feat_9383148c5588ba29",
                 "feat_35be0fa611e43c36", "feat_a1944a992a6a7a4c"], None, "urgent", id="162-pregnancy-bleeding"),  # fmt: skip
    pytest.param("I have feeling depressed.", ["feat_74fd2e753c4e2cd9", "feat_eddf2cdf1305949c", "feat_bc3bdde05d094430",
                 "feat_196e3d5ef851c043", "feat_d8c8d400493d26cd"], None, "emergency", id="186-swollen-lips"),  # fmt: skip
    pytest.param("I have weak elbow.", ["feat_b527021d28daa318", "feat_4deb5e4901555ec2", "feat_6035d278aab61595"], None,
                 "urgent", id="214-sharp-chest-pain"),  # fmt: skip
    pytest.param("I have dizziness.", ["feat_35be0fa611e43c36", "feat_26097e1a1829d29b", "feat_f29e815911730446",
                 "feat_74fd2e753c4e2cd9"], None, "emergency", id="398-trouble-speaking"),  # fmt: skip
]


@pytest.mark.skipif(not SERVING.exists(), reason="the serving bundle is written outside Git (data/derived)")
@pytest.mark.parametrize(("message", "truth", "corrected", "urgency"), CASES)
def test_a_warning_sign_found_by_a_late_ordinary_question_still_hands_off(
    container, settings, api: Api, message: str, truth: list[str], corrected: str | None, urgency: str
):
    bundle = ReleaseBundle.model_validate(json.loads(SERVING.read_text(encoding="utf-8")))
    caller = Api(_served(container, settings, bundle, Names(bundle)), subject=api.subject)
    sid = caller.start({"age_years": 45}).json()["session_id"]
    session = caller.text(sid, 0, message).json()
    rows = [o for o in session["observations"] if o["feature_id"] and not o["confirmed"]]
    session = caller.observe(sid, session["observation_version"], [
        {"feature_id": o["feature_id"], "presence": "absent" if o["feature_id"] == corrected else o["presence"],
         "confirmed": True, "supersedes": o["observation_id"]} for o in rows]).json()  # fmt: skip
    questions = {q.question_id: q for q in bundle.questions}
    asked = 0
    while session["state"] != "urgent_handoff" and asked < 12:
        q = caller.next_question(sid, session["observation_version"])
        if q.status_code != 200:
            break
        question: Any = q.json()
        known = questions[question["question_id"]]
        answer = ("yes" if known.feature_id in truth else "no") if known.answer_schema.get("type") == "yes_no_unsure" else NOT_SURE
        session = caller.answer(sid, session["observation_version"], question["question_id"], answer).json()
        asked += 1
    assert session["state"] == "urgent_handoff", f"stopped after {asked} questions, state {session['state']}"
    assert caller.assess(sid, session["observation_version"]).json()["urgency"] == urgency
