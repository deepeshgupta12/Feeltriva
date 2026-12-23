"""Rules version 3, and 3.1, measured against the frozen reference labels, as development results (E2E1g3d1 and
E2E1g3d1.1, decisions E182 and E183).

The author of versions 3 and 3.1 wrote them from the misses on these labels and read every status they changed: these
are development results, not an independent evaluation (that is E2E1g3d2, on new labels, with the version frozen).
The measurement of E179 is checked first: the pinned setting and every rules-1 and rules-2 reading (E180, E181), and a
stored reading for every relationship it counts (E183). Each report has a pinned setting of its own (`VERSIONS`): its
methods, the other names its readings were made with and the pending ones it reads in memory, each read by identifier
whatever its decision is now, so a later approval or rejection does not move it. Each version's readings are the stored
ones, chosen as `readings()` chooses: all 376 must be stored, and those of the 133 reference rows are reproduced by
re-reading the pinned file; otherwise it stops, naming the rows. Reads only; sends nothing.
"""

from __future__ import annotations

import argparse
import re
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
V31 = "rules-3.1 with approved other names"
FLAGGED = ("R009", "R060", "R069", "R118", "R129")  # kept for a person's decision (the owner, E2E1g3c)
HIV = {"ali_b03487fc5905bfbea9b6": "acute HIV infection"}  # approved (E178)
PROPOSED = {  # proposed in E2E1g3d1, pending
    "ali_9491b5c403aaa9fe706b": "allergic disease",
    "ali_b1ee77d6ccd5b8c8be05": "cervix disorder",
    "ali_efaf64bf79ec3988f2ba": "skin disease",
    "ali_ae78a0aa5997813bc676": "thyroid condition",
}
LABELS = {"medlineplus-rules-3": V3, "medlineplus-rules-3.1": V31}
VERSIONS: dict[str, dict[str, Any]] = {  # E183: each report's setting, so that it never moves
    "3": {"methods": ("medlineplus-rules-3",), "aliases": HIV, "pending": PROPOSED},
    "3.1": {"methods": ("medlineplus-rules-3", "medlineplus-rules-3.1"), "aliases": HIV, "pending": PROPOSED},
}


def _short(label: str) -> str:
    return "Version " + label.split()[0].removeprefix("rules-")


def other_names(db: Any, pinned: dict[str, str]) -> list[tuple[str, str, str, str]]:
    """The pinned other names (identifier, condition, name, the condition's name), whatever their decision now."""
    from feeltriva_api.models import ConditionAlias

    found = []
    with db.transaction(None, role="migration") as tx:
        for alias_id, text in pinned.items():
            row = tx.get(ConditionAlias, alias_id)
            if row is None or row.alias != text:
                raise FrozenFileChanged(f"the other name {alias_id} is missing or not the one pinned")
            found.append((alias_id, row.disease_id, row.alias, row.original_name))
    return sorted(found, key=lambda a: a[2])


