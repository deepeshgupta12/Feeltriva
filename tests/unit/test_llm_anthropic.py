"""M5.1: the Anthropic adapter, with a stand-in client. Nothing is sent anywhere.

Checked: refused without each of its four settings, and then no client is made; a good answer becomes observations
whose spans are computed from the person's own words; a timeout, an error of the provider, a refusal, a cut-off
answer, malformed JSON, a quote not in the message and an item not in the vocabulary each raise the error the service
turns into an incomplete state; the explanation cites only the evidence it was given and names no code.
"""

from __future__ import annotations

import json
from types import SimpleNamespace

import anthropic
import httpx2
import pytest
from feeltriva_llm import EvidenceItem, ExplanationError, ExtractionError, VocabularyTerm
from feeltriva_llm import anthropic_provider as ap

VOCAB = [VocabularyTerm("fx.alpha", ("alpha",)), VocabularyTerm("fx.beta", ("beta", "b-sign"))]
ALLOWED = ap.ProviderConfig(
    api_key="test-key", model="claude-opus-5-5", allow_external_health_data=True, data_terms_record="test record"
)
REQUEST = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")


class Client:
    """Stands in for `anthropic.Anthropic`: gives back one prepared outcome and keeps what was asked."""

    def __init__(self, outcome):
        self.calls: list[dict] = []

        def create(**kwargs):
            self.calls.append(kwargs)
            if isinstance(outcome, BaseException):
                raise outcome
            return outcome

        self.beta = SimpleNamespace(messages=SimpleNamespace(create=create))


def answer(payload, stop="end_turn"):
    text = payload if isinstance(payload, str) else json.dumps(payload)
    return SimpleNamespace(
        content=[SimpleNamespace(type="text", text=text)],
        stop_reason=stop,
        stop_details=None,
        model="claude-opus-5-5",
        _request_id="req_test",
    )


def observation(quote, occurrence=1, feature="fx.alpha", presence="present", **extra):
    return {
        "quote": quote,
        "occurrence": occurrence,
        "feature_id": feature,
        "presence": presence,
        "experiencer": extra.get("experiencer", "self"),
        "time": extra.get("time"),
        "qualifiers": extra.get("qualifiers", []),
    }


@pytest.mark.parametrize(
    ("change", "named"),
    [
        ({"allow_external_health_data": False}, "ALLOW_EXTERNAL_HEALTH_DATA_PROCESSING"),
        ({"api_key": ""}, "LLM_API_KEY"),
        ({"model": ""}, "LLM_MODEL_ID"),
        ({"data_terms_record": "  "}, "LLM_DATA_TERMS_RECORD"),
    ],
)
def test_refused_without_any_of_its_settings_and_then_no_client_is_made(monkeypatch, change, named):
    def no_client(*args, **kwargs):
        raise AssertionError("a client was made although the provider is not allowed")

    monkeypatch.setattr(anthropic, "Anthropic", no_client)
    config = ap.ProviderConfig(**{**ALLOWED.__dict__, **change})
    with pytest.raises(ap.ProviderNotAllowed, match=named):
        ap.AnthropicProvider(config)


def test_a_good_answer_becomes_observations_with_spans_taken_from_the_message():
    message = "I had beta yesterday, no alpha, and maybe beta again since Monday"
    client = Client(
        answer(
            {
                "observations": [
                    observation("beta", occurrence=2, feature="fx.beta", presence="uncertain", time="since Monday"),
                    observation("alpha", presence="absent"),
                    observation("my sister has a rash", feature=None, experiencer="other", qualifiers=["itchy"]),
                ]
            }
        )
    )
    # The third quote is not in the message: the whole answer is refused, nothing is half-used.
    with pytest.raises(ExtractionError, match="not in the message"):
        ap.AnthropicProvider(ALLOWED, client=client).extract(message, VOCAB)

    client = Client(
        answer(
            {
                "observations": [
                    observation("beta", occurrence=2, feature="fx.beta", presence="uncertain", time="since Monday"),
                    observation("alpha", presence="absent", qualifiers=["sharp"]),
                ]
            }
        )
    )
    result = ap.AnthropicProvider(ALLOWED, client=client).extract(message, VOCAB)
    first, second = result.observations  # in the order they stand in the message
    assert (first.feature_id, first.presence, message[first.start : first.end]) == ("fx.alpha", "absent", "alpha")
    assert first.qualifiers == ("sharp",) and first.time is None
    assert (second.feature_id, second.presence, second.time) == ("fx.beta", "uncertain", "since Monday")
    assert second.start == message.index("beta", message.index("beta") + 1)  # the second "beta", as quoted
    assert result.extractor_version == "anthropic:claude-opus-5-5"
    asked = client.calls[0]
    assert asked["model"] == "claude-opus-5-5" and asked["output_config"]["format"]["type"] == "json_schema"
    assert asked["fallbacks"] == "default" and asked["betas"] == [ap.FALLBACK_BETA]
    assert asked["messages"][0]["content"][1]["text"] == f"<message>{message}</message>"


