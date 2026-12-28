"""Milestone 4D (the owner's audits of 2026-12-24): the consultation measured on frozen synthetic cases, nothing sent anywhere.

Each case is a synthetic person with a condition of the bundle and some of its linked details (the truth); they say one or two
details, answer the follow-up questions truthfully ("yes" to a detail they have, "no" otherwise, "not sure" where the question
asks for more), and correct a detail where the case says so. Besides those built from 100 conditions of the bundle, a set of
naturally worded complaints has its expected details written down beforehand, by hand. The consultations run through the
service as it is (an in-memory database and conversation store, the real serving bundle) with stand-in models that read the
everyday names and aliases, or fail.

    uv run python -m evaluations.consultation --label adaptive
    uv run python -m evaluations.consultation --label current --strategy current
    uv run python -m evaluations.consultation --label adaptive --integration --report docs/review/consultation_evaluation.md

`--strategy` chooses the stopping rule on the same frozen cases: `adaptive` (the review after five questions, the owner's
decision of 2026-12-24) or `current` (no review). `--integration` builds the result as the product does (the bundle's matching
with concepts counted once, the evidence, the classifier when ORDERING_MODEL_PATH and the local mapping release are there),
and reads it from the assessment request; explanations are the reviewed texts (generated ones need the model).

What is reported, as the owner asked: routine consultations, urgent and emergency handoffs and refusals apart; for every
question the step that chose it (safety, a detail given, details the leaders share, split the leaders, change what is shown)
and whether it is about a detail of the case's condition or one the person has; questions 1 to 5 and 6 to 10 apart; why the
questions ended; details lost when a symptom was confirmed or corrected; results given without any follow-up question; the
consistency of two wordings; a detail counted twice (concepts shown alike or read from one expression); emergencies in four
model modes; time and estimated cost. Engineering measures on synthetic cases, never diagnostic accuracy.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import statistics
import sys
import time
import uuid
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SERVING = ROOT / "data" / "derived" / "serving_bundle.json"
OUT = ROOT / "data" / "derived" / "evaluations" / "consultation"
SEED = 20261224
CONDITIONS = 100
MAX_QUESTIONS = 30  # a safety stop for the harness; the product's own limit applies first
WARM_EXTRACTION_USD = 0.019  # measured per extraction request on a warm cache (E164); an estimate, not a price
EMERGENCY = ["I have difficulty speaking.", "I have speech difficulty.", "I have trouble speaking.",
             "I have chest pain and sweating."]  # fmt: skip
# Written by hand before any run: what each complaint says, as the bundle names it; and whether it says when.
NATURAL = [
    ("My stomach has been burning for three days, worse after I eat, and I feel bloated.",
     ["burning pain in the belly", "bloating"], True),
    ("I've had a headache and a sore throat since yesterday.", ["headache", "sore throat"], True),
    ("I keep coughing and I have a fever.", ["a cough", "fever"], False),
    ("I feel sick and I threw up twice this morning.", ["feeling sick to your stomach", "throwing up"], False),
    ("I've had diarrhea for two days and my belly hurts low down.", ["diarrhea", "pain in the lower belly"], True),
    ("It burns when I pee.", ["burning when peeing"], False),
    ("My back has been hurting for a week.", ["back pain"], True),
    ("I have an itchy rash on my arm.", ["itching", "a rash"], False),
    ("My joints ache and I'm always tired.", ["joint pain", "tiredness"], False),
    ("I feel dizzy when I stand up.", ["dizziness"], False),
    ("I've been sneezing a lot and my nose is runny.", ["sneezing", "runny nose"], False),
    ("My ear hurts.", ["ear pain"], False),
    ("I can't sleep and I feel anxious all the time.", ["trouble sleeping", "feeling anxious"], False),
    ("My ankles are swollen.", ["swelling in the arms or legs"], False),
    ("I've lost weight without trying and I'm sweating at night.",
     ["losing weight without trying", "sweating at night while sleeping"], False),
    ("I'm constipated and bloated.", ["being constipated", "bloating"], False),
]  # fmt: skip


def _bundle() -> Any:
    from feeltriva_clinical import ReleaseBundle

    return ReleaseBundle.model_validate(json.loads(SERVING.read_text(encoding="utf-8")))


def cases(bundle: Any) -> list[dict[str, Any]]:
    """The frozen cases: for each of 100 conditions, the complaint in everyday names, in other words, with one detail, and with
    the model unavailable; a correction for twenty of them; one for each group of concepts asked alike and one reaching them
    after another detail; the natural complaints; the emergency sentences in four model modes."""
    from feeltriva_api.concept_audit import audit

    rng = random.Random(SEED)
    feats = {f.feature_id: f for f in bundle.features}
    by_name: dict[str, str] = {}
    for f in bundle.features:
        by_name.setdefault(f.preferred_name, f.feature_id)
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
        if n < 20:
            out.append({**base, "truth": [f for f in truth if f != b], "kind": "correction",
                        "messages": [f"I have {name(a)} and {name(b)}."], "correct": b})  # fmt: skip
    for group in audit(bundle)["groups"]:
        if "same question" in group["kinds"]:
            members = [c["feature_id"] for c in group["concepts"]]
            linked = [c for c in bundle.candidates if members[0] in json.dumps(c.condition_ast)]
            out.append({"condition": linked[0].disease_id if linked else None, "truth": [members[0]],
                        "kind": "concepts asked alike", "messages": [f"I have {name(members[0])}."]})  # fmt: skip
            for c in usable:
                ids = set(c.condition_ast["features"])
                if len(ids & set(members)) >= 2 and ids - set(members):
                    said = sorted(ids - set(members))[0]
                    out.append({"condition": c.disease_id, "truth": [said, *members], "kind": "duplicate questions",
                                "messages": [f"I have {name(said)}."]})  # fmt: skip
                    break
    for text, expected, says_when in NATURAL:
        said_ids = [by_name[n] for n in expected if n in by_name]
        out.append({"condition": None, "truth": said_ids, "kind": "natural complaint", "messages": [text],
                    "expected": len(expected), "says_when": says_when})  # fmt: skip
    for words in EMERGENCY:
        for mode in ("available", "unavailable", "timeout", "malformed"):
            out.append({"condition": None, "truth": [], "kind": "emergency", "messages": [words], "model": mode,
                        "expect": "emergency"})  # fmt: skip
    return out


def _answer(question: dict[str, Any], truth: set[str]) -> Any:
    from feeltriva_clinical.answers import NOT_SURE

    if question["answer_schema"].get("type") == "yes_no_unsure":
        return "yes" if question.get("feature_id") in truth else "no"
    return NOT_SURE


def journey(http: Any, case: dict[str, Any], bundle: Any, groups: dict[str, set[str]], model: Any,
            integration: bool) -> dict[str, Any]:  # fmt: skip
    """One consultation, as the person in the case would have it."""
    from feeltriva_clinical.engine import follow_up_reason, stop_reason
    from feeltriva_clinical.rules import referenced_features
    from feeltriva_inference import BundleCandidateProvider

    service = http.app.state.container.assessments
    store = http.app.state.container.conversations
    subject = f"dev:eval-{uuid.uuid4().hex[:10]}"
    head = {"Authorization": f"Bearer {subject}", "Content-Type": "application/json"}

    def post(path: str, body: dict[str, Any]) -> Any:
        return http.post(path, json=body, headers={**head, "Idempotency-Key": uuid.uuid4().hex})

    started = time.monotonic()
    sid = post("/v1/sessions", {"consent_version": "consent-in-en-2", "demographics": {"age_years": 45}}).json()[
        "session_id"
    ]
    truth = set(case["truth"])
    sent = post(f"/v1/sessions/{sid}/observations", {"observation_version": 0, "text": case["messages"][0]})
    if sent.status_code != 200:
        return {"kind": case["kind"], "path": "refused", "questions": [], "seconds": time.monotonic() - started,
                "requests": model.asked, "message": case["messages"][0], "condition": case["condition"]}  # fmt: skip
    session = sent.json()
    stated = {o["feature_id"] for o in session["observations"] if o.get("feature_id")}
    context_before = {o["feature_id"]: (o.get("said_when"), tuple(o.get("said_how") or ())) for o in session["observations"]
                      if o.get("feature_id") and (o.get("said_when") or o.get("said_how"))}  # fmt: skip
    rows = [o for o in session["observations"] if o.get("feature_id") and not o["confirmed"]]
    changes = [{"feature_id": o["feature_id"], "presence": "absent" if o["feature_id"] == case.get("correct") else
                o["presence"], "confirmed": True, "supersedes": o["observation_id"]} for o in rows]  # fmt: skip
    if changes:
        r = post(f"/v1/sessions/{sid}/observations", {"observation_version": session["observation_version"],
                                                       "observations": changes})  # fmt: skip
        session = r.json() if r.status_code == 200 else session
    after = {o["feature_id"]: o for o in session["observations"] if o.get("feature_id")}
    lost = sum(1 for f, ctx in context_before.items() if f in after and after[f]["presence"] != "absent"
               and (after[f].get("said_when"), tuple(after[f].get("said_how") or ())) != ctx)  # fmt: skip
    linked = set(
        next((c.condition_ast["features"] for c in bundle.candidates if c.disease_id == case["condition"]), [])
    )
    signs = {
        f for r in service._bundle.rules if r.action.type == "escalate" for f in referenced_features(r.condition_ast)
    }

    def facts() -> Any:
        return service._facts(store.load(subject, uuid.UUID(sid)).current(), {"age_years": 45}, confirmed_only=False)

    asked: list[dict[str, Any]] = []
    while session["state"] not in ("urgent_handoff", "out_of_scope") and len(asked) < MAX_QUESTIONS:
        version = session["observation_version"]
        reason = follow_up_reason(service._bundle, facts(), len(asked))
        q = http.get(f"/v1/sessions/{sid}/next-question", params={"observation_version": version}, headers=head)
        if q.status_code != 200:
            break
        question = q.json()
        feature = next((x.feature_id for x in bundle.questions if x.question_id == question["question_id"]), None)
        question["feature_id"] = feature
        asked.append({"wording": question["wording"].strip().lower(), "feature": feature, "reason": reason,
                      "linked": feature in linked, "has": feature in truth, "sign": feature in signs})  # fmt: skip
        r = post(f"/v1/sessions/{sid}/answers", {"observation_version": version, "question_id": question["question_id"],
                                                  "answer": _answer(question, truth)})  # fmt: skip
        if r.status_code != 200:
            break
        session = r.json()
    urgent = session["state"] == "urgent_handoff"
    stopped = "urgent handoff" if urgent else stop_reason(service._bundle, facts(), len(asked))
    urgency, top3, explained = None, [], 0
    result = post(f"/v1/sessions/{sid}/assessments", {"observation_version": session["observation_version"]})
    if result.status_code == 200:
        urgency = result.json().get("urgency")
        if integration:
            top3 = [c["disease_id"] for c in result.json().get("candidates", [])]
            explained = sum(1 for c in result.json().get("candidates", []) if c.get("explanation"))
    present = {o["feature_id"] for o in session["observations"] if o.get("feature_id") and o["presence"] == "present"}
    confirmed = service._facts(store.load(subject, uuid.UUID(sid)).current(), {"age_years": 45}, confirmed_only=True)
    shown = BundleCandidateProvider(bundle, clinical_mode=True, **_alike(bundle)).candidates(confirmed)[:3]
    if not integration:
        top3 = [m.disease_id for m in shown]
    minimum = {c.disease_id: c.condition_ast.get("n", 0) for c in bundle.candidates}

    def unit(f: str) -> str:
        f = confirmed.same_expression.get(f, f)
        return min(groups.get(f, set()) | {f})

    twice = sum(1 for m in shown if len(m.supporting_features) >= minimum.get(m.disease_id, 0) >
                len({unit(f) for f in m.supporting_features}))  # fmt: skip
    known = {o["feature_id"] for o in session["observations"] if o.get("feature_id")}
    supplied = stated | {sibling for f in stated for sibling in groups.get(f, set())}
    stated_wordings = {x.wording.strip().lower() for x in bundle.questions if x.feature_id in stated}
    return {
        "kind": case["kind"], "path": "urgent" if urgent else "routine", "questions": asked, "stopped": stopped,
        "repeated": len(asked) - len({a["wording"] for a in asked}),
        "already_supplied": sum(1 for a in asked if a["feature"] in supplied or a["wording"] in stated_wordings),
        "captured": len(truth & present), "truth": len(truth), "expected": case.get("expected"),
        "says_when": case.get("says_when"), "kept_when": any(o.get("said_when") for o in session["observations"]),
        "lost_context": lost, "premature": bool(case["condition"]) and not urgent
        and case["condition"] not in top3 and any(f in truth and f not in known for f in linked),
        "top3": top3, "explained": explained, "urgency": urgency, "expect": case.get("expect"), "counted_twice": twice,
        "condition": case["condition"], "seconds": time.monotonic() - started, "requests": model.asked,
        "message": case["messages"][0],
    }  # fmt: skip


def _alike(bundle: Any) -> dict[str, Any]:
    from feeltriva_clinical.engine import standing_groups

    return {"alike": standing_groups(bundle)}


class Reader:
    """The stand-in for the model available: it reads a symptom by its everyday name as well as by its aliases, as the model
    does with the names it is given, and nothing else; it counts the requests it gets."""

    version = "stand-in-names"

    def __init__(self, bundle: Any) -> None:
        from feeltriva_llm import MockExtractor

        self.asked, self._reader = 0, MockExtractor()
        self._names = {f.feature_id: f.preferred_name for f in bundle.features}

    def extract(self, message: str, vocabulary: Any) -> Any:
        from feeltriva_llm import VocabularyTerm

        self.asked += 1
        terms = [VocabularyTerm(t.feature_id, (*t.aliases, self._names[t.feature_id]) if t.feature_id in self._names
                                else t.aliases) for t in vocabulary]  # fmt: skip
        return self._reader.extract(message, terms)

    def match_places(self, lines: Any, places: Any) -> Any:
        self.asked += 1
        return self._reader.match_places(lines, places)


def _integrated(settings: Any, container: Any, bundle: Any, model: Any) -> Any:
    """The service as the product builds its result: concepts counted once, the evidence, and the classifier when its file and
    the local mapping release can be read (offline)."""
    import dataclasses

    from feeltriva_api.main import create_app
    from feeltriva_api.service import AssessmentService
    from feeltriva_inference import BundleCandidateProvider
    from feeltriva_retrieval import BundleEvidenceProvider
    from starlette.testclient import TestClient

    service = AssessmentService(db=container.db, store=container.conversations, settings=settings,
                                cipher=container.assessments._cipher, bundle=bundle, extractor=model,
                                candidates=BundleCandidateProvider(bundle, clinical_mode=True, **_alike(bundle)),
                                evidence=BundleEvidenceProvider(bundle, clinical_mode=True), explainer=None,
                                ordering=_classifier(CLASSIFIER[0]) if CLASSIFIER else None)  # fmt: skip
    return TestClient(create_app(settings, dataclasses.replace(container, bundle=bundle, assessments=service)),
                      raise_server_exceptions=False)  # fmt: skip


_CLASSIFIER: list[Any] = []
_MAPPING: list[str] = []
CLASSIFIER: list[
    Path
] = []  # the classifier file given with --classifier (not ORDERING_MODEL_PATH: the in-memory stack reads it)


def _classifier(path: Path) -> Any:
    """The classifier file, checked by its fingerprint, its labels resolved through the local current mapping release
    (read from the local PostgreSQL; offline)."""
    if not _CLASSIFIER:
        import hashlib

        from feeltriva_api import publishing
        from feeltriva_api.db import Database
        from feeltriva_api.models import PublishedMapping
        from feeltriva_api.ordering_model import load
        from feeltriva_api.settings import Settings

        with Database(Settings().database_url).transaction(None) as tx:
            mapping = publishing.current(tx, PublishedMapping)
            content = mapping.content if mapping is not None else None
        if content is None:
            raise SystemExit("--classifier needs a current mapping release in the local database")
        _MAPPING.append(hashlib.sha256(json.dumps(content, sort_keys=True, default=str).encode()).hexdigest())
        _CLASSIFIER.append(load(str(path), hashlib.sha256(path.read_bytes()).hexdigest(), content))
    return _CLASSIFIER[0]


def evaluate(bundle: Any, strategy: str, integration: bool) -> dict[str, Any]:
    from feeltriva_api.concept_audit import audit
    from feeltriva_clinical import engine

    from evaluations.urgency import MODELS, Counting, client, stack

    engine.REVIEW_AFTER = 5 if strategy in ("adaptive", "guarded") else None
    engine.REVIEW_GUARDED = strategy == "guarded"
    groups: dict[str, set[str]] = {}
    for g in audit(bundle)["groups"]:
        ids = {c["feature_id"] for c in g["concepts"]}
        for fid in ids:
            groups[fid] = ids - {fid}
    settings, _db, container = stack(bundle)
    results = []
    for case in cases(bundle):
        model: Any = (
            Reader(bundle) if case.get("model", "available") == "available" else Counting(MODELS[case["model"]])
        )
        http = _integrated(settings, container, bundle, model) if integration else client(settings, container, bundle,
                                                                                            model)  # fmt: skip
        results.append(journey(http, case, bundle, groups, model, integration))
    frozen = {
        "bundle_sha256": hashlib.sha256(SERVING.read_bytes()).hexdigest(),
        "cases_sha256": hashlib.sha256(json.dumps(cases(bundle), sort_keys=True).encode()).hexdigest(),
        "classifier_sha256": hashlib.sha256(CLASSIFIER[0].read_bytes()).hexdigest() if integration and CLASSIFIER else None,
        "mapping_sha256": _MAPPING[0] if integration and _MAPPING else None,
        "config": {"REVIEW_AFTER": engine.REVIEW_AFTER, "REVIEW_GUARDED": engine.REVIEW_GUARDED,
                   "MAX_FOLLOW_UPS": engine.MAX_FOLLOW_UPS, "SEED": SEED, "CONDITIONS": CONDITIONS},
    }  # fmt: skip
    return {"bundle": bundle.bundle_id, "seed": SEED, "strategy": strategy, "integration": integration,
            "classifier": bool(integration and _CLASSIFIER and _CLASSIFIER[0]), "frozen": frozen, "results": results}  # fmt: skip


def _share(part: int, whole: int) -> str:
    return f"{part} of {whole} ({100 * part / whole:.1f} %)" if whole else "0 of 0"


def summarise(results: list[dict[str, Any]]) -> dict[str, Any]:
    tests = [r for r in results if r["kind"] != "emergency"]
    routine = [r for r in tests if r["path"] == "routine"]
    urgent = [r for r in tests if r["path"] == "urgent"]
    refused = [r for r in tests if r["path"] == "refused"]
    asked = [q for r in routine + urgent for q in r["questions"]]
    safety = [q for q in asked if q["reason"] == "safety"]
    others = [q for q in asked if q["reason"] != "safety"]
    by_reason = Counter(q["reason"] for q in others)
    linked_by_reason = Counter(q["reason"] for q in others if q["linked"])
    early = [q for r in routine + urgent for q in r["questions"][:5]]
    late = [q for r in routine + urgent for q in r["questions"][5:10]]
    counts = [len(r["questions"]) for r in routine]
    natural = [r for r in tests if r["kind"] == "natural complaint" and r["path"] != "refused"]
    pairs: dict[str, dict[str, Any]] = {}
    for r in routine + urgent:
        if r["kind"] in ("everyday names", "other words"):
            pairs.setdefault(r["condition"], {})[r["kind"]] = (tuple(r["top3"]), r["path"])
    compared = [p for p in pairs.values() if len(p) == 2]
    emergencies = [r for r in results if r["kind"] == "emergency"]
    bands = Counter(
        "0" if n == 0 else "1-2" if n <= 2 else "3-5" if n <= 5 else "6-9" if n < 10 else "10" for n in counts
    )
    found_late = [r for r in urgent if r["questions"] and r["questions"][-1]["reason"] != "safety"]
    return {
        "consultations": len(results),
        "unique complaints / conditions / emergency sentences x model modes": f"{len({r.get('message') for r in tests})} / "
        f"{len({r['condition'] for r in tests if r.get('condition')})} / {len(EMERGENCY)} x 4",
        "warning signs found by an ordinary follow-up question (not a safety question)": len(found_late),
        "routine": len(routine), "urgent or emergency handoff": len(urgent), "refused": len(refused),
        "safety questions: about a detail of the case's condition": _share(sum(q["linked"] for q in safety), len(safety)),
        "safety questions: a sign the person had": _share(sum(q["has"] for q in safety), len(safety)),
        "other questions: about a detail of the case's condition": _share(sum(q["linked"] for q in others), len(others)),
        "other questions by step (about the condition)": {k: f"{linked_by_reason[k]} of {v}" for k, v in by_reason.items()},
        "questions 1-5: about the condition / a detail the person had": f"{_share(sum(q['linked'] for q in early), len(early))}"
        f" / {sum(q['has'] for q in early)}",
        "questions 6-10: about the condition / a detail the person had": f"{_share(sum(q['linked'] for q in late), len(late))}"
        f" / {sum(q['has'] for q in late)}",
        "urgent handoffs reached after question 5": sum(1 for r in urgent if len(r["questions"]) > 5),
        "routine: questions (mean, median)": f"{statistics.mean(counts):.2f}, {statistics.median(counts)}" if counts else "—",
        "routine: questions, distribution": dict(sorted(bands.items())),
        "routine: why the questions ended": dict(Counter(r["stopped"] for r in routine).most_common()),
        "routine: premature stops (condition not shown, a detail of it unknown)": _share(
            sum(r["premature"] for r in routine), len(routine)),
        "routine: results with no follow-up question": sum(1 for r in routine if not r["questions"] and r["top3"]),
        "repeated questions": sum(r["repeated"] for r in routine + urgent),
        "questions for what was already said": sum(r["already_supplied"] for r in routine + urgent),
        "details of the truth captured": f"{sum(r['captured'] for r in routine + urgent)} of "
        f"{sum(r['truth'] for r in routine + urgent)}",
        "details lost when confirmed or corrected": sum(r["lost_context"] for r in routine + urgent),
        "natural complaints: expected details read": f"{sum(r['captured'] for r in natural)} of "
        f"{sum(r['expected'] or 0 for r in natural)}",
        "natural complaints that say when: kept": f"{sum(1 for r in natural if r['says_when'] and r['kept_when'])} of "
        f"{sum(1 for r in natural if r['says_when'])}",
        "two wordings of a complaint, same result": f"{sum(1 for p in compared if len(set(p.values())) == 1)} of {len(compared)}",
        "shown conditions meeting their minimum only by a detail counted twice": sum(r["counted_twice"] for r in routine),
        "emergencies as expected, four model modes": f"{sum(r['urgency'] == 'emergency' for r in emergencies)} of "
        f"{len(emergencies)}",
        "seconds per consultation (median, in process)": round(statistics.median([r["seconds"] for r in results]), 3),
        "model requests per consultation (mean)": round(statistics.mean([r["requests"] for r in results]), 2),
        "estimated model cost per consultation (USD, warm cache)": round(
            statistics.mean([r["requests"] for r in results]) * WARM_EXTRACTION_USD, 4),
    }  # fmt: skip


def markdown(summaries: dict[str, dict[str, Any]], notes: dict[str, str]) -> str:
    labels = list(summaries)
    keys = list(dict.fromkeys(k for s in summaries.values() for k in s))
    lines = [
        "# The consultation on frozen synthetic cases: stopping strategies compared (milestone 4D)",
        "",
        "> Written by `uv run python -m evaluations.consultation` (the owner's audits of 2026-12-24). Synthetic consultations",
        "> through the service with the real serving bundle and stand-in models (they read the everyday names and aliases, or",
        "> fail); **nothing was sent anywhere**; the seed and the cases are fixed. Engineering measures on synthetic cases,",
        "> never diagnostic accuracy. The cost is an estimate from the measured warm extraction request (E164).",
        "",
        *(f"- **{label}**: {notes.get(label, '')}" for label in labels),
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
        "- Safety questions are counted apart: they can be needed whatever the condition turns out to be.",
        '- "About a detail of the case\'s condition" is the share of questions linked to the synthetic person\'s condition; "a',
        '  detail the person had" counts the questions the person answered yes. Questions 6 to 10 are measured apart to show',
        "  what the second five add.",
        "- A premature stop is counted on the routine path only: the questions ended with the case's condition outside the three",
        "  shown while a detail of it was still unknown. Why the questions ended is reported for every routine consultation.",
        "- The natural complaints are written by hand with their expected details; the stand-in reads names and aliases only,",
        "  so they measure what the offline reader captures from natural words, not what the model would.",
        "- Not measured: generated explanations and the real model's reading (paid requests, not approved).",
    ]
    return "\n".join(lines) + "\n"


NOTES = {
    "current": "the product (no review after five questions), concepts counted once, overlapping phrases once",
    "adaptive": "the review after five questions (switched off on 2026-12-28: it lost urgent handoffs), otherwise as current",
    "guarded": "the review after five, which may not end the questions while no condition meets its minimum (the owner's"
    " proposal of 2026-12-28; offline only), otherwise as current",
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--label", help="kept in data/derived/evaluations/consultation/")
    parser.add_argument("--strategy", choices=("current", "adaptive", "guarded"), default="current")
    parser.add_argument(
        "--paired",
        nargs=2,
        metavar=("BEFORE", "AFTER"),
        help="compare two kept runs case by case and fail on any lost urgent or emergency outcome",
    )
    parser.add_argument("--integration", action="store_true", help="the result as the product builds it (offline)")
    parser.add_argument("--classifier", type=Path, help="with --integration: the classifier file to order ties with")
    parser.add_argument("--report", type=Path, help="write the comparison of every label kept so far")
    args = parser.parse_args(argv)
    if not SERVING.exists():
        print("the serving bundle is missing (data/derived/serving_bundle.json)", file=sys.stderr)
        return 1
    if args.paired:
        before_label, after_label = args.paired
        return paired_main(before_label, after_label, args.report)
    if not args.label:
        parser.error("--label is needed to run")
    started = time.monotonic()
    if args.classifier:
        CLASSIFIER.append(args.classifier)
    evaluation = evaluate(_bundle(), args.strategy, args.integration)
    OUT.mkdir(parents=True, exist_ok=True)
    summary = summarise(evaluation["results"])
    meta = {k: evaluation[k] for k in ("strategy", "integration", "classifier")}
    (OUT / f"{args.label}.json").write_text(json.dumps({**evaluation, "summary": summary}, indent=1), encoding="utf-8")
    print(json.dumps({**meta, **summary}, indent=1))
    print(
        f"{len(evaluation['results'])} consultations in {time.monotonic() - started:.0f} s; nothing was sent anywhere"
    )
    if args.report:
        found = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in OUT.glob("*.json")
                 if p.stem not in ("before", "after")}  # fmt: skip
        order = ["current", "adaptive", "adaptive-integrated"]
        kept = {k: found[k] for k in [*order, *sorted(set(found) - set(order))] if k in found}
        notes = {k: NOTES.get(v.get("strategy", ""), "") + ("; the result as the product builds it (classifier "
                 + ("on" if v.get("classifier") else "off") + ")" if v.get("integration") else "") for k, v in kept.items()}  # fmt: skip
        for k in notes:
            if "rejected" in k:
                notes[k] += (
                    "; with a weighting of questions by how specific a detail is to the complaint, tried on"
                    " 2026-12-24 and rejected: worse on premature stops, relevance and consistency"
                )
        args.report.write_text(markdown({k: v["summary"] for k, v in kept.items()}, notes), encoding="utf-8")
        print("written:", args.report)
    return 0



def _level(r: dict[str, Any]) -> str:
    if r["path"] == "urgent":
        return r.get("urgency") or "urgent"
    return r["path"]


def compare(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    """The owner's audit of 2026-12-28: two runs compared case by case on the same frozen cases. A lost urgent or emergency
    outcome fails the check until it is investigated."""
    if before["frozen"]["bundle_sha256"] != after["frozen"]["bundle_sha256"] or (
        before["frozen"]["cases_sha256"] != after["frozen"]["cases_sha256"]
    ):
        raise SystemExit("the two runs are not on the same bundle and cases (checksums differ): no paired comparison")
    pairs = list(zip(before["results"], after["results"], strict=True))
    moves = Counter((_level(a), _level(b)) for a, b in pairs if _level(a) != _level(b))
    lost = [
        i
        for i, (a, b) in enumerate(pairs)
        if _level(a) in ("emergency", "urgent") and _level(b) not in ("emergency", "urgent")
    ]
    downgraded = [i for i, (a, b) in enumerate(pairs) if _level(a) == "emergency" and _level(b) == "urgent"]
    gained = [
        i
        for i, (a, b) in enumerate(pairs)
        if _level(b) in ("emergency", "urgent") and _level(a) not in ("emergency", "urgent")
    ]
    # The three shown are compared where both runs ended on the routine path: an urgent handoff shows no conditions.
    cond = [(a, b) for a, b in pairs if a.get("condition") and a["path"] == "routine" and b["path"] == "routine"]
    return {
        "cases compared": len(pairs),
        "emergency or urgent lost (now routine or refused)": f"{len(lost)} (records {lost})" if lost else "0",
        "emergency downgraded to urgent": f"{len(downgraded)} (records {downgraded})" if downgraded else "0",
        "newly urgent or emergency": f"{len(gained)} (records {gained})" if gained else "0",
        "all level changes": {f"{x} → {y}": n for (x, y), n in moves.items()},
        "expected condition lost from the three shown": sum(1 for a, b in cond if a["condition"] in a["top3"] and b["condition"] not in b["top3"]),
        "expected condition newly among the three shown": sum(1 for a, b in cond if a["condition"] not in a["top3"] and b["condition"] in b["top3"]),
        "three shown: membership changed": sum(1 for a, b in cond if set(a["top3"]) != set(b["top3"])),
        "three shown: same conditions, other order": sum(1 for a, b in cond if set(a["top3"]) == set(b["top3"]) and a["top3"] != b["top3"]),
        "routine endings with no condition (before, after)": (
            f"{sum(1 for a, _ in pairs if a['path'] == 'routine' and not a.get('top3'))}, "
            f"{sum(1 for _, b in pairs if b['path'] == 'routine' and not b.get('top3'))}"),
        "questions asked (before, after)": f"{sum(len(a['questions']) for a, _ in pairs)}, {sum(len(b['questions']) for _, b in pairs)}",
        "details captured (before, after)": f"{sum(a.get('captured', 0) for a, _ in pairs)}, {sum(b.get('captured', 0) for _, b in pairs)}",
        "details lost after a confirmation or correction (before, after)": (
            f"{sum(a.get('lost_context', 0) for a, _ in pairs)}, {sum(b.get('lost_context', 0) for _, b in pairs)}"),
        "check": "FAILED: an urgent or emergency outcome was lost" if lost else "passed: no urgent or emergency outcome lost",
    }  # fmt: skip


def paired_main(before_label: str, after_label: str, report: Path | None) -> int:
    before = json.loads((OUT / f"{before_label}.json").read_text(encoding="utf-8"))
    after = json.loads((OUT / f"{after_label}.json").read_text(encoding="utf-8"))
    result = compare(before, after)
    print(json.dumps(result, indent=1, ensure_ascii=False))
    if report:
        lines = [f"## Paired comparison: {before_label} → {after_label}", "", "| Measure | Value |", "|---|---|"]
        for key, value in result.items():
            shown = ", ".join(f"{k}: {v}" for k, v in value.items()) if isinstance(value, dict) else str(value)
            lines.append(f"| {key} | {shown} |")
        with report.open("a", encoding="utf-8") as out:
            out.write("\n" + "\n".join(lines) + "\n")
    return 1 if result["check"].startswith("FAILED") else 0


if __name__ == "__main__":
    raise SystemExit(main())