def measure(db: Any, version: str = "3") -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any]]:
    """The reference rows with each version's stored reading beside version 2's, and what reading them needs."""
    from .medlineplus_audit import CONFIGURATIONS, FIRST, readings
    from .medlineplus_evidence import Fetcher, _norm
    from .medlineplus_rules_three import FIXES, FIXES_OF, classify3, parse

    pin = VERSIONS[version]
    rows, key, context = load(db)
    check(rows, context)
    pages = reviewer_pages()
    for r in rows:
        r["pages"] = pages[r["review_id"]]
    aliases: dict[str, list[str]] = {}
    for _, disease, alias, _ in other_names(db, pin["aliases"]):
        aliases.setdefault(disease, []).append(alias)
    plain = {d: [n for n in ns if n not in context["aliases"].get(d, [])] for d, ns in context["names"].items()}
    names = {d: ns + aliases.get(d, []) for d, ns in plain.items()} | {
        d: v for d, v in aliases.items() if d not in plain
    }
    parsed = parse(Fetcher(online=False).cache / PINNED["source_file"])  # its checksum was checked by `load`
    topics = context["topics"]
    longer = frozenset(_norm(n) for t in topics for n in (t.title, *t.also_called))
    inside = {r["relationship_id"] for r in rows}
    problems, every, population, kept = [], {}, {}, {}
    for method in pin["methods"]:
        label, fixes = LABELS[method], FIXES_OF[method]
        stored = {
            r.relationship_id: (r, f[CONFIGURATIONS[2]])
            for r, f in readings(db, key["source_version"], aliases, (FIRST, method))
            if r.relationship_id in context["catalogue"]
        }  # fmt: skip  (the frozen 376, E184)
        problems += [f"{rid} (of the {len(stored)} relationships) {label}: no stored reading"
                     for rid, (_, e) in sorted(stored.items()) if e is None and rid not in inside]  # fmt: skip
        for r in rows:
            e = stored[r["relationship_id"]][1]
            r[label] = e.status if e is not None else None
            where = f"{r['review_id']} ({r['relationship_id']}) {label}"
            if e is None:
                problems.append(f"{where}: no stored reading")
                continue
            again = classify3(r["relation"], names[r["left_id"]], names[r["right_id"]], topics, longer, parsed=parsed,
                              fixes=fixes)  # fmt: skip
            if again["status"] != e.status:
                problems.append(f"{where}: stored {e.status}, re-read {again['status']}")
        every[label] = Counter(e.status for _, e in stored.values() if e is not None)
        kept[label] = {rid: e for rid, (_, e) in stored.items()}
        population[label] = [(rel, e) for rid, (rel, e) in stored.items() if rid not in inside and e is not None]
    if problems:
        raise IncompleteMeasurement(f"nothing is measured: {len(problems)} reading(s) of version {version} missing or "
                                    "not reproduced\n" + "\n".join(problems))  # fmt: skip
    configs = [LABELS[m] for m in pin["methods"]]
    fixes = FIXES if version == "3.1" else frozenset()
    return rows, key, {**context, "names3": names, "parsed": parsed, "longer": longer, "approved": aliases,
                       "every": every, "population": population, "configs": configs, "fixes": fixes, "pin": pin,
                       "version": version, "kept": kept}  # fmt: skip


def _read(r: dict[str, Any], context: dict[str, Any], **change: Any) -> str:
    from .medlineplus_rules_three import classify3

    names = change.pop("names", context["names3"])
    options = {"says": None, "parsed": context["parsed"], "fixes": context["fixes"], **change}
    return classify3(r["relation"], names[r["left_id"]], names[r["right_id"]], context["topics"], context["longer"],
                     **options)["status"]  # fmt: skip


def shares(rows: list[dict[str, Any]], context: dict[str, Any]) -> dict[str, list[str]]:
    """Each row re-read in memory with one new pattern of version 3 taken out (nothing stored)."""
    from .medlineplus_rules_three import NEW, tables

    return {n: [_read(r, context, says=tables(n)) for r in rows] for n in NEW}


def corrections(rows: list[dict[str, Any]], context: dict[str, Any]) -> dict[str, list[str]]:
    """Each row re-read in memory with one correction of version 3.1 taken out (nothing stored)."""
    return {f: [_read(r, context, fixes=context["fixes"] - {f}) for r in rows] for f in sorted(context["fixes"])}


def pending(rows: list[dict[str, Any]], db: Any, context: dict[str, Any]) -> list[str]:
    """What each pinned pending other name would change, read in memory: nothing is approved by this."""
    last = context["configs"][-1]
    lines = []
    for alias_id, disease, alias, condition in other_names(db, context["pin"]["pending"]):
        concerned = [r for r in rows if disease in (r["left_id"], r["right_id"])]
        names = {**context["names3"], disease: [*context["names3"].get(disease, []), alias]}
        after = [(r, _read(r, context, names=names)) for r in concerned]
        moved = [f"{r['review_id']} {r[last]} → {s} (label {r['label']})" for r, s in after if s != r[last]]
        lines.append(f"- \"{alias}\" for {condition} ({alias_id}): "
                     + ("; ".join(moved) if moved else f"no change on the {len(concerned)} reference row(s) it concerns"))  # fmt: skip
    return lines


