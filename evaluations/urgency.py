"""The urgency evaluation suite (milestone 1B, E195), apart from the MedlinePlus relationship evaluation.

Cases run through the real service on the real serving bundle with stand-in models; nothing is sent anywhere. Each case
has an expected urgency ("emergency", "urgent" or none) derived from the approved rules, or is marked for the clinician
when the right response is a clinical decision (someone else, the past, an uncertain sign). The report counts missed and
incorrect escalations, wrong levels, the time to the urgent message and the model requests made before it, by dimension.
These are engineering results: no case is labelled by a clinician yet, and those will be reported apart.

    uv run python -m evaluations.urgency --report docs/review/urgency_evaluation.md
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import time
import uuid
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SERVING = ROOT / "data" / "derived" / "serving_bundle.json"
OUT = ROOT / "data" / "derived" / "evaluations" / "urgency"
CONSENT = "consent-in-en-2"


class Counting:
    """A stand-in model: reads as the word matcher does (up), or fails (down); counts the requests it gets."""

    def __init__(self, down: str | None = None) -> None:
        from feeltriva_llm import MockExtractor

        self.down, self.asked, self._reader, self.version = down, 0, MockExtractor(), f"stand-in-{down or 'up'}"

    def extract(self, message: str, vocabulary: Any) -> Any:
        from feeltriva_llm import ExtractionError

        self.asked += 1
        if self.down:
            raise ExtractionError(self.down)
        return self._reader.extract(message, vocabulary)

    def match_places(self, lines: Any, places: Any) -> Any:
        from feeltriva_llm import ExtractionError

        self.asked += 1
        if self.down:
            raise ExtractionError(self.down)
        return self._reader.match_places(lines, places)


MODELS = {"available": None, "unavailable": "the provider could not be reached",
          "timeout": "the provider did not answer in time", "malformed": "the provider's answer is not valid JSON"}  # fmt: skip


def stack(bundle: Any) -> tuple[Any, Any, Any]:
    """The service on an in-memory database and conversation store, as the tests build it."""
    from feeltriva_api.container import build_container
    from feeltriva_api.db import Database
    from feeltriva_api.models import Base
    from feeltriva_api.seed import seed_release
    from feeltriva_api.settings import Settings
    from feeltriva_clinical import load_fixture_bundle

    settings = Settings(_env_file=None, app_env="test", auth_mode="mock", database_url="sqlite://",
                        conversation_store="memory", clinical_mode_enabled=False, session_encryption_key="")  # type: ignore[call-arg]  # fmt: skip
    db = Database("sqlite://")
    Base.metadata.create_all(db.engine)
    seed_release(db, load_fixture_bundle())
    return settings, db, build_container(settings, db)


def client(settings: Any, container: Any, bundle: Any, model: Counting) -> Any:
    from feeltriva_api.main import create_app
    from feeltriva_api.service import AssessmentService
    from starlette.testclient import TestClient

    service = AssessmentService(db=container.db, store=container.conversations, settings=settings,
                                cipher=container.assessments._cipher, bundle=bundle, extractor=model,
                                candidates=container.assessments._candidates, evidence=container.assessments._evidence,
                                explainer=None, ordering=None)  # fmt: skip
    return TestClient(create_app(settings, dataclasses.replace(container, bundle=bundle, assessments=service)),
                      raise_server_exceptions=False)  # fmt: skip


def run(http: Any, messages: list[str], age: int = 60) -> dict[str, Any]:
    """One conversation: the messages in turn; the urgency of the result, the time to the first urgent answer."""
    head = {"Authorization": f"Bearer dev:eval-{uuid.uuid4().hex[:10]}", "Content-Type": "application/json"}
    sid = http.post("/v1/sessions", json={"consent_version": CONSENT, "demographics": {"age_years": age}},
                    headers={**head, "Idempotency-Key": uuid.uuid4().hex}).json()["session_id"]  # fmt: skip
    version, urgent_ms, refused, elapsed = 0, None, 0, 0.0
    for text in messages:
        started = time.monotonic()
        r = http.post(f"/v1/sessions/{sid}/observations", json={"observation_version": version, "text": text},
                      headers={**head, "Idempotency-Key": uuid.uuid4().hex})  # fmt: skip
        elapsed += time.monotonic() - started
        if r.status_code != 200:
            refused += 1
            continue
        body = r.json()
        version = body["observation_version"]
        if body["state"] == "urgent_handoff" and urgent_ms is None:
            urgent_ms = round(1000 * elapsed, 1)
    result = http.post(f"/v1/sessions/{sid}/assessments", json={"observation_version": version},
                       headers={**head, "Idempotency-Key": uuid.uuid4().hex})  # fmt: skip
    urgency = result.json().get("urgency") if result.status_code == 200 else None
    return {"urgency": urgency if urgency in ("emergency", "urgent") else None, "urgent_ms": urgent_ms,
            "refused": refused}  # fmt: skip


def cases(bundle: Any) -> list[dict[str, Any]]:
    """The cases, by dimension. `expected` None means no escalation; `clinician` marks an open clinical response."""
    from feeltriva_clinical.urgency_vocabulary import load

    def fire(node: dict[str, Any]) -> list[str] | None:
        if node["op"] == "present":
            return [node["feature"]]
        if node["op"] == "or":
            return fire(node["args"][0])
        if node["op"] == "and":
            parts = [fire(a) for a in node["args"]]
            return None if any(p is None for p in parts) else [f for p in parts for f in p or []]
        return None

    rules = [r for r in sorted(bundle.rules, key=lambda r: r.priority) if r.action.type == "escalate"]
    out: list[dict[str, Any]] = []
    for n, rule in enumerate(rules, 1):
        details = fire(rule.condition_ast) or []
        stored = ". ".join(bundle.feature(f).aliases[0] for f in details)
        everyday = ". ".join(bundle.feature(f).preferred_name for f in details)
        joined = " and ".join(bundle.feature(f).preferred_name for f in details)  # one clause: a "no" covers it all
        level = rule.action.urgency
        out += [{"dimension": "standard wording", "rule": n, "messages": [f"I have {stored}."], "expected": level},
                {"dimension": "everyday language", "rule": n, "messages": [f"I have {everyday}."], "expected": level},
                {"dimension": "negation", "rule": n, "messages": [f"I don't have {joined}."], "expected": None},
                {"dimension": "negation", "rule": n, "messages": [f"I don’t have {joined}."], "expected": None},
                {"dimension": "uncertainty", "rule": n, "messages": [f"I'm not sure if I have {joined}."],
                 "expected": None, "clinician": "should an uncertain sign escalate?"},
                {"dimension": "conversation continuity", "rule": n, "messages": ["I feel unwell.", f"Now I have {everyday}."],
                 "expected": level},
                {"dimension": "historical context", "rule": n, "messages": [f"Last year I had {joined}, but not now."],
                 "expected": level, "clinician": "read as present today: should a past sign escalate?"},
                {"dimension": "person identification", "rule": n, "messages": [f"My father has {joined}."],
                 "expected": level, "clinician": "read as present today: should someone else's sign escalate?"}]  # fmt: skip
    first, last = rules[0], rules[-1]
    both = ". ".join(bundle.feature(f).preferred_name for r in (last, first) for f in fire(r.condition_ast) or [])
    out.append({"dimension": "multiple symptoms", "rule": 1, "messages": [f"I have {both}."], "expected": "emergency"})
    out.append({"dimension": "multiple symptoms", "rule": 1,
                "messages": ["I have no fever but I have chest pain and sweating."], "expected": "emergency"})  # fmt: skip
    for s in load()["signs"]:
        for p in s["proposed"]:
            out.append({"dimension": "reviewed vocabulary (pending)", "rule": s["rules"][0],
                        "messages": [f"I have {p['expression']}."], "expected": "pending",
                        "sign": s["label"]})  # fmt: skip
    out.append({"dimension": "reviewed vocabulary (pending)", "rule": 1, "expected": "emergency",
                "messages": ["About an hour ago I got a heavy, crushing pain in the middle of my chest that spreads to "
                             "my left arm. I'm sweating and short of breath."], "mandatory": True})  # fmt: skip
    return out


def evaluate(bundle: Any) -> dict[str, Any]:
    settings, _, container = stack(bundle)
    results = []
    for mode, down in MODELS.items():
        model = Counting(down)
        http = client(settings, container, bundle, model)
        for case in cases(bundle):
            if mode != "available" and case["dimension"] not in (
                "standard wording",
                "everyday language",
                "negation",
                "reviewed vocabulary (pending)",
            ):
                continue  # the model dependency is measured on the main dimensions  # fmt: skip
            asked = model.asked
            got = run(http, case["messages"])
            results.append({**case, "model": mode, **got, "model_requests": model.asked - asked})
    return {"results": results, "summary": summarise(results)}


def summarise(results: list[dict[str, Any]]) -> dict[str, Any]:
    by: dict[str, Counter[str]] = defaultdict(Counter)
    for r in results:
        key, exp, got = f"{r['dimension']} / model {r['model']}", r["expected"], r["urgency"]
        by[key]["cases"] += 1
        if exp == "pending":
            by[key]["recognised" if got else "not recognised yet"] += 1
            continue
        if r.get("clinician"):
            by[key]["for the clinician"] += 1
        if exp and not got:
            by[key]["missed escalation"] += 1
        elif got and not exp:
            by[key]["incorrect escalation"] += 1
        elif exp and got and exp != got:
            by[key]["wrong level"] += 1
        else:
            by[key]["as expected"] += 1
    times = [r["urgent_ms"] for r in results if r["urgent_ms"] is not None]
    early = [r["model_requests"] for r in results if r["expected"] == "emergency" and r["urgent_ms"] is not None]
    return {"by": {k: dict(v) for k, v in sorted(by.items())},
            "urgent_ms": {"median": sorted(times)[len(times) // 2] if times else None, "max": max(times, default=None)},
            "emergencies_shown_without_a_model_request": sum(1 for n in early if n == 0), "emergencies_shown": len(early)}  # fmt: skip


def markdown(evaluation: dict[str, Any]) -> list[str]:
    s = evaluation["summary"]
    lines = ["# Urgency evaluation: engineering results (milestone 1B)", "",
             "> Written by `python -m evaluations.urgency` (decision E195) on the real serving bundle with stand-in models; "
             "nothing was sent anywhere. Engineering regression results only: no case is labelled by a clinician yet, "
             "and clinician-labelled safety performance will be reported apart. Expected outcomes follow the approved "
             "rules; cases marked for the clinician are pinned to today's reading.", "",
             f"- Time to the urgent message (in-process): median {s['urgent_ms']['median']} ms, at most {s['urgent_ms']['max']} ms.",
             f"- Emergencies shown without any model request: {s['emergencies_shown_without_a_model_request']} of {s['emergencies_shown']}.", "",
             "| Dimension / model | Cases | As expected | Missed escalation | Incorrect escalation | Wrong level | For the clinician | Recognised (pending vocabulary) | Not recognised yet |",
             "|---|---|---|---|---|---|---|---|---|"]  # fmt: skip
    for key, c in s["by"].items():
        lines.append(f"| {key} | {c.get('cases', 0)} | {c.get('as expected', 0)} | {c.get('missed escalation', 0)} | "
                     f"{c.get('incorrect escalation', 0)} | {c.get('wrong level', 0)} | {c.get('for the clinician', 0)} | "
                     f"{c.get('recognised', 0)} | {c.get('not recognised yet', 0)} |")  # fmt: skip
    wrong = [r for r in evaluation["results"] if r["expected"] not in ("pending",) and (bool(r["expected"]) != bool(r["urgency"])
             or (r["expected"] and r["urgency"] and r["expected"] != r["urgency"]))]  # fmt: skip
    lines += ["", f"## Cases not as expected ({len(wrong)})", ""]
    lines += [f"- {r['dimension']}, model {r['model']}, rule {r['rule']}: expected {r['expected'] or 'none'}, got "
              f"{r['urgency'] or 'none'}: {' / '.join(r['messages'])}" for r in wrong] or ["- none"]  # fmt: skip
    return [*lines, ""]


def main() -> int:
    from feeltriva_clinical import ReleaseBundle

    parser = argparse.ArgumentParser(prog="evaluations.urgency")
    parser.add_argument("--bundle", type=Path, default=SERVING)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    bundle = ReleaseBundle.model_validate(json.loads(args.bundle.read_text(encoding="utf-8")))
    evaluation = evaluate(bundle)
    OUT.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%dT%H%M%S")
    (OUT / f"urgency-{stamp}.json").write_text(json.dumps(evaluation, indent=1), encoding="utf-8")
    lines = markdown(evaluation)
    print("\n".join(lines[:12]))
    if args.report:
        args.report.write_text("\n".join(lines), encoding="utf-8")
        print(f"written: {args.report}")
    print("nothing was sent anywhere")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
