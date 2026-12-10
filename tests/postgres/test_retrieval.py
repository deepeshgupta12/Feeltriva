"""M5.2: search over the approved knowledge, on invented rows published through the review path.

Checked: gold passages are found first; pending, retired and expired passages and passages outside the release are
never returned; the age range of a statement is applied; a query is never answered from another model's index and
a vector of another dimension is refused; one bounded hop adds the reviewed evidence of the condition found; the
corpus file holds exactly the passages of the release.
"""

from __future__ import annotations

import json
import uuid
from pathlib import Path

import pytest
from feeltriva_api import retrieval
from feeltriva_retrieval.providers import MockEmbedder, MockReranker
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError

from tests.api.test_knowledge_releases import _approve_all, _publish, _rows
from tests.conftest import PG_OWNER, Api

pytestmark = pytest.mark.postgres

PASSAGES = {  # key: (statement, record, status, text)
    "rash": ("a", 1, "approved", "A rash spreads across the chest and arms, and it itches most at night."),
    "neck": ("a", 1, "approved", "Sudden fever with chills and a stiff neck needs prompt care."),
    "back": ("a", 1, "approved", "Pain in the lower back gets worse when lifting heavy boxes."),
    "waiting": ("a", 1, "pending", "Fever with a stiff neck and a headache that will not go away."),
    "retiring": ("a", 1, "approved", "Fever, a stiff neck, light hurting the eyes."),
    "ankles": ("b", 1, "approved", "Swollen ankles after long flights in older travellers."),
    "expired": ("f", 1, "approved", "Fever with a stiff neck in an expired statement."),
    "held": ("c", 2, "approved", "Fever with a stiff neck from a source that is not approved."),
}


class OtherModel(MockEmbedder):
    model = "another-model"