def _share_rows(
    evaluation: list[dict[str, Any]], variants: dict[str, list[str]], last: str, fp: bool = True
) -> list[str]:
    out = []
    for name, statuses in variants.items():
        changed = [{**r, last: s} for r, s in zip(evaluation, statuses, strict=True)]
        lost = [scores(evaluation, t, last)["tp"] - scores(changed, t, last)["tp"] for t in TASKS]
        false = [scores(evaluation, t, last)["fp"] - scores(changed, t, last)["fp"] for t in TASKS]
        moved = sum(s != r[last] for r, s in zip(evaluation, statuses, strict=True))
        out.append(f"| {name} | {lost[0]:.0f} | " + (f"{false[0]:.0f} | " if fp else "") + f"{lost[1]:.0f} | {moved} |")
    return out


def report(rows: list[dict[str, Any]], key: dict[str, Any], context: dict[str, Any], db: Any) -> str:  # noqa: C901
    from .medlineplus_evidence import names_of
    from .medlineplus_review import page_text

    version, configs = context["version"], context["configs"]
    last, columns = configs[-1], [V2, *configs]
    evaluation = [r for r in rows if r["set"] == "evaluation"]
    weights = {name: s["weight"] for name, s in key["strata"].items() if s["weight"]}
    heads = " | ".join(_short(c) for c in columns)
    lines = [f"# Rules version {version} against the frozen reference labels: development results", "",
             "> Written by `python -m feeltriva_ingestion.medlineplus_measure_three"
             + (" --version 3.1` (E2E1g3d1.1, decision E183). " if version == "3.1" else "` (E2E1g3d1, decision E182). ")
             + "**Development results, not an independent evaluation**: "
             + ("version 3.1 was written from version 3's misses on these very labels and from the owner's independent "
                "verification of version 3" if version == "3.1" else "version 3 was written from version 2's misses on "
                "these very labels") + ", and its author read every status it changed. An engineering review of what a "
             "source states, not a clinical validation. Nothing was sent; nothing was changed.", "",
             f"- The baselines were checked first: the pinned setting of E180 and all 399 rules-1 and rules-2 readings "
             f"of the 133 reference rows reproduced (E181). Version {version} ("
             + ", ".join(f"`{m}`" for m in context["pin"]["methods"]) + ") is read from its stored rows, each "
             f"reproduced by re-reading the pinned file, with its pinned other names "
             f"({sum(len(v) for v in context['approved'].values())}); every one of the 376 relationships has its stored "
             "reading (E183).", ""]  # fmt: skip
    for task in TASKS:
        lines += [f"## {task.capitalize()}", "", "| Configuration | Scored | TP | FP | FN | Precision (of said) | "
                  "Recall (of true) | F1 | Weighted recall (95 % interval) | Weighted F1 |", "|---|---|---|---|---|---|---|---|---|---|"]  # fmt: skip
        for c in columns:
            s, w = scores(evaluation, task, c), scores(evaluation, task, c, weights)
            ci = interval(evaluation, task, c, weights, "recall")
            lines.append(f"| {c} | {s['n']} | {s['tp']:.0f} | {s['fp']:.0f} | {s['fn']:.0f} | {_pct(s['precision'])} "
                         f"({s['said']}) | {_pct(s['recall'])} ({s['true']}) | {_pct(s['f1'])} | {_pct(w['recall'])}"
                         + (f" ({_pct(ci[0])} to {_pct(ci[1])})" if ci else "") + f" | {_pct(w['f1'])} |")  # fmt: skip
        lines.append("")
    changed = [r for r in rows if r[columns[-2]] != r[last]]
    bar = "|---" * (4 + len(columns)) + "|"
    lines += [f"## Every reference row whose status version {version} changes", "",
              f"| Row | Set | Relationship | Label | {heads} |", bar]  # fmt: skip
    lines += [f"| {r['review_id']} | {r['set']} | {r['says']} | {r['label']} | " + " | ".join(str(r[c]) for c in columns)
              + " |" for r in changed]  # fmt: skip
    lines += ["", "## The five relationships kept for a person's decision", "",
              "Their relationships stay pending; the readings below decide nothing.", "",
              f"| Row | Relationship | Label | {heads} |", bar[4:]]  # fmt: skip
    lines += [f"| {r['review_id']} | {r['says']} | {r['label']} | " + " | ".join(str(r[c]) for c in columns) + " |"
              for r in rows if r["review_id"] in FLAGGED]  # fmt: skip
    lines += ["", "## The regression rows (not in the scores)", "", f"| Row | Relationship | {heads} |", bar[8:]]
    lines += [f"| {r['review_id']} | {r['says']} | " + " | ".join(str(r[c]) for c in columns) + " |"
              for r in rows if r["set"] == "regression"]  # fmt: skip
    if version == "3":
        lines += ["", "## The share of each new pattern", "",
                  "Each evaluation row re-read in memory with one new pattern taken out (nothing stored):", "",
                  "| Taken out | Direct: TP lost | Evidence: TP lost | Rows read differently |", "|---|---|---|---|"]  # fmt: skip
        lines += _share_rows(evaluation, shares(evaluation, context), last, fp=False)
    else:
        lines += ["", "## The share of each correction of version 3.1", "",
                  "Each evaluation row re-read in memory with one correction taken out (nothing stored); a negative "
                  "number of false positives removed is false positives the correction prevents:", "",
                  "| Taken out | Direct: TP lost | Direct: FP removed | Evidence: TP lost | Rows read differently |",
                  "|---|---|---|---|---|", *_share_rows(evaluation, corrections(evaluation, context), last), "",
                  "## The share of each new pattern of version 3, read with the corrections", "",
                  "| Taken out | Direct: TP lost | Direct: FP removed | Evidence: TP lost | Rows read differently |",
                  "|---|---|---|---|---|", *_share_rows(evaluation, shares(evaluation, context), last)]  # fmt: skip
    source = " ".join(page_text(t) for t in context["topics"])
    lines += ["", f"## What version {version} still misses, by cause", ""]
    for task, (pos_labels, pos_statuses) in TASKS.items():
        fps = [r for r in evaluation if r["label"] not in OUT_OF_SCORES and r[last] in pos_statuses and r["label"] not in pos_labels]  # fmt: skip
        fns = [r for r in evaluation if r["label"] in pos_labels and r[last] not in pos_statuses]
        why = {r["review_id"]: cause(r["passages"], (names_of(context["names3"][r["left_id"]], context["topics"])[0],
               names_of(context["names3"][r["right_id"]], context["topics"])[0]), source, context["longer"]) for r in fns}  # fmt: skip
        causes = Counter(why.values())
        lines.append(f"- **{task}**: {len(fps)} false positive(s), {len(fns)} false negative(s) — by cause: "
                     + "; ".join(f"{CAUSES[k].split(':')[0]} {causes[k]}" for k in CAUSES))  # fmt: skip
        lines += [f"  - FP {r['review_id']} {r['says']}: label {r['label']}, read {r[last]}" for r in fps]
        lines += [f"  - FN {r['review_id']} {r['says']}: label {r['label']}, read {r[last]}; {CAUSES[why[r['review_id']]]}"
                  for r in fns]  # fmt: skip
    lines += ["", f"## Other names proposed for version {'3' if version == '3' else '3 and read with 3.1'}, pending the "
              "owner's decision", "", "Each is for one condition only and is used once approved (E2E1g3c2); read here in "
              "memory:", "", *pending(rows, db, context), ""]  # fmt: skip
    for c in configs:
        lines += [f"## All 376 relationships, version {c.split()[0].removeprefix('rules-')} as stored", "",
                  "- " + ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in context["every"][c].most_common()), ""]  # fmt: skip
    if version == "3.1":
        lines += population(context) + passages(rows, context)
    return "\n".join(lines)


