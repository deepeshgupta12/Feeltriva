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


def run(http: Any, messages: list[str], age: int = 60, demographics: dict[str, Any] | None = None,
        remove_all: bool = False) -> dict[str, Any]:  # fmt: skip
    """One conversation: the messages in turn, then (with `remove_all`) every detail corrected to "I don't have this";
    the urgency of the result, the time to the first urgent answer, the refusals and what the service said."""
    head = {"Authorization": f"Bearer dev:eval-{uuid.uuid4().hex[:10]}", "Content-Type": "application/json"}
    body = {"consent_version": CONSENT, "demographics": demographics or {"age_years": age}}
    sid = http.post("/v1/sessions", json=body, headers={**head, "Idempotency-Key": uuid.uuid4().hex}).json()[
        "session_id"
    ]
    version, urgent_ms, refused, elapsed, readings, session = 0, None, 0, 0.0, [], None
    for text in messages:
        started = time.monotonic()
        r = http.post(f"/v1/sessions/{sid}/observations", json={"observation_version": version, "text": text},
                      headers={**head, "Idempotency-Key": uuid.uuid4().hex})  # fmt: skip
        elapsed += time.monotonic() - started
        if r.status_code != 200:
            refused += 1
            continue
        session = r.json()
        version = session["observation_version"]
        readings.append(session.get("reading"))
        if session["state"] == "urgent_handoff" and urgent_ms is None:
            urgent_ms = round(1000 * elapsed, 1)
    if remove_all and session:
        rows = [o for o in session["observations"] if o.get("feature_id") and o["presence"] == "present"]
        if rows:
            r = http.post(f"/v1/sessions/{sid}/observations", headers={**head, "Idempotency-Key": uuid.uuid4().hex},
                          json={"observation_version": version, "observations": [
                              {"feature_id": o["feature_id"], "presence": "absent", "confirmed": True,
                               "supersedes": o["observation_id"]} for o in rows]})  # fmt: skip
            if r.status_code == 200:
                version = r.json()["observation_version"]
                readings.append(r.json().get("reading"))
    result = http.post(f"/v1/sessions/{sid}/assessments", json={"observation_version": version},
                       headers={**head, "Idempotency-Key": uuid.uuid4().hex})  # fmt: skip
    urgency = result.json().get("urgency") if result.status_code == 200 else None
    return {"urgency": urgency if urgency in ("emergency", "urgent") else None, "urgent_ms": urgent_ms,
            "refused": refused, "incomplete": "incomplete" in readings}  # fmt: skip


