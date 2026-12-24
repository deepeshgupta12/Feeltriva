"""Milestone 4D (the owner's audit of 2026-12-24): the consultation measured before and after the changes of milestone 4.

Synthetic consultations run through the service as it is (an in-memory database and conversation store, the real serving
bundle) with stand-in models that read as the word matcher does or fail; nothing is sent anywhere. Each case is a synthetic
person with a condition of the bundle and some of its linked details (the truth); they say one or two of them, answer the
follow-up questions truthfully ("yes" to a detail they have, "no" otherwise, "not sure" where the question asks for more),
and correct a detail where the case says so. The possible conditions are those the bundle's own matching gives for the
confirmed details. The cases, their expectations and the seed are fixed, so a run can be repeated and compared.

    uv run python -m evaluations.consultation --label before
    uv run python -m evaluations.consultation --label after --report docs/review/consultation_evaluation.md

What is measured, per the owner's list: repeated questions, questions asking for what was already said, the details of the
truth captured, premature stopping (the questioning ended with the case's condition outside the three shown while a detail of
it was still unknown), the number of follow-up questions, consistency between two wordings of one complaint, a detail
counted twice (two concepts shown alike both supporting one shown condition), emergency outcomes across the model modes, and
time and estimated cost per consultation. These are engineering measures on synthetic cases, never clinical performance.
"""

from __future__ import annotations

import argparse
import json
import random
import statistics
import sys
import time
import uuid
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SERVING = ROOT / "data" / "derived" / "serving_bundle.json"
OUT = ROOT / "data" / "derived" / "evaluations" / "consultation"
SEED = 20261224
CONDITIONS = 30
MAX_QUESTIONS = 30  # a safety stop for the harness; the product's own limit applies first
WARM_EXTRACTION_USD = 0.019  # measured per extraction request on a warm cache (E164); an estimate, not a price
EMERGENCY = ["I have difficulty speaking.", "I have speech difficulty.", "I have trouble speaking.",
             "I have chest pain and sweating."]  # fmt: skip


def _bundle() -> Any:
    from feeltriva_clinical import ReleaseBundle

    return ReleaseBundle.model_validate(json.loads(SERVING.read_text(encoding="utf-8")))


def cases(bundle: Any) -> list[dict[str, Any]]:
    """The synthetic consultations: for each of 30 conditions, the complaint in the bundle's everyday names, the same in
    other words (its aliases), only one detail, and with the model unavailable; a correction for ten of them; one for each
    group of concepts asked the same question; and the emergency sentences in the four model modes."""
    from feeltriva_api.concept_audit import audit

    rng = random.Random(SEED)
    feats = {f.feature_id: f for f in bundle.features}
    usable = sorted((c for c in bundle.candidates if c.condition_ast.get("op") == "at_least"
                     and len(c.condition_ast["features"]) >= 3 and all(f in feats for f in c.condition_ast["features"])),
                    key=lambda c: c.disease_id)  # fmt: skip
    chosen = rng.sample(usable, min(CONDITIONS, len(usable)))

    def name(f: str) -> str:
        return feats[f].preferred_name

    def other(f: str) -> str:
        words = [a for a in feats[f].aliases if "_" not in a and "?" not in a and a.lower() != name(f).lower()]
        return words[0] if words else name(f)

    out: list[dict[str, Any]] = []
    for n, c in enumerate(chosen):
        truth = rng.sample(sorted(c.condition_ast["features"]), min(5, len(c.condition_ast["features"])))
        a, b = truth[0], truth[1]
        base = {"condition": c.disease_id, "truth": truth}
        out += [
            {**base, "kind": "everyday names", "messages": [f"I have {name(a)} and {name(b)}."]},
            {**base, "kind": "other words", "messages": [f"I have {other(a)} and {other(b)}."]},
            {**base, "kind": "incomplete", "messages": [f"I have {name(a)}."]},
            {**base, "kind": "model unavailable", "messages": [f"I have {name(a)} and {name(b)}."], "model": "unavailable"},
        ]  # fmt: skip
        if n < 10:
            out.append({**base, "truth": [f for f in truth if f != b], "kind": "correction",
                        "messages": [f"I have {name(a)} and {name(b)}."], "correct": b})  # fmt: skip
    for group in audit(bundle)["groups"]:
        if "same question" in group["kinds"]:
            members = [c["feature_id"] for c in group["concepts"]]
            first = members[0]
            linked = [c for c in bundle.candidates if first in json.dumps(c.condition_ast)]
            out.append({"condition": linked[0].disease_id if linked else None, "truth": [first],
                        "kind": "concepts asked alike", "messages": [f"I have {name(first)}."]})  # fmt: skip
            # The person has the symptom but says another detail first, as in the owner's breathlessness journey: the
            # questions may then reach every concept asked in the same words.
            for c in usable:
                ids = set(c.condition_ast["features"])
                if len(ids & set(members)) >= 2 and ids - set(members):
                    said = sorted(ids - set(members))[0]
                    out.append({"condition": c.disease_id, "truth": [said, *members], "kind": "duplicate questions",
                                "messages": [f"I have {name(said)}."]})  # fmt: skip
                    break
    for words in EMERGENCY:
        for mode in ("available", "unavailable", "timeout", "malformed"):
            out.append({"condition": None, "truth": [], "kind": "emergency", "messages": [words], "model": mode,
                        "expect": "emergency"})  # fmt: skip
    return out


