"""M5.5: the language and search parts measured on the real models (decision E150).

    uv run python -m evaluations.language                       # search with the mock only; sends nothing
    uv run python -m evaluations.language --online --prices F   # also the real models; every request counted
    ... --online --prices F --resume RUN                        # only what an earlier run's provider refused

Measured:
- extraction (the Anthropic adapter, as the service calls it) on `gold/extraction_v1.json`, with the vocabulary of the
  current mapping release: items found, and on the items found, presence, whose symptom and whether a time is said;
- search over the current knowledge release (M5.2): for each condition with passages, a query of up to four of its
  reviewed symptom names, made from the release; a passage is right when it is about that condition;
- explanations (M5.3) of 20 of those conditions from their three best passages, through the check of M5.3;
- seconds and tokens of every request, and money from the prices given (read from the official pages, never written
  here).

What is written: the whole run, with every prediction, to `data/derived/evaluations/` (outside Git); the report of
aggregates is made from it. The texts measured are the gold messages and the published knowledge; no person's words.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from feeltriva_llm import EvidenceItem, ExplanationError, ExtractionError, VocabularyTerm
from feeltriva_llm.grounding import check_explanation

from .metrics import ndcg_at, percentile, score_extraction

GOLD = Path(__file__).parent / "gold" / "extraction_v1.json"
OUT = Path("data/derived/evaluations")
QUESTION_STUB = re.compile(r"^e \d+ ")  # DDXPlus question codes kept as names ("e 148 are you feeling nauseous or")
EXPLAINED = 20
STOP_AFTER = 3  # refusals in a row after which nothing more is sent (an account limit refuses every request, M5.5)


def load_gold(path: Path = GOLD) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


# ---- extraction ----------------------------------------------------------------------------------------------------
def run_extraction(
    extractor: Any,
    cases: Sequence[dict[str, Any]],
    vocabulary: list[VocabularyTerm],
    names: dict[str, str],
    earlier: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """With `earlier` (the extraction of an earlier run), only the cases that failed or were not sent there are sent
    again. After STOP_AFTER failures in a row nothing more is sent; a case not sent counts as a failure does."""
    again = set() if earlier is None else {*earlier["failures"], *earlier.get("not_sent", [])}
    answered = {} if earlier is None else {c["id"]: c for c in earlier["cases"] if c["id"] not in again}
    scored, failures, not_sent = [], [], []
    in_a_row = 0
    for case in cases:
        if case["id"] in answered:
            scored.append(answered[case["id"]])
            continue
        predicted: list[dict[str, Any]] = []
        if in_a_row >= STOP_AFTER:
            not_sent.append(case["id"])
        else:
            try:
                result = extractor.extract(case["text"], vocabulary)
                predicted = [
                    {
                        "name": names.get(o.feature_id) if o.feature_id else None,
                        "presence": o.presence,
                        "experiencer": o.experiencer,
                        "time": bool(o.time),
                    }
                    for o in result.observations
                ]
                in_a_row = 0
            except ExtractionError:
                failures.append(case["id"])
                in_a_row += 1
        scored.append(
            {
                "id": case["id"],
                "category": case["category"] if "category" in case else None,
                "gold": case["items"],
                "predicted": predicted,
            }
        )
    by_category: dict[str, Any] = {}
    for category in sorted({c["category"] for c in scored if c["category"]}):
        by_category[category] = score_extraction([c for c in scored if c["category"] == category])["items"]
    return {
        "scores": score_extraction(scored),
        "by_category": by_category,
        "failures": failures,
        "not_sent": not_sent,
        "cases": scored,
    }


# ---- search --------------------------------------------------------------------------------------------------------
def search_queries(cx: Any, release: str, model: str) -> list[dict[str, Any]]:
    """For each condition with passages in the index: up to four of its reviewed symptom names, those resting on the most
    reviewed evidence rows first (then by name); DDXPlus question codes are left out."""
    from sqlalchemy import text

    rows = cx.execute(
        text(
            """WITH p AS MATERIALIZED (SELECT content FROM published_knowledge WHERE release_id = :r),
                    st AS (SELECT s.value ->> 'statement_id' AS statement_id, s.value ->> 'resolves_to' AS condition_id
                           FROM p, jsonb_array_elements(p.content -> 'statements') s),
                    passages AS (SELECT st.condition_id, count(*) AS n FROM retrieval_index i
                                 JOIN evidence_chunks c ON c.chunk_id = i.chunk_id
                                 JOIN st ON st.statement_id = c.statement_id
                                 WHERE i.knowledge_release = :r AND i.embedding_model = :m GROUP BY 1),
                    named AS (SELECT e.value ->> 'resolves_to' AS condition_id, f.preferred_name AS name,
                                     count(*) AS support
                              FROM p, jsonb_array_elements(p.content -> 'evidence') e
                              JOIN features f ON f.feature_id = e.value ->> 'feature_id'
                              GROUP BY 1, 2)
               SELECT passages.condition_id, d.preferred_name AS condition, passages.n,
                      array_agg(named.name ORDER BY named.support DESC, named.name) AS names
               FROM passages JOIN diseases d ON d.disease_id = passages.condition_id
               JOIN named USING (condition_id)
               GROUP BY 1, 2, 3 ORDER BY 2"""
        ),
        {"r": release, "m": model},
    ).all()
    queries = []
    for row in rows:
        names = [n for n in row.names if not QUESTION_STUB.match(n)][:4]
        if names:
            queries.append(
                {
                    "condition_id": row.condition_id,
                    "condition": row.condition,
                    "names": names,
                    "query": ", ".join(names),
                    "relevant_in_index": row.n,
                }
            )
    return queries


def run_search(queries: Sequence[dict[str, Any]], found: Callable[[str], list[str]]) -> dict[str, Any]:
    """`found(query)` gives the condition of each passage found, best first (ten)."""
    per = []
    for q in queries:
        right = [c == q["condition_id"] for c in found(q["query"])]
        first = next((i + 1 for i, r in enumerate(right) if r), None)
        top5 = right[:5]
        per.append(
            {
                "condition_id": q["condition_id"],
                "success_at_1": bool(right[:1] and right[0]),
                "success_at_5": any(top5),
                "precision_at_5": sum(top5) / len(top5) if top5 else 0.0,
                "recall_at_10": sum(right[:10]) / min(q["relevant_in_index"], 10),
                "ndcg_at_10": ndcg_at(right, relevant_in_index=q["relevant_in_index"], k=10) or 0.0,
                "reciprocal_rank": 1 / first if first else 0.0,
            }
        )
    n = len(per)

    def mean(key: str) -> float | None:
        return sum(p[key] for p in per) / n if n else None

    return {
        "queries": n,
        "success_at_1": mean("success_at_1"),
        "success_at_5": mean("success_at_5"),
        "precision_at_5": mean("precision_at_5"),
        "recall_at_10": mean("recall_at_10"),
        "ndcg_at_10": mean("ndcg_at_10"),
        "mrr": mean("reciprocal_rank"),
        "per_query": per,
    }


# ---- explanations --------------------------------------------------------------------------------------------------
def run_explanations(
    explainer: Any, items: Sequence[dict[str, Any]], *, symptoms: Sequence[str], conditions: Sequence[str]
) -> dict[str, Any]:
    refused = kept = withheld = failed = not_sent = in_a_row = 0
    reasons: dict[str, int] = {}
    written = []
    for item in items:
        if in_a_row >= STOP_AFTER:
            not_sent += 1
            continue
        evidence = [EvidenceItem(i, t) for i, t in item["evidence"]]
        try:
            result = explainer.explain(
                {"possible_explanation": item["condition"], "details": item["details"]}, evidence
            )
            in_a_row = 0
        except ExplanationError:
            failed += 1
            in_a_row += 1
            continue
        check = check_explanation(
            result,
            dict(item["evidence"]),
            symptoms=symptoms,
            shown_conditions=[item["condition"]],
            other_conditions=[c for c in conditions if c != item["condition"]],
        )
        kept, withheld = kept + check.kept, withheld + check.withheld
        written.append(
            {
                "condition": item["condition"],
                "evidence": [list(e) for e in item["evidence"]],
                "sentences": [{"text": s.text, "evidence_ids": list(s.evidence_ids)} for s in result.sentences],
                "shown": check.text,
                "refused_because": check.rejected,
            }
        )
        if check.rejected:
            refused += 1
            reasons[check.rejected] = reasons.get(check.rejected, 0) + 1
    return {
        "explanations": len(items),
        "failed": failed,
        "not_sent": not_sent,
        "refused": refused,
        "sentences_kept": kept,
        "sentences_withheld": withheld,
        "refused_because": reasons,
        "written": written,
    }


# ---- time, tokens, money and versions ------------------------------------------------------------------------------
CACHED = {"cache_read": "cache_read_input_tokens", "cache_write_5m": "cache_write_5m_input_tokens",
          "cache_write_1h": "cache_write_1h_input_tokens"}  # fmt: skip


def cost(calls: Sequence[dict[str, Any]], prices: dict[str, float] | None) -> dict[str, Any]:
    """Prices are per million tokens: `input` and `output` (Anthropic), or `tokens` (Voyage); for the cache (E2E1p2)
    `cache_read`, `cache_write_5m` and `cache_write_1h`. Tokens without their price give no money, not a smaller sum."""
    inp = sum(c.get("input_tokens") or 0 for c in calls)
    out = sum(c.get("output_tokens") or 0 for c in calls)
    tok = sum(c.get("tokens") or 0 for c in calls)
    cached = {key: sum(c.get(field) or 0 for c in calls) for key, field in CACHED.items()}
    seconds = [c["seconds"] for c in calls if c.get("seconds") is not None]
    money = None
    if prices is not None and all(key in prices for key, count in cached.items() if count):
        money = (inp * prices.get("input", 0) + out * prices.get("output", 0) + tok * prices.get("tokens", 0)) / 1e6
        money += sum(count * prices.get(key, 0) for key, count in cached.items()) / 1e6
    totals: dict[str, Any] = {"requests": len(calls)}
    totals.update({"tokens": tok} if tok else {"input_tokens": inp, "output_tokens": out})
    totals.update({CACHED[key]: count for key, count in cached.items() if count})
    totals.update({"money": money, "seconds_p50": percentile(seconds, 50), "seconds_p95": percentile(seconds, 95)})
    return totals


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def versions(*, model: str, embedding: str, rerank: str, mapping: str | None, knowledge: str | None) -> dict[str, Any]:
    from feeltriva_llm.anthropic_provider import EXPLANATION_SYSTEM, EXTRACTION_SYSTEM

    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    return {
        "model": model,
        "extraction_prompt_sha256": _sha(EXTRACTION_SYSTEM),
        "explanation_prompt_sha256": _sha(EXPLANATION_SYSTEM),
        "embedding_model": embedding,
        "rerank_model": rerank,
        "mapping_release": mapping,
        "knowledge_release": knowledge,
        "gold_sha256": hashlib.sha256(GOLD.read_bytes()).hexdigest(),
        "commit": commit,
    }


def write_report(report: dict[str, Any], directory: Path = OUT) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"m5_5_{datetime.now(UTC):%Y%m%dT%H%M%SZ}.json"
    path.write_text(json.dumps(report, indent=1, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    return path


# ---- the run -------------------------------------------------------------------------------------------------------
def main(argv: Sequence[str] | None = None) -> int:
    from feeltriva_api import retrieval
    from feeltriva_api.settings import Settings
    from feeltriva_retrieval.providers import MockEmbedder, MockReranker
    from sqlalchemy import create_engine

    parser = argparse.ArgumentParser(prog="evaluations.language", description=__doc__.split("\n")[0])
    parser.add_argument("--online", action="store_true", help="also measure the real models (sends requests)")
    parser.add_argument("--prices", type=Path, help="JSON: per model, prices per million tokens, with the source")
    parser.add_argument(
        "--resume",
        type=Path,
        help="an earlier online run: send again only its failed extractions, and the explanations",
    )
    args = parser.parse_args(argv)
    if args.resume and not args.online:
        parser.error("--resume needs --online")
    earlier = json.loads(args.resume.read_text()) if args.resume else None
    settings = Settings()
    prices = json.loads(args.prices.read_text()) if args.prices else None
    engine = create_engine(settings.database_url)
    report: dict[str, Any] = {"run_at": datetime.now(UTC).isoformat(), "online": args.online, "prices": prices}
    inputs = release_inputs(engine)
    release, mapping, names, vocabulary = inputs["release"], inputs["mapping"], inputs["names"], inputs["vocabulary"]
    symptoms, conditions, gold = inputs["symptoms"], inputs["conditions"], inputs["gold"]

    def searcher(embedder: Any, reranker: Any) -> Callable[[str], list[str]]:
        def found(query: str) -> list[str]:
            with engine.connect() as cx:
                result = retrieval.search(cx, embedder, reranker, query, top=10)
            return [p.condition_id for p in result.passages]

        return found

    with engine.connect() as cx:
        queries = search_queries(cx, release, MockEmbedder.model)
    report["search_mock"] = run_search(queries, searcher(MockEmbedder(), MockReranker()))
    model = embedding = rerank = "mock"
    if args.online:
        from feeltriva_api.container import build_extractor

        provider = build_extractor(settings)
        voyage, reranker = retrieval.providers(settings, True, max_chars=10000, pause=21.0)
        model, embedding, rerank = settings.llm_model_id, settings.embedding_model_id, settings.rerank_model_id
        if earlier is not None:
            now = versions(model=model, embedding=embedding, rerank=rerank, mapping=mapping, knowledge=release)
            differ = sorted(k for k in now if k != "commit" and now[k] != earlier["versions"].get(k))
            if differ:
                raise SystemExit(f"the earlier run measured something else ({', '.join(differ)}): run it whole")
            report["resumed_from"] = {"file": args.resume.name, "requests": earlier["requests"]}
        report["extraction"] = run_extraction(
            provider, gold["cases"], vocabulary, names, earlier=earlier["extraction"] if earlier else None
        )
        extraction_calls = list(provider.calls)  # type: ignore[attr-defined]
        with engine.connect() as cx:
            online_queries = search_queries(cx, release, embedding)
        best: dict[str, list[tuple[str, str, str]]] = {}  # query: (passage, text, condition) as found

        def found(query: str) -> list[str]:
            with engine.connect() as cx:
                result = retrieval.search(cx, voyage, reranker, query, top=10)
            best[query] = [(p.chunk_id, p.text, p.condition_id) for p in result.passages]
            return [p.condition_id for p in result.passages]

        if earlier is None:
            report["search_online"] = run_search(online_queries, found)
        else:  # measured already; searched again only for the passages the explanations are written from
            report["search_online"] = earlier["search_online"]
            for q in online_queries[:EXPLAINED]:
                found(q["query"])
        report["explanations"] = run_explanations(
            provider, explanation_items(online_queries, best), symptoms=symptoms, conditions=conditions
        )
        explanation_calls = list(provider.calls)[len(extraction_calls) :]  # type: ignore[attr-defined]
        price = (prices or {}).get("per_million_tokens", {})
        report["requests"] = {
            "anthropic_extraction": cost(extraction_calls, price.get(model)),
            "anthropic_explanation": cost(explanation_calls, price.get(model)),
            "voyage_embedding": cost(
                [c for c in voyage.calls if c["endpoint"] == "/embeddings"],  # type: ignore[attr-defined]
                price.get(embedding),
            ),
            "voyage_rerank": cost(
                [c for c in voyage.calls if c["endpoint"] == "/rerank"],  # type: ignore[attr-defined]
                price.get(rerank),
            ),
            "voyage_requests_sent": voyage.requests,  # type: ignore[attr-defined]
        }
    report["versions"] = versions(model=model, embedding=embedding, rerank=rerank, mapping=mapping, knowledge=release)
    path = write_report(report)
    print(f"written: {path}", file=sys.stderr)
    return 0


def release_inputs(engine: Any) -> dict[str, Any]:
    """What the current releases give the measures: the knowledge release, the mapping release, the vocabulary of its
    items with their names, every name of a symptom and of a condition, and the gold set, checked against them."""
    from feeltriva_api import retrieval
    from sqlalchemy import text

    with engine.connect() as cx:
        release = retrieval.current_release(cx)
        mapping = cx.scalar(text("SELECT release_id FROM published_mappings WHERE is_current"))
        features = cx.execute(
            text(
                "SELECT e.value ->> 'feature_id' AS id, e.value ->> 'preferred_name' AS name, e.value -> 'aliases' AS al "
                "FROM published_mappings p, jsonb_array_elements(p.content -> 'features') e WHERE p.is_current"
            )
        ).all()
        conditions = list(
            cx.scalars(
                text(
                    "SELECT e.value ->> 'preferred_name' FROM published_mappings p, "
                    "jsonb_array_elements(p.content -> 'diseases') e WHERE p.is_current"
                )
            )
        )
    if release is None:
        raise SystemExit("no knowledge release is current: nothing to measure")
    names = {f.id: f.name for f in features}
    gold = load_gold()
    missing = sorted({n for c in gold["cases"] for i in c["items"] for n in i["names"]} - set(names.values()))
    if missing:
        raise SystemExit(f"names of the gold set not in mapping release {mapping}: {missing}")
    return {
        "release": release,
        "mapping": mapping,
        "names": names,
        "vocabulary": [VocabularyTerm(f.id, (f.name, *(f.al or []))) for f in features],
        "symptoms": sorted({n for f in features for n in (f.name, *(f.al or []))}),
        "conditions": conditions,
        "gold": gold,
    }


def explanation_items(
    queries: Sequence[dict[str, Any]], best: Mapping[str, list[tuple[str, str, str]]]
) -> list[dict[str, Any]]:
    """The first EXPLAINED conditions searched, each with the three best passages found about the condition itself
    (`best`: query -> (passage, text, condition) as found); a condition with none is left out."""
    chosen = [
        {
            "condition": q["condition"],
            "details": q["names"],
            "evidence": [(i, t) for i, t, c in best[q["query"]] if c == q["condition_id"]][:3],
        }
        for q in queries[:EXPLAINED]
    ]
    return [c for c in chosen if c["evidence"]]


if __name__ == "__main__":
    raise SystemExit(main())
