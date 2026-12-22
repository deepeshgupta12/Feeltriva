"""The extraction rules measured against the frozen reference labels (E2E1g3c4; decision E179).

Three configurations, from the stored readings (`medlineplus_audit.readings`, one deterministic choice each): rules
version 1; rules version 2 without other names; rules version 2 with the approved other names. Two tasks: identifying
a relationship MedlinePlus directly supports, and detecting any evidence (directly or partially supported). On the
evaluation set, unweighted and weighted by stratum (estimates over all relationships outside the regression cases),
every measure with its sample size and denominator, a measure on fewer than `MIN_CASES` cases called unavailable, and
95 % intervals for the weighted ones from a stratified bootstrap. Also: the confusion matrices; every false positive
and false negative, the false negatives by cause; the cases labelled ambiguous or undetermined, those read as directly
supported apart; the share of each rules-2 pattern (taken out one at a time, in memory); the owner's supplementary and
regression rows; coverage. Labels "Ambiguous" and "Unable to determine" stay out of the scores and are listed.

The labels and the key are read only when their SHA-256 is the frozen one. Nothing is sent and nothing is stored.
An engineering review of what a source states, not a clinical validation.

    uv run python -m feeltriva_ingestion.medlineplus_measure [--report docs/review/relationship_evidence_measurement.md]
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import random
import re
from collections import Counter
from pathlib import Path
from typing import Any

from .medlineplus_evidence import (
    CACHE,
    RULES_TWO,
    STATUSES,
    _marked,
    _norm,
    _pattern,
    classify,
    names_of,
    tables_without,
)

LABELS_SHA256 = "60ac2efd5ce59a619ad6c20475f173755b509d79a08f2f513fdbfe7583ec4fd3"  # frozen 2026-12-21 (E2E1g3c1)
KEY_SHA256 = "c969ab045f15a61ed8c3bcc76ca552fe6354f860e8243623c996f6fb7ade1bcb"
LABELS = CACHE / "review" / "labels" / "Feeltriva_reference_sample_2026-12-19_AI_review.csv"
KEY = CACHE / "review" / "reference_sample_2026-12-19.key.json"
CATALOGUE = CACHE / "review" / "catalogue_2026-12-19.json"  # E184: the 376 relationships every measurement counts
CATALOGUE_SHA256 = "6207013f5dd1b907979b49d2b48bc4d1cdbcadce83491d31193aa0995cfb9936"
LABEL_WORDS = ("Directly supported", "Partially supported", "Contradicted", "Ambiguous", "No evidence found",
               "Unable to determine")  # fmt: skip
OUT_OF_SCORES = ("Ambiguous", "Unable to determine")
TASKS = {  # task: (labels that count as positive, statuses that count as positive)
    "direct relationship identification": ({"Directly supported"}, {"directly_supported"}),
    "evidence detection": ({"Directly supported", "Partially supported", "Contradicted"},
                           {"directly_supported", "partially_supported", "contradicted"}),
}  # fmt: skip
MIN_CASES = 10
SEED, DRAWS = 20261221, 2000
CAUSES = {
    "context": "contextual interpretation: the label rests on more than one passage put together",
    "terminology": "missing terminology: the passage names a condition in words the extractor does not have",
    "structure": "unsupported sentence structure: the passage names both, and no rule reads its statement",
    "not found": "missing source coverage: the cited passage is not in the cached MedlinePlus file",
}


class FrozenFileChanged(RuntimeError):
    pass


def frozen(path: Path, sha256: str) -> bytes:
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != sha256:
        raise FrozenFileChanged(f"{path.name} is not the frozen file (its SHA-256 differs): nothing is measured")
    return data


def scores(
    rows: list[dict[str, Any]], task: str, config: str, weights: dict[str, float] | None = None
) -> dict[str, Any]:
    """One configuration on one task: the counts (weighted when `weights`, stratum -> weight), the cases scored, and
    precision, recall and F1, unavailable on fewer than MIN_CASES unweighted cases behind them."""
    positive_labels, positive_statuses = TASKS[task]
    counts: dict[str, float] = {"tp": 0.0, "fp": 0.0, "fn": 0.0, "tn": 0.0}
    behind: Counter[str] = Counter()  # unweighted cases behind each denominator
    for r in rows:
        if r["label"] in OUT_OF_SCORES or r[config] is None:
            continue
        w = weights[r["stratum"]] if weights else 1.0
        truth, said = r["label"] in positive_labels, r[config] in positive_statuses
        cell = "tp" if truth and said else "fp" if said else "fn" if truth else "tn"
        counts[cell] += w
        behind[cell] += 1
        behind["n"] += 1
    tp, fp, fn = counts["tp"], counts["fp"], counts["fn"]
    precision = tp / (tp + fp) if behind["tp"] + behind["fp"] >= MIN_CASES else None
    recall = tp / (tp + fn) if behind["tp"] + behind["fn"] >= MIN_CASES else None
    f1 = None if precision is None or recall is None else 2 * tp / (2 * tp + fp + fn) if tp else 0.0  # 0 is a score
    return {"tp": tp, "fp": fp, "fn": fn, "tn": counts["tn"], "n": behind["n"],
            "said": behind["tp"] + behind["fp"], "true": behind["tp"] + behind["fn"],
            "precision": precision, "recall": recall, "f1": f1}  # fmt: skip


def interval(rows: list[dict[str, Any]], task: str, config: str, weights: dict[str, float], measure: str
             ) -> tuple[float, float] | None:  # fmt: skip
    """A 95 % interval for a weighted estimate: the rows drawn again with replacement within each stratum."""
    rng = random.Random(SEED)
    strata: dict[str, list[dict[str, Any]]] = {}
    for r in rows:
        strata.setdefault(r["stratum"], []).append(r)
    found = []
    for _ in range(DRAWS):
        value = scores([rng.choice(g) for g in strata.values() for _ in g], task, config, weights)[measure]
        if value is not None:
            found.append(value)
    if len(found) < DRAWS * 0.9:
        return None
    found.sort()
    return found[int(0.025 * len(found))], found[int(0.975 * len(found)) - 1]


def confusion(rows: list[dict[str, Any]], config: str) -> list[list[int]]:
    """Labels down, statuses across."""
    table = Counter((r["label"], r[config]) for r in rows if r[config] is not None)
    return [[table[(label, status)] for status in STATUSES] for label in LABEL_WORDS]


def cause(passages: str, names: tuple[set[str], set[str]], text: str, longer: frozenset[str]) -> str:
    """Why a passage the reviewer cites was missed: put together from several passages; a condition not named in
    the extractor's words; or named, and no rule reads the statement."""
    quoted = [re.sub(r"\s+", " ", re.sub(r"(?m)^\s*-\s*", "", p)).strip() for p in passages.split(" || ") if p.strip()]
    flat = " " + " ".join(re.findall(r"\w+", text.lower())) + " "  # compared word by word: bullets, line ends and
    if not quoted or any(
        " " + " ".join(re.findall(r"\w+", q.lower())) + " " not in flat for q in quoted
    ):  # spacing aside
        return "not found"
    if len(quoted) > 1:
        return "context"
    a, b = _pattern(names[0] - names[1]), _pattern(names[1] - names[0])
    if a is None or b is None:
        return "terminology"
    _, seen = _marked(quoted[0], a, b, longer)
    return "structure" if seen == {"A", "B"} else "terminology"


