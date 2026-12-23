"""BUG-077 (E194): over MCP as over REST, a warning sign is screened when the language model fails, and a message
without one is refused with the same code and words. Nothing is sent anywhere."""

from __future__ import annotations

import dataclasses

from feeltriva_api.auth import ASSESSMENT_SCOPES, Principal
from feeltriva_api.service import AssessmentService
from feeltriva_clinical import load_fixture_bundle
from feeltriva_mcp.server import build_server

from tests.api.test_urgency_stands_alone import Untouchable
from tests.api.test_urgency_without_model import MARKER, Down
from tests.conftest import CONSENT
from tests.mcp.test_mcp_parity import Mcp


def _mcp_with_model_down(container, settings) -> Mcp:
    bundle = load_fixture_bundle()
    service = AssessmentService(
        db=container.db, store=container.conversations, settings=settings, cipher=container.assessments._cipher,
        bundle=bundle, extractor=Down(), candidates=Untouchable(), evidence=Untouchable(), explainer=Untouchable(),
        ordering=Untouchable(),  # type: ignore[arg-type]
    )  # fmt: skip
    mcp = Mcp(container)
    served = dataclasses.replace(container, bundle=bundle, assessments=service)
    mcp.server = build_server(served, lambda: Principal(mcp.subject, frozenset(ASSESSMENT_SCOPES)))
    return mcp


def test_over_mcp_a_warning_sign_is_screened_and_a_plain_message_refused_when_the_model_is_down(container, settings):
    mcp = _mcp_with_model_down(container, settings)
    sid = mcp.call("start_assessment", consent_version=CONSENT)["session_id"]
    session = mcp.call("submit_observations", session_id=sid, observation_version=0, text=MARKER)
    assert (session["state"], session["observation_version"], session["reading"]) == ("urgent_handoff", 1, "words")
    result = mcp.call("assess_session", session_id=sid, observation_version=1)
    assert (result["status"], result["urgency"], result["candidates"]) == ("urgent_handoff", "urgent", [])
    other = mcp.call("start_assessment", consent_version=CONSENT)["session_id"]
    refused = mcp.error("submit_observations", session_id=other, observation_version=0, text="I have alpha")
    assert refused["code"] == "extraction_unavailable" and refused["retryable"]
    assert "Nothing was saved" in refused["message"]


def test_over_mcp_an_excluded_person_is_out_of_scope_and_a_warning_sign_still_escalates(container):
    """Milestone 2 (E196): the exclusions over MCP as over REST."""
    mcp = Mcp(container)
    sid = mcp.call("start_assessment", consent_version=CONSENT, demographics={"for_someone_else": True})["session_id"]
    assert mcp.call("get_assessment_session", session_id=sid)["state"] == "out_of_scope"
    session = mcp.call("submit_observations", session_id=sid, observation_version=0, text=MARKER)
    assert session["state"] == "urgent_handoff"


def test_over_mcp_a_correction_after_a_words_only_emergency_reads_the_message_first(container, settings):
    """BUG-089 (E197) over MCP as over REST."""
    import json

    import pytest
    from feeltriva_clinical import ReleaseBundle

    from tests.api.test_urgency_without_model import CASE_F, SERVING, LikeClaude

    if not SERVING.exists():
        pytest.skip("the serving bundle is written outside Git (data/derived)")
    bundle = ReleaseBundle.model_validate(json.loads(SERVING.read_text(encoding="utf-8")))
    service = AssessmentService(db=container.db, store=container.conversations, settings=settings,
                                cipher=container.assessments._cipher, bundle=bundle, extractor=LikeClaude(),
                                candidates=Untouchable(), evidence=Untouchable(), explainer=Untouchable(),
                                ordering=Untouchable())  # type: ignore[arg-type]  # fmt: skip
    mcp = Mcp(container)
    mcp.server = build_server(dataclasses.replace(container, bundle=bundle, assessments=service),
                              lambda: Principal(mcp.subject, frozenset(ASSESSMENT_SCOPES)))  # fmt: skip
    sid = mcp.call("start_assessment", consent_version=CONSENT, demographics={"age_years": 60})["session_id"]
    first = mcp.call("submit_observations", session_id=sid, observation_version=0, text=CASE_F)
    chest = next(f.feature_id for f in bundle.features if f.preferred_name == "chest pain")
    (row,) = [o for o in first["observations"] if o["feature_id"] == chest]
    corrected = mcp.call("submit_observations", session_id=sid, observation_version=first["observation_version"],
                         observations=[{"feature_id": chest, "presence": "absent", "confirmed": True,
                                        "supersedes": row["observation_id"]}])  # fmt: skip
    assert corrected["state"] == "urgent_handoff"
