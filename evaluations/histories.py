"""The owner's audit of f6964ce (E211): consultations of synthetic people with a complete history, measured layer by layer.

Each person has a condition of the bundle and a history over the details it lists: present (at least as many as the condition
needs to be shown, so that a complete consultation can find it), absent ("no"), and unknown ("not sure"). A detail outside the
history is answered "not sure", never "no": an unlisted detail is not taken as absent. They say one or two present details by
their everyday names. The 483 frozen consultations stay the regression baseline; this population is apart (its own seed).

The layers, apart: reading (the details named in the first message and read, by the offline stand-in); question selection
(questions about the person's condition, "yes" answers); evidence sufficiency (the person's condition has the details it
needs); ranking (then, is it among the three shown); and what the person is shown, through the product's result path with the
classifier. Synthetic people, stand-in models, nothing sent anywhere; engineering measures, never diagnostic accuracy.

    uv run python -m evaluations.histories --classifier data/derived/m4_4/models/<run>.joblib [--variant NAME] --label LABEL
    uv run python -m evaluations.histories --report docs/review/consultation_layers.md
"""

from __future__ import annotations

import argparse
import json
import random
import time
from pathlib import Path
from typing import Any

from evaluations import consultation as q
from evaluations.consultation_report import _share

SEED = 20261229
CONDITIONS = 100
KEPT = q.OUT.parent / "histories"