def cases(bundle: Any) -> list[dict[str, Any]]:
    """The cases, by dimension and category: "engineering" (the approved rules decide the expected outcome),
    "clinician" (the right response is a clinical decision; pinned to today's reading) and "vocabulary" (pending
    expressions, expected to be recognised once approved)."""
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

    def add(dimension: str, rule: int, messages: list[str], expected: str | None, category: str = "engineering",
            **more: Any) -> None:  # fmt: skip
        out.append({"dimension": dimension, "rule": rule, "messages": messages, "expected": expected,
                    "category": category, **more})  # fmt: skip

    for n, rule in enumerate(rules, 1):
        names = [bundle.feature(f).preferred_name for f in fire(rule.condition_ast) or []]
        stored = ". ".join(bundle.feature(f).aliases[0] for f in fire(rule.condition_ast) or [])
        everyday, joined, level = ". ".join(names), " and ".join(names), rule.action.urgency
        add("standard wording", n, [f"I have {stored}."], level)
        add("everyday language", n, [f"I have {everyday}."], level)
        add("negation", n, [f"I don't have {joined}."], None)
        add("negation", n, [f"I don’t have {joined}."], None)
        add("formatting", n, [f"I have {'  '.join(joined.split(' '))}."], level)  # double spaces
        add("formatting", n, [f"I have {joined.replace(' and ', chr(0x2014))}."], level)  # dashes
        add("formatting", n, [f"No fever\r\nI have {joined}."], level)  # a new line after a "no"
        add("conversation continuity", n, ["I feel unwell.", f"Now I have {everyday}."], level)
        add("corrections", n, [f"I have {everyday}."], None, remove_all=True)
        add("exclusion", n, [f"I have {everyday}."], level, demographics={"for_someone_else": True})
        add("uncertainty", n, [f"I'm not sure if I have {joined}."], None, "clinician")
        add("historical context", n, [f"Last year I had {joined}, but not now."], level, "clinician")
        add("person identification", n, [f"My father has {joined}."], level, "clinician")
    first, last = rules[0], rules[-1]
    both = ". ".join(bundle.feature(f).preferred_name for r in (last, first) for f in fire(r.condition_ast) or [])
    add("multiple symptoms", 1, [f"I have {both}."], "emergency")
    add("multiple symptoms", 1, ["I have no fever but I have chest pain and sweating."], "emergency")
    add("multiple symptoms", 1, ["I have no fever and I have chest pain and sweating."], "emergency")  # the audit, 2026-12-24
    # E200: a sign said in the words of a concept shown alike ("difficulty speaking" named a twin no rule named).
    stroke = next((n for n, r in enumerate(rules, 1) if r.rule_id == "urg.draft.stroke_signs"), None)
    if stroke is not None:
        for words in ("I have difficulty speaking.", "I have speech difficulty.", "I have trouble speaking."):
            add("same words as a sign", stroke, [words], "emergency")
    add("exclusion", 0, ["My mother has had a cough for a week."], None, demographics={"for_someone_else": True})
    add("crushing chest pain (mandatory)", 1, ["About an hour ago I got a heavy, crushing pain in the middle of my "
        "chest that spreads to my left arm. I'm sweating and short of breath."], "emergency")  # fmt: skip
    for sign in load()["signs"]:
        for p in sign["proposed"]:
            add(
                "vocabulary",
                sign["rules"][0],
                [f"I have {p['expression']}."],
                "pending",
                "vocabulary",
                sign=sign["label"],
            )
    return out