def _answer(question: dict[str, Any], truth: set[str]) -> Any:
    from feeltriva_clinical.answers import NOT_SURE

    schema = question["answer_schema"]
    if schema.get("type") == "yes_no_unsure":
        return "yes" if question.get("feature_id") in truth else "no"
    return NOT_SURE


def journey(http: Any, case: dict[str, Any], bundle: Any, groups: dict[str, set[str]], model: Any) -> dict[str, Any]:
    """One consultation, as the person in the case would have it."""
    from feeltriva_clinical import Facts
    from feeltriva_inference import BundleCandidateProvider

    head = {"Authorization": f"Bearer dev:eval-{uuid.uuid4().hex[:10]}", "Content-Type": "application/json"}

    def post(path: str, body: dict[str, Any]) -> Any:
        return http.post(path, json=body, headers={**head, "Idempotency-Key": uuid.uuid4().hex})

    started = time.monotonic()
    sid = post("/v1/sessions", {"consent_version": "consent-in-en-2", "demographics": {"age_years": 45}}).json()[
        "session_id"
    ]
    truth = set(case["truth"])
    sent = post(f"/v1/sessions/{sid}/observations", {"observation_version": 0, "text": case["messages"][0]})
    if sent.status_code != 200:
        return {"kind": case["kind"], "refused": True, "questions": 0, "seconds": time.monotonic() - started,
                "requests": model.asked}  # fmt: skip
    session = sent.json()
    stated = {o["feature_id"] for o in session["observations"] if o.get("feature_id")}
    rows = [o for o in session["observations"] if o.get("feature_id") and not o["confirmed"]]
    changes = [{"feature_id": o["feature_id"], "presence": "absent" if o["feature_id"] == case.get("correct") else
                o["presence"], "confirmed": True, "supersedes": o["observation_id"]} for o in rows]  # fmt: skip
    if changes:
        r = post(f"/v1/sessions/{sid}/observations", {"observation_version": session["observation_version"],
                                                       "observations": changes})  # fmt: skip
        session = r.json() if r.status_code == 200 else session
    asked: list[dict[str, Any]] = []
    while session["state"] not in ("urgent_handoff", "out_of_scope") and len(asked) < MAX_QUESTIONS:
        version = session["observation_version"]
        q = http.get(f"/v1/sessions/{sid}/next-question", params={"observation_version": version}, headers=head)
        if q.status_code != 200:
            break
        question = q.json()
        feature = next((x.feature_id for x in bundle.questions if x.question_id == question["question_id"]), None)
        question["feature_id"] = feature
        asked.append({"wording": question["wording"].strip().lower(), "feature": feature})
        r = post(f"/v1/sessions/{sid}/answers", {"observation_version": version, "question_id": question["question_id"],
                                                  "answer": _answer(question, truth)})  # fmt: skip
        if r.status_code != 200:
            break
        session = r.json()
    urgency = None
    if session["state"] == "urgent_handoff":
        result = post(f"/v1/sessions/{sid}/assessments", {"observation_version": session["observation_version"]})
        urgency = result.json().get("urgency") if result.status_code == 200 else None
    present = {o["feature_id"] for o in session["observations"] if o.get("feature_id") and o["presence"] == "present"}
    facts = Facts({o["feature_id"]: o["presence"] for o in session["observations"] if o.get("feature_id")
                   and o["confirmed"]}, {})  # fmt: skip
    shown = BundleCandidateProvider(bundle, clinical_mode=True, **_alike(bundle)).candidates(facts)[:3]
    supplied = stated | {sibling for f in stated for sibling in groups.get(f, set())}
    stated_wordings = {x.wording.strip().lower() for x in bundle.questions if x.feature_id in stated}
    minimum = {c.disease_id: c.condition_ast.get("n", 0) for c in bundle.candidates}
    twice = sum(1 for m in shown if len(m.supporting_features) >= minimum.get(m.disease_id, 0) >
                len({min(groups.get(f, set()) | {f}) for f in m.supporting_features}))  # fmt: skip
    linked: list[str] = next(
        (c.condition_ast["features"] for c in bundle.candidates if c.disease_id == case["condition"]), []
    )
    known = {o["feature_id"] for o in session["observations"] if o.get("feature_id")}
    in_top = case["condition"] in [m.disease_id for m in shown]
    return {
        "kind": case["kind"], "refused": False, "questions": len(asked),
        "repeated": len(asked) - len({a["wording"] for a in asked}),
        "already_supplied": sum(1 for a in asked if a["feature"] in supplied or a["wording"] in stated_wordings),
        "relevant": sum(1 for a in asked if a["feature"] in set(linked)),
        "captured": len(truth & present), "truth": len(truth),
        "premature": bool(case["condition"]) and not in_top and session["state"] not in ("urgent_handoff",)
        and any(f in truth and f not in known for f in linked),
        "top3": [m.disease_id for m in shown], "state": session["state"], "urgency": urgency,
        "expect": case.get("expect"), "counted_twice": twice, "condition": case["condition"],
        "seconds": time.monotonic() - started, "requests": model.asked,
    }  # fmt: skip


