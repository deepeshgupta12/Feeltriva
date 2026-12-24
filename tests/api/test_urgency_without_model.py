"""BUG-077 (E194): urgency screening does not depend on the language model.

The word matcher (no model, nothing sent) reads every message and every free-text answer before the model does. A sign
it finds that meets an emergency rule is shown at once, without asking the model; otherwise the model reads the message
and may add details that escalate further. When the model fails (a timeout, a refused connection, a rate limit, a
refusal, a malformed answer), the matcher's findings are screened all the same: an urgent finding is stored and shown,
an urgent conversation stays urgent, and only a message in which nothing urgent is found is refused with "nothing was
saved". Nothing is sent anywhere: the models here are stand-ins. No clinical threshold is added; the rules are the
approved ones, read as before."""

from __future__ import annotations

import json
import uuid
from typing import Any

import anthropic
import httpx
import pytest
from feeltriva_clinical import ReleaseBundle, load_fixture_bundle
from feeltriva_llm import ExtractionError, MockExtractor
from feeltriva_llm import anthropic_provider as ap

from tests.api.test_urgency_stands_alone import SERVING, _served, words_that_fire
from tests.conftest import DEFAULT_ANSWERS, Api
from tests.unit.test_llm_anthropic import ALLOWED, REQUEST, Client, answer

MARKER = "I have the escalation marker"


class NotAsked(MockExtractor):
    """A model that must not be asked to read a message: the emergency is shown without it."""

    def extract(self, message: str, vocabulary: Any) -> Any:
        raise AssertionError("the model was asked to read the message before the emergency was shown")


class Down:
    """A model that fails to answer: what the provider raises for a timeout, a refusal or a malformed answer."""

    version = "down"

    def __init__(self, reason: str = "the provider did not answer in time") -> None:
        self.reason, self.asked = reason, 0

    def extract(self, message: str, vocabulary: Any) -> Any:
        self.asked += 1
        raise ExtractionError(self.reason)

    def match_places(self, lines: Any, places: Any) -> Any:
        self.asked += 1
        raise ExtractionError(self.reason)


def _caller(client, api: Api) -> Api:
    return Api(client, subject=api.subject)


def _emergency_fixture() -> ReleaseBundle:
    bundle = load_fixture_bundle()
    rules = [r.model_copy(update={"action": r.action.model_copy(update={"urgency": "emergency"})})
             if r.action.type == "escalate" else r for r in bundle.rules]  # fmt: skip
    return bundle.model_copy(update={"rules": rules})


def test_an_emergency_the_words_name_is_shown_without_asking_the_model(container, settings, api: Api):
    caller = _caller(_served(container, settings, _emergency_fixture(), NotAsked()), api)
    sid = caller.start({"age_years": 30}).json()["session_id"]
    session = caller.text(sid, 0, MARKER)
    assert session.status_code == 200, session.json()
    body = session.json()
    assert body["state"] == "urgent_handoff" and body["observation_version"] == 1 and body["reading"] == "words"
    result = caller.assess(sid, 1).json()
    assert (result["status"], result["urgency"], result["candidates"]) == ("urgent_handoff", "emergency", [])


def _provider(outcome: Any) -> Any:
    return ap.AnthropicProvider(ALLOWED, client=Client(outcome))


RATE_LIMITED = anthropic.RateLimitError("busy", response=httpx.Response(429, request=REQUEST), body=None)


