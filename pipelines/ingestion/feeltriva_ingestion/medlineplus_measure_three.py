"""Rules version 3 measured against the frozen reference labels, as development results (E2E1g3d1, decision E182).

The author of version 3 wrote it from version 2's misses on these labels and read every status it changed: these
are development results, not an independent evaluation (that is E2E1g3d2, on new labels, with version 3 frozen).
The measurement of E179 is unchanged and checked first: the pinned setting and every rules-1 and rules-2 reading
(E180, E181). Version 3's readings are the stored ones, chosen as `readings()` chooses, each reproduced by re-reading
the pinned file with the other names approved now; a reading missing or not reproduced stops it, naming the row.
Reads only; sends nothing.
"""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
from typing import Any

from .medlineplus_measure import (
    CAUSES,
    OUT_OF_SCORES,
    PINNED,
    TASKS,
    FrozenFileChanged,
    IncompleteMeasurement,
    _pct,
    cause,
    check,
    interval,
    load,
    scores,
)

V2, V3 = "rules-2 with approved other names", "rules-3 with approved other names"
FLAGGED = ("R009", "R060", "R069", "R118", "R129")  # kept for a person's decision (the owner, E2E1g3c)


def measure(db: Any) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any]]:
    """The reference rows with version 3's stored reading beside version 2's, and what reading them needs."""
    from feeltriva_api.condition_aliases import approved

    from .medlineplus_audit import CONFIGURATIONS, FIRST, readings
    from .medlineplus_evidence import Fetcher, _norm
    from .medlineplus_rules_three import METHOD, classify3, parse

    rows, key, context = load(db)
    check(rows, context)
    now = approved(db)
    plain = {d: [n for n in ns if n not in context["aliases"].get(d, [])] for d, ns in context["names"].items()}
    names = {d: ns + now.get(d, []) for d, ns in plain.items()} | {d: v for d, v in now.items() if d not in plain}
    parsed = parse(Fetcher(online=False).cache / PINNED["source_file"])  # its checksum was checked by `load`
    topics = context["topics"]
    longer = frozenset(_norm(n) for t in topics for n in (t.title, *t.also_called))
    stored = {
        r.relationship_id: (r, f[CONFIGURATIONS[2]])
        for r, f in readings(db, key["source_version"], now, (FIRST, METHOD))
    }
    problems = []
    for r in rows:
        e = stored[r["relationship_id"]][1]
        r[V3] = e.status if e is not None else None
        where = f"{r['review_id']} ({r['relationship_id']}) {V3}"
        if e is None:
            problems.append(f"{where}: no stored reading")
            continue
        again = classify3(r["relation"], names[r["left_id"]], names[r["right_id"]], topics, longer, parsed=parsed)
        if again["status"] != e.status:
            problems.append(f"{where}: stored {e.status}, re-read {again['status']}")
    if problems:
        raise IncompleteMeasurement(f"nothing is measured: {len(problems)} reading(s) of version 3 missing or not "
                                    "reproduced\n" + "\n".join(problems))  # fmt: skip
    every = Counter(e.status for _, e in stored.values() if e is not None)
    return rows, key, {**context, "names3": names, "parsed": parsed, "longer": longer, "approved": now,
                       "every": every, "stored": stored}  # fmt: skip


def shares(rows: list[dict[str, Any]], context: dict[str, Any]) -> dict[str, list[str]]:
    """Each row re-read in memory with one new pattern of version 3 taken out (nothing stored)."""
    from .medlineplus_rules_three import NEW, classify3, tables

    names, topics = context["names3"], context["topics"]
    return {n: [classify3(r["relation"], names[r["left_id"]], names[r["right_id"]], topics, context["longer"],
                          tables(n), context["parsed"])["status"] for r in rows] for n in NEW}  # fmt: skip