class Reader:
    """The stand-in for the model available: it reads a symptom by its everyday name as well as by its aliases, as the
    model does with the names it is given, and nothing else; it counts the requests it gets."""

    version = "stand-in-names"

    def __init__(self) -> None:
        from feeltriva_llm import MockExtractor

        self.asked, self._reader = 0, MockExtractor()

    def extract(self, message: str, vocabulary: Any) -> Any:
        from feeltriva_llm import VocabularyTerm

        self.asked += 1
        names = {f.feature_id: f.preferred_name for f in _bundle_cache()}
        terms = [VocabularyTerm(t.feature_id, (*t.aliases, names[t.feature_id]) if t.feature_id in names else t.aliases)
                 for t in vocabulary]  # fmt: skip
        return self._reader.extract(message, terms)

    def match_places(self, lines: Any, places: Any) -> Any:
        self.asked += 1
        return self._reader.match_places(lines, places)


_FEATURES: list[Any] = []


def _bundle_cache() -> list[Any]:
    if not _FEATURES:
        _FEATURES.extend(_bundle().features)
    return _FEATURES


def _alike(bundle: Any) -> dict[str, Any]:
    """The ranking as the product builds it: since milestone 4B, concepts shown alike counted once (absent before)."""
    try:
        from feeltriva_clinical.engine import standing_groups
    except ImportError:
        return {}
    return {"alike": standing_groups(bundle)}


def evaluate(bundle: Any) -> dict[str, Any]:
    from feeltriva_api.concept_audit import audit

    from evaluations.urgency import MODELS, Counting, client, stack

    groups: dict[str, set[str]] = {}
    for g in audit(bundle)["groups"]:
        ids = {c["feature_id"] for c in g["concepts"]}
        for fid in ids:
            groups[fid] = ids - {fid}
    settings, _db, container = stack(bundle)
    results = []
    for case in cases(bundle):
        model: Any = Reader() if case.get("model", "available") == "available" else Counting(MODELS[case["model"]])
        results.append(journey(client(settings, container, bundle, model), case, bundle, groups, model))
    return {"bundle": bundle.bundle_id, "seed": SEED, "results": results}


def summarise(results: list[dict[str, Any]]) -> dict[str, Any]:
    done = [r for r in results if not r["refused"] and r["kind"] != "emergency"]
    questions = [r["questions"] for r in done]
    pairs: dict[str, dict[str, Any]] = {}
    for r in done:
        if r["kind"] in ("everyday names", "other words"):
            pairs.setdefault(r["condition"], {})[r["kind"]] = (tuple(r["top3"]), r["state"])
    compared = [p for p in pairs.values() if len(p) == 2]
    emergencies = [r for r in results if r["kind"] == "emergency"]
    bands = {"0": 0, "1": 0, "2": 0, "3-5": 0, "6-10": 0, "more than 10": 0}
    for n in questions:
        bands["0" if n == 0 else "1" if n == 1 else "2" if n == 2 else "3-5" if n <= 5 else "6-10" if n <= 10
              else "more than 10"] += 1  # fmt: skip
    asked = sum(questions) or 1
    return {
        "consultations": len(results), "completed": len(done), "refused": sum(r["refused"] for r in results),
        "with a repeated question": sum(1 for r in done if r["repeated"]),
        "repeated-question rate": round(sum(r["repeated"] for r in done) / asked, 3),
        "questions for what was already said": sum(r["already_supplied"] for r in done),
        "questions about a detail of the case's condition": f"{sum(r.get('relevant', 0) for r in done)} of {sum(questions)}",
        "details of the truth captured": f"{sum(r['captured'] for r in done)} of {sum(r['truth'] for r in done)}",
        "premature stops": sum(1 for r in done if r["premature"]),
        "premature-stop rate": round(sum(1 for r in done if r["premature"]) / (len(done) or 1), 3),
        "questions per consultation (mean)": round(statistics.mean(questions), 2) if questions else 0,
        "questions per consultation (median)": statistics.median(questions) if questions else 0,
        "questions, distribution": bands,
        "the two wordings of a complaint giving the same outcome": f"{sum(1 for p in compared if len(set(p.values())) == 1)} of {len(compared)}",
        "shown conditions meeting their minimum only by counting a detail twice": sum(r["counted_twice"] for r in done),
        "emergencies as expected, four model modes": f"{sum(1 for r in emergencies if r['urgency'] == 'emergency')} of {len(emergencies)}",
        "seconds per consultation (median, in process)": round(statistics.median([r["seconds"] for r in results]), 3),
        "model requests per consultation (mean)": round(statistics.mean([r["requests"] for r in results]), 2),
        "estimated model cost per consultation (USD, warm cache)": round(
            statistics.mean([r["requests"] for r in results]) * WARM_EXTRACTION_USD, 4),
    }  # fmt: skip


