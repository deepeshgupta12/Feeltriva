"""E2E1g4 (the owner's decisions E194 (3) and of 2026-12-28): descriptions of conditions prepared from the MedlinePlus file
already held, for a person to review. Nothing is approved, served or stored in the database, and nothing is sent.

For each condition of the coverage audit (its name, its other names and the names its sources give it), the MedlinePlus
health topics whose title or "also called" is one of those names are found (`names_of`, as for the relationship evidence).
One topic: the opening paragraph of its summary is proposed, with the topic, its page, the file, its date and checksum, and
MedlinePlus's attribution. Several topics: no text is chosen; the topics are listed for the reviewer. None: no row. Every
row is pending: whether the match is right and whether the text is fit to show a person are a reviewer's to say.

    uv run python -m feeltriva_ingestion.medlineplus_descriptions [--audit PATH] [--out PATH] [--review PATH]
        [--new-version LABEL]

The rows hold MedlinePlus's text and are written outside Git (`data/derived/medlineplus/descriptions/`).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import shutil
from collections import Counter
from pathlib import Path
from typing import Any

from .medlineplus_evidence import ATTRIBUTION, CACHE, Sentence, Topic, names_of, read_topics

AUDIT = CACHE.parents[0] / "coverage_audit" / "conditions.csv"
OUT = CACHE / "descriptions" / "proposals.csv"
REVIEW = ("Match is right (yes/no)", "Fit to show a person (yes/no)", "Reviewer", "Date", "Note")


def _opening(topic: Topic) -> str:
    """The summary's first paragraph before any heading, or its first paragraph when it opens with a heading."""
    first = [s for s in topic.sentences if not s.section] or list(topic.sentences)
    return " ".join(s.text for s in first if s.paragraph == first[0].paragraph) if first else ""


def prepare(conditions: list[dict[str, str]], path: Path) -> list[dict[str, str]]:
    date, topics = read_topics(path)
    checksum = hashlib.sha256(path.read_bytes()).hexdigest()
    out = []
    for row in conditions:
        own = [row["Condition"], *row.get("Other names", "").split(" | ")]
        own += [n.split(": ", 1)[-1] for n in row.get("Names in the sources", "").split(" | ") if n]
        _, found, _near = names_of([n for n in own if n], topics)
        if not found:
            continue
        one = found[0] if len(found) == 1 else None
        text = _opening(one) if one else ""
        out.append({
            "Condition ID": row["Condition ID"], "Condition": row["Condition"],
            "Shown now": "yes" if row.get("Possible explanation") == "yes" else "no", "Why not shown": row.get("Why not", ""),
            "Topic": " | ".join(t.title for t in found), "Topic page": " | ".join(t.url for t in found),
            "Proposed description": text,
            "Why no text": "" if text else ("several topics match: the reviewer chooses" if not one else "no summary"),
            "File": path.name, "File date": date, "File SHA-256": checksum, "Attribution": ATTRIBUTION,
            "Status": "pending", "Match confirmed by": "", **dict.fromkeys(REVIEW, ""),
        })  # fmt: skip
    return out


def write(rows: list[dict[str, Any]], out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8-sig", newline="") as f:  # with a BOM, so a spreadsheet reads it right
        # every column of every row (a first row without review columns would make the later rows fail, E209)
        writer = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for r in rows for k in r)) or ["Condition ID"])
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--audit", type=Path, default=AUDIT, help="the coverage audit's rows (feeltriva_api.coverage_audit)"
    )
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--review", type=Path, help="the owner's source review (JSON) to merge into the sheet (E208)")
    parser.add_argument("--new-version", metavar="LABEL", help="write over a sheet already there, kept in history/")
    args = parser.parse_args()
    files = sorted(CACHE.glob("mplus_topics_compressed_*.zip"))
    if not files or not args.audit.exists():
        raise SystemExit("needs the MedlinePlus file in data/derived/medlineplus/ and the coverage audit's rows")
    conditions = list(csv.DictReader(args.audit.open(encoding="utf-8-sig")))
    rows = prepare(conditions, files[-1])
    if args.review:
        review = json.loads(args.review.read_text(encoding="utf-8")).get("rows") or []
        previous = list(csv.DictReader(args.out.open(encoding="utf-8-sig"))) if args.out.exists() else []
        check_review(rows, review, previous)  # before any file is changed
        rows = apply_review(rows, review, files[-1])
        print("review merged:", dict(Counter(r.get("Review action", "not reviewed") for r in rows)),
              "how chosen:", dict(Counter(r.get("Text: how chosen", "").split(":")[0] for r in rows)))  # fmt: skip
    merging = args.review is not None
    kept = replace_sheet(rows, args.out, args.new_version, merging=merging, reviewed=merging)
    if kept:
        print(f"the previous sheet is kept, read-only, at {kept}, with its SHA-256 beside it")
    count = Counter((r["Why not shown"] or "shown now", " | " not in r["Topic"]) for r in rows)
    print(f"{files[-1].name}: {len(rows)} of {len(conditions)} conditions match a topic by one of their names")
    for group, n in sorted(Counter(r.get("Why not") or "shown now" for r in conditions).items()):
        print(
            f"    {group} ({n}): one topic (a text proposed) {count[(group, True)]}, several topics {count[(group, False)]}"
        )
    print(f"written to {args.out}: every row pending; nothing approved, stored, served or sent")
    return 0


