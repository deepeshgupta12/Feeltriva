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
import json
import math
import time
from pathlib import Path
from typing import Any

from evaluations import consultation as q

KEPT = q.OUT.parent / "extraction"
STOP_AFTER = 3
WARM_USD = q.WARM_EXTRACTION_USD  # measured per extraction request on a warm cache (E164); an estimate


def cases(bundle: Any) -> list[dict[str, Any]]:
    """What is read, each with the presence each named detail should be read as (`expect`): the 16 natural complaints,
    scored against the details the frozen run gives them (the owner's audit of be9c47b); the first messages of the kept
    frozen run whose named details the stand-in did not all read; and (E213) second messages from the invitation
    experiment, negation, corrections, a conversational reference that names nothing new, and further warning signs."""
    from evaluations import histories as h

    run = json.loads((q.OUT / "withheld.json").read_text(encoding="utf-8"))
    frozen = {c["messages"][0]: c["truth"] for c in run["cases"] if c["kind"] == "natural complaint"}
    out: list[dict[str, Any]] = [{"id": f"natural-{i + 1}", "text": text, "named": list(frozen[text]), "named_words": list(names)}
           for i, (text, names, _) in enumerate(q.NATURAL)]  # fmt: skip
    for case, result in zip(run["cases"], run["results"], strict=True):
        n = q.SAID.get(case["kind"])
        if n and result.get("said", 0) > result.get("read", 0) and case["kind"] != "model unavailable":
            out.append(
                {"id": result["case_id"], "text": case["messages"][0], "named": case["truth"][:n], "named_words": []}
            )
    invited = [c for c in h.cases(bundle, True) if c["kind"] == "history, one detail, then one more when invited"]
    out += [{"id": f"second-{i + 1}", "text": c["messages"][1], "named": c["truth"][1:2], "named_words": []}
            for i, c in enumerate(invited[:SECOND_MESSAGES])]  # fmt: skip
    by_name = {f.preferred_name: f.feature_id for f in bundle.features}
    for i, (text, expect) in enumerate(WRITTEN):
        out.append({"id": f"written-{i + 1}", "text": text, "named": [by_name[n] for n in expect], "named_words": list(expect),
                    "expect": {by_name[n]: p for n, p in expect.items()}})  # fmt: skip
    for c in out:
        c.setdefault("expect", dict.fromkeys(c["named"], "present"))
    return out


SECOND_MESSAGES = 10  # second messages of the invitation experiment, the first ten histories (E213)
# E213: written beforehand, each with the presence its details should be read as; names as the bundle has them.
WRITTEN: tuple[tuple[str, dict[str, str]], ...] = (
    ("I have no monthly periods and itching in the vagina.", {"no monthly periods": "present", "itching in the vagina": "present"}),
    ("I have leaking urine without meaning to and periods that come unpredictably.",
     {"leaking urine without meaning to": "present", "periods that come unpredictably": "present"}),
    ("I don't have chest pain and sweating.", {"chest pain": "absent", "sweating": "absent"}),
    ("I have a headache but no fever.", {"headache": "present", "fever": "absent"}),
    ("Actually, I don't have a fever after all.", {"fever": "absent"}),
    ("Sorry, I meant dizziness, not throwing up.", {"dizziness": "present", "throwing up": "absent"}),
    ("It started three days ago and it gets worse at night.", {}),
    ("The same pain is still there today.", {}),
    ("I have also noticed fainting.", {"fainting": "present"}),
    ("Now I am having trouble breathing too.", {"trouble breathing": "present"}),
    ("I also have sharp chest pain and shortness of breath.", {"sharp chest pain": "present", "shortness of breath": "present"}),
)  # fmt: skip


PRICE_KEYS = ("input", "output", "cache_read", "cache_write_5m", "cache_write_1h")


def rates(prices: dict[str, Any], model: str) -> dict[str, float]:
    """Prices per million tokens for the model: a flat file, or {"per_million_tokens": {model: {...}}}. Refused unless every
    price the request can incur (prompt caching included) is a finite number of zero or more."""
    chosen = prices.get("per_million_tokens", {}).get(model) if "per_million_tokens" in prices else prices
    if not isinstance(chosen, dict):
        raise SystemExit(f"no prices for the model {model}: nothing is sent")
    bad = [
        k
        for k in PRICE_KEYS
        if not isinstance(chosen.get(k), int | float) or not math.isfinite(chosen[k]) or chosen[k] < 0
    ]
    if bad:
        raise SystemExit(f"prices missing or invalid ({', '.join(bad)}): nothing is sent")
    return {k: float(chosen[k]) for k in PRICE_KEYS}


