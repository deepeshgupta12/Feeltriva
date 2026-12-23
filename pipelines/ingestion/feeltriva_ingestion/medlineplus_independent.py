"""The independent labels received, checked and kept, then measured (E2E1g3d2c2, decision E187). Offline: nothing is
sent and nothing in the database is changed.

    uv run python -m feeltriva_ingestion.medlineplus_independent receive --role primary PATH
    uv run python -m feeltriva_ingestion.medlineplus_independent measure --report PATH

`receive` keeps every file a reviewer sends, byte for byte and read-only, in `submissions/`, and records it in
`submissions.jsonl`, accepted or not, with the reasons. A file is accepted only when it holds every row of the frozen
sheet once and nothing else, with the columns the reviewer does not fill unchanged; one of the six labels on every row;
a passage and its page where the label rests on one, and none where no evidence was found; pages of the MedlinePlus
file; and the reviewer and the date filled in. The first accepted file of each reviewer is frozen: a later one is kept
and refused.

`measure` reads the accepted primary labels (and the secondary ones, for agreement only) against the frozen key. It
reports each population apart and every rules version: unweighted, and weighted by the draw with 95 % intervals; a
precision or recall with fewer than 10 cases behind it is unavailable, and F1 needs both. It also reports the confusion
matrices, the passages (complete quotation, partial overlap, page and stance), every error, and the two reviewers'
agreement. No reviewer's name is written into the report.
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
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from .medlineplus_evaluation import CONFIGS, OUT, SOURCE_TEXT

PACKAGES_SHA256 = "064f19adf3c2748f289451a23156e178d90bd84ad10c94639a91d687f1c9b81c"  # packages/checksums.json, written by `package` (E186)
FILLED = ("Your label", "The passage your label rests on", "Its page", "Notes", "Reviewer", "Reviewed on")
RESTS_ON_A_PASSAGE = ("Directly supported", "Partially supported", "Contradicted", "Ambiguous")
PAGE = re.compile(r"https?://[^\s|]+")
POPULATIONS = ("existing", "MONDO batch", "HPO hierarchy", "HPO shared term")  # E190: HPO's two groups apart
REVIEWS = {"main": ("packages", "blinded_{role}_review_2026-12-19.csv"),
           "hpo": ("packages_hpo", "blinded_{role}_review_hpo_2026-12-19.csv")}  # fmt: skip


def _cell(value: str | None) -> str:
    return (value or "").replace("\r\n", "\n")


def pages_of(text: str) -> dict[str, str]:
    """Each page of the MedlinePlus text by its address: a page opens with its title and address, and two empty lines
    separate the pages."""
    found = {}
    for page in text.split("\n\n\n"):
        opening = re.match(r"^.* \((https?://\S+)\)$", page.split("\n", 1)[0])
        if opening:
            found[opening.group(1)] = page
    return found


def _words(text: str) -> str:
    return " " + " ".join(re.findall(r"\w+", text.lower())) + " "


def on_page(quote: str, page: str) -> bool:
    """Whether a quotation is on a page word for word: case, spaces, line ends, punctuation and list marks set aside;
    a list item may follow the line that leads its list, as the instructions ask it to be copied (E189)."""
    wanted = _words(quote)
    if not wanted.strip():
        return False
    if wanted in _words(page):
        return True
    lead = ""
    for line in page.split("\n"):
        if not line.startswith("  - "):
            lead = line
        elif wanted in _words(f"{lead} {line}"):
            return True
    return False


def addresses(cell: str) -> list[str]:
    return [u.rstrip(".,;)") for u in PAGE.findall(cell or "")]


def _filled(row: dict[str, str], pages: dict[str, str]) -> list[str]:
    from .medlineplus_measure import LABEL_WORDS
    from .medlineplus_measure_three import parts

    label, passage, page, notes = (_cell(row[c]).strip() for c in FILLED[:4])
    out = [] if label in LABEL_WORDS else [f"the label {label!r} is not one of the six"]
    quotes, where = parts(passage), parts(page)
    if label == "No evidence found":
        if passage or page:
            out.append("No evidence found has no passage and no page (say in Notes where you looked)")
        elif not notes:
            out.append("No evidence found needs Notes saying where you looked")
    elif label in RESTS_ON_A_PASSAGE and not (quotes and where):
        out.append("a passage and its page are needed with this label")
    elif len(quotes) != len(where):
        out.append(f"{len(quotes)} passage{'s' * (len(quotes) != 1)} and {len(where)} page{'s' * (len(where) != 1)}: "
                   "give one page for each passage, separated by ||")  # fmt: skip
    else:
        for n, (quote, cell) in enumerate(zip(quotes, where, strict=True), 1):
            found = addresses(cell)
            if len(found) != 1:
                out.append(f"page {n} is not one page address")
            elif found[0] not in pages:
                out.append(f"{found[0]} is not a page of the MedlinePlus file")
            elif not on_page(quote, pages[found[0]]):
                out.append(f"passage {n} is not on {found[0]} (compared word for word)")
    if label == "Unable to determine" and not notes:
        out.append("Unable to determine needs Notes saying why")
    if label == "Ambiguous" and not notes:
        out.append("Ambiguous needs Notes saying how the passages can be read or which page says what")
    if not _cell(row["Reviewer"]).strip():
        out.append("Reviewer is empty")
    try:
        date.fromisoformat(_cell(row["Reviewed on"]).strip())
    except ValueError:
        out.append("Reviewed on is not a date written as 2026-12-30")
    return out


def check(sent: bytes, sheet: bytes, pages: dict[str, str]) -> tuple[dict[str, dict[str, str]], list[str]]:
    """A returned sheet's rows by review ID, and every reason it cannot be accepted."""
    try:
        text = sent.decode("utf-8-sig")
    except UnicodeDecodeError:
        return {}, ["the file is not UTF-8 text"]
    reference = list(csv.DictReader(io.StringIO(sheet.decode("utf-8-sig"))))
    header = list(reference[0])
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames != header:
        return {}, [f"the columns are not the sheet's: {reader.fieldnames}"]
    expected = {r["Review ID"]: r for r in reference}
    rows: dict[str, dict[str, str]] = {}
    problems = []
    for row in reader:
        rid = row["Review ID"]
        if None in row:
            problems.append(f"{rid}: more cells than columns")
        elif rid in rows:
            problems.append(f"{rid}: the row appears more than once")
        elif rid not in expected:
            problems.append(f"{rid or '(no ID)'}: not a row of the sheet")
        else:
            rows[rid] = row
            changed = [c for c in header if c not in FILLED and _cell(row[c]) != _cell(expected[rid][c])]
            problems += [f"{rid}: changed: {', '.join(changed)}"] if changed else []
            problems += [f"{rid}: {p}" for p in _filled(row, pages)]
    problems += [f"{rid}: missing" for rid in expected if rid not in rows]
    if set(rows) == set(expected) and list(rows) != list(expected):
        problems.append("the rows are not in the sheet's order")
    return rows, problems