def pending(rows: list[dict[str, Any]], db: Any, context: dict[str, Any]) -> list[str]:
    """What each other name still pending would change, read in memory: nothing is approved by this."""
    from feeltriva_api.models import ConditionAlias
    from sqlalchemy import select

    from .medlineplus_rules_three import classify3

    with db.transaction(None, role="migration") as tx:
        waiting = [(a.alias_id, a.disease_id, a.alias, a.original_name) for a in
                   tx.scalars(select(ConditionAlias).where(ConditionAlias.status == "pending").order_by(ConditionAlias.alias))]  # fmt: skip
    lines = []
    for alias_id, disease, alias, condition in waiting:
        concerned = [r for r in rows if disease in (r["left_id"], r["right_id"])]
        names = {**context["names3"], disease: [*context["names3"].get(disease, []), alias]}
        after = [(r, classify3(r["relation"], names[r["left_id"]], names[r["right_id"]], context["topics"],
                               context["longer"], parsed=context["parsed"])["status"]) for r in concerned]  # fmt: skip
        moved = [f"{r['review_id']} {r[V3]} → {s} (label {r['label']})" for r, s in after if s != r[V3]]
        lines.append(f"- \"{alias}\" for {condition} ({alias_id}): "
                     + ("; ".join(moved) if moved else f"no change on the {len(concerned)} reference row(s) it concerns"))  # fmt: skip
    return lines