def _status(e: Any) -> str | None:
    return e.status if e is not None else None


def load(db: Any) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any]]:
    """One row per labelled relationship (label, set, stratum, the three readings, the reviewer's passages), the
    key, and what re-reading needs (the conditions' names and the cached topics)."""
    from .medlineplus_audit import CONFIGURATIONS, readings

    labels = list(csv.DictReader(io.StringIO(frozen(LABELS, LABELS_SHA256).decode("utf-8-sig"))))  # fields span lines
    key = json.loads(frozen(KEY, KEY_SHA256))
    names, topics, aliases = pinned(db, PINNED)
    by_relationship = {r.relationship_id: (r, found) for r, found in
                       readings(db, key["source_version"], aliases, PINNED["methods"])}  # fmt: skip
    by_relationship = in_catalogue(by_relationship)
    rows = []
    for label in labels:
        k = next(x for x in key["rows"] if x["review_id"] == label["Review ID"])
        r, found = by_relationship[k["relationship_id"]]
        rows.append({"review_id": label["Review ID"], "set": k["set"], "stratum": k["stratum"],
                     "relationship_id": r.relationship_id, "relation": r.relation, "left_id": r.left_id,
                     "right_id": r.right_id, "says": f"{r.left_label} — {r.relation.replace('_', ' ')} — {r.right_label}",
                     "label": label["Your label"], "passages": label["The passage your label rests on"],
                     **{c: _status(found[c]) for c in CONFIGURATIONS}})  # fmt: skip
    current = {rid: found[CONFIGURATIONS[2]] for rid, (_, found) in by_relationship.items()}
    inside = {k["relationship_id"] for k in key["rows"]}
    coverage = Counter(e.coverage for e in current.values() if e is not None)
    statuses = {c: Counter(s for _, f in by_relationship.values() if (s := _status(f[c]))) for c in CONFIGURATIONS}
    outside = Counter(e.status for rid, e in current.items() if e is not None and rid not in inside)
    return rows, key, {"names": names, "aliases": aliases, "topics": topics, "catalogue": by_relationship, "coverage": coverage, "statuses": statuses,
                       "outside": outside}  # fmt: skip