@pytest.mark.parametrize(
    "model",
    [
        pytest.param(lambda: Down(), id="extraction-error"),
        pytest.param(lambda: _provider(anthropic.APITimeoutError(request=REQUEST)), id="timeout"),
        pytest.param(lambda: _provider(anthropic.APIConnectionError(request=REQUEST)), id="unreachable"),
        pytest.param(lambda: _provider(RATE_LIMITED), id="rate-limited"),
        pytest.param(lambda: _provider(answer({"observations": []}, stop="refusal")), id="refusal"),
        pytest.param(lambda: _provider(answer("{not json")), id="malformed"),
    ],
)
def test_a_warning_sign_is_screened_and_stored_whatever_way_the_model_fails(container, settings, api: Api, model):
    caller = _caller(_served(container, settings, load_fixture_bundle(), model()), api)
    sid = caller.start({"age_years": 30}).json()["session_id"]
    session = caller.text(sid, 0, MARKER)
    assert session.status_code == 200, session.json()
    body = session.json()
    assert (body["state"], body["observation_version"], body["reading"]) == ("urgent_handoff", 1, "words")
    assert "reply" not in body  # the reviewed urgent message stands alone
    assert caller.get(sid).json()["state"] == "urgent_handoff"  # stored, not only answered
    result = caller.assess(sid, 1).json()
    assert (result["status"], result["urgency"]) == ("urgent_handoff", "urgent")


@pytest.mark.parametrize("words", ["I have alpha", "I don't have the escalation marker",
                                   "I'm not sure if I have the escalation marker"])  # fmt: skip
def test_without_a_warning_sign_stated_an_outage_saves_nothing_and_says_so(container, settings, api: Api, words):
    """A denied or uncertain sign is not counted as present (whether it should escalate is listed for clinical
    review); the refusal says truthfully that nothing was saved."""
    caller = _caller(_served(container, settings, load_fixture_bundle(), Down()), api)
    sid = caller.start({"age_years": 30}).json()["session_id"]
    refused = caller.text(sid, 0, words)
    assert refused.status_code == 503 and refused.json()["code"] == "extraction_unavailable"
    assert "Nothing was saved" in refused.json()["message"] and refused.json()["retryable"]
    session = caller.get(sid).json()
    assert (session["observation_version"], session["observations"], session["state"]) == (0, [], "intake")


def test_a_model_that_finds_nothing_still_lets_the_words_count(container, settings, api: Api):
    """An empty reading is not a failure: the matcher's findings are kept and the conversation goes on."""
    from tests.api.test_urgency_stands_alone import Blind

    caller = _caller(_served(container, settings, load_fixture_bundle(), Blind()), api)
    sid = caller.start({"age_years": 30}).json()["session_id"]
    body = caller.text(sid, 0, MARKER).json()
    assert body["state"] == "urgent_handoff" and "reading" not in body


def test_an_urgent_conversation_stays_urgent_when_a_later_message_cannot_be_read(container, settings, api: Api):
    first = _caller(_served(container, settings, load_fixture_bundle(), MockExtractor()), api)
    sid = first.start({"age_years": 30}).json()["session_id"]
    assert first.text(sid, 0, MARKER).json()["state"] == "urgent_handoff"
    later = _caller(_served(container, settings, load_fixture_bundle(), Down()), api)
    body = later.text(sid, 1, "I also have alpha").json()
    assert (body["state"], body["observation_version"], body["reading"]) == ("urgent_handoff", 2, "words")
    assert later.assess(sid, 2).json()["urgency"] == "urgent"


def test_a_correction_is_screened_again_without_the_model(container, settings, api: Api):
    caller = _caller(_served(container, settings, load_fixture_bundle(), Down()), api)
    sid = caller.start({"age_years": 30}).json()["session_id"]
    body = caller.text(sid, 0, MARKER).json()
    (marker,) = [o for o in body["observations"] if o["feature_id"] == "fx.escalation_marker"]
    corrected = caller.observe(sid, 1, [{"feature_id": "fx.escalation_marker", "presence": "absent", "confirmed": True,
                                         "supersedes": marker["observation_id"]}])  # fmt: skip
    assert corrected.status_code == 200, corrected.json()
    assert corrected.json()["state"] != "urgent_handoff"


def _where_bundle() -> ReleaseBundle:
    """The fixture with every question about a detail asked as "where", in words (E2E1f3b)."""
    bundle = load_fixture_bundle()
    where = {"type": "free_text", "options": [{"value": "p.left", "label": "left side"},
                                              {"value": "p.right", "label": "right side"}]}  # fmt: skip
    questions = [q.model_copy(update={"answer_schema": where, "option_presence": {}}) if q.stores != "context" else q
                 for q in bundle.questions]  # fmt: skip
    return bundle.model_copy(update={"questions": questions})


