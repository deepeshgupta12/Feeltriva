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