def report(rows: list[dict[str, Any]], key: dict[str, Any], context: dict[str, Any], db: Any) -> str:  # noqa: C901
    from .medlineplus_evidence import names_of
    from .medlineplus_review import page_text
    from .medlineplus_rules_three import METHOD

    evaluation = [r for r in rows if r["set"] == "evaluation"]
    weights = {name: s["weight"] for name, s in key["strata"].items() if s["weight"]}
    lines = ["# Rules version 3 against the frozen reference labels: development results", "",
             "> Written by `python -m feeltriva_ingestion.medlineplus_measure_three` (E2E1g3d1, decision E182). "
             "**Development results, not an independent evaluation**: version 3 was written from version 2's misses on "
             "these very labels, and its author read every status it changed. An engineering review of what a source "
             "states, not a clinical validation. Nothing was sent; nothing was changed.", "",
             f"- The baselines were checked first: the pinned setting of E180 and all 399 rules-1 and rules-2 readings "
             f"of the 133 reference rows reproduced (E181). Version 3 (`{METHOD}`) is read from its stored rows, each "
             f"reproduced by re-reading the pinned file, with the other names approved now "
             f"({sum(len(v) for v in context['approved'].values())}).", ""]  # fmt: skip
    for task in TASKS:
        lines += [f"## {task.capitalize()}", "", "| Configuration | Scored | TP | FP | FN | Precision (of said) | "
                  "Recall (of true) | F1 | Weighted recall (95 % interval) | Weighted F1 |", "|---|---|---|---|---|---|---|---|---|---|"]  # fmt: skip
        for c in (V2, V3):
            s, w = scores(evaluation, task, c), scores(evaluation, task, c, weights)
            ci = interval(evaluation, task, c, weights, "recall")
            lines.append(f"| {c} | {s['n']} | {s['tp']:.0f} | {s['fp']:.0f} | {s['fn']:.0f} | {_pct(s['precision'])} "
                         f"({s['said']}) | {_pct(s['recall'])} ({s['true']}) | {_pct(s['f1'])} | {_pct(w['recall'])}"
                         + (f" ({_pct(ci[0])} to {_pct(ci[1])})" if ci else "") + f" | {_pct(w['f1'])} |")  # fmt: skip
        lines.append("")
    changed = [r for r in rows if r[V2] != r[V3]]
    lines += ["## Every reference row whose status version 3 changes", "",
              "| Row | Set | Relationship | Label | Version 2 | Version 3 |", "|---|---|---|---|---|---|"]  # fmt: skip
    lines += [f"| {r['review_id']} | {r['set']} | {r['says']} | {r['label']} | {r[V2]} | {r[V3]} |" for r in changed]
    lines += ["", "## The five relationships kept for a person's decision", "",
              "Their relationships stay pending; the readings below decide nothing.", "",
              "| Row | Relationship | Label | Version 2 | Version 3 |", "|---|---|---|---|---|"]  # fmt: skip
    lines += [
        f"| {r['review_id']} | {r['says']} | {r['label']} | {r[V2]} | {r[V3]} |"
        for r in rows
        if r["review_id"] in FLAGGED
    ]
    lines += ["", "## The regression rows (not in the scores)", "", "| Row | Relationship | Version 2 | Version 3 |",
              "|---|---|---|---|"]  # fmt: skip
    lines += [f"| {r['review_id']} | {r['says']} | {r[V2]} | {r[V3]} |" for r in rows if r["set"] == "regression"]
    lines += ["", "## The share of each new pattern", "",
              "Each evaluation row re-read in memory with one new pattern taken out (nothing stored):", "",
              "| Taken out | Direct: TP lost | Evidence: TP lost | Rows read differently |", "|---|---|---|---|"]  # fmt: skip
    for name, statuses in shares(evaluation, context).items():
        out = [{**r, V3: s} for r, s in zip(evaluation, statuses, strict=True)]
        lost = [scores(evaluation, t, V3)["tp"] - scores(out, t, V3)["tp"] for t in TASKS]
        moved = sum(s != r[V3] for r, s in zip(evaluation, statuses, strict=True))
        lines.append(f"| {name} | {lost[0]:.0f} | {lost[1]:.0f} | {moved} |")
    source = " ".join(page_text(t) for t in context["topics"])
    lines += ["", "## What version 3 still misses, by cause", ""]
    for task, (pos_labels, pos_statuses) in TASKS.items():
        fps = [r for r in evaluation if r["label"] not in OUT_OF_SCORES and r[V3] in pos_statuses and r["label"] not in pos_labels]  # fmt: skip
        fns = [r for r in evaluation if r["label"] in pos_labels and r[V3] not in pos_statuses]
        why = {r["review_id"]: cause(r["passages"], (names_of(context["names3"][r["left_id"]], context["topics"])[0],
               names_of(context["names3"][r["right_id"]], context["topics"])[0]), source, context["longer"]) for r in fns}  # fmt: skip
        causes = Counter(why.values())
        lines.append(f"- **{task}**: {len(fps)} false positive(s), {len(fns)} false negative(s) — by cause: "
                     + "; ".join(f"{CAUSES[k].split(':')[0]} {causes[k]}" for k in CAUSES))  # fmt: skip
        lines += [f"  - FP {r['review_id']} {r['says']}: label {r['label']}, read {r[V3]}" for r in fps]
        lines += [f"  - FN {r['review_id']} {r['says']}: label {r['label']}, read {r[V3]}; {CAUSES[why[r['review_id']]]}"
                  for r in fns]  # fmt: skip
    lines += ["", "## Other names proposed for version 3, pending the owner's decision", "",
              "Each is for one condition only and is used once approved (E2E1g3c2); read here in memory:", "",
              *pending(rows, db, context), "", "## All 376 relationships, version 3 as stored", "",
              "- " + ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in context["every"].most_common()), ""]  # fmt: skip
    return "\n".join(lines)


def main() -> int:
    from feeltriva_api.db import Database
    from feeltriva_api.settings import get_settings

    parser = argparse.ArgumentParser(prog="feeltriva_ingestion.medlineplus_measure_three")
    parser.add_argument("--report", type=Path, help="write the development results in Markdown here")
    args = parser.parse_args()
    settings = get_settings()
    db = Database(settings.migration_database_url or settings.database_url)
    try:
        rows, key, context = measure(db)
    except (FrozenFileChanged, IncompleteMeasurement) as error:
        print(error)
        return 1
    evaluation = [r for r in rows if r["set"] == "evaluation"]
    for task in TASKS:
        for c in (V2, V3):
            s = scores(evaluation, task, c)
            print(f"{task} | {c}: precision {_pct(s['precision'])} of {s['said']}, recall {_pct(s['recall'])} of "
                  f"{s['true']}, F1 {_pct(s['f1'])} (scored {s['n']})")  # fmt: skip
    if args.report:
        args.report.write_text(report(rows, key, context, db), encoding="utf-8")
        print(f"written: {args.report}")
    print("nothing was sent and nothing was changed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