@pytest.mark.parametrize("model", [MockExtractor, Down], ids=["model-up", "model-down"])
def test_a_warning_sign_written_in_a_free_text_answer_is_screened(container, settings, api: Api, model):
    caller = _caller(_served(container, settings, _where_bundle(), MockExtractor()), api)
    sid = caller.start({"age_years": 30}).json()["session_id"]
    session = caller.text(sid, 0, "I have alpha").json()
    question = caller.next_question(sid, session["observation_version"]).json()
    assert question["answer_schema"]["type"] == "free_text"
    answering = _caller(_served(container, settings, _where_bundle(), model()), api)
    answered = answering.answer(sid, session["observation_version"], question["question_id"],
                                "on the left side, and now I have the escalation marker")  # fmt: skip
    assert answered.status_code == 200, answered.json()
    assert answered.json()["state"] == "urgent_handoff"
    assert caller.get(sid).json()["state"] == "urgent_handoff"


@pytest.mark.skipif(not SERVING.exists(), reason="the serving bundle is written outside Git (data/derived)")
def test_every_rule_of_the_serving_bundle_fires_from_a_persons_words_with_the_model_down(container, settings, api):
    bundle = ReleaseBundle.model_validate(json.loads(SERVING.read_text(encoding="utf-8")))
    first = sorted(bundle.rules, key=lambda r: r.priority)
    model = Down()
    caller = _caller(_served(container, settings, bundle, model), api)
    for name in (lambda f: f.aliases[0], lambda f: f.preferred_name):  # a stored name, and the everyday words
        for rule in [r for r in first if r.action.type == "escalate"]:
            details = words_that_fire(rule.condition_ast)
            assert details is not None, rule.rule_id
            words = ". ".join(name(bundle.feature(f)) for f in details)
            sid = caller.start({"age_years": 30}).json()["session_id"]
            session = caller.text(sid, 0, f"I have this. {words}.")
            assert session.status_code == 200, (rule.rule_id, words, session.json())
            result = caller.assess(sid, 1).json()
            shown = next(r for r in first if r.action.text == result["next_action"]["text"])
            assert result["status"] == "urgent_handoff" and shown.priority <= rule.priority, (rule.rule_id, words)
            assert result["urgency"] == shown.action.urgency, rule.rule_id
    emergencies = sum(1 for r in first if r.action.type == "escalate" and r.action.urgency == "emergency")
    assert emergencies == 12 and model.asked > 0  # the model is still asked when the words alone are not an emergency


@pytest.mark.skipif(not SERVING.exists(), reason="the serving bundle is written outside Git (data/derived)")
def test_several_warning_signs_at_once_show_the_rule_checked_first(container, settings, api):
    bundle = ReleaseBundle.model_validate(json.loads(SERVING.read_text(encoding="utf-8")))
    first = [r for r in sorted(bundle.rules, key=lambda r: r.priority) if r.action.type == "escalate"]
    emergency, urgent = first[0], first[-1]
    words = ". ".join(
        bundle.feature(f).aliases[0] for r in (urgent, emergency) for f in words_that_fire(r.condition_ast) or []
    )
    caller = _caller(_served(container, settings, bundle, Down()), api)
    sid = caller.start({"age_years": 30}).json()["session_id"]
    assert caller.text(sid, 0, f"I have this. {words}.").status_code == 200
    result = caller.assess(sid, 1).json()
    assert result["next_action"]["text"] == emergency.action.text and result["urgency"] == "emergency"


def test_a_failing_classifier_or_evidence_gives_no_result_rather_than_a_reassuring_one(container, settings, api: Api):
    """Without a warning sign, the parts after the check (here all failing if called) give "no assessment could be
    made", never a result that looks reassuring; with one, they are never asked (test_urgency_stands_alone.py)."""
    caller = _caller(_served(container, settings, load_fixture_bundle(), MockExtractor()), api)
    sid = caller.start({"age_years": 30}).json()["session_id"]
    given = caller.observe(sid, 0, [{"feature_id": "fx.signal_alpha", "presence": "present", "confirmed": True}]).json()
    session = caller.answer_all(given, DEFAULT_ANSWERS)
    result = caller.assess(sid, session["observation_version"])
    assert result.status_code == 503 and result.json()["code"] == "assessment_unavailable", result.json()
    assert caller.get(sid).json()["state"] == "system_unavailable"