def cap(text: str) -> float:
    """A spending limit: a finite number above zero."""
    value = float(text)
    if not math.isfinite(value) or value <= 0:
        raise argparse.ArgumentTypeError("a finite amount above zero")
    return value


FRAMING_TOKENS = 4096  # E213: an allowance for the request's own framing and the structured-output instructions


def worst_tokens(message: str, vocabulary: list[Any]) -> tuple[int, int]:
    """The most a request can use: every byte of the text it sends counted as a token (a token stands for one byte or more,
    so the text cannot be more tokens than bytes), FRAMING_TOKENS for what the request adds around it, and the extractor's
    output limit."""
    from feeltriva_llm.anthropic_provider import EXTRACTION_SCHEMA, EXTRACTION_SYSTEM, MAX_TOKENS

    listed = json.dumps(
        [{"feature_id": t.feature_id, "names": list(t.aliases)} for t in vocabulary], ensure_ascii=False
    )
    sent = (
        EXTRACTION_SYSTEM + json.dumps(EXTRACTION_SCHEMA) + f"Vocabulary:\n{listed}" + f"<message>{message}</message>"
    )
    return len(sent.encode("utf-8")) + FRAMING_TOKENS, MAX_TOKENS


# E213: the extractor sends `fallbacks: "default"`, so a declined request is run again on a fallback model and one call can
# bill two runs; the prices given must be the highest of the models that may serve it (the product's model and its fallbacks).
RUNS_PER_REQUEST = 2


def reserve(message: str, vocabulary: list[Any], price: dict[str, float]) -> float:
    """The most a request can cost: for each run it may bill, every input token at the highest input or cache price, and
    the output limit."""
    inp, out = worst_tokens(message, vocabulary)
    top = max(price["input"], price["cache_write_5m"], price["cache_write_1h"], price["cache_read"])
    return RUNS_PER_REQUEST * (inp * top + out * price["output"]) / 1e6


def spent(calls: list[dict[str, Any]], price: dict[str, float]) -> float | None:
    """What the requests cost, or None when a request's usage cannot be read."""
    total = 0.0
    for c in calls:
        if not isinstance(c.get("input_tokens"), int) or not isinstance(c.get("output_tokens"), int):
            return None
        five, hour = c.get("cache_write_5m_input_tokens") or 0, c.get("cache_write_1h_input_tokens") or 0
        # E213: cache writes reported as a total without their lifetimes are priced at the higher cache-write price
        unsplit = max(0, (c.get("cache_creation_input_tokens") or 0) - five - hour)
        total += (c["input_tokens"] * price["input"] + c["output_tokens"] * price["output"]
                  + (c.get("cache_read_input_tokens") or 0) * price["cache_read"]
                  + five * price["cache_write_5m"] + hour * price["cache_write_1h"]
                  + unsplit * max(price["cache_write_5m"], price["cache_write_1h"])) / 1e6  # fmt: skip
    return total


def plan(settings: Any, items: list[dict[str, Any]], max_usd: float | None) -> dict[str, Any]:
    return {
        "model": settings.llm_model_id or "(LLM_MODEL_ID not set)",
        "requests": len(items),
        "retries": 0,
        "stops after refusals in a row": STOP_AFTER,
        "estimate (USD, warm cache, E164)": round(len(items) * WARM_USD, 2),
        "estimate note": "the first request writes the prompt cache and costs more; the vocabulary is the same for all",
        "spending cap (USD)": max_usd,
        "guard": "before each request its worst case is reserved: two runs (the product's model and, after a decline, its "
        "fallback), each with every byte sent as a token plus a framing allowance at the highest input or cache price and "
        "the output limit; it is sent only if what was spent and that reserve stay within the cap; it stops when a "
        "request's usage cannot be read; the prices given must be the highest of the models that may serve",
        "sent": "each synthetic message (no person's data) and the product's vocabulary (the bundle's details and their "
        "everyday names and aliases); nothing else: no explanation, no search, no embedding, no Voyage request",
    }


