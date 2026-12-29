"""The summary and the report of the consultation evaluation (milestone 4D), apart from the harness so that each module stays
under the size the code graph reads (32 KB)."""

from __future__ import annotations

import itertools
import re
import statistics
from collections import Counter
from typing import Any


def _share(part: int, whole: int) -> str:
    return f"{part} of {whole} ({100 * part / whole:.1f} %)" if whole else "0 of 0"


def summarise(results: list[dict[str, Any]]) -> dict[str, Any]:
    from evaluations.consultation import EMERGENCY, WARM_EXTRACTION_USD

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
        **_relevance(routine, urgent),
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


_STOP = frozenset(
    "do does did you your have has had been are is am a an the any of in on at to when or and with that it feel "
    "feeling more than usual noticed".split()
)


def _words(wording: str) -> set[str]:
    return {re.sub(r"(ing|ed|es|s)$", "", w) for w in re.findall(r"[a-z]+", wording.lower()) if w not in _STOP}


def _relevance(routine: list[dict[str, Any]], urgent: list[dict[str, Any]]) -> dict[str, Any]:
    """The owner's audit of cc8b383: intimate questions (by the words of E210), questions asked again in other words
    (three quarters of their words or more the same, apart from the exact repeats), and routine results with no condition."""
    from feeltriva_clinical.engine import intimate

    asked = [q for r in routine + urgent for q in r["questions"]]
    close = 0
    for r in routine + urgent:
        for a, b in itertools.combinations(r["questions"], 2):
            wa, wb = _words(a["wording"]), _words(b["wording"])
            close += a["wording"] != b["wording"] and bool(wa and wb) and len(wa & wb) >= 0.75 * len(wa | wb)
    private = [q for q in asked if intimate(q["wording"])]
    return {
        "intimate questions (E210 words)": _share(len(private), len(asked)),
        "intimate questions not about the case's condition": len([q for q in private if not q["linked"]]),
        "consultations with an intimate question": sum(1 for r in routine + urgent
                                                       if any(intimate(q["wording"]) for q in r["questions"])),
        "questions asked again in other words": close,
        "routine: no condition shown": _share(sum(1 for r in routine if not r["top3"]), len(routine)),
        "reading the first message (stand-in reader), details read of those named, by kind": {
            k: f"{sum(r.get('read', 0) for r in rs)} of {sum(r.get('said', 0) for r in rs)}"
            for k, rs in sorted(_by_kind(routine + urgent).items()) if sum(r.get("said", 0) for r in rs)},
    }  # fmt: skip


def _by_kind(results: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    kinds: dict[str, list[dict[str, Any]]] = {}
    for r in results:
        kinds.setdefault(r["kind"], []).append(r)
    return kinds