def _blocks(topic: Topic) -> dict[int, list[Sentence]]:
    """The summary's paragraphs and list items by number (from 1, headings not counted), as the owner's review counts them."""
    blocks: dict[int, list[Sentence]] = {}
    for sentence in topic.sentences:
        blocks.setdefault(sentence.paragraph, []).append(sentence)
    return blocks


def _with_list(blocks: dict[int, list[Sentence]], number: int) -> str:
    """A block in the file's words; when it ends in a colon, followed by the list it leads into."""
    text = " ".join(s.text for s in blocks[number])
    if text.endswith(":"):
        items = [n for n in blocks if n > number and blocks[n][0].lead == blocks[number][-1].text]
        text += "".join("\n- " + " ".join(s.text for s in blocks[n]) for n in items)
    return text


def apply_review(rows: list[dict[str, str]], review: list[dict[str, Any]], path: Path) -> list[dict[str, str]]:
    """E208: the owner's AI-assisted source review of 2026-12-29 merged into the sheet, each row still pending. The text
    put to the reviewer is the file's own words: a later passage the review points to, when that block of the file says
    the same words; otherwise the opening, given the list it leads into when it ends in a colon; none for a held row."""
    _, topics = read_topics(path)
    by_title = {t.title: t for t in topics}
    of = {r["condition_id"]: r for r in review if r["code"].startswith("M")}
    out = []
    for row in rows:
        found, topic = of.get(row["Condition ID"]), by_title.get(row["Topic"])
        if found is None or topic is None:
            out.append(row)
            continue
        blocks = _blocks(topic)
        opening = (
            min(n for n, b in blocks.items() if not b[0].section)
            if any(not b[0].section for b in blocks.values())
            else min(blocks)
        )
        text, how = _with_list(blocks, opening), "the opening, in the file's words"
        pointer = found.get("next_block")
        if found["action"] == "Hold":
            text, how = "", "held by the review: no text until its question is settled"
        elif pointer:
            words = " ".join(" ".join(s.text for s in blocks.get(pointer, [])).split())
            if words and words == " ".join(found["passage_to_check"].split()):
                text, how = (
                    _with_list(blocks, pointer),
                    f"block {pointer} the review points to, the same words as the file",
                )
            else:
                how = f"the opening: block {pointer} the review points to differs from the file"
        out.append({**row, "Review code": found["code"], "Review action": found["action"],
                    "Topic fit": found["topic_fit"], "Review reason": found["reason"],
                    "Review flags": " | ".join(found["flags"]), "Text for review": text, "Text: how chosen": how,
                    "Status": "pending"})  # fmt: skip
    return out


def keep_history(out: Path, version: str | None, merging: bool) -> Path | None:
    """The owner's audit of 006e065: a sheet already there is written over only for a new version named outright, and is
    then kept, read-only, in history/ beside it; a sheet holding the merged review is not replaced by one without it. The
    path the old sheet was kept at, or None when there was none."""
    kept = _history_path(out, version, merging)
    if kept is not None:
        _keep(out, kept)
    return kept


def _history_path(out: Path, version: str | None, merging: bool) -> Path | None:
    """Where the sheet in place would be kept, after the checks of `keep_history`; changes nothing."""
    if not out.exists():
        return None
    if version is None:
        raise SystemExit(f"{out} is already there (a person's work may be in it): give --new-version LABEL to write a new "
                         "one; the old one is kept in history/")  # fmt: skip
    with out.open(encoding="utf-8-sig") as f:
        if "Review action" in (csv.DictReader(f).fieldnames or []) and not merging:
            raise SystemExit(
                f"{out} holds the merged source review: write the new version with --review, or it is lost"
            )
    kept = out.parent / "history" / f"{out.stem}.{version}{out.suffix}"
    if kept.exists():
        raise SystemExit(f"{kept.name} is already in history: choose another --new-version")
    return kept