def population(context: dict[str, Any]) -> list[str]:
    """The relationships outside the 133 as version 3.1 reads them: what the independent evaluation can draw from."""
    found = context["population"][V31]
    statuses = Counter(e.status for _, e in found)
    positive = [(r, e) for r, e in found if e.status != "no_evidence_found"]
    strata = Counter(e.coverage for _, e in found if e.status == "no_evidence_found")
    lines = ["## The population for the independent evaluation (E2E1g3d2), version 3.1 as stored", "",
             f"- Outside the 133 reference rows: {len(found)} relationships; "
             + ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in statuses.most_common()) + ".",
             f"- Every positive reading ({len(positive)}), to be labelled in full:"]  # fmt: skip
    lines += [f"  - {r.relationship_id} {r.left_label} — {r.relation.replace('_', ' ')} — {r.right_label}: {e.status}"
              for r, e in sorted(positive, key=lambda p: p[0].relationship_id)]  # fmt: skip
    lines += ["- The readings without evidence, by what MedlinePlus has (the strata of a random draw): "
              + ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in sorted(strata.items())) + ".", ""]  # fmt: skip
    return lines


def main() -> int:
    from feeltriva_api.db import Database
    from feeltriva_api.settings import get_settings

    parser = argparse.ArgumentParser(prog="feeltriva_ingestion.medlineplus_measure_three")
    parser.add_argument("--version", choices=sorted(VERSIONS), default="3", help="the version measured (its pin)")
    parser.add_argument("--report", type=Path, help="write the development results in Markdown here")
    args = parser.parse_args()
    settings = get_settings()
    db = Database(settings.migration_database_url or settings.database_url)
    try:
        rows, key, context = measure(db, args.version)
    except (FrozenFileChanged, IncompleteMeasurement) as error:
        print(error)
        return 1
    evaluation = [r for r in rows if r["set"] == "evaluation"]
    for task in TASKS:
        for c in (V2, *context["configs"]):
            s = scores(evaluation, task, c)
            print(f"{task} | {c}: precision {_pct(s['precision'])} of {s['said']}, recall {_pct(s['recall'])} of "
                  f"{s['true']}, F1 {_pct(s['f1'])} (scored {s['n']})")  # fmt: skip
    if args.report:
        args.report.write_text(report(rows, key, context, db), encoding="utf-8")
        print(f"written: {args.report}")
    print("nothing was sent and nothing was changed")
    return 0


