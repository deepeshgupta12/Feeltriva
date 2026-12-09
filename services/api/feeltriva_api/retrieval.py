"""Search over the approved knowledge of the current knowledge release (M5.2).

    uv run python -m feeltriva_api.retrieval index [--online]
    uv run python -m feeltriva_api.retrieval search "words" [--age N] [--top N] [--online]

`index` embeds the passages of the current knowledge release that the configured model has not embedded yet, and
writes the release's corpus file (`data/derived/retrieval_corpus/<release>.jsonl`). `search` prints what a search
finds. With `EMBEDDING_PROVIDER=voyage` both send text to Voyage AI and run only with `--online` (E98); the number
of requests sent is printed.

A passage is found only when, at the time of the search, it is in the current knowledge release, it and its
statement are approved, the statement has not expired, its source is approved, the person's age is inside the
statement's age range when one is recorded (`applicability.age_years.min/max`; none is, decision E146), and it was
embedded by the model the query is embedded with. Lexical (PostgreSQL full text) and vector rankings are fused by
reciprocal rank, the best are reranked, and one bounded hop adds the reviewed evidence of the conditions found.
Scores order passages; they are not a probability of anything.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Protocol

from feeltriva_retrieval.providers import (
    MockEmbedder,
    MockReranker,
    Voyage,
    VoyageConfig,
)
from sqlalchemy import Connection, Engine, create_engine, text

from .settings import Settings

POOL = 50  # candidates taken from each of the two rankings
RRF_K = 60  # the usual constant of reciprocal rank fusion
RERANKED = 20  # fused candidates the reranker sees
HOP_PER_CONDITION = 3  # reviewed evidence rows added per condition found
CORPUS_DIR = Path("data/derived/retrieval_corpus")


class Embedder(Protocol):
    model: str

    def embed(self, texts: Sequence[str], kind: Any) -> list[list[float]]: ...


class Reranker(Protocol):
    def rerank(self, query: str, documents: Sequence[str]) -> list[float]: ...


class IndexMissing(RuntimeError):
    """The current release has no passage embedded by this model: nothing of another model is used instead."""


@dataclass(frozen=True)
class Passage:
    chunk_id: str
    statement_id: str
    condition_id: str
    condition: str
    text: str
    source_url: str | None
    score: float


@dataclass(frozen=True)
class LinkedEvidence:
    evidence_id: str
    condition_id: str
    condition: str
    feature_id: str
    feature: str
    relationship: str


@dataclass(frozen=True)
class SearchResult:
    knowledge_release: str | None
    embedding_model: str
    passages: tuple[Passage, ...]
    linked: tuple[LinkedEvidence, ...]


def _vector(values: Sequence[float]) -> str:
    return "[" + ",".join(repr(v) for v in values) + "]"


def current_release(cx: Connection) -> str | None:
    return cx.scalar(text("SELECT release_id FROM published_knowledge WHERE is_current"))


# The approved passages of a release: the passage is approved, its statement is in the release, and the source of
# its own record is one of the release's sources (a source is in a release only when approved).
_IN_RELEASE = """
    WITH p AS MATERIALIZED (SELECT published_at, content FROM published_knowledge WHERE release_id = :release),
         allowed AS (SELECT s.value ->> 'source_id' AS source_id FROM p, jsonb_array_elements(p.content -> 'sources') s)
    SELECT c.chunk_id, c.chunk_text, c.metadata, st.value AS statement, so.source_id, so.source_name, so.licence,
           so.permitted_uses, p.published_at
    FROM p
    CROSS JOIN jsonb_array_elements(p.content -> 'statements') st
    JOIN evidence_chunks c ON c.statement_id = st.value ->> 'statement_id' AND c.status = 'approved'
    JOIN source_records r ON r.record_id = c.record_id
    JOIN sources so ON so.source_id = r.source_id
    JOIN allowed ON allowed.source_id = so.source_id
"""


def build_index(engine: Engine, embedder: Embedder, release: str) -> dict[str, int]:
    """Embed the passages of the release not yet embedded by this model, and write the release's corpus file."""
    with engine.connect() as cx:  # before anything is sent to a provider (BUG-048)
        if not cx.scalar(text("SELECT has_table_privilege('retrieval_index', 'INSERT')")):
            raise PermissionError("this database login cannot write the index: it needs MIGRATION_DATABASE_URL")
    with engine.begin() as cx:
        rows = cx.execute(text(_IN_RELEASE + " ORDER BY c.chunk_id"), {"release": release}).all()
        done = set(
            cx.scalars(
                text("SELECT chunk_id FROM retrieval_index WHERE knowledge_release = :r AND embedding_model = :m"),
                {"r": release, "m": embedder.model},
            )
        )
    todo = [row for row in rows if row.chunk_id not in done]
    for start in range(0, len(todo), 128):
        batch = todo[start : start + 128]
        vectors = embedder.embed([row.chunk_text for row in batch], "document")
        with engine.begin() as cx:
            cx.execute(
                text(
                    "INSERT INTO retrieval_index (knowledge_release, embedding_model, chunk_id, embedding) "
                    "VALUES (:r, :m, :c, CAST(:v AS vector))"
                ),
                [
                    {"r": release, "m": embedder.model, "c": row.chunk_id, "v": _vector(vector)}
                    for row, vector in zip(batch, vectors, strict=True)
                ],
            )
    _write_corpus(rows, release)
    return {"passages_in_release": len(rows), "embedded_now": len(todo), "embedded_before": len(done)}


