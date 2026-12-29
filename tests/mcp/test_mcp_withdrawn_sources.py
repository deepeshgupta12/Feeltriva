"""The owner's audit of 006e065 (P0): a result made before a source was withdrawn shows, over MCP as over REST, only what is
served now, when it is read again and when the same request is answered again from its stored copy. Synthetic fixture."""

from __future__ import annotations

from tests.conftest import CONSENT, DEFAULT_ANSWERS
from tests.mcp.test_mcp_parity import Mcp


def test_a_result_read_again_over_mcp_no_longer_cites_a_withdrawn_source(container, monkeypatch):
    mcp = Mcp(container)
    sid = mcp.call("start_assessment", consent_version=CONSENT, demographics={"age_years": 30})["session_id"]
    m = mcp.call("submit_observations", session_id=sid, observation_version=0, text="I have alpha")
    confirm = [{"feature_id": o["feature_id"], "presence": o["presence"], "confirmed": True,
                "supersedes": o["observation_id"]} for o in m["observations"]]  # fmt: skip
    m = mcp.call("submit_observations", session_id=sid, observation_version=1, observations=confirm)
    while (q := mcp.call("get_next_question", session_id=sid, observation_version=m["observation_version"])["question"]):
        m = mcp.call("submit_answer", session_id=sid, observation_version=m["observation_version"],
                     question_id=q["question_id"], answer=DEFAULT_ANSWERS[q["question_id"]])  # fmt: skip
    key = "withdrawn-source-replay"
    made = mcp.call("assess_session", session_id=sid, observation_version=m["observation_version"], idempotency_key=key)
    assert made["candidates"] and made["evidence"], "precondition: the result cites evidence"
    assert mcp.call("get_current_assessment", session_id=sid) == made  # nothing withdrawn: unchanged

    # The evidence it cites is withdrawn from what is served.
    evidence = container.assessments._evidence
    monkeypatch.setattr(evidence, "get_many", lambda ids: {})
    for again in (
        mcp.call("get_current_assessment", session_id=sid),
        mcp.call("assess_session", session_id=sid, observation_version=m["observation_version"], idempotency_key=key),
    ):
        assert (again["candidates"], again["evidence"], again["evidence_ids"]) == ([], [], [])
        assert again["assessment_id"] == made["assessment_id"]  # the same stored result, shown as served now