def _package(role: str, out: Path, packages_sha256: str, review: str = "main") -> tuple[bytes, str]:
    """The role's frozen sheet and MedlinePlus text of a review, each checked against its packages' checksums."""
    from .medlineplus_measure import frozen

    folder_name, pattern = REVIEWS[review]
    sums = json.loads(frozen(out / folder_name / "checksums.json", packages_sha256))
    sheet = pattern.format(role=role)
    folder = out / folder_name / role
    return (frozen(folder / sheet, sums[f"{role}/{sheet}"]),
            frozen(folder / SOURCE_TEXT, sums[f"{role}/{SOURCE_TEXT}"]).decode())  # fmt: skip


def receive(
    role: str, path: Path, out: Path = OUT, packages_sha256: str | None = None, review: str = "main"
) -> dict[str, Any]:
    """Keep the file as it arrived, check it against the review's sheet (the first, or HPO's), and record the outcome."""
    from .medlineplus_evaluation_hpo import PACKAGES_SHA256 as HPO_PACKAGES_SHA256

    pin = packages_sha256 or (PACKAGES_SHA256 if review == "main" else HPO_PACKAGES_SHA256)
    sheet, text = _package(role, out, pin, review)
    sent = path.read_bytes()
    sha = hashlib.sha256(sent).hexdigest()
    kept = out / "submissions" / f"{role}_{sha[:16]}.csv"
    kept.parent.mkdir(parents=True, exist_ok=True)
    if not kept.exists():
        kept.write_bytes(sent)
        kept.chmod(0o444)
    _, problems = check(sent, sheet, pages_of(text))
    if not problems and accepted(role, out, review) is not None:
        problems = [f"a file of the {role} reviewer is already accepted and frozen"]
    record = {"role": role, "review": review, "file": kept.name, "sha256": sha, "sent_as": path.name,
              "received_at": datetime.now(UTC).isoformat(), "accepted": not problems, "problems": problems}  # fmt: skip
    with (out / "submissions" / "submissions.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, sort_keys=True) + "\n")
    return record


def accepted(role: str, out: Path = OUT, review: str = "main") -> dict[str, dict[str, str]] | None:
    """The role's accepted labels of a review by review ID, read from the kept file after its checksum; None if none."""
    from .medlineplus_measure import frozen

    log = out / "submissions" / "submissions.jsonl"
    records = [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []
    first = next(
        (r for r in records if r["role"] == role and r.get("review", "main") == review and r["accepted"]), None
    )
    if first is None:
        return None
    data = frozen(out / "submissions" / first["file"], first["sha256"])
    return {r["Review ID"]: r for r in csv.DictReader(io.StringIO(data.decode("utf-8-sig")))}


def kappa(a: list[Any], b: list[Any]) -> float | None:
    """Cohen's kappa of two reviewers' labels on the same rows; None when chance agreement is complete."""
    n = len(a)
    if not n:
        return None
    seen = sum(x == y for x, y in zip(a, b, strict=True)) / n
    ca, cb = Counter(a), Counter(b)
    chance = sum(ca[k] * cb[k] for k in ca) / (n * n)
    return None if chance == 1 else (seen - chance) / (1 - chance)


def joined(key_rows: list[dict[str, Any]], primary: dict[str, dict[str, str]]) -> list[dict[str, Any]]:
    """One row per drawn relationship: the primary label, its passages and pages, the draw, the four readings."""
    return [{"review_id": k["review_id"], "population": k["population"], "stratum": k["stratum"],
             "probability": k["probability"], "relation": k["relation"],
             "says": primary[k["review_id"]]["The proposal reads"],
             "label": primary[k["review_id"]]["Your label"].strip(),
             "passages": _cell(primary[k["review_id"]]["The passage your label rests on"]),
             "pages": _cell(primary[k["review_id"]]["Its page"]), **k["readings"]}
            for k in key_rows]  # fmt: skip


def _measures(rows: list[dict[str, Any]], weights: dict[str, float]) -> list[str]:
    from .medlineplus_measure import TASKS, _pct, scores

    lines = ["Intervals: 95 %, a stratified bootstrap of the sampled strata; a stratum reviewed in full (inclusion "
             "probability 1) is held fixed, and a population reviewed in full is a census, with no sampling interval "
             "(E191).", "", "| Version | Task | Precision (said) | Recall (true) | F1 | Weighted precision (95 %) | Weighted recall "
             "(95 %) | Weighted F1 (95 %) |", "|---|---|---|---|---|---|---|---|"]  # fmt: skip
    census = all(r["probability"] == 1.0 for r in rows)
    for c in CONFIGS:
        for task in TASKS:
            s, w = scores(rows, task, c), scores(rows, task, c, weights)
            cell = {}
            for m in ("precision", "recall", "f1"):
                ci = _interval(rows, task, c, weights, m) if w[m] is not None else None
                cell[m] = _pct(w[m]) + (
                    f" ({_pct(ci[0])} – {_pct(ci[1])})" if ci else " (census)" if census and w[m] is not None else ""
                )
            lines.append(f"| {c} | {task} | {_pct(s['precision'])} ({s['said']}) | {_pct(s['recall'])} ({s['true']}) | "
                         f"{_pct(s['f1'])} | {cell['precision']} | {cell['recall']} | {cell['f1']} |")  # fmt: skip
    return lines


def _confusion(rows: list[dict[str, Any]], config: str) -> list[str]:
    from .medlineplus_evidence import STATUSES
    from .medlineplus_measure import LABEL_WORDS, confusion

    lines = [f"{config} (labels down, readings across):", "",
             "| Label | " + " | ".join(s.replace("_", " ") for s in STATUSES) + " |",
             "|---|" + "---|" * len(STATUSES)]  # fmt: skip
    lines += [f"| {label} | " + " | ".join(map(str, counts)) + " |"
              for label, counts in zip(LABEL_WORDS, confusion(rows, config), strict=True)]  # fmt: skip
    return [*lines, ""]


def _passages(rows: list[dict[str, Any]], cited: dict[str, dict[str, list[dict[str, Any]]]]) -> list[str]:
    from .medlineplus_measure_three import EXPECTED, PASSAGE_COLUMNS, agreement

    stated = [r for r in rows if r["label"] in EXPECTED]
    lines = [f"Rows labelled directly or partially supported or contradicted: {len(stated)}.", "",
             "| Version | " + " | ".join(PASSAGE_COLUMNS) + " | Of |", "|---|" + "---|" * (len(PASSAGE_COLUMNS) + 1)]  # fmt: skip
    for c in CONFIGS:
        found = Counter(k for r in stated for k, v in
                        agreement(r["passages"], r["pages"], r["label"], cited[r["review_id"]][c]).items() if v)  # fmt: skip
        lines.append(f"| {c} | " + " | ".join(str(found[k]) for k in PASSAGE_COLUMNS) + f" | {len(stated)} |")
    return [*lines, ""]


def _errors(rows: list[dict[str, Any]]) -> list[str]:
    from .medlineplus_measure import OUT_OF_SCORES, TASKS

    lines = []
    for c in CONFIGS:
        for task, (labels, statuses) in TASKS.items():
            for r in rows:
                if r["label"] in OUT_OF_SCORES:
                    continue
                truth, said = r["label"] in labels, r[c] in statuses
                if truth != said:
                    lines.append(f"- {c}, {task}: {'FP' if said else 'FN'} {r['review_id']} {r['says']}: label "
                                 f"{r['label']}, read {r[c].replace('_', ' ')}")  # fmt: skip
    evidence = TASKS["evidence detection"]
    missed = Counter((c, r["relation"]) for c in CONFIGS for r in rows
                     if r["label"] in evidence[0] and r[c] not in evidence[1])  # fmt: skip
    table = ["", "Missed, by proposed relation (labelled with evidence, read without; E191):", "",
             "| Version | Proposed relation | Missed |", "|---|---|---|"]  # fmt: skip
    table += [f"| {c} | {rel.replace('_', ' ')} | {n} |" for (c, rel), n in sorted(missed.items())] or ["| — | — | 0 |"]
    return [*(lines or ["- none"]), *table]


def _agreement(rows: list[dict[str, Any]], secondary: dict[str, dict[str, str]]) -> list[str]:
    from .medlineplus_measure import OUT_OF_SCORES, TASKS

    evidence = TASKS["evidence detection"][0]
    lines = [
        "| Population | Rows | Same label | Kappa (six labels) | Rows both determinate | Kappa (evidence or not, on "
        "those rows) |",
        "|---|---|---|---|---|---|",
    ]  # E189: Ambiguous and Unable to determine are neither evidence nor its absence, so they are left out and counted
    disagreements = []
    for p in (*POPULATIONS, "both"):
        part = [r for r in rows if p in ("both", r["population"])]
        if not part:
            continue
        a = [r["label"] for r in part]
        b = [secondary[r["review_id"]]["Your label"].strip() for r in part]
        both = [(x, y) for x, y in zip(a, b, strict=True) if x not in OUT_OF_SCORES and y not in OUT_OF_SCORES]
        k6, k2 = kappa(a, b), kappa([x in evidence for x, _ in both], [y in evidence for _, y in both])
        lines.append(f"| {p} | {len(part)} | {sum(x == y for x, y in zip(a, b, strict=True))} | "
                     f"{'unavailable' if k6 is None else f'{k6:.2f}'} | {len(both)} of {len(part)} ({len(part) - len(both)} "
                     f"left out) | {'unavailable' if k2 is None else f'{k2:.2f}'} |")  # fmt: skip
        if p == "both":
            disagreements = [f"- {r['review_id']} {r['says']}: primary {x}, secondary {y}"
                             for r, x, y in zip(part, a, b, strict=True) if x != y]  # fmt: skip
    return [*lines, "", f"Rows the two labelled differently ({len(disagreements)}), for a person to settle beside the "
            "original labels, which stay as they are:", "", *(disagreements or ["- none"]), ""]  # fmt: skip


def evaluate(key_rows: list[dict[str, Any]], primary: dict[str, dict[str, str]],
             secondary: dict[str, dict[str, str]] | None, cited: dict[str, dict[str, list[dict[str, Any]]]]) -> list[str]:  # fmt: skip
    """The report's sections: each population apart, then the reviewers' agreement."""
    from .medlineplus_measure import LABEL_WORDS, OUT_OF_SCORES

    rows = joined(key_rows, primary)
    lines = []
    for p in POPULATIONS:
        part = [r for r in rows if r["population"] == p]
        if not part:
            continue
        weights = {r["stratum"]: 1 / r["probability"] for r in part}
        labels = Counter(r["label"] for r in part)
        lines += [f"## Population: {p}", "",
                  f"- Rows: {len(part)}; labels: " + ", ".join(f"{x} {labels[x]}" for x in LABEL_WORDS) + ".",
                  f"- Out of the scores ({', '.join(OUT_OF_SCORES)}): {sum(labels[x] for x in OUT_OF_SCORES)}.",
                  "- Strata and weights: " + "; ".join(f"{k} {w:.3f}" for k, w in sorted(weights.items())) + ".", "",
                  "### Precision, recall and F1", "", *_measures(part, weights), "", "### Confusion matrices", "",
                  *[x for c in CONFIGS for x in _confusion(part, c)], "### Passages", "", *_passages(part, cited),
                  "### Every error", "", *_errors(part), ""]  # fmt: skip
    if secondary is not None:
        both = [r for r in rows if r["review_id"] in secondary]  # rows the secondary reviewer has labelled
        lines += ["## The two reviewers' agreement", "", *_agreement(both, secondary)]
    return lines


def main() -> int:
    parser = argparse.ArgumentParser(prog="feeltriva_ingestion.medlineplus_independent")
    sub = parser.add_subparsers(dest="step", required=True)
    got = sub.add_parser("receive")
    got.add_argument("--role", choices=("primary", "secondary"), required=True)
    got.add_argument("--review", choices=tuple(REVIEWS), default="main", help="the first sheet, or HPO's (E190)")
    got.add_argument("path", type=Path)
    sub.add_parser("measure").add_argument("--report", type=Path)
    args = parser.parse_args()
    if args.step == "receive":
        record = receive(args.role, args.path, review=args.review)
        print(f"kept as {record['file']} (SHA-256 {record['sha256']}); "
              + ("accepted and frozen" if record["accepted"] else f"not accepted, {len(record['problems'])} reason(s):"))  # fmt: skip
        print("\n".join(record["problems"][:100]))
        return 0 if record["accepted"] else 1
    return measure_command(args.report)


def measure_command(report: Path | None) -> int:
    """The accepted labels against the frozen key, the batch's readings and the stored readings of the existing ones."""
    from feeltriva_api.db import Database
    from feeltriva_api.settings import get_settings

    from . import medlineplus_evaluation_hpo as hpo
    from .medlineplus_evaluation import BATCH, BATCH_SHA256, KEY_SHA256, existing
    from .medlineplus_measure import frozen

    primary = accepted("primary")
    if primary is None:
        print("no accepted primary labels: nothing is measured")
        return 1
    key = json.loads(frozen(OUT / "evaluation_key_2026-12-19.json", KEY_SHA256))
    batch = {c["candidate_id"]: c for c in json.loads(frozen(BATCH, BATCH_SHA256))["candidates"]}
    settings = get_settings()
    population, _ = existing(Database(settings.migration_database_url or settings.database_url))
    stored = {r["id"]: r for r in population}
    sources = {"existing": stored, "MONDO batch": batch}
    rows, note = key["rows"], "No HPO labels are accepted yet: the HPO populations are not measured."
    primary_hpo = accepted("primary", review="hpo")
    if primary_hpo is not None:  # E190: HPO's key and batch, each by its pinned checksum
        rows = rows + json.loads(frozen(hpo.KEY, hpo.KEY_SHA256))["rows"]
        candidates = {c["candidate_id"]: c for c in json.loads(frozen(hpo.BATCH, hpo.BATCH_SHA256))["candidates"]}
        sources |= dict.fromkeys(hpo.GROUPS, candidates)
        primary, note = {**primary, **primary_hpo}, "The HPO batch was not read; its pairs are Feeltriva's hypotheses."
    cited, problems = {}, []
    for k in rows:
        found = sources[k["population"]][k["id"]]["readings"]
        problems += [f"{k['review_id']} {c}: the key says {k['readings'][c]}, now {found[c]['status']}"
                     for c in CONFIGS if found[c]["status"] != k["readings"][c]]  # fmt: skip
        cited[k["review_id"]] = {c: found[c]["citations"] for c in CONFIGS}
    if problems:
        print("nothing is measured: readings not as frozen\n" + "\n".join(problems))
        return 1
    secondary = {**(accepted("secondary") or {}), **(accepted("secondary", review="hpo") or {})} or None
    lines = ["# The independent evaluation of the MedlinePlus evidence: measured (E2E1g3d2)", "",
             "> Written by `python -m feeltriva_ingestion.medlineplus_independent measure` (decision E187), on the "
             "accepted labels. An engineering evaluation of what a source states, not a clinical validation. The six "
             "positive readings of the existing population were read by the extractor's author (as readings, not "
             f"labels); the MONDO batch was not read. {note}", "",
             *evaluate(rows, primary, secondary, cited)]  # fmt: skip
    print("\n".join(lines))
    if report:
        report.write_text("\n".join(lines), encoding="utf-8")
        print(f"written: {report}")
    print("nothing was sent and nothing was changed")
    return 0


def _interval(rows: list[dict[str, Any]], task: str, config: str, weights: dict[str, float], measure: str
              ) -> tuple[float, float] | None:  # fmt: skip
    """E191: a 95 % interval by the stratified bootstrap of E181, the strata reviewed in full held fixed; None for a
    census (every stratum reviewed in full) or when fewer than 90 % of the draws give a value."""
    from .medlineplus_measure import DRAWS, SEED, scores

    fixed = [r for r in rows if r["probability"] == 1.0]
    strata: dict[str, list[dict[str, Any]]] = {}
    for r in rows:
        if r["probability"] < 1.0:
            strata.setdefault(r["stratum"], []).append(r)
    if not strata:
        return None
    rng = random.Random(SEED)
    found = []
    for _ in range(DRAWS):
        value = scores(fixed + [rng.choice(g) for g in strata.values() for _ in g], task, config, weights)[measure]
        if value is not None:
            found.append(value)
    if len(found) < DRAWS * 0.9:
        return None
    found.sort()
    return found[int(0.025 * len(found))], found[int(0.975 * len(found)) - 1]


if __name__ == "__main__":
    raise SystemExit(main())
