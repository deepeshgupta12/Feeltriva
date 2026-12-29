"""The owner's audit of 006e065 (E209): which urgent and emergency outcomes of the frozen consultations depend on one condition.

For every frozen consultation of a kept run that ended in an urgent or emergency handoff after at least one follow-up
question, each condition that links a detail of the case (one the person has, or one they were asked about) is taken out of
the bundle alone (out of what is shown and out of what chooses the questions) and the consultation is run again on the same
frozen case. An outcome lost or lowered is a dependency: the warning sign was reached only through that condition's links.
Removing a condition that links nothing of the case could only reorder the reviewed questions; it is not run (a limit).

Each dependency becomes a proposal for a clinician: whether the warning-sign question should be asked whenever the complaint
is said, whatever the conditions. Proposals only, all pending; nothing here is active or changes a rule.

    uv run python -m evaluations.candidate_sensitivity --report docs/review/candidate_sensitivity.md \
        --proposals docs/review/safety_question_proposals.md

Reads the serving bundle and the kept run; writes data/derived/evaluations/sensitivity/ (outside Git); sends nothing.
"""

from __future__ import annotations

import argparse
import json
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

from evaluations.consultation import OUT, SERVING, Reader, _bundle, journey
from evaluations.consultation_pairs import case_id, kept_cases

RANK = {"emergency": 2, "urgent": 1}
KEPT = OUT.parent / "sensitivity"


def targets(run: dict[str, Any], cases: list[dict[str, Any]]) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    """The frozen consultations that reached an urgent or emergency handoff after a follow-up question."""
    return [(c, r) for c, r in zip(cases, run["results"], strict=True) if r.get("path") == "urgent" and r["questions"]]


def relevant(bundle: Any, case: dict[str, Any], result: dict[str, Any]) -> list[str]:
    """The conditions that link a detail the person has or was asked about (those that can change the questions)."""
    details = set(case["truth"]) | {q["feature"] for q in result["questions"] if q["feature"]}
    return [c.disease_id for c in bundle.questioning or bundle.candidates if details & set(c.condition_ast["features"])]


def without(bundle: Any, disease_id: str) -> Any:
    return bundle.model_copy(update={
        "candidates": [c for c in bundle.candidates if c.disease_id != disease_id],
        "questioning": [c for c in bundle.questioning or bundle.candidates if c.disease_id != disease_id],
    })  # fmt: skip


def measure(label: str) -> dict[str, Any]:
    from feeltriva_api.concept_audit import audit

    from evaluations.urgency import client, stack

    bundle = _bundle()
    run = json.loads((OUT / f"{label}.json").read_text(encoding="utf-8"))
    chosen = targets(run, kept_cases(OUT, label))
    groups: dict[str, set[str]] = {}
    for g in audit(bundle)["groups"]:
        ids = {c["feature_id"] for c in g["concepts"]}
        for fid in ids:
            groups[fid] = ids - {fid}
    settings, _db, container = stack(bundle)

    def urgency(b: Any, case: dict[str, Any]) -> str | None:
        reader: Any = Reader(b)
        return journey(client(settings, container, b, reader), case, b, groups, reader, False).get("urgency")

    by_condition: dict[str, list[tuple[dict[str, Any], dict[str, Any]]]] = defaultdict(list)
    reproduced = []
    for case, result in chosen:
        if urgency(bundle, case) != result["urgency"]:
            raise SystemExit(f"case {case_id(case)} does not reproduce its kept outcome on this bundle and code")
        reproduced.append(case_id(case))
        for d in relevant(bundle, case, result):
            by_condition[d].append((case, result))
    found, runs = [], 0
    for d, pairs in by_condition.items():
        smaller = without(bundle, d)
        for case, result in pairs:
            runs += 1
            after = urgency(smaller, case)
            if RANK.get(after or "", 0) < RANK[result["urgency"]]:
                found.append({"case_id": case_id(case), "message": case["messages"][0], "before": result["urgency"],
                              "after": after, "removed": d, "case_condition": case["condition"],
                              "signs_asked": [q["wording"] for q in result["questions"] if q["sign"] and q["has"]]})  # fmt: skip
    return {"label": label, "bundle": bundle.bundle_id, "cases": reproduced, "runs": runs, "dependencies": found}