# E184: passage-level regression tracking, beside the relationship-level measures above.
STANCES = ("supports", "contradicts", "compares")


def _words(text: str) -> str:
    return " ".join(re.findall(r"\w+", text.lower()))


def cited(e: Any) -> set[tuple[str, str, str]]:
    """A reading's passages that state something of the proposal: (address, its words, stance)."""
    return {
        (c["url"], _words(c["passage"]), c["stance"])
        for c in (e.citations if e is not None else [])
        if c["stance"] in STANCES
    }


def passages(rows: list[dict[str, Any]], context: dict[str, Any]) -> list[str]:
    """Per version, the reviewer's passages against its passages, each measure apart (E187); and every passage that
    states something lost or gained between the last two versions, over the frozen 376."""
    from .medlineplus_audit import CONFIGURATIONS

    readings = {V2: {rid: f[CONFIGURATIONS[2]] for rid, (_, f) in context["catalogue"].items()}, **context["kept"]}
    positive = [r for r in rows if r["set"] == "evaluation" and r["label"] in TASKS["evidence detection"][0]]
    lines = ["## Passages: the reviewer's passages against each version's passages", "",
             f"Evaluation rows labelled directly or partially supported or contradicted ({len(positive)}). "
             + PASSAGES_READ, "", "| Configuration | " + " | ".join(PASSAGE_COLUMNS) + " | Of |",
             "|---|" + "---|" * (len(PASSAGE_COLUMNS) + 1)]  # fmt: skip
    for c in readings:
        hits = Counter(k for r in positive for k, v in agreement(r["passages"], r["pages"], r["label"], getattr(
            readings[c][r["relationship_id"]], "citations", None)).items() if v)  # fmt: skip
        lines.append(f"| {c} | " + " | ".join(str(hits[k]) for k in PASSAGE_COLUMNS) + f" | {len(positive)} |")
    before, after = list(readings)[-2:]
    lost = {rid: cited(readings[before][rid]) - cited(readings[after][rid]) for rid in context["catalogue"]}
    gained = {rid: cited(readings[after][rid]) - cited(readings[before][rid]) for rid in context["catalogue"]}
    lines += ["", f"## Passages lost and gained from {_short(before).lower()} to {_short(after).lower()} (the frozen "
              f"{len(context['catalogue'])})", "",
              f"- Lost: {sum(map(len, lost.values()))} passage(s) in {sum(1 for v in lost.values() if v)} relationship(s); "
              f"gained: {sum(map(len, gained.values()))} in {sum(1 for v in gained.values() if v)}. A lost passage is "
              "a regression even where the status stays.", ""]  # fmt: skip
    for kind, changes in (("lost", lost), ("gained", gained)):
        for rid, found in sorted(changes.items()):
            r = context["catalogue"][rid][0]
            for url, words, stance in sorted(found):
                text = next(c["passage"] for c in (readings[before if kind == "lost" else after][rid].citations)
                            if c["url"] == url and _words(c["passage"]) == words)  # fmt: skip
                lines.append(f"- {kind}: {r.left_label} — {r.relation.replace('_', ' ')} — {r.right_label} "
                             f"({stance}): \"{text}\" ({url})")  # fmt: skip
    return [*lines, ""]