def cases(bundle: Any, presentations: bool = False) -> list[dict[str, Any]]:
    """The histories, each said with one and with two details; with `presentations` (E212) also with three, and with one
    and then one more when the person is invited to add anything else (a second message before the questions)."""
    rng = random.Random(SEED)
    feats = {f.feature_id: f for f in bundle.features}
    usable = sorted((c for c in bundle.candidates if c.condition_ast.get("op") == "at_least"
                     and len(c.condition_ast["features"]) > c.condition_ast["n"]
                     and all(f in feats for f in c.condition_ast["features"])), key=lambda c: c.disease_id)  # fmt: skip
    out = []
    for c in rng.sample(usable, min(CONDITIONS, len(usable))):
        listed = sorted(c.condition_ast["features"])
        n = c.condition_ast["n"]
        present = rng.sample(listed, n + rng.randint(0, min(2, len(listed) - n)))
        rest = [f for f in listed if f not in present]
        absent = sorted(rng.sample(rest, len(rest) // 2))
        unknown = sorted(f for f in rest if f not in absent)
        base = {"condition": c.disease_id, "truth": present, "absent": absent, "unknown": unknown}
        name = [feats[f].preferred_name for f in present]
        out += [{**base, "kind": "history, one detail", "messages": [f"I have {name[0]}."]},
                {**base, "kind": "history, two details", "messages": [f"I have {name[0]} and {name[1]}."]}]  # fmt: skip
        if presentations:
            out[-2]["after_empty"] = f"I have also noticed {name[1]}."  # E213: after an empty result, one more
            out += [{**base, "kind": "history, three details", "messages": [f"I have {name[0]}, {name[1]} and {name[2]}."]},
                    {**base, "kind": "history, one detail, then one more when invited",
                     "messages": [f"I have {name[0]}.", f"I have also noticed {name[1]}."]}]  # fmt: skip
    return out


def layers(results: list[dict[str, Any]], bundle: Any) -> dict[str, Any]:
    from feeltriva_clinical.engine import intimate

    need = {c.disease_id: c.condition_ast.get("n", 0) for c in bundle.candidates}
    routine = [r for r in results if r["path"] == "routine"]
    asked = [x for r in results for x in r.get("questions") or []]
    enough = [r for r in routine if r["captured"] >= need.get(r["condition"], 0)]
    return {
        "consultations": len(results),
        "urgent or emergency handoffs (no shortlist shown)": sum(1 for r in results if r["path"] == "urgent"),
        "1. reading: details named in the first message, read": f"{sum(r.get('read', 0) for r in results)} of "
        f"{sum(r.get('said', 0) for r in results)}",
        "2. questions about the person's condition": _share(sum(x["linked"] for x in asked), len(asked)),
        "2. yes answers per consultation (mean)": round(sum(x["has"] for x in asked) / max(len(results), 1), 2),
        "3. routine: the person's condition has the details it needs": _share(len(enough), len(routine)),
        "4. of those, the condition among the three shown": _share(sum(r["condition"] in r["top3"] for r in enough),
                                                                    len(enough)),
        "5. routine: the person's condition shown to the person": _share(sum(r["condition"] in r["top3"] for r in routine),
                                                                         len(routine)),
        "5. routine: no condition shown": _share(sum(1 for r in routine if not r["top3"]), len(routine)),
        "1. reading the first message: read as absent / uncertain / missed": f"{sum(r.get('read as absent', 0) for r in results)}"
        f" / {sum(r.get('read as uncertain', 0) for r in results)} / {sum(r.get('missed', 0) for r in results)}",
        "1b. reading the second message: read (of named) / as absent / uncertain / missed": (
            f"{sum(r.get('read 2', 0) for r in results)} of {sum(r.get('said 2', 0) for r in results)} / "
            f"{sum(r.get('read as absent 2', 0) for r in results)} / {sum(r.get('read as uncertain 2', 0) for r in results)} / "
            f"{sum(r.get('missed 2', 0) for r in results)}"
        ),
        "6. after an empty result, one more detail: condition shown / any shown": (
            f"{sum(1 for r in results if (r.get('recovery') or {}).get('condition shown'))} / "
            f"{sum(1 for r in results if (r.get('recovery') or {}).get('shown'))} of "
            f"{sum(1 for r in results if (r.get('recovery') or {}).get('sent'))}"
        ),
        "intimate questions (not about the person's condition)": f"{sum(1 for x in asked if intimate(x['wording']))} "
        f"({sum(1 for x in asked if intimate(x['wording']) and not x['linked'])})",
        "routine: why the questions ended": dict(sorted({s: sum(1 for r in routine if r["stopped"] == s)
                                                         for s in {r["stopped"] for r in routine}}.items())),
    }  # fmt: skip


KINDS = ("history, one detail", "history, two details", "history, three details",
         "history, one detail, then one more when invited")  # fmt: skip


def by_presentation(results: list[dict[str, Any]], bundle: Any) -> dict[str, dict[str, Any]]:
    """E212: the same histories said four ways, measured apart; an urgent or emergency outcome a history reaches with one
    detail and loses in another presentation is counted."""
    rank = {"emergency": 2, "urgent": 1}
    one = {r["condition"]: rank.get(r.get("urgency") or "", 0) for r in results if r["kind"] == KINDS[0]}
    out = {}
    for kind in KINDS:
        rs = [r for r in results if r["kind"] == kind]
        if not rs:
            continue
        measured = layers(rs, bundle)
        measured["urgent or emergency outcome lost compared with one detail"] = sum(
            1 for r in rs if rank.get(r.get("urgency") or "", 0) < one.get(r["condition"], 0)
        )
        out[kind] = measured
    return out


def _presentations_section(said: dict[str, Any], bundle: Any) -> list[str]:
    lines: list[str] = []
    for label, run in said.items():
        measured = by_presentation(run["results"], bundle)
        rows = list(next(iter(measured.values())))
        lines += ["", f"## The same histories said four ways (`{label}`, E212)", "",
                  "Each of the 100 histories said with one, two or three of its present details, and with one and then one "
                  "more when invited to add anything else (a second message before the questions). The person's answers "
                  "follow the same history in every presentation.", "",
                  "| Measure | " + " | ".join(measured) + " |", "|---|" + "---|" * len(measured),
                  *(f"| {row} | " + " | ".join(str(m[row]) for m in measured.values()) + " |" for row in rows)]  # fmt: skip
    return lines


def _bundle_of(variant: str | None, bundle: Any) -> Any:
    """The bundle a run measured: minimum-two's own threshold; the others change how questions are chosen, not the bundle
    (applying them here would change the engine of this process, E212)."""
    from evaluations.selection_experiments import minimum_two

    return minimum_two(bundle) if variant == "minimum-two" else bundle


def main(argv: list[str] | None = None) -> int:
    from evaluations.selection_experiments import VARIANTS

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--label")
    parser.add_argument("--classifier", type=Path, help="the classifier file the product orders ties with")
    parser.add_argument("--variant", choices=sorted(VARIANTS), help="a way of choosing questions, tried offline")
    parser.add_argument("--report", type=Path)
    parser.add_argument("--presentations", action="store_true", help="each history said four ways (E212)")
    args = parser.parse_args(argv)
    if args.label:
        if not args.classifier:
            parser.error("--classifier: what the person is shown is read through the product's result path")
        q.CLASSIFIER.append(args.classifier)
        bundle = q._bundle()
        population = cases(bundle, args.presentations)
        if args.variant:
            bundle = VARIANTS[args.variant](bundle)
        started = time.monotonic()
        evaluation = q.evaluate(bundle, "current", True, population)
        results = evaluation["results"]
        KEPT.mkdir(parents=True, exist_ok=True)
        (KEPT / f"{args.label}.json").write_text(json.dumps({"variant": args.variant, "presentations": args.presentations, "seed": SEED, "frozen": evaluation["frozen"], "cases": population,
                                                             "results": results}), encoding="utf-8")  # fmt: skip
        print(json.dumps(by_presentation(results, bundle) if args.presentations else layers(results, bundle), indent=1))
        print(f"{len(results)} consultations in {time.monotonic() - started:.0f} s; nothing was sent anywhere")
    if args.report:
        bundle = q._bundle()
        every = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(KEPT.glob("*.json"))}
        kept = {k: v for k, v in every.items() if not v.get("presentations")}
        said = {k: v for k, v in every.items() if v.get("presentations")}
        # each run measured with the bundle it ran on (minimum-two: its own threshold; the owner's audit of be9c47b)
        columns = {label: layers(run["results"], _bundle_of(run.get("variant"), bundle)) for label, run in kept.items()}
        rows = list(next(iter(columns.values()))) if columns else []
        args.report.write_text("\n".join([
            "# Consultations with a complete history, layer by layer (E211)",
            "",
            "Written by `uv run python -m evaluations.histories`. 200 synthetic people (100 conditions, saying one or two "
            f"present details; seed {SEED}), each with a history of present, absent and unknown details; a detail outside it "
            "is answered not sure. Through the product's result path with the classifier; stand-in models; nothing sent.",
            "",
            "| Measure | " + " | ".join(f"{k} ({v['variant'] or 'the product'})" for k, v in kept.items()) + " |",
            "|---|" + "---|" * len(kept),
            *(f"| {row} | " + " | ".join(str(c[row]) for c in columns.values()) + " |" for row in rows),
            *_presentations_section(said, bundle),
        ]) + "\n", encoding="utf-8")  # fmt: skip
        print("written:", args.report)
    if not (args.label or args.report):
        parser.error("--label or --report")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