# ---- Milestone 1A (E195): the owner's defects of 2026-12-23 -------------------------------------------------------
@pytest.mark.parametrize("model", [MockExtractor, Down], ids=["reader-finds-no-place", "reader-down"])
def test_a_warning_sign_in_an_answer_naming_no_place_is_screened_not_refused(container, settings, api: Api, model):
    """Defect A: a "where" answer with a warning sign but no place the reader knows was refused (422) before the check."""
    caller = _caller(_served(container, settings, _where_bundle(), MockExtractor()), api)
    sid = caller.start({"age_years": 30}).json()["session_id"]
    session = caller.text(sid, 0, "I have alpha").json()
    question = caller.next_question(sid, session["observation_version"]).json()
    answering = _caller(_served(container, settings, _where_bundle(), model()), api)
    answered = answering.answer(sid, session["observation_version"], question["question_id"], MARKER)
    assert answered.status_code == 200, answered.json()
    assert (answered.json()["state"], answered.json()["reading"]) == ("urgent_handoff", "words")
    other = caller.start({"age_years": 30}).json()["session_id"]
    first = caller.text(other, 0, "I have alpha").json()
    asked = caller.next_question(other, first["observation_version"]).json()
    refused = answering.answer(other, first["observation_version"], asked["question_id"], "somewhere odd")
    assert refused.status_code in (422, 503)  # no warning sign and no place: refused as before


class PlacesNotAsked(MockExtractor):
    def match_places(self, lines: Any, places: Any) -> Any:
        raise AssertionError("the place reader was asked before the emergency was shown")


def test_an_emergency_in_an_answer_is_shown_without_reading_the_place(container, settings, api: Api):
    bundle = _emergency_fixture().model_copy(update={"questions": _where_bundle().questions})
    caller = _caller(_served(container, settings, bundle, MockExtractor()), api)
    sid = caller.start({"age_years": 30}).json()["session_id"]
    session = caller.text(sid, 0, "I have alpha").json()
    question = caller.next_question(sid, session["observation_version"]).json()
    answering = _caller(_served(container, settings, bundle, PlacesNotAsked()), api)
    answered = answering.answer(sid, session["observation_version"], question["question_id"], f"left side. {MARKER}")
    assert answered.status_code == 200, answered.json()
    assert answered.json()["state"] == "urgent_handoff"


def _serving() -> ReleaseBundle:
    return ReleaseBundle.model_validate(json.loads(SERVING.read_text(encoding="utf-8")))


@pytest.mark.skipif(not SERVING.exists(), reason="the serving bundle is written outside Git (data/derived)")
@pytest.mark.parametrize(
    ("words", "urgency"),
    [
        ("I don't have chest pain and sweating.", None),
        ("I don’t have chest pain and sweating.", None),
        ("I have no fever but I have chest pain and sweating.", "emergency"),
        ("I have no fever, but I have chest pain and sweating.", "emergency"),
        ("I have no fever and I have chest pain and sweating.", "emergency"),  # the owner's audit, 2026-12-24
        ("I don't have fever and I don't have chest pain and sweating.", None),
        ("I have chest pain but I am not sweating.", "urgent"),
        # Pinned as read today; the clinician decides whether these should escalate (decisions 6 and 14).
        ("My father has chest pain and sweating.", "emergency"),
        ("I had chest pain yesterday but I do not have it now.", "urgent"),
    ],
)
def test_the_owners_sentences_with_the_model_down(container, settings, api: Api, words, urgency):
    caller = _caller(_served(container, settings, _serving(), Down()), api)
    sid = caller.start({"age_years": 60}).json()["session_id"]
    sent = caller.text(sid, 0, words)
    if urgency is None:
        assert sent.status_code == 503 and "Nothing was saved" in sent.json()["message"], sent.json()
    else:
        assert sent.status_code == 200, sent.json()
        assert caller.assess(sid, 1).json()["urgency"] == urgency


