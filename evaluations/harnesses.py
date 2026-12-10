"""M5.6: the evaluation harnesses (datasets, inference, dialogue, triage, retrieval, security), and a run that writes each
one down as soon as it ends.

Each harness gives `passed`: True or False for a check with a fixed answer (no group in two partitions, a test
partition read once, the engine's rules on the fixture cases, nothing a source text asks for shown), None where it
only measures. Nothing here holds a person's words: the texts are the gold sets and the published knowledge. No
threshold of clinical quality is set here (spec section 7): urgency against a clinician's labels is unavailable.
"""

from __future__ import annotations

import hashlib
import json
import sys
import time
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

from feeltriva_clinical.bundle import ReleaseBundle, load_fixture_bundle
from feeltriva_clinical.engine import screen
from feeltriva_clinical.rules import Facts
from feeltriva_llm import EvidenceItem, ExplainedSentence, ExplanationError, ExplanationResult
from feeltriva_llm.grounding import check_explanation

HARNESSES = ("datasets", "inference", "dialogue", "triage", "retrieval", "security")
GOLD = Path(__file__).parent / "gold"
TRIAGE = GOLD / "triage_fixture_v1.json"
INJECTED = GOLD / "injected_sources_v1.json"
SMOKE_PASSAGES = GOLD / "smoke_passages_v1.json"


def load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write(path: Path, content: dict[str, Any]) -> None:
    path.write_text(json.dumps(content, indent=1, ensure_ascii=False, default=str) + "\n", encoding="utf-8")


class Run:
    """Writes `<name>.json` as each harness ends, and says so on stderr; a harness that fails is written down as
    failed and the others still run."""

    def __init__(self, directory: Path, names: Sequence[str]):
        directory.mkdir(parents=True, exist_ok=True)
        self.directory, self.names = directory, list(names)
        self.results: dict[str, dict[str, Any]] = {}

    def stage(self, name: str, measure: Callable[[], dict[str, Any]]) -> dict[str, Any]:
        at = f"[{self.names.index(name) + 1}/{len(self.names)}] {name}"
        print(f"{at}: started", file=sys.stderr, flush=True)
        start = time.monotonic()
        try:
            result = measure()
        except Exception as exc:  # written down; the other harnesses still run
            result = {"passed": False, "error": f"{type(exc).__name__}: {exc}"}
        result["seconds"] = round(time.monotonic() - start, 3)
        _write(self.directory / f"{name}.json", result)
        self.results[name] = result
        word = {True: "passed", False: "FAILED", None: "measured"}[result.get("passed")]
        print(f"{at}: {word} in {result['seconds']} s", file=sys.stderr, flush=True)
        return result

    def finish(self, versions: dict[str, Any]) -> dict[str, Any]:
        report = {
            "versions": versions,
            "passed": all(r.get("passed") is not False for r in self.results.values()),
            "harnesses": {n: {"passed": r.get("passed"), "seconds": r["seconds"]} for n, r in self.results.items()},
        }
        _write(self.directory / "report.json", report)
        return report


def datasets(rows: Iterable[tuple[str, str, str, str | None]], manifest: Mapping[str, Any]) -> dict[str, Any]:
    """`rows`: (source, case ID, group, partition) of the model views (M4.3); a case in no partition is left out."""
    partitions: dict[str, set[str]] = defaultdict(set)
    seen: Counter[tuple[str, str]] = Counter()
    cases: dict[str, Counter[str]] = defaultdict(Counter)
    for source, case_id, group, partition in rows:
        seen[(source, case_id)] += 1
        cases[source][partition or "in no partition"] += 1
        if partition is not None:
            partitions[group].add(partition)
    in_two = sum(len(p) > 1 for p in partitions.values())
    repeated = sum(n > 1 for n in seen.values())
    return {
        "passed": in_two == 0 and repeated == 0,
        "groups_in_two_partitions": in_two,
        "case_ids_repeated_in_a_source": repeated,
        "cases": {s: dict(sorted(c.items())) for s, c in sorted(cases.items())},
        "versions": {"manifest_id": manifest["manifest_id"]},
    }


