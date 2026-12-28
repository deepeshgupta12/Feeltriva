"""E2E1g4 (the owner's decisions E194 (3) and of 2026-12-28): descriptions of conditions prepared from the MedlinePlus file
already held, for a person to review. Nothing is approved, served or stored in the database, and nothing is sent.

For each condition of the coverage audit (its name, its other names and the names its sources give it), the MedlinePlus
health topics whose title or "also called" is one of those names are found (`names_of`, as for the relationship evidence).
One topic: the opening paragraph of its summary is proposed, with the topic, its page, the file, its date and checksum, and
MedlinePlus's attribution. Several topics: no text is chosen; the topics are listed for the reviewer. None: no row. Every
row is pending: whether the match is right and whether the text is fit to show a person are a reviewer's to say.

    uv run python -m feeltriva_ingestion.medlineplus_descriptions [--audit PATH] [--out PATH]

The rows hold MedlinePlus's text and are written outside Git (`data/derived/medlineplus/descriptions/`).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
from collections import Counter
from pathlib import Path
from typing import Any

from .medlineplus_evidence import ATTRIBUTION, CACHE, Topic, names_of, read_topics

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
        writer = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["Condition ID"])
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--audit", type=Path, default=AUDIT, help="the coverage audit's rows (feeltriva_api.coverage_audit)"
    )
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    files = sorted(CACHE.glob("mplus_topics_compressed_*.zip"))
    if not files or not args.audit.exists():
        raise SystemExit("needs the MedlinePlus file in data/derived/medlineplus/ and the coverage audit's rows")
    conditions = list(csv.DictReader(args.audit.open(encoding="utf-8-sig")))
    rows = prepare(conditions, files[-1])
    write(rows, args.out)
    count = Counter((r["Why not shown"] or "shown now", " | " not in r["Topic"]) for r in rows)
    print(f"{files[-1].name}: {len(rows)} of {len(conditions)} conditions match a topic by one of their names")
    for group, n in sorted(Counter(r.get("Why not") or "shown now" for r in conditions).items()):
        print(
            f"    {group} ({n}): one topic (a text proposed) {count[(group, True)]}, several topics {count[(group, False)]}"
        )
    print(f"written to {args.out}: every row pending; nothing approved, stored, served or sent")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