def shares(rows: list[dict[str, Any]], context: dict[str, Any]) -> dict[str, list[str | None]]:
    """Each evaluation row re-read in memory with one rules-2 pattern taken out, and with all of them (rules-1)."""
    topics = context["topics"]
    longer = frozenset(_norm(n) for t in topics for n in (t.title, *t.also_called))
    names = context["names"]
    variants = {**{f"without {n}": (n,) for n in RULES_TWO}, "without all of them (rules-1)": tuple(RULES_TWO),
                "with all of them (rules-2)": ()}  # fmt: skip
    out: dict[str, list[str | None]] = {}
    for label, taken in variants.items():
        tables = tables_without(*taken)
        out[label] = [classify(r["relation"], names[r["left_id"]], names[r["right_id"]], topics, longer, tables)["status"]
                      for r in rows]  # fmt: skip
    return out


def _pct(value: float | None) -> str:
    return "unavailable" if value is None else f"{100 * value:.1f} %"


def report(rows: list[dict[str, Any]], key: dict[str, Any], context: dict[str, Any]) -> str:  # noqa: C901
    from .medlineplus_audit import CONFIGURATIONS

    evaluation = [r for r in rows if r["set"] == "evaluation"]
    weights = {name: s["weight"] for name, s in key["strata"].items() if s["weight"]}
    reviewer = "; ".join(
        sorted({r["Reviewer"] for r in csv.DictReader(io.StringIO(LABELS.read_text(encoding="utf-8-sig")))})
    )
    lines = ["# The MedlinePlus extraction measured against the frozen reference labels", "",
             "> Written by `python -m feeltriva_ingestion.medlineplus_measure` (E2E1g3c4, decision E179) from the stored "
             "readings of the MedlinePlus file of " + key["source_version"] + ". An engineering review of what a "
             "source states, **not a clinical validation**. Nothing was sent; nothing was changed.", "",
             "## Disclosures: what was seen before measuring", "",
             f"- Pinned (E180): the MedlinePlus file `{PINNED['source_file']}` (SHA-256 `{PINNED['source_sha256'][:12]}…`), "
             f"the mapping release `{PINNED['mapping_release']}` (SHA-256 `{PINNED['mapping_sha256'][:12]}…`), the methods "
             f"{' and '.join(PINNED['methods'])}, and {len(PINNED['aliases'])} other name(s) for configuration 3; a later "
             "download, release or decision does not change this measurement.",
             f"- The labels ({len(rows)} rows, SHA-256 `{LABELS_SHA256[:12]}…`, frozen on arrival) are by \"{reviewer}\": "
             "an AI-assisted engineering review; the reviewer had seen some rules-1 results before labelling (the "
             "owner's statement). They are measured as they are, never changed.",
             "- Rules version 2 was written after its author (the assistant) had seen the labels, and its readings of "
             "all 376 relationships, the sample included, were read to find mechanical faults (E177). Its scores here "
             "may be optimistic; a second, independent evaluation is proposed below.",
             "- The one approved other name (\"acute HIV infection\", E178) concerns a regression row only: on the "
             "evaluation set the two rules-2 configurations are expected to score the same.",
             "- The strata come from rules-1: all of its directly and partially supported relationships were drawn, so "
             "unweighted measures over-represent them; the weighted estimates correct for it.", ""]  # fmt: skip
    for task in TASKS:
        lines += [f"## {task.capitalize()}", "", f"Evaluation set: {len(evaluation)} rows, of which "
                  f"{sum(r['label'] in OUT_OF_SCORES for r in evaluation)} have a label out of the scores. Unweighted "
                  f"(a measure on fewer than {MIN_CASES} cases behind it is unavailable):", "",
                  "| Configuration | Scored | TP | FP | FN | TN | Precision (of said) | Recall (of true) | F1 |",
                  "|---|---|---|---|---|---|---|---|---|"]  # fmt: skip
        for c in CONFIGURATIONS:
            s = scores(evaluation, task, c)
            lines.append(f"| {c} | {s['n']} | {s['tp']:.0f} | {s['fp']:.0f} | {s['fn']:.0f} | {s['tn']:.0f} | "
                         f"{_pct(s['precision'])} ({s['said']}) | {_pct(s['recall'])} ({s['true']}) | {_pct(s['f1'])} |")  # fmt: skip
        total = sum(s["population"] for s in key["strata"].values())
        lines += ["", f"Weighted, an estimate over the {total} relationships outside the regression cases (weights "
                  + ", ".join(f"{n} {s['weight']:.3g}" for n, s in key["strata"].items() if s["weight"])
                  + f"; 95 % intervals, stratified bootstrap, {DRAWS} draws):", "",
                  "| Configuration | Weighted TP | FP | FN | Precision | Recall | F1 |", "|---|---|---|---|---|---|---|"]  # fmt: skip
        for c in CONFIGURATIONS:
            s = scores(evaluation, task, c, weights)
            cells = []
            for m in ("precision", "recall", "f1"):
                ci = interval(evaluation, task, c, weights, m)
                cells.append(_pct(s[m]) + (f" ({_pct(ci[0])} to {_pct(ci[1])})" if ci else ""))
            lines.append(f"| {c} | {s['tp']:.1f} | {s['fp']:.1f} | {s['fn']:.1f} | " + " | ".join(cells) + " |")
        lines.append("")
    lines += ["## The share of each rules-2 pattern", "",
              "Each evaluation row re-read in memory from the cached file with one rules-2 pattern taken out (nothing "
              "stored), against rules-2 with approved other names. Taking none out must give the stored rules-2 "
              "reading again, and taking all of them out the stored rules-1 reading (the code still reads as those "
              "two methods did):", ""]  # fmt: skip
    variants = shares(evaluation, context)
    full = CONFIGURATIONS[2]
    same = sum(
        v == r[CONFIGURATIONS[0]] for v, r in zip(variants["without all of them (rules-1)"], evaluation, strict=True)
    )
    kept = sum(v == r[full] for v, r in zip(variants["with all of them (rules-2)"], evaluation, strict=True))
    lines += [f"- Re-read with all rules-2 patterns: {kept} of {len(evaluation)} rows equal the stored rules-2 reading.",
              f"- Re-read without all rules-2 patterns: {same} of {len(evaluation)} rows equal the stored rules-1 reading.", "",
              "| Taken out | Direct: TP lost | Direct: FP removed | Evidence: TP lost | Evidence: FP removed |",
              "|---|---|---|---|---|"]  # fmt: skip
    for name, statuses in variants.items():
        if name.startswith(("without all", "with all")):
            continue
        shadow = [{**r, "variant": s} for r, s in zip(evaluation, statuses, strict=True)]
        row = []
        for task in TASKS:
            a, b = scores(evaluation, task, full), scores(shadow, task, "variant")
            row += [f"{a['tp'] - b['tp']:.0f}", f"{a['fp'] - b['fp']:.0f}"]
        lines.append(f"| {name[len('without ') :]} | " + " | ".join(row) + " |")
    lines += ["", "## Labelled ambiguous or unable to determine", "",
              "Out of the scores. Read as directly supported where the reviewer was unsure: the extractor states more "
              "certainty than the reviewer.", "",
              "| Row | Set | Relationship | Label | " + " | ".join(CONFIGURATIONS) + " |", "|---|---|---|---|---|---|---|"]  # fmt: skip
    for r in rows:
        if r["label"] in OUT_OF_SCORES:
            flag = " **(more certain than the reviewer)**" if r[full] == "directly_supported" else ""
            lines.append(f"| {r['review_id']} | {r['set']} | {r['says']} | {r['label']}{flag} | "
                         + " | ".join(str(r[c]) for c in CONFIGURATIONS) + " |")  # fmt: skip
    for c in CONFIGURATIONS:
        lines += ["", f"## Confusion matrix: {c}", "", "Evaluation set; labels down, statuses across.", "",
                  "| Label | " + " | ".join(s.replace("_", " ") for s in STATUSES) + " |", "|---|" + "---|" * len(STATUSES)]  # fmt: skip
        lines += [f"| {label} | " + " | ".join(map(str, counts)) + " |"
                  for label, counts in zip(LABEL_WORDS, confusion(evaluation, c), strict=True)]  # fmt: skip
    topics = context["topics"]
    from .medlineplus_review import page_text

    source = " ".join(page_text(t) for t in topics)  # the text the reviewer read and quoted
    longer = frozenset(_norm(n) for t in topics for n in (t.title, *t.also_called))
    for c in CONFIGURATIONS:
        lines += ["", f"## False positives and false negatives: {c}", ""]
        for task, (pos_labels, pos_statuses) in TASKS.items():
            fps = [r for r in evaluation if r["label"] not in OUT_OF_SCORES and r[c] in pos_statuses and r["label"] not in pos_labels]  # fmt: skip
            fns = [r for r in evaluation if r["label"] in pos_labels and r[c] not in pos_statuses]
            causes: Counter[str] = Counter()
            detail = []
            for r in fns:
                names = (
                    names_of(context["names"][r["left_id"]], topics)[0],
                    names_of(context["names"][r["right_id"]], topics)[0],
                )
                why = cause(r["passages"], names, source, longer)
                causes[why] += 1
                detail.append(f"  - FN {r['review_id']} {r['says']}: label {r['label']}, read {r[c]}; {CAUSES[why]}")
            lines.append(f"- **{task}**: {len(fps)} false positive(s), {len(fns)} false negative(s)"
                         + (" — by cause: " + "; ".join(f"{CAUSES[k].split(':')[0]} {causes[k]}" for k in CAUSES) if causes else ""))  # fmt: skip
            lines += [f"  - FP {r['review_id']} {r['says']}: label {r['label']}, read {r[c]}" for r in fps] + detail
    no_evidence = [r for r in evaluation if r["label"] == "No evidence found"]
    lines += ["", "## Where nobody found evidence", "",
              f"- {len(no_evidence)} evaluation rows are labelled no evidence found: neither the reviewer nor the rules "
              "found a statement in MedlinePlus. Another source, not better reading, is what these need (E2E1g3d).",
              "- Coverage over all 376, rules-2 with approved other names: "
              + ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in context["coverage"].most_common()), ""]  # fmt: skip
    for name in ("owner supplement", "regression"):
        lines += [f"## The {name} rows (not in the scores)", "",
                  "| Row | Relationship | Label | " + " | ".join(CONFIGURATIONS) + " |", "|---|---|---|---|---|---|"]  # fmt: skip
        lines += [f"| {r['review_id']} | {r['says']} | {r['label']} | " + " | ".join(str(r[c]) for c in CONFIGURATIONS) + " |"
                  for r in rows if r["set"] == name]  # fmt: skip
        lines.append("")
    lines += ["## All 376 relationships, by configuration", "", "| Configuration | " + " | ".join(s.replace("_", " ") for s in STATUSES)
              + " | Evidence coverage |", "|---|" + "---|" * (len(STATUSES) + 1)]  # fmt: skip
    for c in CONFIGURATIONS:
        found = context["statuses"][c]
        seen = sum(found.values())
        share = (seen - found["no_evidence_found"]) / seen if seen else None
        lines.append(f"| {c} | " + " | ".join(str(found[s]) for s in STATUSES) + f" | {_pct(share)} of {seen} |")
    lines += ["", "Outside the frozen 133 (rules-2 with approved other names): "
              + ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in sorted(context["outside"].items())), "",
              SECOND_EVALUATION]  # fmt: skip
    return "\n".join(lines)


