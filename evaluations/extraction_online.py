"""The owner's audit of f6964ce (E211, P2): reading alone, on the frozen natural complaints and the first messages the offline
stand-in misread. Nothing else: no explanation, no search, no Voyage request.

Without `--online` (the default) nothing is sent: the command prints the plan (the model, the exact number of requests, the
estimate, the cap, what would be sent) and measures the offline stand-in on the same messages. With `--online` (only on the
owner's instruction) each message is sent once to the product's extractor (no retry), its usage priced after each request,
and nothing more is sent once the spending reaches `--max-usd` or after three refusals in a row.

    uv run python -m evaluations.extraction_online
    uv run python -m evaluations.extraction_online --online --prices FILE --max-usd 2
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import time
from pathlib import Path
from typing import Any

from evaluations import consultation as q

KEPT = q.OUT.parent / "extraction"
STOP_AFTER = 3
WARM_USD = q.WARM_EXTRACTION_USD  # measured per extraction request on a warm cache (E164); an estimate


def cases(bundle: Any) -> list[dict[str, Any]]:
    """The 16 natural complaints (the details written down beforehand) and the first messages of the kept frozen run whose
    named details the stand-in did not all read."""
    by_name = {f.preferred_name: f.feature_id for f in bundle.features}
    out = [{"id": f"natural-{i + 1}", "text": text, "named": [by_name[n] for n in names if n in by_name],
            "named_words": list(names)} for i, (text, names, _) in enumerate(q.NATURAL)]  # fmt: skip
    run = json.loads((q.OUT / "withheld.json").read_text(encoding="utf-8"))
    for case, result in zip(run["cases"], run["results"], strict=True):
        n = q.SAID.get(case["kind"])
        if n and result.get("said", 0) > result.get("read", 0) and case["kind"] != "model unavailable":
            out.append(
                {"id": result["case_id"], "text": case["messages"][0], "named": case["truth"][:n], "named_words": []}
            )
    return out


def plan(settings: Any, items: list[dict[str, Any]], max_usd: float | None) -> dict[str, Any]:
    return {
        "model": settings.llm_model_id or "(LLM_MODEL_ID not set)",
        "requests": len(items),
        "retries": 0,
        "stops after refusals in a row": STOP_AFTER,
        "estimate (USD, warm cache, E164)": round(len(items) * WARM_USD, 2),
        "estimate note": "the first request writes the prompt cache and costs more; the vocabulary is the same for all",
        "spending cap (USD)": max_usd,
        "sent": "each synthetic message (no person's data) and the product's vocabulary (the bundle's details and their "
        "everyday names and aliases); nothing else: no explanation, no search, no embedding, no Voyage request",
    }


def score(items: list[dict[str, Any]], read: dict[str, set[str]]) -> dict[str, Any]:
    named = sum(len(c["named"]) for c in items)
    found = sum(len(set(c["named"]) & read.get(c["id"], set())) for c in items)
    extra = sum(len(read.get(c["id"], set()) - set(c["named"])) for c in items)
    return {"details named": named, "read": found, "read but not named": extra}


def main(argv: list[str] | None = None) -> int:
    from feeltriva_api.settings import Settings
    from feeltriva_llm import ExtractionError, VocabularyTerm

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--online", action="store_true", help="send the messages to the real model (owner's instruction)"
    )
    parser.add_argument(
        "--prices", type=Path, help="with --online: prices per million tokens (as evaluations.language)"
    )
    parser.add_argument("--max-usd", type=float, help="with --online: nothing more is sent once this is spent")
    args = parser.parse_args(argv)
    if args.online and (args.prices is None or args.max_usd is None):
        parser.error("--online needs --prices and --max-usd")
    settings = Settings()
    bundle = q._bundle()
    items = cases(bundle)
    vocabulary = [VocabularyTerm(f.feature_id, tuple(f.aliases)) for f in bundle.features]  # as the service sends it
    report: dict[str, Any] = {"plan": plan(settings, items, args.max_usd)}
    print(json.dumps(report["plan"], indent=1))
    stand_in = q.Reader(bundle)
    report["offline stand-in"] = score(items, {c["id"]: {o.feature_id for o in stand_in.extract(c["text"], vocabulary).observations
                                                         if o.feature_id} for c in items})  # fmt: skip
    print("offline stand-in:", report["offline stand-in"], "; nothing was sent")
    if args.online:
        from feeltriva_api.container import build_extractor

        from evaluations.language import cost

        prices = json.loads(args.prices.read_text(encoding="utf-8"))
        provider: Any = build_extractor(dataclasses.replace(settings, llm_max_retries=0) if dataclasses.is_dataclass(settings)
                                        else settings.model_copy(update={"llm_max_retries": 0}))  # fmt: skip
        read: dict[str, set[str]] = {}
        refused = in_a_row = 0
        for c in items:
            spent = cost(provider.calls, prices)["money"] or 0.0
            if spent >= args.max_usd or in_a_row >= STOP_AFTER:
                break
            try:
                result = provider.extract(c["text"], vocabulary)
                read[c["id"]] = {o.feature_id for o in result.observations if o.feature_id}
                in_a_row = 0
            except ExtractionError:
                refused += 1
                in_a_row += 1
        report["online"] = {**score(items, read), "requests sent": len(provider.calls), "refused": refused,
                            "spent": cost(provider.calls, prices)}  # fmt: skip
        print("the real model:", json.dumps(report["online"], indent=1))
        KEPT.mkdir(parents=True, exist_ok=True)
        path = KEPT / f"{time.strftime('%Y%m%dT%H%M%S')}.json"
        path.write_text(json.dumps(report, indent=1), encoding="utf-8")
        print("kept:", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