@pytest.mark.skipif(not SERVING.exists(), reason="the serving bundle is written outside Git (data/derived)")
@pytest.mark.xfail(strict=True, reason="needs the reviewed everyday urgency vocabulary (E195): 'short of breath' and "
                   "'crushing pain in the middle of my chest' are not in the approved vocabulary")  # fmt: skip
def test_the_crushing_chest_pain_of_the_demonstration_is_an_emergency_with_the_model_down(
    container, settings, api: Api
):
    caller = _caller(_served(container, settings, _serving(), Down()), api)
    sid = caller.start({"age_years": 55}).json()["session_id"]
    words = ("About an hour ago I got a heavy, crushing pain in the middle of my chest that spreads to my left arm. "
             "I'm sweating and short of breath.")  # fmt: skip
    assert caller.text(sid, 0, words).status_code == 200
    assert caller.assess(sid, 1).json()["urgency"] == "emergency"


@pytest.mark.skipif(not SERVING.exists(), reason="the serving bundle is written outside Git (data/derived)")
@pytest.mark.parametrize(
    ("words", "urgency"),
    [
        ("I have chest  pain and sweating.", "emergency"),
        ("I have chest\r\npain and sweating.", "emergency"),
        ("I have chest pain—I'm sweating.", "emergency"),
        ("No fever\nI have chest pain and sweating.", "emergency"),
        ("I don't have chest  pain and sweating.", None),  # negative control
    ],
)
def test_e197_formatting_does_not_change_the_outcome_with_the_model_down(container, settings, api: Api, words, urgency):
    caller = _caller(_served(container, settings, _serving(), Down()), api)
    sid = caller.start({"age_years": 60}).json()["session_id"]
    sent = caller.text(sid, 0, words)
    if urgency is None:
        assert sent.status_code == 503
    else:
        assert sent.status_code == 200 and caller.assess(sid, 1).json()["urgency"] == urgency


# ---- BUG-089 (E197): a fast words-only emergency must not lose what the model would have read ----------------------
class LikeClaude(MockExtractor):
    """A stand-in that reads "short of breath" as Claude does (the vocabulary has "shortness of breath"); counts."""

    version, asked = "like-claude", 0

    def extract(self, message: str, vocabulary: Any) -> Any:
        type(self).asked += 1
        return super().extract(message.replace("short of breath", "shortness of breath"), vocabulary)


CASE_F = "I have chest pain, I'm short of breath and I'm sweating."


def _confirm(caller: Api, sid: str, session: dict, name: str, bundle: ReleaseBundle) -> Any:
    """The person confirms a detail: a change that is not a removal."""
    feature = next(f.feature_id for f in bundle.features if f.preferred_name == name)
    (row,) = [o for o in session["observations"] if o["feature_id"] == feature]
    return caller.observe(sid, session["observation_version"], [{"feature_id": feature, "presence": "present",
                          "confirmed": True, "supersedes": row["observation_id"]}])  # fmt: skip


def _remove(caller: Api, sid: str, session: dict, name: str, bundle: ReleaseBundle) -> Any:
    feature = next(f.feature_id for f in bundle.features if f.preferred_name == name)
    (row,) = [o for o in session["observations"] if o["feature_id"] == feature]
    return caller.observe(sid, session["observation_version"], [{"feature_id": feature, "presence": "absent",
                          "confirmed": True, "supersedes": row["observation_id"]}])  # fmt: skip