# E187: the passage measures apart (the owner's finding: one text inside the other counted a short passage as the
# reviewer's longer quotation).
EXPECTED = {"Directly supported": "supports", "Partially supported": "supports", "Contradicted": "contradicts"}
PASSAGE_COLUMNS = ("One quotation complete, passage alone", "One quotation complete, with its list line",
                   "Every quotation complete, passage alone", "Every quotation complete, with its list line",
                   "Partial overlap only", "No overlap", "Every page given among the version's", "Stance agrees")  # fmt: skip
PASSAGES_READ = (
    "Each of the reviewer's quotations (separated by ` || `) is compared, word for word, with the version's passages that "
    "state something of the proposal (supporting, contradicting or comparing). A quotation is complete when all its words "
    "lie in order inside one passage, read alone or after the line that leads its list. A partial overlap is a passage "
    "lying inside a quotation when no quotation is complete. The pages agree when every page the reviewer gives is a page "
    "of those passages. The stance agrees when a passage that matches, completely or in part, has the stance of the label "
    "(supporting for directly or partially supported, contradicting for contradicted)."
)


def agreement(quoted: str, pages: str, label: str, citations: list[dict[str, Any]] | None) -> dict[str, bool]:
    """The reviewer's passages and pages against a reading's passages, by `PASSAGE_COLUMNS`."""
    quotes = [f" {_words(q)} " for q in parts(quoted) if _words(q)]
    stated = [c for c in citations or [] if c["stance"] in STANCES]
    alone = [f" {_words(c['passage'])} " for c in stated]
    led = [f" {_words(c.get('lead', '') + ' ' + c['passage'])} " for c in stated]
    one = {"alone": any(q in a for q in quotes for a in alone), "led": any(q in a for q in quotes for a in alone + led)}
    every = {"alone": bool(quotes) and all(any(q in a for a in alone) for q in quotes),
             "led": bool(quotes) and all(any(q in a for a in alone + led) for q in quotes)}  # fmt: skip
    matched = [c for c, a, x in zip(stated, alone, led, strict=True)
               if any(q in a or q in x or (a.strip() and a in q) for q in quotes)]  # fmt: skip
    given = {u.rstrip("/.,;)").lower() for p in parts(pages) for u in re.findall(r"https?://[^\s|]+", p)}
    return dict(zip(PASSAGE_COLUMNS, (one["alone"], one["led"], every["alone"], every["led"],
                                      bool(matched) and not one["led"], not matched,
                                      bool(given) and given <= {c["url"].rstrip("/").lower() for c in stated},
                                      any(c["stance"] == EXPECTED.get(label) for c in matched)), strict=True))  # fmt: skip


def reviewer_pages() -> dict[str, str]:
    """The page each frozen reference label rests on ("Its page"), by review ID."""
    import csv
    import io

    from .medlineplus_measure import LABELS, LABELS_SHA256, frozen

    text = frozen(LABELS, LABELS_SHA256).decode("utf-8-sig")
    return {x["Review ID"]: x["Its page"] for x in csv.DictReader(io.StringIO(text))}


SEPARATOR = re.compile(r"\s*\|\|\s*")


def parts(cell: str) -> list[str]:
    """The passages, or the pages, of one cell, separated by `||` with or without spaces: the one reading of the
    separator for the import of the reviewers' files and for every measurement (E191)."""
    return [p.strip() for p in SEPARATOR.split(cell or "") if p.strip()]


if __name__ == "__main__":
    raise SystemExit(main())