SECOND_EVALUATION = """## A second, independent evaluation: the method proposed (not implemented)

Proposed for the owner's decision before anything is built (E179):

1. **Freeze first.** The extraction is frozen at the commit that writes this report: the method `medlineplus-rules-2`,
   the MedlinePlus file of 2026-12-19 by its SHA-256, and the approved other names by their fingerprint. No rule
   changes until the second labels are back and measured.
2. **What can be independent.** The author has read the readings of all 376 relationships, so none of them is unseen
   by the author. Independence can come from the labeller and from new material:
   - a labeller with no exposure to any reading or label: a person (the owner, or the clinician for the clinical
     questions), working from a blinded file like the first;
   - relationships no one has read: newly proposed pairs (for example MONDO pairs through the loose links left out in
     E174, or pairs from another vocabulary), or the same 376 read in a new authoritative source (E2E1g3d).
3. **What to draw.** All 5 rules-2 positive readings outside the frozen 133, as a supplementary set (they carry most of
   what can be learnt about precision outside the sample, but the author has seen them, which the report will state);
   a random draw from the 238 remaining relationships without evidence, sized for false negatives (about 100 to bound a
   rare miss rate usefully); and, if new pairs are proposed, a random draw of them before any is read.
4. **Freezing and measuring** as here: the seed and the file recorded before labelling, the labels frozen on arrival,
   both frozen readings measured on the same labels, the stratum weights from the draw.
5. **Separately and mandatory before any patient-facing use:** a clinical validation by a qualified clinician.
"""


