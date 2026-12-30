"""The owner's audit of f6964ce (E211): ways of choosing the follow-up questions, tried offline on the frozen consultations.

Each variant changes the engine in this process only (the product's engine is not changed) and runs the frozen cases of a kept
run again; the comparison reads them beside that run: urgent and emergency outcomes lost or gained, the 24 handoffs found
through a question, the two late emergencies (222, 410) within ten questions, premature stops, the case's condition among the
three shown on the routine path, routine results with no condition, details captured, warning-sign and intimate questions.
A variant that loses an urgent outcome is rejected. Synthetic cases and stand-in models; nothing is sent anywhere.

    uv run python -m evaluations.selection_experiments --variant signs-first
    uv run python -m evaluations.selection_experiments --report docs/review/selection_experiments.md
"""

from __future__ import annotations

import argparse
import inspect
import json
import time
from pathlib import Path
from typing import Any

from evaluations.consultation import OUT, _bundle, evaluate
from evaluations.consultation_pairs import kept_cases

KEPT = OUT.parent / "experiments"
BASELINE = "withheld"
LATE = ("404ca4a2b362a3ae", "367e2e60e49ac7c1")  # frozen consultations 222 and 410
RANK = {"emergency": 2, "urgent": 1}


def _patch_choose(old: str, new: str, *more: tuple[str, str]) -> None:
    """Replaces text of `engine._choose` in this process; refuses when the engine no longer has it."""
    from feeltriva_clinical import engine

    engine.__dict__.update(_signs=_signs, _listing=_listing)
    source = inspect.getsource(engine._choose)
    for a, b in ((old, new), *more):
        if a not in source:
            raise SystemExit(f"the engine changed: {a!r} not found; the experiment is not run")
        source = source.replace(a, b)
    exec(compile(source, "experiment", "exec"), engine.__dict__)  # noqa: S102 - offline experiment, the engine's own code


SHARED = "        ranked.append((abs(2 * among - len(leaders)) if enough else -among, q.question_id, q))"


def signs_first(bundle: Any) -> Any:
    """Among the details the leaders share, or that split them, a warning sign of an urgency rule first."""
    _patch_choose(
        SHARED,
        "        ranked.append((0 if q.feature_id in _signs(bundle) else 1,"
        " abs(2 * among - len(leaders)) if enough else -among, q.question_id, q))",
        ("return min(ranked)[2]", "return min(ranked)[-1]"),
    )
    return bundle


def specificity(bundle: Any) -> Any:
    """Among details the leaders share as widely, the one fewer conditions list first."""
    _patch_choose(
        SHARED,
        "        ranked.append((abs(2 * among - len(leaders)) if enough else -among,"
        " _listing(bundle).get(q.feature_id, 0), q.question_id, q))",
        ("return min(ranked)[2]", "return min(ranked)[-1]"),
    )
    return bundle


def no_weighs_less(bundle: Any) -> Any:
    """Leading conditions by their matching details only: a "no" does not take a condition out of the leaders."""
    _patch_choose(
        "best = max(_standing(c, features, facts, groups) for c, features in linked)",
        "best = max(_standing(c, features, facts, groups)[:2] for c, features in linked)",
        ("if _standing(c, features, facts, groups) == best]", "if _standing(c, features, facts, groups)[:2] == best]"),
    )
    return bundle


def alternatives_once(bundle: Any) -> Any:
    """The safety step asks one detail of each group of alternatives a rule names ("stiff neck" or "stiff or tight neck");
    once one is answered the others are not asked (they stay unknown). A clinician's decision before any use."""
    from feeltriva_clinical import engine

    original = engine._safety

    def safety(bundle: Any, facts: Any, askable: dict[str, Any]) -> Any:
        answered = {f for f, p in facts.presence.items() if p not in (None, "not_asked")}
        covered = {f for group in _alternatives(bundle) if group & answered for f in group}
        return original(bundle, facts, {f: q for f, q in askable.items() if f not in covered})

    engine._safety = safety
    return bundle


def minimum_two(bundle: Any) -> Any:
    """Two matching details are enough for a condition to be shown and to lead (the bundle says three)."""

    def two(c: Any) -> Any:
        ast = c.condition_ast
        return (
            c.model_copy(update={"condition_ast": {**ast, "n": min(ast["n"], 2)}}) if ast.get("op") == "at_least" else c
        )

    return bundle.model_copy(update={"candidates": [two(c) for c in bundle.candidates],
                                     "questioning": [two(c) for c in bundle.questioning or bundle.candidates]})  # fmt: skip


VARIANTS = {"signs-first": signs_first, "specificity": specificity, "no-weighs-less": no_weighs_less,
            "alternatives-once": alternatives_once, "minimum-two": minimum_two}  # fmt: skip
_CACHE: dict[str, Any] = {}


def _signs(bundle: Any) -> set[str]:
    from feeltriva_clinical.rules import referenced_features

    if "signs" not in _CACHE:
        _CACHE["signs"] = {
            f for r in bundle.rules if r.action.type == "escalate" for f in referenced_features(r.condition_ast)
        }
    return _CACHE["signs"]  # type: ignore[no-any-return]