def score(
    items: list[dict[str, Any]], read: dict[str, list[tuple[str, str]]], sent: set[str] | None = None
) -> dict[str, Any]:
    """For each detail a message should be read with (`expect`): read as expected, or read with another presence, or
    missed; details read as present that were not expected ("added"); and, apart, the details of messages never sent
    (E213: not counted as missed). "read": expected present and read as present."""
    out = {"details expected": 0, "read as expected": 0, "read": 0, "absent read as absent": 0, "read as absent": 0,
           "read as present though absent": 0, "read as uncertain": 0, "missed": 0, "added": 0, "not sent": 0}  # fmt: skip
    for c in items:
        if sent is not None and c["id"] not in sent:
            out["not sent"] += len(c["expect"])
            continue
        got = dict(read.get(c["id"], []))
        for f, want in c["expect"].items():
            out["details expected"] += 1
            p = got.get(f)
            out["read as expected"] += p == want
            if p is None:
                out["missed"] += 1
            elif want == "present":
                out["read" if p == "present" else "read as absent" if p == "absent" else "read as uncertain"] += 1
            elif want == "absent":
                out["absent read as absent" if p == "absent" else "read as present though absent" if p == "present"
                    else "read as uncertain"] += 1  # fmt: skip
        out["added"] += sum(1 for f, p in got.items() if p == "present" and f not in c["expect"])
    return out


def _read(result: Any) -> list[tuple[str, str]]:
    return [(o.feature_id, o.presence) for o in result.observations if o.feature_id]


def main(argv: list[str] | None = None) -> int:
    from feeltriva_api.settings import Settings
    from feeltriva_llm import ExtractionError, VocabularyTerm

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--online", action="store_true", help="send the messages to the real model (owner's instruction)"
    )
    parser.add_argument("--prices", type=Path, help="with --online: prices per million tokens, prompt caching included")
    parser.add_argument("--max-usd", type=cap, help="with --online: the most that may be spent, worst case reserved")
    args = parser.parse_args(argv)
    if args.online and (args.prices is None or args.max_usd is None):
        parser.error("--online needs --prices and --max-usd")
    settings = Settings()
    bundle = q._bundle()
    items = cases(bundle)
    vocabulary = [VocabularyTerm(f.feature_id, tuple(f.aliases)) for f in bundle.features]  # as the service sends it
    report: dict[str, Any] = {"plan": plan(settings, items, args.max_usd)}
    inp, out = worst_tokens(max((c["text"] for c in items), key=len), vocabulary)
    report["plan"]["worst case a request (tokens in, out)"] = [inp, out]
    price = rates(json.loads(args.prices.read_text(encoding="utf-8")), settings.llm_model_id) if args.prices else None
    if price:
        report["plan"]["worst case a request (USD)"] = round(reserve(items[0]["text"], vocabulary, price), 4)
        report["plan"]["worst case all requests (USD)"] = round(
            sum(reserve(c["text"], vocabulary, price) for c in items), 2
        )
    print(json.dumps(report["plan"], indent=1))
    stand_in = q.Reader(bundle)
    report["offline stand-in"] = score(items, {c["id"]: _read(stand_in.extract(c["text"], vocabulary)) for c in items})
    print("offline stand-in:", report["offline stand-in"], "; nothing was sent")
    if args.online and price is not None:
        from feeltriva_api.container import build_extractor

        provider: Any = build_extractor(settings.model_copy(update={"llm_max_retries": 0}))
        read: dict[str, list[tuple[str, str]]] = {}
        attempted: set[str] = set()  # E213: sent, whether answered or refused; the rest is "not sent", never "missed"
        refused = in_a_row = 0
        stopped = "all sent"
        for c in items:
            so_far = spent(provider.calls, price)
            if so_far is None:
                stopped = "a request's usage could not be read"
                break
            if so_far + reserve(c["text"], vocabulary, price) > args.max_usd:
                stopped = "the next request's worst case would pass the cap"
                break
            if in_a_row >= STOP_AFTER:
                stopped = f"{STOP_AFTER} refusals in a row"
                break
            attempted.add(c["id"])
            try:
                read[c["id"]] = _read(provider.extract(c["text"], vocabulary))
                in_a_row = 0
            except ExtractionError:
                refused += 1
                in_a_row += 1
        report["online"] = {**score(items, read, attempted), "requests sent": len(attempted), "refused": refused,
                            "requests not sent": len(items) - len(attempted),
                            "stopped": stopped, "spent (USD)": spent(provider.calls, price)}  # fmt: skip
        print("the real model:", json.dumps(report["online"], indent=1))
        KEPT.mkdir(parents=True, exist_ok=True)
        path = KEPT / f"{time.strftime('%Y%m%dT%H%M%S')}.json"
        path.write_text(json.dumps(report, indent=1), encoding="utf-8")
        print("kept:", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