def test_search_finds_gold_passages_of_the_current_release_and_nothing_unapproved(
    client, owner_db, db, tmp_path: Path, monkeypatch, request
):
    tag = uuid.uuid4().hex[:10]
    _rows(owner_db, tag)
    owner = create_engine(PG_OWNER)
    chunk = {key: f"chunk_{tag}_{key}" for key in PASSAGES}

    def remove() -> None:
        """BUG-051: every run inserted the same passages again and left them; on a test database kept between runs
        their copies crowded this run's own passages out of the first twenty found. The run removes its own."""
        with owner.begin() as cx:
            for table in ("retrieval_index", "evidence_chunks"):
                cx.execute(text(f"DELETE FROM {table} WHERE chunk_id LIKE :c"), {"c": f"chunk_{tag}_%"})
        owner.dispose()

    request.addfinalizer(remove)
    with owner.begin() as cx:
        for key, (statement, record, status, words) in PASSAGES.items():
            cx.execute(
                text(
                    "INSERT INTO evidence_chunks (chunk_id, statement_id, record_id, knowledge_release_id, chunk_text,"
                    " search_vector, metadata, status) VALUES (:c, :s, :r, :k, :t, to_tsvector('english', :t),"
                    " CAST(:m AS jsonb), :st)"
                ),
                {
                    "c": chunk[key],
                    "s": f"st_{tag}_{statement}",
                    "r": f"rec_{tag}_{record}",
                    "k": f"know-{tag}",
                    "t": words,
                    "m": json.dumps({"source_url": "https://example.org/sample"}),
                    "st": status,
                },
            )
        cx.execute(
            text("UPDATE statements SET applicability = CAST(:a AS jsonb) WHERE statement_id = :s"),
            {"a": json.dumps({"age_years": {"min": 60}}), "s": f"st_{tag}_b"},
        )
    name = f"rev-{uuid.uuid4().hex[:8]}"
    reviewer = Api(client, subject=name, token=f"dev-reviewer:{name}")
    _approve_all(client, reviewer, tag)
    assert _publish(client, reviewer, tag).status_code == 200
    release = f"know-{tag}.r1"

    monkeypatch.setattr(retrieval, "CORPUS_DIR", tmp_path)
    embedder, reranker = MockEmbedder(), MockReranker()
    with pytest.raises(retrieval.IndexMissing):
        with db.engine.connect() as cx:
            retrieval.search(cx, embedder, reranker, "fever")
    # A release holds every approved statement of the database, so the test database's other rows are in it too.
    counts = retrieval.build_index(owner, embedder, release)
    assert counts["embedded_now"] == counts["passages_in_release"] and counts["embedded_before"] == 0
    assert retrieval.build_index(owner, embedder, release)["embedded_now"] == 0
    corpus = [json.loads(line) for line in (tmp_path / f"{release}.jsonl").read_text().splitlines()]
    assert len(corpus) == counts["passages_in_release"]
    assert sorted(item["chunk_id"] for item in corpus if tag in item["chunk_id"]) == sorted(
        chunk[k] for k in ("rash", "neck", "back", "retiring", "ankles")
    )

    def found(query, **kwargs):
        """The passages of this test only, in the order found."""
        with db.engine.connect() as cx:  # the application's role, as the service reads
            result = retrieval.search(cx, embedder, reranker, query, top=20, **kwargs)
        return result, [p for p in result.passages if tag in p.chunk_id]

    for query, gold in (
        ("itchy rash at night", "rash"),
        ("fever and a stiff neck", "neck"),
        ("back pain when lifting", "back"),
    ):
        result, mine = found(query)
        assert (result.knowledge_release, mine[0].chunk_id) == (release, chunk[gold]), query
    result, mine = found("fever and a stiff neck")
    returned = {p.chunk_id for p in mine}
    assert chunk["retiring"] in returned
    assert not returned & {chunk["waiting"], chunk["expired"], chunk["held"]}
    assert {p.condition_id for p in mine} == {f"dis_{tag}_kept"}  # the merged label read as the kept one
    assert {e.evidence_id for e in result.linked if tag in e.evidence_id} == {f"ev_{tag}_1", f"ev_{tag}_2"}
    assert all(sum(e.condition_id == c for e in result.linked) <= 3 for c in {e.condition_id for e in result.linked})

    with owner.begin() as cx:
        cx.execute(text("UPDATE evidence_chunks SET status = 'retired' WHERE chunk_id = :c"), {"c": chunk["retiring"]})
    assert chunk["retiring"] not in {p.chunk_id for p in found("fever and a stiff neck")[1]}

    ankles = "swollen ankles after flights"
    assert chunk["ankles"] not in {p.chunk_id for p in found(ankles, age_years=30)[1]}
    assert found(ankles, age_years=70)[1][0].chunk_id == chunk["ankles"]
    with owner.begin() as cx:
        cx.execute(
            text("UPDATE statements SET expires_at = now() - interval '1 minute' WHERE statement_id = :s"),
            {"s": f"st_{tag}_b"},
        )
    assert chunk["ankles"] not in {p.chunk_id for p in found(ankles, age_years=70)[1]}

    with pytest.raises(retrieval.IndexMissing):
        with db.engine.connect() as cx:
            retrieval.search(cx, OtherModel(), reranker, "fever")
    with pytest.raises(DBAPIError, match="dimensions"):
        with owner.begin() as cx:
            cx.execute(
                text("INSERT INTO retrieval_index VALUES (:r, 'short', :c, CAST(:v AS vector))"),
                {"r": release, "c": chunk["rash"], "v": "[" + ",".join(["0.1"] * 512) + "]"},
            )


def test_the_index_is_refused_before_anything_is_embedded_when_it_cannot_be_stored(db):
    """BUG-048: run with the application's login, the index sent its texts to Voyage and only then found it could not
    store what came back. Now nothing is embedded unless the table can be written."""

    class Refuse(MockEmbedder):
        def embed(self, texts, kind):
            raise AssertionError("texts were embedded although they cannot be stored")

    with pytest.raises(PermissionError, match="cannot write"):
        retrieval.build_index(db.engine, Refuse(), "any-release")