def _keep(out: Path, kept: Path) -> None:
    """The sheet in place copied, read-only, to history/ with its SHA-256 beside it (E209: copied, never moved, so that
    the active sheet is never missing)."""
    kept.parent.mkdir(exist_ok=True)
    shutil.copyfile(out, kept)
    checksum = kept.with_name(kept.name + ".sha256")
    checksum.write_text(f"{hashlib.sha256(kept.read_bytes()).hexdigest()}  {kept.name}\n", encoding="utf-8")
    for path in (kept, checksum):
        path.chmod(0o444)


ACTIONS = frozenset({"Candidate", "Edit", "Reselect", "Hold"})


def check_review(rows: list[dict[str, str]], review: list[dict[str, Any]], previous: list[dict[str, str]]) -> None:
    """The owner's audit of cc8b383: a review is refused whole, before any file is changed, when it has no MedlinePlus
    rows; names a condition twice or one not on the sheet; gives a malformed code, an unknown action or another topic than
    the sheet's; leaves a row of the sheet without a decision; or would lose a decision of the sheet in place (the Holds
    among them). A decision the reviewer changed is a new review, and accepted."""
    mine = [r for r in review if str(r.get("code", "")).startswith("M")]
    if not mine:
        raise SystemExit("the review is refused, nothing was changed: it has no MedlinePlus rows")
    sheet = {r["Condition ID"]: r for r in rows}
    seen = Counter(r.get("condition_id") for r in mine)
    found: dict[str, list[str]] = {}

    def note(kind: str, what: Any) -> None:
        found.setdefault(kind, []).append(str(what))

    for r in mine:
        own = sheet.get(r.get("condition_id", ""))
        if not re.fullmatch(r"M\d{3}", str(r["code"])):
            note("not a MedlinePlus code", r["code"])
        if r.get("action") not in ACTIONS:
            note("unknown action", r.get("action"))
        if own is None:
            note("not on the sheet", r.get("condition_id"))
        elif (r.get("source"), r.get("url")) != (own["Topic"], own["Topic page"]):
            note("another topic than the sheet", r["condition_id"])
    for d, n in seen.items():
        if n > 1:
            note("twice", d)
    for code, n in Counter(r.get("code") for r in mine).items():
        if n > 1:
            note("a code given twice", code)
    # E210 (the owner's audit of f6964ce): a code names the same condition while its topic is unchanged
    given = {r.get("condition_id"): r.get("code") for r in mine}
    for r in previous:
        own = sheet.get(r["Condition ID"])
        same_topic = own is not None and own["Topic"] == r.get("Topic")
        if r.get("Review code") and same_topic and given.get(r["Condition ID"], r["Review code"]) != r["Review code"]:
            note("another code than the sheet in place", f"{r['Condition ID']} ({r['Review code']})")
    for d in sheet:
        if d not in seen:
            note("no decision for", d)
    for r in previous:
        if r.get("Review action") and r["Condition ID"] not in seen:
            note("a decision of the sheet in place would be lost", f"{r['Condition ID']} ({r['Review action']})")
    if found:
        said = "; ".join(f"{kind}: {', '.join(sorted(set(v))[:5])}" + (" ..." if len(set(v)) > 5 else "")
                         for kind, v in found.items())  # fmt: skip
        raise SystemExit(f"the review is refused, nothing was changed: {said}")


def replace_sheet(
    rows: list[dict[str, Any]], out: Path, version: str | None, merging: bool, reviewed: bool
) -> Path | None:
    """The sheet written to a temporary file beside it, read back and checked whole (every row, and with a review every
    row's decision), the sheet in place kept in history/ with its checksum, then the new one put in place in one step
    (`os.replace`). An interruption or a failed check leaves the sheet in place and its history as they were."""
    kept = _history_path(out, version, merging)
    temporary = out.with_name(out.name + ".tmp")
    try:
        write(rows, temporary)
        written = list(csv.DictReader(temporary.open(encoding="utf-8-sig")))
        if [r["Condition ID"] for r in written] != [r["Condition ID"] for r in rows]:
            raise SystemExit("the sheet written does not hold every row: nothing was changed")
        columns = list(dict.fromkeys(k for r in rows for k in r))
        intended = [{k: "" if r.get(k) is None else str(r[k]) for k in columns} for r in rows]
        differ = [
            w["Condition ID"] for w, i in zip(written, intended, strict=True) if {k: w.get(k) for k in columns} != i
        ]
        if differ:
            raise SystemExit(
                f"the sheet written differs from the rows intended: {', '.join(differ[:5])}; nothing was changed"
            )
        missing = [r["Condition ID"] for r in written if reviewed and not r.get("Review action")]
        if missing:
            raise SystemExit(f"rows without a review decision: {', '.join(missing[:5])}; nothing was changed")
        if kept is not None:
            _keep(out, kept)
        os.replace(temporary, out)
    finally:
        temporary.unlink(missing_ok=True)
    return kept


if __name__ == "__main__":
    raise SystemExit(main())