def _write_corpus(rows: Sequence[Any], release: str) -> None:
    """`retrieval_corpus` (docs/04): passage, parent text, source, condition, population, dates, permissions."""
    CORPUS_DIR.mkdir(parents=True, exist_ok=True)
    with (CORPUS_DIR / f"{release}.jsonl").open("w", encoding="utf-8") as out:
        for row in rows:
            meta, statement = row.metadata, row.statement
            record = {
                "chunk_id": row.chunk_id,
                "text": row.chunk_text,
                "parent": {
                    key: meta.get(key) for key in ("file", "document_sha256", "section_path", "char_start", "char_end")
                },
                "source": {"source_id": row.source_id, "source_name": row.source_name, "url": meta.get("source_url")},
                "statement_id": statement["statement_id"],
                "condition_id": statement["resolves_to"],
                "population": statement["applicability"],
                "dates": {
                    "reviewed_at": statement["reviewed_at"],
                    "expires_at": statement["expires_at"],
                    "release_published_at": row.published_at.isoformat(),
                },
                "permissions": {"licence": row.licence, "permitted_uses": row.permitted_uses},
            }
            out.write(json.dumps(record, ensure_ascii=False) + "\n")


_SEARCH = """
WITH hits AS (
    SELECT i.chunk_id, c.statement_id, c.chunk_text, c.metadata ->> 'source_url' AS source_url,
           i.embedding <=> CAST(:vector AS vector) AS distance,
           CASE WHEN c.search_vector @@ q.query THEN ts_rank_cd(c.search_vector, q.query) END AS lexical
    FROM retrieval_index i
    JOIN evidence_chunks c ON c.chunk_id = i.chunk_id AND c.status = 'approved'
    JOIN statements s ON s.statement_id = c.statement_id AND s.status = 'approved'
    JOIN source_records r ON r.record_id = c.record_id
    JOIN sources so ON so.source_id = r.source_id AND so.provenance_status = 'approved'
    CROSS JOIN (SELECT websearch_to_tsquery('english', :query) AS query) q
    WHERE i.knowledge_release = :release AND i.embedding_model = :model
      AND (s.expires_at IS NULL OR s.expires_at > now())
      AND (CAST(:age AS numeric) IS NULL OR (
           coalesce((s.applicability #>> '{age_years,min}')::numeric, 0) <= CAST(:age AS numeric)
           AND coalesce((s.applicability #>> '{age_years,max}')::numeric, 1000) >= CAST(:age AS numeric)))
), ranked AS (
    SELECT *, row_number() OVER (ORDER BY distance, chunk_id) AS dense_rank,
           row_number() OVER (ORDER BY lexical DESC NULLS LAST, chunk_id) AS lexical_rank
    FROM hits
)
SELECT chunk_id, statement_id, chunk_text, source_url, dense_rank,
       CASE WHEN lexical IS NOT NULL THEN lexical_rank END AS lexical_rank
FROM ranked
WHERE dense_rank <= :pool OR (lexical IS NOT NULL AND lexical_rank <= :pool)
"""

_CONDITIONS = """
SELECT st.value ->> 'statement_id' AS statement_id, st.value ->> 'resolves_to' AS condition_id,
       d.preferred_name AS condition
FROM published_knowledge p
CROSS JOIN jsonb_array_elements(p.content -> 'statements') st
JOIN diseases d ON d.disease_id = st.value ->> 'resolves_to'
WHERE p.release_id = :release AND st.value ->> 'statement_id' = ANY(:statements)
"""

_HOP = """
SELECT e.value ->> 'evidence_id' AS evidence_id, e.value ->> 'resolves_to' AS condition_id,
       d.preferred_name AS condition, e.value ->> 'feature_id' AS feature_id, f.preferred_name AS feature,
       e.value ->> 'relationship' AS relationship
FROM published_knowledge p
CROSS JOIN jsonb_array_elements(p.content -> 'evidence') e
JOIN disease_feature_evidence x ON x.evidence_id = e.value ->> 'evidence_id' AND x.status = 'approved'
JOIN diseases d ON d.disease_id = e.value ->> 'resolves_to'
JOIN features f ON f.feature_id = e.value ->> 'feature_id'
WHERE p.release_id = :release AND e.value ->> 'resolves_to' = ANY(:conditions)
ORDER BY (e.value ->> 'feature_id') = ANY(:features) DESC, e.value ->> 'evidence_id'
"""