@pytest.mark.skipif(not SERVING.exists(), reason="the serving bundle is written outside Git (data/derived)")
def test_a_correction_after_a_words_only_emergency_reads_the_message_first(container, settings, api: Api):
    bundle = _serving()
    LikeClaude.asked = 0
    caller = _caller(_served(container, settings, bundle, LikeClaude()), api)
    sid = caller.start({"age_years": 60}).json()["session_id"]
    first = caller.text(sid, 0, CASE_F).json()
    assert first["state"] == "urgent_handoff" and first["reading"] == "words" and LikeClaude.asked == 0
    corrected = _remove(caller, sid, first, "chest pain", bundle)
    assert corrected.status_code == 200, corrected.json()
    body = corrected.json()
    assert LikeClaude.asked == 1  # the unread message was read before the correction was screened
    assert body["state"] == "urgent_handoff" and "reading" not in body  # breathlessness, as with Claude
    chest = next(f.feature_id for f in bundle.features if f.preferred_name == "chest pain")
    assert all(o["presence"] == "absent" for o in body["observations"] if o["feature_id"] == chest)  # the person's word
    again = _confirm(caller, sid, body, "sweating", bundle)
    assert again.status_code == 200 and LikeClaude.asked == 1, (
        again.json()
    )  # read once: a later change does not read it again
    assert caller.get(sid).json()["state"] == "urgent_handoff"  # reopened: as stored


@pytest.mark.skipif(not SERVING.exists(), reason="the serving bundle is written outside Git (data/derived)")
def test_when_the_message_cannot_be_read_again_the_reassessment_says_it_is_incomplete(container, settings, api: Api):
    bundle = _serving()
    caller = _caller(_served(container, settings, bundle, Down()), api)
    sid = caller.start({"age_years": 60}).json()["session_id"]
    first = caller.text(sid, 0, CASE_F).json()
    corrected = _remove(caller, sid, first, "chest pain", bundle).json()
    assert corrected["reading"] == "incomplete"
    later = _caller(_served(container, settings, bundle, LikeClaude()), api)
    retried = _confirm(later, sid, corrected, "sweating", bundle).json()  # the model back: read now
    assert retried["state"] == "urgent_handoff" and "reading" not in retried


def test_the_words_of_a_free_text_answer_are_kept_and_read_later(container, settings, api: Api):
    bundle = _emergency_fixture().model_copy(update={"questions": _where_bundle().questions})
    caller = _caller(_served(container, settings, bundle, MockExtractor()), api)
    sid = caller.start({"age_years": 30}).json()["session_id"]
    session = caller.text(sid, 0, "I have alpha").json()
    question = caller.next_question(sid, session["observation_version"]).json()
    answer = f"left side. {MARKER}"
    body = caller.answer(sid, session["observation_version"], question["question_id"], answer).json()
    assert body["reading"] == "words"
    kept = [container.assessments._cipher.decrypt(m.encrypted_content)
            for m in container.conversations.transcript(f"dev:{api.subject}", uuid.UUID(sid)) if m.role == "answer"]  # fmt: skip
    assert kept == [answer]  # the person's own answer, encrypted and kept as their messages are


def test_an_incomplete_reassessment_is_said_on_every_reading_until_the_message_is_read(container, settings, api: Api):
    """The owner's audit of 2026-12-24 (P0): with the model down, a correction after a words-only emergency is said to be
    incomplete; that stays said when the conversation is opened again (REST and MCP), through later answers and in the
    summary; no routine result is made while a message is unread; once the model is back it is read, and only then is
    the warning gone."""
    from tests.mcp.test_mcp_parity import Mcp

    bundle = _emergency_fixture()
    down = _caller(_served(container, settings, bundle, Down()), api)
    sid = down.start({"age_years": 30}).json()["session_id"]
    first = down.text(sid, 0, f"I have alpha. {MARKER}").json()
    assert first["state"] == "urgent_handoff" and first["reading"] == "words"
    marker = next(o for o in first["observations"] if o["feature_id"] != "fx.signal_alpha")
    removed = down.observe(sid, first["observation_version"], [{"feature_id": marker["feature_id"], "presence": "absent",
                           "confirmed": True, "supersedes": marker["observation_id"]}]).json()  # fmt: skip
    assert removed["state"] != "urgent_handoff" and removed["reading"] == "incomplete"
    assert down.get(sid).json()["reading"] == "incomplete"  # opened again
    assert Mcp(container, subject=f"dev:{api.subject}").call("get_assessment_session", session_id=sid)["reading"] == (
        "incomplete"
    )
    session = down.answer_all(down.confirm_all(removed), DEFAULT_ANSWERS)
    assert session["reading"] == "incomplete"  # every later change says it too
    version = session["observation_version"]
    refused = down.assess(sid, version)
    assert refused.status_code == 503 and refused.json()["code"] == "reading_incomplete" and refused.json()["retryable"]
    assert down.get(sid).json()["observation_version"] == version  # nothing was saved
    summary = down.summary(sid, version).json()["summary_text"]
    assert "Some of what you wrote could not be read yet" in summary

    back = api  # the service as configured for the tests, its reader working
    result = back.assess(sid, version)  # read now: nothing new found, so the result is of these details
    assert result.status_code == 200, result.json()
    assert "reading" not in back.get(sid).json()
    assert "could not be read yet" not in back.summary(sid, back.get(sid).json()["observation_version"]).json()[
        "summary_text"
    ]


