"""The paired comparison of two kept consultation runs (the owner's audits of 2026-12-28): case by case on the same frozen
inputs, failing on any loss or downgrade of an urgent or emergency outcome.

    uv run python -m evaluations.consultation --paired current guarded [--allow config.REVIEW_AFTER ...]
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any


def case_id(case: dict[str, Any]) -> str:
    """A stable identifier of a frozen case, from its definition."""
    return hashlib.sha256(json.dumps(case, sort_keys=True).encode()).hexdigest()[:16]


# The only outcomes a record may end with: (path, urgency). Anything else is invalid (the owner's audit of 2026-12-28).
PERMITTED = {("routine", "not_assessed"): "routine", ("routine", "routine"): "routine", ("refused", None): "refused",
             ("urgent", "emergency"): "emergency", ("urgent", "urgent"): "urgent"}  # fmt: skip
REQUIRED = ("case_id", "kind", "path", "questions", "condition", "message")
FROZEN = ("bundle_sha256", "cases_sha256", "classifier_sha256", "mapping_sha256", "code_sha256", "config")
CONFIG = ("REVIEW_AFTER", "REVIEW_GUARDED", "MAX_FOLLOW_UPS", "SEED", "CONDITIONS")


def _level(r: dict[str, Any] | None) -> str:
    """The disposition a record ended with: emergency, urgent, routine or refused; "unassessed" for an urgent handoff with no
    urgency; "invalid" for any other path and urgency; "missing" for no record."""
    if r is None:
        return "missing"
    outcome = (r.get("path"), r.get("urgency"))
    if outcome in PERMITTED:
        return PERMITTED[outcome]
    return "unassessed" if r.get("path") == "urgent" and r.get("urgency") is None else "invalid"


LOST = ("urgent", "routine", "refused", "unassessed", "invalid", "missing")
FAILING = {("emergency", x) for x in LOST} | {("urgent", x) for x in LOST if x != "urgent"}


def _frozen(run: dict[str, Any], label: str) -> dict[str, Any]:
    """Every frozen input a run must name: the checksums (a classifier and a mapping release may be None, but are named) and
    the engine settings. Missing from both runs is refused as well."""
    frozen = run.get("frozen")
    if not isinstance(frozen, dict):
        raise SystemExit(f"{label}: the run holds no frozen inputs")
    missing = [k for k in FROZEN if k not in frozen]
    missing += [k for k in ("bundle_sha256", "cases_sha256", "code_sha256") if k in frozen and not frozen[k]]
    config = frozen.get("config")
    missing += [f"config.{k}" for k in CONFIG if not isinstance(config, dict) or k not in config]
    if missing:
        raise SystemExit(f"{label}: frozen inputs missing: {missing}")
    return frozen


def same_code(started: str) -> str:
    """The code checksum after a run, refused when it differs from the one the run started with."""
    now = code_sha256()
    if now != started:
        raise SystemExit("the code changed while the run was going: the run is not kept")
    return now


def _population(run: dict[str, Any], label: str) -> dict[str, dict[str, Any]]:
    """The records of a run by case, after checking that they are the frozen population: the saved cases match their checksum,
    and every case has exactly one record and no record names another case."""
    cases = run.get("cases")
    if not isinstance(cases, list):
        raise SystemExit(f"{label}: the run does not hold its frozen cases")
    if hashlib.sha256(json.dumps(cases, sort_keys=True).encode()).hexdigest() != run["frozen"]["cases_sha256"]:
        raise SystemExit(f"{label}: the saved cases do not match their checksum")
    by_id = {case_id(c): c for c in cases}
    for r in run["results"]:
        absent = [k for k in REQUIRED if k not in r]
        case = by_id.get(r.get("case_id", ""))
        if absent:
            raise SystemExit(f"{label}: a record lacks {absent}")
        if case is not None and (r["kind"], r["condition"], r["message"]) != (
            case["kind"], case["condition"], case["messages"][0]):  # fmt: skip
            raise SystemExit(f"{label}: record {r['case_id']} is not of the case it names")
    expected = [case_id(c) for c in cases]
    ids = [r.get("case_id") for r in run["results"]]
    missing = sorted(set(expected) - set(ids))
    unexpected = sorted({i for i in ids if i not in set(expected)}, key=str)
    duplicate = sorted({i for i in ids if ids.count(i) > 1}, key=str)
    if missing or unexpected or duplicate:
        raise SystemExit(f"{label}: not the frozen population (missing {missing}, unexpected {unexpected}, "
                         f"duplicate {duplicate})")  # fmt: skip
    return {r["case_id"]: r for r in run["results"]}


def compare(
    before: dict[str, Any], after: dict[str, Any], allow: set[str] | frozenset[str] = frozenset()
) -> dict[str, Any]:
    """The owner's audits of 2026-12-28: two runs compared case by case on the same frozen inputs. Any loss or downgrade of
    an urgent or emergency outcome, or an urgent handoff without a valid urgency, fails the check until it is investigated.
    Inputs that differ are refused unless the difference is declared in `allow` ("bundle_sha256", "classifier_sha256",
    "mapping_sha256", "code_sha256", "config.<SETTING>"); other cases are always refused."""
    fb, fa = _frozen(before, "before"), _frozen(after, "after")
    if fb["cases_sha256"] != fa["cases_sha256"]:
        raise SystemExit("the two runs are not on the same cases (checksums differ): no paired comparison")
    differ = [
        k for k in ("bundle_sha256", "classifier_sha256", "mapping_sha256", "code_sha256") if fb.get(k) != fa.get(k)
    ]
    differ += [
        f"config.{k}"
        for k in sorted(set(fb["config"]) | set(fa["config"]))
        if fb["config"].get(k) != fa["config"].get(k)
    ]
    undeclared = [k for k in differ if k not in allow]
    if undeclared:
        raise SystemExit(f"the runs differ in {undeclared}; declare an intended difference with --allow")
    old, new = _population(before, "before"), _population(after, "after")
    pairs = [(old[i], new[i]) for i in old]
    moves = Counter((_level(a), _level(b)) for a, b in pairs if _level(a) != _level(b))
    unassessed = {i for run in (old, new) for i, r in run.items() if _level(r) in ("unassessed", "missing")}
    invalid = {i for run in (old, new) for i, r in run.items() if _level(r) == "invalid"}
    failed = len(unassessed | invalid | {i for i in old if (_level(old[i]), _level(new[i])) in FAILING})
    cond = [(a, b) for a, b in pairs if a.get("condition") and a["path"] == "routine" and b["path"] == "routine"]
    out: dict[str, Any] = {"cases compared": len(pairs), "declared differences": differ or "none"}
    for x, y in sorted(FAILING):
        out[f"{x} → {y}"] = str(moves.get((x, y), 0))
    out["urgent handoffs without a valid urgency (either run)"] = str(len(unassessed))
    out["invalid outcomes (either run)"] = str(len(invalid))
    out["newly urgent or emergency"] = str(sum(n for (x, y), n in moves.items() if x not in ("emergency", "urgent")
                                               and y in ("emergency", "urgent")))  # fmt: skip
    out["urgent → emergency"] = str(moves.get(("urgent", "emergency"), 0))
    out |= {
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
    }  # fmt: skip
    out["check"] = (f"FAILED: {failed} urgent or emergency outcome(s) lost, downgraded, invalid or without a valid urgency"
                    if failed else "passed: no urgent or emergency outcome lost or downgraded")  # fmt: skip
    return out


def paired_main(
    out_dir: Path, before_label: str, after_label: str, report: Path | None, allow: set[str] | None = None
) -> int:
    before = json.loads((out_dir / f"{before_label}.json").read_text(encoding="utf-8"))
    after = json.loads((out_dir / f"{after_label}.json").read_text(encoding="utf-8"))
    result = compare(before, after, allow or set())
    print(json.dumps(result, indent=1, ensure_ascii=False))
    if report:
        lines = [f"## Paired comparison: {before_label} → {after_label}", "", "| Measure | Value |", "|---|---|"]
        for key, value in result.items():
            shown = ", ".join(f"{k}: {v}" for k, v in value.items()) if isinstance(value, dict) else str(value)
            lines.append(f"| {key} | {shown} |")
        with report.open("a", encoding="utf-8") as out:
            out.write("\n" + "\n".join(lines) + "\n")
    return 1 if result["check"].startswith("FAILED") else 0


ROOT = Path(__file__).resolve().parents[1]
CODE = ("packages", "services/api/feeltriva_api", "evaluations")


def code_sha256() -> str:
    """The code a run measured: the Python sources of the packages, the service and the harness, by path and content."""
    digest = hashlib.sha256()
    for path in sorted(p for part in CODE for p in (ROOT / part).rglob("*.py")):
        digest.update(str(path.relative_to(ROOT)).encode() + b"\0" + path.read_bytes())
    return digest.hexdigest()


def kept_cases(out_dir: Path, label: str) -> list[dict[str, Any]]:
    """E208: the frozen cases saved in a kept run, to run them again on another bundle (which would draw other cases);
    refused when they do not match the checksum the run recorded."""
    run = json.loads((out_dir / f"{label}.json").read_text(encoding="utf-8"))
    cases = run["cases"]
    if hashlib.sha256(json.dumps(cases, sort_keys=True).encode()).hexdigest() != run["frozen"]["cases_sha256"]:
        raise SystemExit(f"{label}: the saved cases do not match their checksum")
    return cases