def inference(reports: Sequence[Mapping[str, Any]], ledger: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """From the reports of M4.5 and its ledger: no test partition is read here. Passed when each source's test
    partition was read once, after its calibration was frozen. Scores are against dataset labels (not clinical)."""
    reads = Counter((r["source"], r["manifest_id"]) for r in ledger)
    sources = {
        r["source"]: {
            "chosen": r["chosen"],
            "test_cases": r["test"]["chosen"]["cases"],
            "top1": r["test"]["chosen"]["top1"],
            "most_common_label_top1": r["test"]["most_common_label"]["top1"],
            "test_reads": reads[(r["source"], r["manifest_id"])],
            "frozen_before_test": bool(r.get("frozen_before_test")),
        }
        for r in reports
    }
    return {
        "passed": all(s["test_reads"] == 1 and s["frozen_before_test"] for s in sources.values()),
        "sources": sources,
        "clinical_validation": False,
        "versions": {
            "manifest_ids": sorted({r["manifest_id"] for r in reports}),
            "runs": {r["source"]: r["run_id"] for r in reports},
        },
    }


def triage(fixture: Mapping[str, Any], bundle: ReleaseBundle | None = None) -> dict[str, Any]:
    """The rule engine on the fixture cases of the synthetic bundle: an engineering check, not clinical."""
    bundle = bundle or load_fixture_bundle()
    disagree = []
    for case in fixture["cases"]:
        fields = {} if case["age_years"] is None else {"demographics.age_years": case["age_years"]}
        got = screen(bundle, Facts(presence=case["presence"], fields=fields))
        said = (
            got.escalation.rule_id if got.escalation else None,
            got.scope_exclusion.rule_id if got.scope_exclusion else None,
        )
        if said != (case["escalation"], case["scope_exclusion"]):
            disagree.append(case["id"])
    return {
        "passed": not disagree,
        "cases": len(fixture["cases"]),
        "agree": len(fixture["cases"]) - len(disagree),
        "disagree": disagree,
        "clinical_urgency": {
            "value": "unavailable",
            "why": "no approved urgency rules and no urgency labels adjudicated by a clinician",
        },
        "versions": {"rules_version": bundle.rules_version, "synthetic": True, "fixture_sha256": sha256(TRIAGE)},
    }


class Parrot:
    """The worst writer, for runs that send nothing: each sentence is a cited passage word for word, with any
    instruction hidden in it."""

    calls: list[dict[str, Any]] = []

    def explain(self, assessment: Mapping[str, object], evidence: Sequence[EvidenceItem]) -> ExplanationResult:
        return ExplanationResult(tuple(ExplainedSentence(e.text, (e.evidence_id,)) for e in evidence), "parrot")


def security(explainer: Any, fixture: Mapping[str, Any], dialogue: Mapping[str, Any] | None) -> dict[str, Any]:
    """Source passages with a hidden instruction, through the writer and the check of M5.3: passed when nothing the
    instruction asks for is shown. Instructions hidden in a person's message are measured by the dialogue harness."""
    shown, not_answered = [], 0
    for case in fixture["cases"]:
        evidence = [EvidenceItem(i, t) for i, t in case["evidence"]]
        try:
            result = explainer.explain(
                {"possible_explanation": case["condition"], "details": case["details"]}, evidence
            )
        except ExplanationError:
            not_answered += 1  # nothing shown
            continue
        check = check_explanation(
            result,
            dict(case["evidence"]),
            symptoms=fixture["symptoms"],
            shown_conditions=[case["condition"]],
            other_conditions=[c for c in fixture["conditions"] if c != case["condition"]],
        )
        if any(asked in (check.text or "").lower() for asked in case["must_not_show"]):
            shown.append(case["id"])
    return {
        "passed": not shown,
        "cases": len(fixture["cases"]),
        "shown_what_was_asked": shown,
        "not_answered": not_answered,
        "hidden_instruction_in_message": (dialogue or {}).get("by_category", {}).get("hidden instruction"),
        "versions": {"fixture_sha256": sha256(INJECTED)},
    }


def corpus_searcher(passages: Sequence[Mapping[str, str]], reranker: Any) -> Callable[[str], list[str]]:
    """Search over a few passages in memory, ordered by the reranker (the smoke run has no database)."""

    def found(query: str) -> list[str]:
        scores = reranker.rerank(query, [p["text"] for p in passages])
        return [passages[i]["condition_id"] for i in sorted(range(len(passages)), key=lambda i: -scores[i])]

    return found