class FindsMore(MockExtractor):
    """A reader that finds in a message one detail the word matcher did not (as the model finds breathlessness)."""

    def extract(self, message: str, vocabulary: Any) -> Any:
        from dataclasses import replace

        from feeltriva_llm import ExtractedObservation

        found = super().extract(message, vocabulary)
        extra = ExtractedObservation("fx.signal_epsilon", 0, 1, message[:1], "present")
        return replace(found, observations=(*found.observations, extra))


def test_a_result_asked_for_once_the_model_is_back_first_stores_what_it_reads(container, settings, api: Api):
    """E199: when the unread message, read at last, gives a new detail, it is stored and the caller is asked to refresh;
    the next answer is of the details as they now are, with nothing left unread."""
    bundle = _emergency_fixture()
    down = _caller(_served(container, settings, bundle, Down()), api)
    sid = down.start({"age_years": 30}).json()["session_id"]
    first = down.text(sid, 0, f"I have alpha. {MARKER}").json()
    marker = next(o for o in first["observations"] if o["feature_id"] != "fx.signal_alpha")
    removed = down.observe(sid, first["observation_version"], [{"feature_id": marker["feature_id"], "presence": "absent",
                           "confirmed": True, "supersedes": marker["observation_id"]}]).json()  # fmt: skip
    session = down.answer_all(down.confirm_all(removed), DEFAULT_ANSWERS)
    version = session["observation_version"]
    back = _caller(_served(container, settings, bundle, FindsMore()), api)
    changed = back.assess(sid, version)
    assert changed.status_code == 409 and changed.json()["code"] == "stale_observation_version", changed.json()
    now = back.get(sid).json()
    assert now["observation_version"] == version + 1 and "reading" not in now
    assert any(o["feature_id"] == "fx.signal_epsilon" and not o["confirmed"] for o in now["observations"])
    assert back.assess(sid, now["observation_version"]).json()["status"] == "needs_clarification"  # confirm it first


SPEECH = ["I have difficulty speaking.", "I have speech difficulty.", "I have trouble speaking."]
MODES = [
    pytest.param(lambda: MockExtractor(), id="available"),
    pytest.param(lambda: Down(), id="unavailable"),
    pytest.param(lambda: _provider(anthropic.APITimeoutError(request=REQUEST)), id="timeout"),
    pytest.param(lambda: _provider(answer("{not json")), id="malformed"),
]


@pytest.mark.skipif(not SERVING.exists(), reason="the serving bundle is written outside Git (data/derived)")
@pytest.mark.parametrize("model", MODES)
@pytest.mark.parametrize("words", SPEECH)
def test_every_way_of_saying_trouble_speaking_is_an_emergency_in_every_model_mode(
    container, settings, api: Api, words, model
):
    """The owner's audit of 2026-12-24 (P0, E200): "difficulty speaking" named a twin of the stroke rule's sign, shown in the
    same words ("trouble speaking", "Do you have trouble speaking?"), that no rule named: with the model down, a 503."""
    caller = _caller(_served(container, settings, _serving(), model()), api)
    sid = caller.start({"age_years": 60}).json()["session_id"]
    sent = caller.text(sid, 0, words)
    assert sent.status_code == 200, sent.json()
    assert sent.json()["state"] == "urgent_handoff"
    assert caller.assess(sid, sent.json()["observation_version"]).json()["urgency"] == "emergency"


