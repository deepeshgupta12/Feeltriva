"""M5.6: the evaluation harnesses, run together (decision E151).

    uv run python -m evaluations smoke                      # CI: invented cases and stand-ins; reads no data, sends nothing
    uv run python -m evaluations full                       # the real data and releases, with the mock models
    uv run python -m evaluations full --online --prices F   # also the real models (only on the owner's instruction)

Each harness is written to `<out>/<name>.json` when it ends, with progress on stderr; then `report.json` with the
versions of what was measured. A full run goes to `data/derived/evaluations/` (outside Git). The exit code is 1 when
a check failed.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from feeltriva_llm import MockExtractor, VocabularyTerm
from feeltriva_retrieval.providers import MockEmbedder, MockReranker

from . import harnesses as h
from . import language as ev

M4_3 = Path("data/derived/m4_3")
M4_5 = Path("data/derived/m4_5")


def _measured(result: dict[str, Any], versions: dict[str, Any]) -> dict[str, Any]:
    return {**result, "passed": None, "versions": versions}


def smoke(run: h.Run) -> dict[str, Any]:
    gold = ev.load_gold()
    names = sorted({n for c in gold["cases"] for i in c["items"] for n in i["names"]})
    vocabulary = [VocabularyTerm(n, (n,)) for n in names]  # each gold name an item of its own
    report = {"source": "synthetic", "manifest_id": "smoke", "chosen": "x", "run_id": "r", "frozen_before_test": {"t": 1},
              "test": {"chosen": {"top1": 0.5, "cases": 2}, "most_common_label": {"top1": 0.5}}}  # fmt: skip
    run.stage("datasets", lambda: h.datasets([("synthetic", "1", "g1", "train"), ("synthetic", "2", "g2", "test")],
                                             {"manifest_id": "smoke"}))  # fmt: skip
    run.stage("inference", lambda: h.inference([report], [{"source": "synthetic", "manifest_id": "smoke"}]))
    versions = ev.versions(model="word-matcher", embedding=MockEmbedder.model, rerank=MockReranker.model,
                           mapping=None, knowledge=None)  # fmt: skip
    run.stage(
        "dialogue",
        lambda: _measured(
            ev.run_extraction(MockExtractor(), gold["cases"], vocabulary, {n: n for n in names}), versions
        ),
    )
    run.stage("triage", lambda: h.triage(h.load(h.TRIAGE)))
    corpus = h.load(h.SMOKE_PASSAGES)
    run.stage(
        "retrieval",
        lambda: _measured(
            ev.run_search(corpus["queries"], h.corpus_searcher(corpus["passages"], MockReranker())),
            {**versions, "corpus_sha256": h.sha256(h.SMOKE_PASSAGES)},
        ),
    )
    run.stage("security", lambda: h.security(h.Parrot(), h.load(h.INJECTED), run.results.get("dialogue")))
    return {**versions, "mode": "smoke"}


def full(run: h.Run, online: bool, prices: dict[str, Any] | None, views: Path | None) -> dict[str, Any]:
    import pyarrow.parquet as pq
    from feeltriva_api import retrieval
    from feeltriva_api.settings import Settings
    from sqlalchemy import create_engine

    settings = Settings()
    engine = create_engine(settings.database_url)
    views = views or max(M4_3.glob("*/manifest.json"), key=lambda p: p.stat().st_mtime).parent
    inputs = ev.release_inputs(engine)

    def rows() -> Any:
        t = pq.read_table(views / "model_cases.parquet", columns=["source", "case_id", "group", "partition"])
        return zip(*(t.column(c).to_pylist() for c in ("source", "case_id", "group", "partition")), strict=True)

    run.stage("datasets", lambda: h.datasets(rows(), h.load(views / "manifest.json")))
    run.stage(
        "inference",
        lambda: h.inference(
            [h.load(p) for p in sorted(M4_5.glob("report-*.json"))],
            [json.loads(line) for line in (M4_5 / "test_reads.jsonl").read_text().splitlines() if line],
        ),
    )
    if online:
        from feeltriva_api.container import build_extractor

        provider: Any = build_extractor(settings)
        embedder, reranker = retrieval.providers(settings, True, max_chars=10000, pause=21.0)
        model, embedding, rerank = settings.llm_model_id, settings.embedding_model_id, settings.rerank_model_id
        explainer: Any = provider
    else:
        provider, embedder, reranker, explainer = MockExtractor(), MockEmbedder(), MockReranker(), h.Parrot()
        model, embedding, rerank = "word-matcher", MockEmbedder.model, MockReranker.model
    versions = ev.versions(model=model, embedding=embedding, rerank=rerank, mapping=inputs["mapping"],
                           knowledge=inputs["release"])  # fmt: skip
    price = (prices or {}).get("per_million_tokens", {})

    def sent(since: int) -> dict[str, Any]:
        return ev.cost(list(getattr(provider, "calls", []))[since:], price.get(model))

    def dialogue() -> dict[str, Any]:
        start = len(getattr(provider, "calls", []))
        result = ev.run_extraction(provider, inputs["gold"]["cases"], inputs["vocabulary"], inputs["names"])
        return {**_measured(result, versions), "requests": sent(start)}

    def search() -> dict[str, Any]:
        best: dict[str, list[tuple[str, str, str]]] = {}

        def found(query: str) -> list[str]:
            with engine.connect() as cx:
                result = retrieval.search(cx, embedder, reranker, query, top=10)
            best[query] = [(p.chunk_id, p.text, p.condition_id) for p in result.passages]
            return [p.condition_id for p in result.passages]

        with engine.connect() as cx:
            queries = ev.search_queries(cx, inputs["release"], embedding)
        result = _measured(ev.run_search(queries, found), versions)
        if online:  # groundedness: explanations from the passages found, through the check of M5.3
            start = len(provider.calls)
            result["explanations"] = ev.run_explanations(
                provider,
                ev.explanation_items(queries, best),
                symptoms=inputs["symptoms"],
                conditions=inputs["conditions"],
            )
            result["requests"] = {"anthropic": sent(start), "voyage": getattr(embedder, "requests", 0)}
        return result

    run.stage("dialogue", dialogue)
    run.stage("triage", lambda: h.triage(h.load(h.TRIAGE)))
    run.stage("retrieval", search)
    run.stage("security", lambda: h.security(explainer, h.load(h.INJECTED), run.results.get("dialogue")))
    return {**versions, "mode": "full", "online": online, "views": str(views), "prices": prices}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="evaluations", description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="mode", required=True)
    sub.add_parser("smoke", help="invented cases and stand-ins; reads no data, sends nothing").add_argument(
        "--out", type=Path
    )
    real = sub.add_parser("full", help="the real data and releases")
    real.add_argument("--out", type=Path)
    real.add_argument("--online", action="store_true", help="also the real models (sends requests)")
    real.add_argument("--prices", type=Path, help="JSON: prices per million tokens, with the source")
    real.add_argument("--views", type=Path, help="a model-view directory of M4.3 (default: the latest)")
    args = parser.parse_args(argv)
    out = args.out or ev.OUT / f"m5_6_{args.mode}_{datetime.now(UTC):%Y%m%dT%H%M%SZ}"
    run = h.Run(out, h.HARNESSES)
    if args.mode == "smoke":
        versions = smoke(run)
    else:
        prices = json.loads(args.prices.read_text()) if args.prices else None
        versions = full(run, args.online, prices, args.views)
    report = run.finish(versions)
    print(f"{'passed' if report['passed'] else 'FAILED'}; written: {out}", file=sys.stderr)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