def main() -> int:
    from feeltriva_api.db import Database
    from feeltriva_api.settings import get_settings

    from .medlineplus_audit import CONFIGURATIONS

    parser = argparse.ArgumentParser(prog="feeltriva_ingestion.medlineplus_measure")
    parser.add_argument("--report", type=Path, help="write the measurement in Markdown here")
    args = parser.parse_args()
    settings = get_settings()
    db = Database(settings.migration_database_url or settings.database_url)
    try:
        rows, key, context = load(db)
        check(rows, context)
    except (FrozenFileChanged, IncompleteMeasurement) as error:
        print(error)
        return 1
    evaluation = [r for r in rows if r["set"] == "evaluation"]
    for task in TASKS:
        for c in CONFIGURATIONS:
            s = scores(evaluation, task, c)
            print(f"{task} | {c}: precision {_pct(s['precision'])} of {s['said']}, recall {_pct(s['recall'])} of "
                  f"{s['true']}, F1 {_pct(s['f1'])} (scored {s['n']}; TP {s['tp']:.0f}, FP {s['fp']:.0f}, FN {s['fn']:.0f})")  # fmt: skip
    if args.report:
        args.report.write_text(report(rows, key, context), encoding="utf-8")
        print(f"written: {args.report}")
    print("nothing was sent and nothing was changed")
    return 0


