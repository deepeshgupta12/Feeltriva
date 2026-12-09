"""Embedding and reranking providers for the search over approved knowledge (M5.2).

`MockEmbedder` and `MockReranker` are deterministic and send nothing; tests and a machine without a key use them.
`Voyage` calls Voyage AI's two endpoints over HTTPS (`/v1/embeddings`, `/v1/rerank`). It is refused, before any
client exists, unless its key, both models, `ALLOW_EXTERNAL_HEALTH_DATA_PROCESSING` and a record of the owner's
review of Voyage's data terms are all set. It logs nothing of the text it sends.
"""

from __future__ import annotations

import hashlib
import math
import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal

import httpx

DIMENSION = 1024  # fixed: the index column is vector(1024)
Kind = Literal["query", "document"]
_WORD = re.compile(r"[a-z0-9]+")


class RetrievalUnavailable(RuntimeError):
    """The provider did not give a usable answer; the caller abstains."""


class ProviderNotAllowed(RuntimeError):
    """The provider may not be used: a setting it needs is missing."""


def _words(text: str) -> list[str]:
    return _WORD.findall(text.lower())


class MockEmbedder:
    """Each word adds +1 or -1 to one of 1024 places chosen by its hash; the vector is scaled to length 1."""

    model = "mock-hash-1024"

    def embed(self, texts: Sequence[str], kind: Kind) -> list[list[float]]:
        return [self._one(text) for text in texts]

    @staticmethod
    def _one(text: str) -> list[float]:
        vector = [0.0] * DIMENSION
        for word in _words(text):
            digest = int.from_bytes(hashlib.blake2b(word.encode(), digest_size=8).digest(), "big")
            vector[digest % DIMENSION] += 1.0 if digest >> 63 else -1.0
        norm = math.sqrt(sum(v * v for v in vector))
        if norm == 0:
            vector[0], norm = 1.0, 1.0
        return [v / norm for v in vector]


class MockReranker:
    """The share of the query's words found in the document."""

    model = "mock-overlap"

    def rerank(self, query: str, documents: Sequence[str]) -> list[float]:
        asked = set(_words(query))
        return [len(asked & set(_words(document))) / max(len(asked), 1) for document in documents]


@dataclass(frozen=True)
class VoyageConfig:
    api_key: str
    embedding_model: str
    rerank_model: str
    allow_external_health_data: bool
    data_terms_record: str
    timeout_seconds: float = 20.0


def check_allowed(config: VoyageConfig) -> None:
    missing = [
        message
        for message, absent in (
            ("ALLOW_EXTERNAL_HEALTH_DATA_PROCESSING is not true", not config.allow_external_health_data),
            ("EMBEDDING_API_KEY is empty", not config.api_key),
            ("EMBEDDING_MODEL_ID is empty", not config.embedding_model),
            ("RERANK_MODEL_ID is empty", not config.rerank_model),
            (
                "EMBEDDING_DATA_TERMS_RECORD is empty (the owner's review of Voyage's data terms)",
                not config.data_terms_record.strip(),
            ),
        )
        if absent
    ]
    if missing:
        raise ProviderNotAllowed("the Voyage provider is not allowed: " + "; ".join(missing))


class Voyage:
    """Embedding and reranking by Voyage AI. `requests` counts what was sent, for the report of a run."""

    URL = "https://api.voyageai.com/v1"
    BATCH = 128  # texts per embedding request: well under 1,000 texts and 320K tokens for passages of 2,000 characters

    def __init__(self, config: VoyageConfig, transport: httpx.BaseTransport | None = None) -> None:
        check_allowed(config)
        self.model = config.embedding_model
        self.rerank_model = config.rerank_model
        self.requests = 0
        self._http = httpx.Client(
            base_url=self.URL,
            headers={"Authorization": f"Bearer {config.api_key}"},
            timeout=config.timeout_seconds,
            transport=transport,
        )

    def embed(self, texts: Sequence[str], kind: Kind) -> list[list[float]]:
        vectors: list[list[float]] = []
        for start in range(0, len(texts), self.BATCH):
            batch = list(texts[start : start + self.BATCH])
            body = {"input": batch, "model": self.model, "input_type": kind, "output_dimension": DIMENSION}
            data = self._post("/embeddings", body)
            try:
                by_index = {item["index"]: [float(v) for v in item["embedding"]] for item in data}
            except (KeyError, TypeError, ValueError) as exc:
                raise RetrievalUnavailable("Voyage's answer is malformed") from exc
            if sorted(by_index) != list(range(len(batch))) or len(data) != len(batch):
                raise RetrievalUnavailable("Voyage returned embeddings that do not match the texts sent")
            if any(len(vector) != DIMENSION for vector in by_index.values()):
                raise RetrievalUnavailable("Voyage returned an embedding of another dimension")
            vectors.extend(by_index[i] for i in range(len(batch)))
        return vectors

    def rerank(self, query: str, documents: Sequence[str]) -> list[float]:
        data = self._post("/rerank", {"query": query, "documents": list(documents), "model": self.rerank_model})
        try:
            by_index = {item["index"]: float(item["relevance_score"]) for item in data}
        except (KeyError, TypeError, ValueError) as exc:
            raise RetrievalUnavailable("Voyage's answer is malformed") from exc
        if sorted(by_index) != list(range(len(documents))):
            raise RetrievalUnavailable("Voyage did not score every document")
        return [by_index[i] for i in range(len(documents))]

    def _post(self, path: str, body: dict[str, Any]) -> list[dict[str, Any]]:
        self.requests += 1
        try:
            response = self._http.post(path, json=body)
        except httpx.TimeoutException as exc:
            raise RetrievalUnavailable("Voyage did not answer in time") from exc
        except httpx.HTTPError as exc:
            raise RetrievalUnavailable("Voyage could not be reached") from exc
        if response.status_code != 200:
            raise RetrievalUnavailable(f"Voyage answered with status {response.status_code}")
        try:
            data = response.json()["data"]
        except (ValueError, KeyError, TypeError) as exc:
            raise RetrievalUnavailable("Voyage's answer is malformed") from exc
        if not isinstance(data, list):
            raise RetrievalUnavailable("Voyage's answer is malformed")
        return data
