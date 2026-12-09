"""M5.2: the embedding and reranking providers. Voyage is tested with a stand-in transport; nothing is sent."""

from __future__ import annotations

import json
import math

import httpx
import pytest
from feeltriva_retrieval import providers as p

ALLOWED = p.VoyageConfig(
    api_key="test-key",
    embedding_model="voyage-4",
    rerank_model="rerank-test",
    allow_external_health_data=True,
    data_terms_record="test record",
)


def cosine(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def test_the_mock_embedding_is_fixed_in_size_length_one_repeatable_and_closer_for_shared_words():
    embed = p.MockEmbedder().embed
    fever, fever_again, rash = embed(["fever and chills", "chills with fever", "an itchy rash"], "document")
    assert len(fever) == p.DIMENSION and math.isclose(math.sqrt(cosine(fever, fever)), 1.0)
    assert embed(["fever and chills"], "query")[0] == fever
    assert cosine(fever, fever_again) > cosine(fever, rash)


def test_the_mock_reranker_scores_the_share_of_the_query_words_found():
    assert p.MockReranker().rerank("stiff neck", ["a stiff neck", "a stiff back", "nothing"]) == [1.0, 0.5, 0.0]


@pytest.mark.parametrize(
    ("change", "named"),
    [
        ({"allow_external_health_data": False}, "ALLOW_EXTERNAL_HEALTH_DATA_PROCESSING"),
        ({"api_key": ""}, "EMBEDDING_API_KEY"),
        ({"embedding_model": ""}, "EMBEDDING_MODEL_ID"),
        ({"rerank_model": ""}, "RERANK_MODEL_ID"),
        ({"data_terms_record": " "}, "EMBEDDING_DATA_TERMS_RECORD"),
    ],
)
def test_voyage_is_refused_without_any_of_its_settings_and_sends_nothing(change, named):
    def refuse(request):
        raise AssertionError("a request was sent although the provider is not allowed")

    with pytest.raises(p.ProviderNotAllowed, match=named):
        p.Voyage(p.VoyageConfig(**{**ALLOWED.__dict__, **change}), transport=httpx.MockTransport(refuse))


def test_voyage_embeds_in_batches_and_reranks_by_the_documented_endpoints():
    sent = []

    def answer(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        sent.append((request.url.path, request.headers["authorization"], body))
        if request.url.path == "/v1/embeddings":
            n = len(body["input"])  # answered in reverse order: the adapter puts them back by index
            data = [{"index": i, "embedding": [float(i)] * p.DIMENSION} for i in reversed(range(n))]
        else:
            data = [{"index": 1, "relevance_score": 0.9}, {"index": 0, "relevance_score": 0.2}]
        return httpx.Response(200, json={"data": data})

    voyage = p.Voyage(ALLOWED, transport=httpx.MockTransport(answer))
    vectors = voyage.embed([f"text {i}" for i in range(130)], "document")
    assert [v[0] for v in vectors] == [float(i) for i in range(128)] + [0.0, 1.0]
    assert voyage.rerank("query", ["first", "second"]) == [0.2, 0.9]
    assert voyage.requests == 3
    (path, auth, body) = sent[0]
    assert (path, auth, len(body["input"])) == ("/v1/embeddings", "Bearer test-key", 128)
    assert (body["model"], body["input_type"], body["output_dimension"]) == ("voyage-4", "document", p.DIMENSION)
    assert sent[2][0] == "/v1/rerank" and sent[2][2]["model"] == "rerank-test"


@pytest.mark.parametrize(
    ("respond", "reason"),
    [
        (httpx.TimeoutException("slow"), "in time"),
        (httpx.ConnectError("down"), "could not be reached"),
        (httpx.Response(500), "status 500"),
        (httpx.Response(200, text="not json"), "malformed"),
        (httpx.Response(200, json={"data": [{"index": 0, "embedding": [0.0] * 3}]}), "another dimension"),
        (httpx.Response(200, json={"data": [{"index": 5, "embedding": [0.0] * p.DIMENSION}]}), "do not match"),
        (httpx.Response(200, json={"data": [{"embedding": [0.0]}]}), "malformed"),
    ],
)
def test_every_failure_of_voyage_raises_the_error_that_makes_the_caller_abstain(respond, reason):
    def answer(request):
        if isinstance(respond, Exception):
            raise respond
        return respond

    with pytest.raises(p.RetrievalUnavailable, match=reason):
        p.Voyage(ALLOWED, transport=httpx.MockTransport(answer)).embed(["text"], "query")


def test_voyage_waits_and_retries_when_it_is_rate_limited_and_gives_up_after_six_tries():
    """Voyage's own advice for a 429 (too many requests a minute): wait longer each time and try again."""
    waits: list[float] = []
    answers = [httpx.Response(429), httpx.Response(429)]

    def answer(request):
        if answers:
            return answers.pop(0)
        return httpx.Response(200, json={"data": [{"index": 0, "embedding": [0.5] * p.DIMENSION}]})

    voyage = p.Voyage(ALLOWED, transport=httpx.MockTransport(answer), sleep=waits.append)
    assert voyage.embed(["text"], "query")[0][0] == 0.5
    assert (waits, voyage.requests) == ([1.0, 2.0], 3)

    waits.clear()
    always = p.Voyage(ALLOWED, transport=httpx.MockTransport(lambda r: httpx.Response(429)), sleep=waits.append)
    with pytest.raises(p.RetrievalUnavailable, match="rate limited"):
        always.embed(["text"], "query")
    assert (waits, always.requests) == ([1.0, 2.0, 4.0, 8.0, 16.0], 6)


def test_the_number_of_texts_per_request_can_be_lowered():
    sizes = []

    def answer(request):
        n = len(json.loads(request.content)["input"])
        sizes.append(n)
        return httpx.Response(200, json={"data": [{"index": i, "embedding": [0.0] * p.DIMENSION} for i in range(n)]})

    p.Voyage(ALLOWED, transport=httpx.MockTransport(answer), batch=8).embed([str(i) for i in range(20)], "document")
    assert sizes == [8, 8, 4]


def test_requests_are_paced_and_batches_capped_by_characters_for_a_low_limit():
    """3 requests and 10,000 tokens a minute (an account without a payment method): a pause between requests and
    batches capped by characters keep within both."""
    sizes, waits, now = [], [], [100.0]

    def answer(request):
        n = len(json.loads(request.content)["input"])
        sizes.append(n)
        now[0] += 1.0  # each request takes a second
        return httpx.Response(200, json={"data": [{"index": i, "embedding": [0.0] * p.DIMENSION} for i in range(n)]})

    def sleep(seconds):
        waits.append(seconds)
        now[0] += seconds

    voyage = p.Voyage(
        ALLOWED, transport=httpx.MockTransport(answer), max_chars=25, pause=21.0, sleep=sleep, clock=lambda: now[0]
    )
    voyage.embed(["x" * 10] * 5, "document")
    assert sizes == [2, 2, 1]  # 10 + 10 fits in 25 characters, a third does not
    assert waits == [20.0, 20.0]  # 21 seconds from one request to the next


def test_each_voyage_request_records_its_tokens_and_seconds():
    def answer(request):
        n = len(json.loads(request.content)["input"])
        data = [{"index": i, "embedding": [0.0] * p.DIMENSION} for i in range(n)]
        return httpx.Response(200, json={"data": data, "usage": {"total_tokens": 42}})

    voyage = p.Voyage(ALLOWED, transport=httpx.MockTransport(answer))
    voyage.embed(["text"], "query")
    (call,) = voyage.calls
    assert (call["endpoint"], call["tokens"]) == ("/embeddings", 42) and call["seconds"] >= 0  # priced per endpoint


def test_the_record_of_voyage_requests_is_bounded():
    def answer(request):
        return httpx.Response(200, json={"data": [{"index": 0, "embedding": [0.0] * p.DIMENSION}]})

    voyage = p.Voyage(ALLOWED, transport=httpx.MockTransport(answer))
    for _ in range(p.KEPT_CALLS + 5):
        voyage.embed(["text"], "query")
    assert len(voyage.calls) == p.KEPT_CALLS