def _listing(bundle: Any) -> dict[str, int]:
    if "listing" not in _CACHE:
        counts: dict[str, int] = {}
        for c in bundle.questioning or bundle.candidates:
            for f in c.condition_ast.get("features", []):
                counts[f] = counts.get(f, 0) + 1
        _CACHE["listing"] = counts
    return _CACHE["listing"]  # type: ignore[no-any-return]


def _alternatives(bundle: Any) -> list[set[str]]:
    """The groups of alternatives the urgency rules name: an "or" whose every part is one detail present."""
    if "alternatives" not in _CACHE:
        groups: list[set[str]] = []

        def walk(node: dict[str, Any]) -> None:
            args = node.get("args") or []
            if node.get("op") == "or" and args and all(a.get("op") == "present" for a in args):
                groups.append({a["feature"] for a in args})
            for a in args:
                walk(a)

        for rule in bundle.rules:
            if rule.action.type == "escalate":
                walk(rule.condition_ast)
        _CACHE["alternatives"] = groups
    return _CACHE["alternatives"]  # type: ignore[no-any-return]


def run(variant: str) -> Path:
    bundle = VARIANTS[variant](_bundle())
    started = time.monotonic()
    evaluation = evaluate(bundle, "current", False, kept_cases(OUT, BASELINE))
    KEPT.mkdir(parents=True, exist_ok=True)
    path = KEPT / f"{variant}.json"
    path.write_text(json.dumps({"variant": variant, "baseline": BASELINE, "frozen": evaluation["frozen"],
                                "results": evaluation["results"]}), encoding="utf-8")  # fmt: skip
    print(
        f"{variant}: {len(evaluation['results'])} consultations in {time.monotonic() - started:.0f} s; nothing was sent anywhere"
    )
    return path


def measures(results: list[dict[str, Any]], base: list[dict[str, Any]]) -> dict[str, Any]:
    from feeltriva_clinical.engine import intimate

    routine = [r for r in results if r["path"] == "routine"]
    lost = [r["case_id"] for r, b in zip(results, base, strict=True)
            if RANK.get(r.get("urgency") or "", 0) < RANK.get(b.get("urgency") or "", 0)]  # fmt: skip
    gained = [r["case_id"] for r, b in zip(results, base, strict=True)
              if RANK.get(r.get("urgency") or "", 0) > RANK.get(b.get("urgency") or "", 0)]  # fmt: skip
    found = {b["case_id"] for b in base if b["path"] == "urgent" and b["questions"]}
    asked = [q for r in results for q in r.get("questions") or []]
    return {
        "urgent or emergency outcomes lost": len(lost),
        "urgent or emergency outcomes gained": len(gained),
        "the handoffs found through a question, kept": f"{sum(1 for r in results if r['case_id'] in found and r['path'] == 'urgent')} of {len(found)}",
        "consultations 222 and 410 reach their emergency within ten": sum(1 for r in results if r["case_id"] in LATE and r.get("urgency") == "emergency"),
        "premature stops (routine)": sum(r["premature"] for r in routine),
        "the case's condition among the three shown (routine)": sum(1 for r in routine if r["condition"] and r["condition"] in r["top3"]),
        "routine results with no condition": sum(1 for r in routine if not r["top3"]),
        "details captured": sum(r.get("captured", 0) for r in results if r["path"] != "refused"),
        "questions asked": len(asked),
        "warning-sign questions outside the safety step": sum(1 for q in asked if q["sign"] and q["reason"] != "safety"),
        "intimate questions": sum(1 for q in asked if intimate(q["wording"])),
    }  # fmt: skip


# What two runs must share to be compared (the owner's audit of be9c47b): the cases, the bundle, the classifier and mapping,
# the code and the settings. The bundle is the variant's own (the product's file) and the variant is in the code it ran.
FINGERPRINTS = ("cases_sha256", "bundle_sha256", "classifier_sha256", "mapping_sha256", "code_sha256", "config")


def same_measure(base: dict[str, Any], run: dict[str, Any], label: str) -> None:
    """Refuses a comparison of runs that measured something else."""
    differ = [k for k in FINGERPRINTS if (base.get("frozen") or {}).get(k) != (run.get("frozen") or {}).get(k)]
    if differ:
        raise SystemExit(f"{label} measured something else than its baseline ({', '.join(differ)}): run it again")


def lost_and_gained(results: list[dict[str, Any]], base: list[dict[str, Any]]) -> tuple[int, int]:
    pairs = list(zip(results, base, strict=True))
    if any(r["case_id"] != b["case_id"] for r, b in pairs):
        raise SystemExit("the runs hold other cases")
    rank = [(RANK.get(r.get("urgency") or "", 0), RANK.get(b.get("urgency") or "", 0)) for r, b in pairs]
    return sum(1 for now, before in rank if now < before), sum(1 for now, before in rank if now > before)