def report(result: dict[str, Any], bundle: Any) -> str:
    names = {c.disease_id: c.name for c in bundle.candidates}
    deps = result["dependencies"]
    depending = sorted({d["case_id"] for d in deps})
    pairs = {c: [d for d in deps if d["case_id"] == c] for c in depending}
    fragile = sorted(c for c, ds in pairs.items() if len(ds) >= 3)
    single = [ds[0] for c, ds in pairs.items() if c not in fragile]
    own = sum(d["removed"] == d["case_condition"] for d in single)
    others = sorted(
        f"{names.get(d['removed'], d['removed'])} (the person has {names.get(d['case_condition'], d['case_condition'])})"
        for d in single
        if d["removed"] != d["case_condition"]
    )
    many = "; ".join(
        f"{c}: any one of {len(pairs[c])}, the person's own condition among them"
        if any(d["removed"] == d["case_condition"] for d in pairs[c])
        else f"{c}: any one of {len(pairs[c])}, the person's own condition not among them"
        for c in fragile
    )
    lines = [
        "# Urgent outcomes that depend on one condition (E209)",
        "",
        f"The frozen run `{result['label']}`: {len(result['cases'])} consultations ended in an urgent or emergency handoff "
        "after at least one follow-up question, each reproduced on the current bundle and code before it was measured. "
        f"Each condition linking a detail of the case was taken out alone: {result['runs']} consultations run again, "
        "nothing sent anywhere. Synthetic cases; an engineering measure, not a clinical one.",
        "",
        f"**{len(depending)} of {len(result['cases'])} consultations lose or lower their outcome when one condition is "
        f"taken out ({len(deps)} condition and consultation pairs).** Taking a condition off what is shown no longer "
        "changes the questions (E209); these dependencies are on the conditions' links, which choose the questions.",
        "",
        f"Three kinds, read apart (corrected after the owner's audit of `cc8b383`). (1) {own} consultation(s) depend on one "
        "condition only, the synthetic person's own: the warning sign is one of its details, and once the bundle no "
        "longer knows that condition nothing else asks for the sign after what was said. (2) "
        f"{len(others)} consultation(s) depend on one condition only, not the person's own: {', '.join(others) or 'none'}. "
        f"(3) {len(fragile)} consultation(s) lose the outcome when any one of several conditions is taken out ({many or 'none'}): "
        "the sign is asked because it is the detail most of the leading conditions share, so with one of them gone another "
        "detail is chosen at that step and the sign is never asked. That is a fragility of the order of the questions, "
        "not a link of the sign to each of those conditions.",
        "",
        "| Consultation | What the person said | Outcome | Without | The person's own condition | Becomes | "
        "Warning sign found by |",
        "|---|---|---|---|---|---|---|",
    ]
    for d in sorted(deps, key=lambda d: (d["case_id"], names.get(d["removed"], ""))):
        lines.append(f"| {d['case_id']} | {d['message']} | {d['before']} | {names.get(d['removed'], d['removed'])} | "
                     f"{'yes' if d['removed'] == d['case_condition'] else 'no'} | {d['after'] or 'refused'} | "
                     f"{'; '.join(d['signs_asked']) or '-'} |")  # fmt: skip
    return "\n".join(lines) + "\n"


def proposals(result: dict[str, Any], bundle: Any) -> str:
    names = {c.disease_id: c.name for c in bundle.candidates}
    seen: dict[tuple[str, str], set[str]] = defaultdict(set)
    for d in result["dependencies"]:
        for sign in d["signs_asked"]:
            seen[(d["message"], sign)].add(names.get(d["removed"], d["removed"]))
    lines = [
        "# Safety questions to be asked whatever the conditions: proposals for a clinician (E209)",
        "",
        "Each row is a warning-sign question that a frozen consultation reached only through the links of the conditions "
        "named, measured by `evaluations.candidate_sensitivity`. The question for the clinician: should this warning "
        "sign be asked whenever a person says this, whatever conditions are in the bundle? **All pending. None is "
        "active; no rule, threshold or link was written or changed.** A clinician's approval would be recorded as a "
        "reviewed safety question, never from this list alone. These are engineering findings on synthetic people, "
        "whose details were drawn from one condition's links: a row says that a sign was reached through that "
        "condition, not that the sign belongs with the complaint; many rows may rightly be declined. A row reached "
        "through many conditions is one whose sign is asked only as the detail most leading conditions share "
        "(see `candidate_sensitivity.md`).",
        "",
        "| What the person said | Warning-sign question | Reached today only through | Decision |",
        "|---|---|---|---|",
    ]
    for (message, sign), via in sorted(seen.items()):
        lines.append(f"| {message} | {sign} | {', '.join(sorted(via))} | pending |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--label", default="withheld", help="the kept run whose frozen consultations are measured")
    parser.add_argument("--report", type=Path)
    parser.add_argument("--proposals", type=Path)
    parser.add_argument(
        "--from-kept", action="store_true", help="write the reports from the kept measurement, not run it"
    )
    args = parser.parse_args(argv)
    if not SERVING.exists():
        raise SystemExit("the serving bundle is missing (data/derived/serving_bundle.json)")
    started = time.monotonic()
    if args.from_kept:
        result = json.loads((KEPT / f"{args.label}.json").read_text(encoding="utf-8"))
    else:
        result = measure(args.label)
        KEPT.mkdir(parents=True, exist_ok=True)
        (KEPT / f"{args.label}.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    bundle = _bundle()
    if args.report:
        args.report.write_text(report(result, bundle), encoding="utf-8")
    if args.proposals:
        args.proposals.write_text(proposals(result, bundle), encoding="utf-8")
    print(f"{len(result['cases'])} consultations, {result['runs']} runs, {len(result['dependencies'])} dependencies "
          f"in {time.monotonic() - started:.0f} s; nothing was sent anywhere")  # fmt: skip
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