def test_an_answer_with_no_observation_keeps_the_whole_message_as_one_unmapped_detail():
    message = "  something else entirely  "
    result = ap.AnthropicProvider(ALLOWED, client=Client(answer({"observations": []}))).extract(message, VOCAB)
    (only,) = result.observations
    assert (only.feature_id, only.presence, message[only.start : only.end]) == (None, "uncertain", message.strip())


@pytest.mark.parametrize(
    ("outcome", "reason"),
    [
        (anthropic.APITimeoutError(request=REQUEST), "in time"),
        (anthropic.APIConnectionError(request=REQUEST), "could not be reached"),
        (
            anthropic.InternalServerError("down", response=httpx2.Response(500, request=REQUEST), body=None),
            "status 500",
        ),
        (answer({"observations": []}, stop="refusal"), "declined"),
        (answer('{"observations": [', stop="max_tokens"), "ended early"),
        (answer("not json at all"), "not JSON"),
        (answer({"something": "else"}), "no list of observations"),
        (answer({"observations": [observation("alpha", feature="fx.unknown")]}), "not in the vocabulary"),
        (answer({"observations": [observation("alpha", presence="maybe")]}), "allowed values"),
        (answer({"observations": [observation("alpha", occurrence=2)]}), "not in the message"),
    ],
)
def test_every_failure_raises_the_error_the_service_turns_into_an_incomplete_state(outcome, reason):
    with pytest.raises(ExtractionError, match=reason):
        ap.AnthropicProvider(ALLOWED, client=Client(outcome)).extract("I have alpha", VOCAB)


EVIDENCE = [EvidenceItem("ev-1", "Alpha is often seen with beta."), EvidenceItem("ev-2", "Rest is advised.")]


def test_an_explanation_cites_only_the_evidence_it_was_given_and_names_no_code():
    good = {"sentences": [{"text": "Alpha often comes with beta.", "evidence_ids": ["ev-1"]}]}
    result = ap.AnthropicProvider(ALLOWED, client=Client(answer(good))).explain({"next_step": "rest"}, EVIDENCE)
    assert [(s.text, s.evidence_ids) for s in result.sentences] == [("Alpha often comes with beta.", ("ev-1",))]
    for bad, reason in [
        ({"sentences": [{"text": "Something.", "evidence_ids": ["ev-9"]}]}, "not given"),
        ({"sentences": [{"text": "Something.", "evidence_ids": []}]}, "cites no evidence"),
        ({"sentences": [{"text": "This is HP:0001945.", "evidence_ids": ["ev-1"]}]}, "code"),
        ({"sentences": []}, "empty"),
    ]:
        with pytest.raises(ExplanationError, match=reason):
            ap.AnthropicProvider(ALLOWED, client=Client(answer(bad))).explain({}, EVIDENCE)
    with pytest.raises(ExplanationError, match="declined"):
        ap.AnthropicProvider(ALLOWED, client=Client(answer(good, stop="refusal"))).explain({}, EVIDENCE)
    with pytest.raises(ExplanationError, match="no reviewed evidence"):
        ap.AnthropicProvider(ALLOWED, client=Client(answer(good))).explain({}, [])


def test_each_request_records_its_tokens_and_seconds_for_the_measurements():
    """M5.5: what a request used, kept on the provider (never the text), for the cost and time of a turn."""
    response = answer({"observations": [observation("alpha")]})
    response.usage = SimpleNamespace(input_tokens=1200, output_tokens=80)
    provider = ap.AnthropicProvider(ALLOWED, client=Client(response))
    provider.extract("I have alpha", VOCAB)
    (call,) = provider.calls
    assert (call["input_tokens"], call["output_tokens"]) == (1200, 80) and call["seconds"] >= 0


def test_the_record_of_requests_is_bounded_in_a_long_running_service():
    """A service keeps one provider for its life: the record keeps the latest requests only (BUG-049)."""
    provider = ap.AnthropicProvider(ALLOWED, client=Client(answer({"observations": []})))
    for _ in range(ap.KEPT_CALLS + 5):
        provider.extract("I have alpha", VOCAB)
    assert len(provider.calls) == ap.KEPT_CALLS


def test_the_reply_to_the_message_is_asked_for_and_given_back_as_written():
    """M5.8 (E152): the reply is written in the request that reads the message; the service checks it."""
    message = "I have beta"
    reply = "Thank you for telling me about the beta. Is that right?"
    client = Client(answer({"observations": [observation("beta", feature="fx.beta")], "reply": reply}))
    result = ap.AnthropicProvider(ALLOWED, client=client).extract(message, VOCAB)
    assert result.reply == reply
    assert "reply" in ap.EXTRACTION_SCHEMA["required"] and "reply" in ap.EXTRACTION_SYSTEM
    assert len(client.calls) == 1  # no second request
    # An answer without a reply (or with one that is not text) gives none; the observations stand.
    client = Client(answer({"observations": [observation("beta", feature="fx.beta")], "reply": 7}))
    assert ap.AnthropicProvider(ALLOWED, client=client).extract(message, VOCAB).reply is None