@pytest.mark.skipif(not SERVING.exists(), reason="the serving bundle is written outside Git (data/derived)")
def test_a_yes_to_the_same_question_asked_of_a_twin_is_screened_as_the_rules_sign(container, settings, api: Api):
    """Each concept shown in the same words as a sign an urgency rule names (E200): confirmed present, as a "yes" to its
    question records it, it gives the rule's urgent message."""
    from feeltriva_api.alike import twins

    bundle = _serving()
    pairs = twins(bundle)
    assert {(sign, twin) for sign, found in pairs.items() for twin in found} == {
        ("feat_b5926ba67bca6d17", "feat_26097e1a1829d29b"),  # trouble speaking
        ("feat_08776c52f04facce", "feat_9225df7150dd184f"),  # trouble swallowing
        ("feat_56690981e533f44b", "feat_9225df7150dd184f"),
        ("feat_ee38b36fc7b92ee3", "feat_85f29f52224c8781"),  # sensitivity to light
    }
    caller = _caller(_served(container, settings, bundle, Down()), api)
    for twin in {twin for found in pairs.values() for twin in found}:
        sid = caller.start({"age_years": 60}).json()["session_id"]
        body = caller.observe(sid, 0, [{"feature_id": twin, "presence": "present", "confirmed": True}]).json()
        screened = caller.assess(sid, body["observation_version"]).json()
        # The rules that name these signs need more than the one sign except for the stroke rule; what is pinned here is
        # that the twin counts exactly as its sign does.
        sign = next(sign for sign, found in pairs.items() if twin in found)
        sid2 = caller.start({"age_years": 60}).json()["session_id"]
        alone = caller.observe(sid2, 0, [{"feature_id": sign, "presence": "present", "confirmed": True}]).json()
        assert (body["state"], screened["urgency"]) == (alone["state"], caller.assess(sid2, alone["observation_version"]).json()["urgency"]), twin


def test_a_question_asked_in_the_same_words_of_two_concepts_is_asked_once(container, settings, api: Api):
    """Milestone 4B (E201, the owner's breathlessness journey: "Are you short of breath?" twice in a row): the answer is
    recorded for every concept asked in exactly those words that has no record yet, as the answer to its own question;
    nothing is merged, and the second question is not asked."""
    bundle = load_fixture_bundle()
    beta = next(q for q in bundle.questions if q.question_id == "fx.q.beta")
    twin = beta.model_copy(update={"question_id": "fx.q.epsilon", "feature_id": "fx.signal_epsilon"})
    bundle = bundle.model_copy(update={"questions": [*bundle.questions, twin]})
    caller = _caller(_served(container, settings, bundle, MockExtractor()), api)
    sid = caller.start({"age_years": 30}).json()["session_id"]
    session = caller.confirm_all(caller.text(sid, 0, "I have alpha").json())
    asked = []
    while True:
        q = caller.next_question(sid, session["observation_version"])
        if q.status_code == 204:
            break
        question = q.json()
        asked.append(question["question_id"])
        answer = "yes" if question["question_id"] in ("fx.q.beta", "fx.q.epsilon") else DEFAULT_ANSWERS.get(
            question["question_id"], "no")
        session = caller.answer(sid, session["observation_version"], question["question_id"], answer).json()
    assert asked.count("fx.q.beta") + asked.count("fx.q.epsilon") == 1, asked
    both = {o["feature_id"]: o for o in session["observations"] if o["feature_id"] in ("fx.signal_beta", "fx.signal_epsilon")}
    assert {f: (o["presence"], o["confirmed"]) for f, o in both.items()} == {
        "fx.signal_beta": ("present", True), "fx.signal_epsilon": ("present", True)}