def markdown(summaries: dict[str, dict[str, Any]]) -> str:
    labels = list(summaries)
    keys = list(next(iter(summaries.values())))
    lines = [
        "# The consultation, measured before and after milestone 4 (4D)",
        "",
        "> Written by `uv run python -m evaluations.consultation` (the owner's audit of 2026-12-24). Synthetic consultations",
        "> through the service with the real serving bundle and stand-in models (they read as the word matcher does, or",
        "> fail); **nothing was sent anywhere**; the seed and the cases are fixed. Engineering measures on synthetic cases,",
        "> never clinical performance. The cost is an estimate from the measured warm extraction request (E164).",
        "",
        "| Measure | " + " | ".join(labels) + " |",
        "|---|" + "---|" * len(labels),
    ]
    for key in keys:
        cells = []
        for label in labels:
            value = summaries[label].get(key, "—")
            cells.append(", ".join(f"{k}: {v}" for k, v in value.items()) if isinstance(value, dict) else str(value))
        lines.append(f"| {key} | " + " | ".join(cells) + " |")
    lines += [
        "",
        "## How to read it",
        "",
        "- *Before* is the product at `dbbed72` (E154's stopping rule, every concept counted, identical questions asked",
        "  again); *after* is milestone 4B and 4C (E201): safety questions an opened urgency rule needs first, then the",
        "  questions that follow a detail, then those that decide whether the conditions have enough details, then only",
        "  answers whose \"yes\" would give a condition near the top more matching details than one shown (E202); concepts",
        "  shown alike counted once and not asked about again; an identical question asked once.",
        "- More questions are asked: most consultations now use the existing limit of ten (MAX_FOLLOW_UPS, kept until a",
        "  reviewer decides). Each question can change what is shown; with many conditions standing level in the knowledge",
        "  base, the limit is often reached. A lower limit, or a stricter idea of what changes the result, is the owner's",
        "  decision; this report measures the trade-off (premature stops against questions asked).",
        "- The share of questions about a detail of the case's condition is lower after (more questions, several from",
        "  the unchanged step that asks the detail most tied conditions share); their number is higher. Relevance in that",
        "  step needs a decision (essential questions per complaint, the detailed questions of U19, or the classifier).",
        "- Not measured here: what the real model reads (the stand-in reads names and aliases only), questions about",
        '  information said in words the vocabulary does not hold (the owner\'s "upper middle of my stomach"), and',
        "  explanations. A paid comparison needs the owner's approval (`docs/DATA_RESIDENCY.md`).",
    ]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--label", required=True, help="before or after, kept in data/derived/evaluations/")
    parser.add_argument("--report", type=Path, help="write the comparison of every label kept so far")
    args = parser.parse_args(argv)
    if not SERVING.exists():
        print("the serving bundle is missing (data/derived/serving_bundle.json)", file=sys.stderr)
        return 1
    started = time.monotonic()
    evaluation = evaluate(_bundle())
    OUT.mkdir(parents=True, exist_ok=True)
    summary = summarise(evaluation["results"])
    (OUT / f"{args.label}.json").write_text(json.dumps({**evaluation, "summary": summary}, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))
    print(
        f"{len(evaluation['results'])} consultations in {time.monotonic() - started:.0f} s; nothing was sent anywhere"
    )
    if args.report:
        kept = {p.stem: json.loads(p.read_text(encoding="utf-8"))["summary"] for p in sorted(OUT.glob("*.json"))}
        ordered = {k: kept[k] for k in ("before", "after") if k in kept} | {k: v for k, v in kept.items()
                                                                              if k not in ("before", "after")}  # fmt: skip
        args.report.write_text(markdown(ordered), encoding="utf-8")
        print("written:", args.report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