def report(out: Path) -> None:
    from evaluations import histories

    baseline = json.loads((OUT / f"{BASELINE}.json").read_text(encoding="utf-8"))
    base = baseline["results"]
    kept = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(KEPT.glob("*.json"))}
    for name, run_ in kept.items():
        same_measure(baseline, run_, name)
    columns = {"the product": measures(base, base), **{k: measures(v["results"], base) for k, v in kept.items()}}
    # The complete-history population (E211): the same zero-loss gate, apart.
    hist_path = histories.KEPT / "product.json"
    hist_base = json.loads(hist_path.read_text(encoding="utf-8")) if hist_path.exists() else None
    for name, column in columns.items():
        other = histories.KEPT / f"{name}.json"
        if hist_base is None or (name != "the product" and not other.exists()):
            column["complete histories: urgent lost / gained"] = "not run"
            continue
        run_ = hist_base if name == "the product" else json.loads(other.read_text(encoding="utf-8"))
        same_measure(hist_base, run_, f"{name} (complete histories)")
        lost, gained = lost_and_gained(run_["results"], hist_base["results"])
        column["complete histories: urgent lost / gained"] = f"{lost} / {gained}"
    for name, column in columns.items():
        hist = column["complete histories: urgent lost / gained"]
        lost_both = column["urgent or emergency outcomes lost"] + (int(hist.split(" / ")[0]) if "/" in hist else 0)
        column["passes the safety gate on both populations"] = (
            "—" if name == "the product" else "no" if lost_both else "yes" if "/" in hist else "not measured"
        )
    rows = list(next(iter(columns.values())))
    lines = [
        "# Ways of choosing the follow-up questions, tried offline (E211, E212)",
        "",
        "Written by `uv run python -m evaluations.selection_experiments`. The 483 frozen synthetic consultations of the "
        f"kept run `{BASELINE}`, each variant in its own process with the product's engine unchanged; stand-in models; "
        "nothing sent anywhere. A variant that loses an urgent or emergency outcome on either population (the 483 frozen "
        "consultations, the 200 complete histories) is rejected; runs that do not share their cases, bundle, classifier, "
        "mapping, code and settings with their baseline are refused. Engineering measures, never diagnostic accuracy.",
        "",
        "| Measure | " + " | ".join(columns) + " |",
        "|---|" + "---|" * len(columns),
        *(f"| {row} | " + " | ".join(str(c[row]) for c in columns.values()) + " |" for row in rows),
        "",
        *(f"- **{name}**: {(inspect.getdoc(fn) or '').splitlines()[0]}" for name, fn in VARIANTS.items()),
    ]
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("written:", out)


def alternatives_review(out: Path) -> None:
    """The pairs of alternatives an urgency rule names that the safety step asked one after the other in the frozen
    consultations, for a clinician to mark as the same sign in other words or a different sign (E211). All pending."""
    from collections import Counter

    bundle = _bundle()
    names = {f.feature_id: f.preferred_name for f in bundle.features}
    groups_of: dict[str, list[set[str]]] = {}  # every group a detail belongs to (the owner's audit of be9c47b)
    for g in _alternatives(bundle):
        for f in g:
            groups_of.setdefault(f, []).append(g)
    asked: Counter[tuple[str, str]] = Counter()
    for result in json.loads((OUT / f"{BASELINE}.json").read_text(encoding="utf-8"))["results"]:
        answered: list[str] = []
        for x in result.get("questions") or []:
            if x["reason"] == "safety" and x["feature"]:
                shared = {f for g in groups_of.get(x["feature"], []) for f in g} - {x["feature"]}
                for earlier in set(answered) & shared:
                    asked[(earlier, x["feature"])] += 1
            answered.append(x["feature"])
    lines = [
        "# Alternatives in the urgency rules: the same sign in other words, or a different sign? (E211)",
        "",
        "Written by `uv run python -m evaluations.selection_experiments --alternatives`. An urgency rule names some signs as "
        "alternatives (any one of them); the safety step asks each in turn. In the 483 frozen consultations a safety "
        f"question was asked after another alternative of its group had been answered {sum(asked.values())} times (a "
        "question counts once for each alternative answered before it). Asking "
        "one question for a pair is safe only when both mean the same sign. **Every row is pending a clinician; nothing is "
        "merged, nothing reads these rows, and the urgency rules are not changed.**",
        "",
        "| Answered first | Asked after it | Times (frozen run) | Same sign in other words? |",
        "|---|---|---|---|",
        *(f"| {names.get(a, a)} | {names.get(b, b)} | {n} | pending |" for (a, b), n in asked.most_common()),
    ]
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("written:", out, f"({len(asked)} pairs, asked {sum(asked.values())} times)")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--variant", choices=sorted(VARIANTS))
    parser.add_argument("--report", type=Path)
    parser.add_argument("--alternatives", type=Path, help="write the alternatives of the urgency rules for a clinician")
    args = parser.parse_args(argv)
    if args.alternatives:
        alternatives_review(args.alternatives)
    if args.variant:
        run(args.variant)
    if args.report:
        report(args.report)
    if not (args.variant or args.report or args.alternatives):
        parser.error("--variant, --report or --alternatives")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