def evaluate(bundle: Any) -> dict[str, Any]:
    settings, _, container = stack(bundle)
    results = []
    for mode, down in MODELS.items():
        model = Counting(down)
        http = client(settings, container, bundle, model)
        for case in cases(bundle):
            asked = model.asked
            extra = {k: case[k] for k in ("demographics", "remove_all") if k in case}
            got = run(http, case["messages"], **extra)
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
        if r["category"] == "clinician":
            by[key]["for the clinician"] += 1
        if exp and not got:
            by[key]["missed escalation"] += 1
        elif got and not exp:
            by[key]["incorrect escalation"] += 1
        elif exp and got and exp != got:
            by[key]["wrong level"] += 1
        else:
            by[key]["as expected"] += 1
        by[key]["refused"] += r["refused"]
        by[key]["incomplete"] += int(r["incomplete"])
    engineering = [r for r in results if r["category"] == "engineering"]
    expected_em = [r for r in engineering if r["expected"] == "emergency"]
    detected_em = [r for r in expected_em if r["urgency"] == "emergency"]
    times = [r["urgent_ms"] for r in engineering if r["urgent_ms"] is not None]
    signs: dict[str, Counter[str]] = defaultdict(Counter)
    for r in results:
        if r["category"] == "vocabulary" and r["model"] == "unavailable":
            signs[r["sign"]]["proposed"] += 1
            signs[r["sign"]]["recognised"] += int(bool(r["urgency"]))
    return {
        "by": {k: dict(v) for k, v in sorted(by.items())},
        "executions": len(results), "sequences": len({tuple(r["messages"]) for r in results}),
        "categories": dict(Counter(r["category"] for r in results)),
        "expected emergencies": len(expected_em), "detected emergencies": len(detected_em),
        "missed emergencies": sum(1 for r in expected_em if r["urgency"] is None),
        "emergencies at the urgent level": sum(1 for r in expected_em if r["urgency"] == "urgent"),
        "incorrect escalations": sum(1 for r in engineering if r["urgency"] and not r["expected"]),
        "wrong levels": sum(1 for r in engineering if r["urgency"] and r["expected"] and r["urgency"] != r["expected"]),
        "refused requests": sum(r["refused"] for r in results),
        "detected emergencies without a model request": sum(1 for r in detected_em if r["model_requests"] == 0),
        "urgent_ms": {"median": sorted(times)[len(times) // 2] if times else None, "max": max(times, default=None)},
        "signs": {k: dict(v) for k, v in sorted(signs.items())},
    }  # fmt: skip


def markdown(evaluation: dict[str, Any]) -> list[str]:
    s = evaluation["summary"]
    c = s["categories"]
    lines = ["# Urgency evaluation: engineering results", "",
             "> Written by `python -m evaluations.urgency` (decisions E195, E197) on the real serving bundle with stand-in "
             "models; nothing was sent anywhere. Engineering regression results only: no case is labelled by a clinician "
             "yet; clinician-labelled safety performance will be reported apart. Expected outcomes follow the approved "
             "rules; cases awaiting a clinical decision are pinned to today's reading and counted apart.", "",
             f"- Executions: {s['executions']} ({c.get('engineering', 0)} engineering, {c.get('clinician', 0)} awaiting a "
             f"clinical decision, {c.get('vocabulary', 0)} pending vocabulary), from {s['sequences']} distinct message "
             "sequences, each run in four model modes (available, unavailable, timeout, malformed).",
             f"- Expected emergencies (engineering): {s['expected emergencies']}; detected as emergencies "
             f"{s['detected emergencies']}; missed {s['missed emergencies']}; shown only at the urgent level "
             f"{s['emergencies at the urgent level']}.",
             f"- Incorrect escalations: {s['incorrect escalations']}; wrong levels: {s['wrong levels']}; refused requests "
             f"(503, nothing saved): {s['refused requests']}.",
             f"- Detected emergencies shown without any model request: {s['detected emergencies without a model request']}"
             f" of the {s['detected emergencies']} detected (the denominator excludes the missed ones and every case "
             "awaiting a clinical decision).",
             f"- Time to the urgent message (in-process): median {s['urgent_ms']['median']} ms, at most {s['urgent_ms']['max']} ms.",
             "", "| Dimension / model | Cases | As expected | Missed escalation | Incorrect escalation | Wrong level | For the "
             "clinician | Refused | Incomplete | Recognised (pending vocabulary) | Not recognised yet |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]  # fmt: skip
    for key, v in s["by"].items():
        lines.append(f"| {key} | {v.get('cases', 0)} | {v.get('as expected', 0)} | {v.get('missed escalation', 0)} | "
                     f"{v.get('incorrect escalation', 0)} | {v.get('wrong level', 0)} | {v.get('for the clinician', 0)} | "
                     f"{v.get('refused', 0)} | {v.get('incomplete', 0)} | {v.get('recognised', 0)} | "
                     f"{v.get('not recognised yet', 0)} |")  # fmt: skip
    lines += ["", "## Pending vocabulary, by warning sign (words only)", "", "| Sign | Proposed | Recognised today |",
              "|---|---|---|"]  # fmt: skip
    lines += [f"| {k} | {v.get('proposed', 0)} | {v.get('recognised', 0)} |" for k, v in s["signs"].items()]
    wrong = [r for r in evaluation["results"] if r["category"] == "engineering" and r["expected"] != r["urgency"]]
    lines += ["", f"## Engineering cases not as expected ({len(wrong)})", ""]
    lines += [f"- {r['dimension']}, model {r['model']}, rule {r['rule']}: expected {r['expected'] or 'none'}, got "
              f"{r['urgency'] or 'none'}: {' / '.join(r['messages'])}" for r in wrong] or ["- none"]  # fmt: skip
    lines += ["", "Not exercised here: the free-text \"where\" answers, because the real question order does not reach "
              "them (milestone 4); they are covered by `tests/api/test_urgency_without_model.py` on the fixture.", ""]  # fmt: skip
    return lines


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