PINNED: dict[str, Any] = {  # E180: the setting the measurement of E179 was made with, so that it never moves
    "source_file": "mplus_topics_compressed_2026-12-19.zip",
    "source_sha256": "4b69ce9fea96fb8e070e2585ac9c65fabaf95cfb8028f5806a743a80557af867",
    "mapping_release": "mapping-lexical-0.r2",
    "mapping_sha256": "0a45da267c8e4ab8ebabc2b459edd01717b355809c45b75b850ba597c1abb8f5",
    "methods": ("medlineplus-rules-1", "medlineplus-rules-2"),
    "aliases": {"ali_b03487fc5905bfbea9b6": "acute HIV infection"},  # the other names of configuration 3
}


def pinned(
    db: Any, pin: dict[str, Any], cache: Path | None = None
) -> tuple[dict[str, list[str]], list[Any], dict[str, list[str]]]:
    """The conditions' names from the pinned mapping release with the pinned other names, the pinned MedlinePlus
    file's topics, and those other names by condition: whatever was downloaded, published or decided since. Stops
    when one of them is missing or not what was pinned."""
    from feeltriva_api import publishing
    from feeltriva_api.models import ConditionAlias, PublishedMapping

    from .medlineplus_evidence import Fetcher, read_topics

    path = (cache or Fetcher(online=False).cache) / pin["source_file"]
    if not path.exists():
        raise FrozenFileChanged(f"{path} is missing: the pinned source file is needed to measure again")
    frozen(path, pin["source_sha256"])
    with db.transaction(None, role="migration") as tx:
        mapping = tx.get(PublishedMapping, pin["mapping_release"])
        if (
            mapping is None
            or mapping.sha256 != pin["mapping_sha256"]
            or publishing.digest(mapping.content) != mapping.sha256
        ):
            raise FrozenFileChanged(f"the mapping release {pin['mapping_release']} is missing or not the one pinned")
        names = {d["disease_id"]: [d["preferred_name"], *(d.get("synonyms") or []), *(d.get("merged_labels") or [])]
                 for d in mapping.content["diseases"]}  # fmt: skip
        aliases: dict[str, list[str]] = {}
        for alias_id, text in pin["aliases"].items():
            row = tx.get(ConditionAlias, alias_id)
            if row is None or row.alias != text:
                raise FrozenFileChanged(f"the other name {alias_id} is missing or not the one pinned")
            aliases.setdefault(row.disease_id, []).append(row.alias)  # as pinned, whatever its decision now
    for disease, other in aliases.items():
        names.setdefault(disease, []).extend(other)
    return names, read_topics(path)[1], aliases