def search(
    cx: Connection,
    embedder: Embedder,
    reranker: Reranker,
    query: str,
    *,
    age_years: int | None = None,
    feature_ids: Sequence[str] = (),
    top: int = 5,
) -> SearchResult:
    release = current_release(cx)
    if release is None or not query.strip():
        return SearchResult(release, embedder.model, (), ())
    known = cx.scalar(
        text("SELECT 1 FROM retrieval_index WHERE knowledge_release = :r AND embedding_model = :m LIMIT 1"),
        {"r": release, "m": embedder.model},
    )
    if known is None:
        raise IndexMissing(f"release {release} has no passage embedded by {embedder.model}; run the index first")
    (vector,) = embedder.embed([query], "query")
    rows = cx.execute(
        text(_SEARCH),
        {
            "vector": _vector(vector),
            "query": query,
            "release": release,
            "model": embedder.model,
            "age": age_years,
            "pool": POOL,
        },
    ).all()
    fused = sorted(
        rows,
        key=lambda row: (
            -(1 / (RRF_K + row.dense_rank) + (1 / (RRF_K + row.lexical_rank) if row.lexical_rank else 0)),
            row.chunk_id,
        ),
    )[:RERANKED]
    if not fused:
        return SearchResult(release, embedder.model, (), ())
    scores = reranker.rerank(query, [row.chunk_text for row in fused])
    best = sorted(zip(fused, scores, strict=True), key=lambda pair: -pair[1])[:top]
    conditions = {
        row.statement_id: row
        for row in cx.execute(text(_CONDITIONS), {"release": release, "statements": [r.statement_id for r, _ in best]})
    }
    passages = tuple(
        Passage(
            row.chunk_id,
            row.statement_id,
            conditions[row.statement_id].condition_id,
            conditions[row.statement_id].condition,
            row.chunk_text,
            row.source_url,
            score,
        )
        for row, score in best
    )
    found = sorted({p.condition_id for p in passages})
    per_condition: dict[str, int] = {}
    linked = []
    for row in cx.execute(text(_HOP), {"release": release, "conditions": found, "features": list(feature_ids)}):
        if per_condition.get(row.condition_id, 0) < HOP_PER_CONDITION:
            per_condition[row.condition_id] = per_condition.get(row.condition_id, 0) + 1
            linked.append(LinkedEvidence(**row._asdict()))
    return SearchResult(release, embedder.model, passages, tuple(linked))


def providers(
    settings: Settings, online: bool, batch: int = 128, max_chars: int | None = None, pause: float = 0.0
) -> tuple[Embedder, Reranker]:
    """The mock, or Voyage when it is configured and the command was run with --online (E98)."""
    if settings.embedding_provider == "mock":
        return MockEmbedder(), MockReranker()
    if not online:
        raise SystemExit("EMBEDDING_PROVIDER is voyage: this sends text to Voyage AI; run again with --online")
    voyage = Voyage(
        VoyageConfig(
            api_key=settings.embedding_api_key,
            embedding_model=settings.embedding_model_id,
            rerank_model=settings.rerank_model_id,
            allow_external_health_data=settings.allow_external_health_data_processing,
            data_terms_record=settings.embedding_data_terms_record,
        ),
        batch=batch,
        max_chars=max_chars,
        pause=pause,
    )
    return voyage, voyage


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="feeltriva_api.retrieval", description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    index = sub.add_parser("index")
    index.add_argument("--online", action="store_true")
    index.add_argument("--batch", type=int, default=128, help="texts per request to Voyage (lower for a low limit)")
    index.add_argument("--max-chars", type=int, help="characters per request to Voyage, for a limit of tokens a minute")
    index.add_argument("--pause", type=float, default=0.0, help="seconds between requests, for a limit a minute")
    find = sub.add_parser("search")
    find.add_argument("query")
    find.add_argument("--age", type=int)
    find.add_argument("--top", type=int, default=5)
    find.add_argument("--online", action="store_true")
    args = parser.parse_args(argv)
    settings = Settings()
    embedder, reranker = providers(
        settings,
        args.online,
        getattr(args, "batch", 128),
        getattr(args, "max_chars", None),
        getattr(args, "pause", 0.0),
    )
    try:
        if args.command == "index":
            url = settings.migration_database_url or settings.database_url  # as the other commands (BUG-048)
            engine = create_engine(url)
            with engine.connect() as cx:
                release = current_release(cx)
            if release is None:
                print("no knowledge release is current: nothing to index")
                return 1
            print(json.dumps({"release": release, "model": embedder.model, **build_index(engine, embedder, release)}))
        else:
            with create_engine(settings.database_url).connect() as cx:
                result = search(cx, embedder, reranker, args.query, age_years=args.age, top=args.top)
            print(json.dumps(asdict(result), indent=1, ensure_ascii=False))
    finally:  # counted also when a run fails (E98)
        if isinstance(embedder, Voyage):
            print(f"requests sent to Voyage AI: {embedder.requests}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