def test_the_message_with_its_identifiers_replaced_is_asked_for_in_the_same_request():
    """L1b (E156): the request that reads the message also gives it back with names, places, phone numbers and email
    addresses replaced, for the learning copy; the service checks it."""
    message = "I'm Asha and I have beta"
    redacted = "I'm [name] and I have beta"
    client = Client(
        answer({"observations": [observation("beta", feature="fx.beta")], "reply": "Thanks.", "redacted": redacted})
    )
    result = ap.AnthropicProvider(ALLOWED, client=client).extract(message, VOCAB)
    assert result.redacted == redacted and len(client.calls) == 1
    assert "redacted" in ap.EXTRACTION_SCHEMA["required"] and "[name]" in ap.EXTRACTION_SYSTEM


def test_the_vocabulary_is_cached_and_the_message_comes_after_it():
    """The vocabulary is the same in every extraction request: it is a block of its own with a cache marker of one
    hour, and the person's message follows it, so that only the message is new in each request. What was written to
    and read from the cache is recorded with the tokens."""
    usage = SimpleNamespace(
        input_tokens=40, output_tokens=12, cache_creation_input_tokens=0, cache_read_input_tokens=48000
    )
    response = answer({"observations": [observation("beta", feature="fx.beta")], "reply": "Thanks.", "redacted": "x"})
    response.usage = usage
    client = Client(response)
    provider = ap.AnthropicProvider(ALLOWED, client=client)
    provider.extract("I have beta", VOCAB)
    vocabulary, message = client.calls[0]["messages"][0]["content"]
    assert vocabulary["text"].startswith("Vocabulary:") and vocabulary["cache_control"] == {
        "type": "ephemeral",
        "ttl": "1h",
    }
    assert message == {"type": "text", "text": "<message>I have beta</message>"}  # after the marker: never cached
    assert (
        provider.calls[-1]["cache_read_input_tokens"] == 48000
        and provider.calls[-1]["cache_creation_input_tokens"] == 0
    )
    # The same vocabulary gives the same block, byte for byte, in the next request (a prefix that can be read back).
    provider.extract("I have beta again", VOCAB)
    assert client.calls[1]["messages"][0]["content"][0] == vocabulary


def test_the_evidence_of_an_explanation_is_cached_and_the_persons_details_come_after_it():
    """E2E1p2: the evidence of a condition is the same for everyone shown it: a block of its own with a cache marker of
    five minutes (a write that is never read costs 1.25 times the input, not 2), and the assessment, which holds the
    person's details, after it. The same evidence gives the same block, byte for byte."""
    good = {"sentences": [{"text": "Alpha often comes with beta.", "evidence_ids": ["ev-1"]}]}
    client = Client(answer(good))
    provider = ap.AnthropicProvider(ALLOWED, client=client)
    provider.explain({"possible_explanation": "Gamma", "details": ["alpha"]}, EVIDENCE)
    evidence, assessment = client.calls[0]["messages"][0]["content"]
    assert evidence["text"].startswith("Evidence:") and evidence["cache_control"] == {"type": "ephemeral"}
    assert json.loads(evidence["text"].removeprefix("Evidence:\n")) == [
        {"evidence_id": e.evidence_id, "text": e.text} for e in EVIDENCE
    ]
    assert assessment == {
        "type": "text",
        "text": "Assessment:\n" + json.dumps({"possible_explanation": "Gamma", "details": ["alpha"]}),
    }
    provider.explain({"possible_explanation": "Gamma", "details": ["beta"]}, EVIDENCE)
    assert client.calls[1]["messages"][0]["content"][0] == evidence


def test_the_writes_to_the_cache_are_recorded_by_their_lifetime():
    """E2E1p2: a write of one hour costs 2 times the input and one of five minutes 1.25 times: both are kept apart."""
    response = answer({"observations": [observation("alpha")], "reply": "Thanks.", "redacted": "x"})
    response.usage = SimpleNamespace(
        input_tokens=20, output_tokens=9, cache_creation_input_tokens=700, cache_read_input_tokens=0,
        cache_creation=SimpleNamespace(ephemeral_5m_input_tokens=300, ephemeral_1h_input_tokens=400),
    )  # fmt: skip
    provider = ap.AnthropicProvider(ALLOWED, client=Client(response))
    provider.extract("I have alpha", VOCAB)
    (call,) = provider.calls
    assert (call["cache_write_5m_input_tokens"], call["cache_write_1h_input_tokens"]) == (300, 400)