class IncompleteMeasurement(RuntimeError):
    pass


def check(rows: list[dict[str, Any]], context: dict[str, Any]) -> None:
    """E181: every reference row has a stored reading in each configuration, and re-reading it in memory with that
    configuration's rules and names gives that reading again; E183: so has every relationship of the catalogue the
    report counts; otherwise nothing is measured and the rows are named."""
    from .medlineplus_audit import CONFIGURATIONS

    topics, aliases = context["topics"], context["aliases"]
    longer = frozenset(_norm(n) for t in topics for n in (t.title, *t.also_called))
    plain = {d: [n for n in ns if n not in aliases.get(d, [])] for d, ns in context["names"].items()}
    setting = dict(zip(CONFIGURATIONS, ((tables_without(*RULES_TWO), plain), (tables_without(), plain),
                                        (tables_without(), context["names"])), strict=True))  # fmt: skip
    problems = [f"{rid} (of the {len(context['catalogue'])} relationships) {c}: no stored reading"
                for rid, (_, found) in sorted(context["catalogue"].items()) for c in CONFIGURATIONS if found[c] is None]  # fmt: skip
    for r in rows:
        for c, (tables, names) in setting.items():
            where = f"{r['review_id']} ({r['relationship_id']}) {c}"
            if r[c] is None:
                problems.append(f"{where}: no stored reading")
                continue
            again = classify(r["relation"], names[r["left_id"]], names[r["right_id"]], topics, longer, tables)["status"]
            if again != r[c]:
                problems.append(f"{where}: stored {r[c]}, re-read {again}")
    if problems:
        raise IncompleteMeasurement(
            f"nothing is measured: {len(problems)} reading(s) missing or not reproduced\n" + "\n".join(problems)
        )


def in_catalogue(
    found: dict[str, tuple[Any, Any]], path: Path = CATALOGUE, sha256: str = CATALOGUE_SHA256
) -> dict[str, tuple[Any, Any]]:
    """E184: the relationships of the frozen catalogue, each as it was frozen (direction, type, conditions); one
    missing or changed stops the measurement, and a relationship added since is left out."""
    frozen_rows = json.loads(frozen(path, sha256))["relationships"]
    problems = []
    for f in frozen_rows:
        r = found.get(f["relationship_id"], (None, None))[0]
        if r is None:
            problems.append(f"{f['relationship_id']}: a relationship of the frozen catalogue is missing")
        elif (r.left_id, r.relation, r.right_id) != (f["left_id"], f["relation"], f["right_id"]):
            problems.append(f"{f['relationship_id']}: changed since it was frozen ({f['left_id']} {f['relation']} "
                            f"{f['right_id']} → {r.left_id} {r.relation} {r.right_id})")  # fmt: skip
    if problems:
        raise IncompleteMeasurement(f"nothing is measured: the frozen catalogue of {len(frozen_rows)} relationships "
                                    "does not hold\n" + "\n".join(problems))  # fmt: skip
    return {f["relationship_id"]: found[f["relationship_id"]] for f in frozen_rows}


if __name__ == "__main__":
    raise SystemExit(main())
