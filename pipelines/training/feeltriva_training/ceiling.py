"""M4.4: the highest first-choice accuracy any model can reach on a source with these features (the ceiling).

    uv run python -m feeltriva_training.ceiling --views data/derived/m4_3/<manifest>

Cases with exactly what the models see in common (the items present or conflicting, the answers, the age and the
demographic value) are one profile. Where one profile carries several labels, a model that sees only the profile
can name only one of them, so at best it is right for the most common label of each profile. Summed over profiles,
that is the ceiling. Counted on the training, validation and calibration partitions only: the test partition is
read once, by M4.5, and not here.

It is an upper bound for this feature set, not a target: a model can reach it only by knowing every profile's
label shares exactly. It says nothing about medicine.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter, defaultdict
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import numpy as np
import pyarrow.parquet as pq
from sqlalchemy import Engine, create_engine, text

from .features import SourceData, load_source

PARTITIONS = ("train", "validation", "calibration")


def profiles(data: SourceData) -> list[str]:
    """For each case, its profile as the models see it."""
    parts: list[list[str]] = [[] for _ in data.labels]
    for row, item, present in zip(data.value_row, data.value_item, data.value_present, strict=True):
        parts[int(row)].append(f"{item}{'=1' if present else '=?'}")
    for row, item, answer in zip(data.answer_row, data.answer_item, data.answer_value, strict=True):
        parts[int(row)].append(f"{item}:{answer}")
    out = []
    for i, found in enumerate(parts):
        age = "" if np.isnan(data.age[i]) else f"{float(data.age[i]):g}"
        out.append("|".join(sorted(found)) + f"#age={age}#demographic={data.demographic[i] or ''}")
    return out


def ceiling(data: SourceData) -> dict[str, Any]:
    groups: dict[str, Counter[str]] = defaultdict(Counter)
    for key, label in zip(profiles(data), data.labels, strict=True):
        groups[key][label] += 1
    mixed = [c for c in groups.values() if len(c) > 1]
    cases = len(data.labels)
    return {
        "cases": cases,
        "profiles": len(groups),
        "profiles_with_more_than_one_label": len(mixed),
        "cases_in_them": sum(sum(c.values()) for c in mixed),
        "ceiling_first_choice": sum(max(c.values()) for c in groups.values()) / cases if cases else None,
        "counted_on": list(PARTITIONS),
    }


def main() -> int:
    parser = argparse.ArgumentParser(prog="feeltriva_training.ceiling")
    parser.add_argument("--views", type=Path, required=True)
    parser.add_argument("--sources", nargs="+", default=["archive 12", "archive 14", "archive 15", "archive 16"])
    parser.add_argument(
        "--output", type=Path, default=Path(__file__).resolve().parents[3] / "data" / "derived" / "m4_4"
    )
    parser.add_argument(
        "--merges",
        action="store_true",
        help="also read each label as its condition after the reviewed merges (PostgreSQL, MIGRATION_DATABASE_URL) "
        "and list the labels that share a profile",
    )
    args = parser.parse_args()
    engine = None
    if args.merges:
        url = os.environ.get("MIGRATION_DATABASE_URL")
        if not url:
            print("not run: the reviewed merges are in PostgreSQL (MIGRATION_DATABASE_URL)", file=sys.stderr)
            return 2
        engine = create_engine(url)
    found = {}
    for source in args.sources:
        data = load_source(args.views, source, PARTITIONS)
        found[source] = ceiling(data)
        c = found[source]
        print(
            f"{source}: ceiling {100 * c['ceiling_first_choice']:.2f} % over {c['cases']} cases in {c['profiles']} "
            f"profiles; {c['profiles_with_more_than_one_label']} profiles carry more than one label "
            f"({c['cases_in_them']} cases)"
        )
        if engine is not None:
            c["collisions"] = collisions(data, reviewed_conditions(args.views, source, engine))
            k = c["collisions"]
            print(
                f"  read as conditions after the reviewed merges: {k['labels']} labels are "
                f"{k['conditions_after_reviewed_merges']} conditions, ceiling "
                f"{100 * k['ceiling_first_choice_after_reviewed_merges']:.2f} %"
            )
            for pair in k["pairs_most_cases_lost"][:5]:
                print(f"  {pair['cases']:>5} cases: {pair['labels'][0]} / {pair['labels'][1]}")
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "ceiling.json").write_text(json.dumps(found, indent=2) + "\n")
    return 0


def collisions(data: SourceData, condition_of: Mapping[str, str] | None = None, top: int = 15) -> dict[str, Any]:
    """Which labels share a profile, and the ceiling when each label is read as its condition.

    `condition_of` gives a label's condition after the reviewed merges (two names of one condition are one
    condition); a label not in it stands for itself. A pair counts the cases of a profile that its most common label
    does not name, against that label: what a model must get wrong however well it learns.
    """
    condition_of = condition_of or {}
    by_label: dict[str, Counter[str]] = defaultdict(Counter)
    by_condition: dict[str, Counter[str]] = defaultdict(Counter)
    for key, label in zip(profiles(data), data.labels, strict=True):
        by_label[key][label] += 1
        by_condition[key][condition_of.get(label, label)] += 1
    pairs: Counter[tuple[str, str]] = Counter()
    items: Counter[int] = Counter()
    for key, labels in by_label.items():
        if len(labels) < 2:
            continue
        ranked = sorted(labels.items(), key=lambda kv: (-kv[1], kv[0]))  # a tie goes to the first name, every time
        for label, n in ranked[1:]:
            first, second = sorted((ranked[0][0], label))
            pairs[(first, second)] += n
        found = key.split("#", 1)[0]
        items[found.count("|") + 1 if found else 0] += 1
    cases = len(data.labels)
    return {
        "labels": len(set(data.labels)),
        "conditions_after_reviewed_merges": len({condition_of.get(label, label) for label in set(data.labels)}),
        "ceiling_first_choice_after_reviewed_merges": (
            sum(max(c.values()) for c in by_condition.values()) / cases if cases else None
        ),
        "profiles_with_more_than_one_label_by_number_of_items": {str(k): v for k, v in sorted(items.items())},
        "pairs_most_cases_lost": [
            {"labels": [a, b], "cases": n} for (a, b), n in sorted(pairs.items(), key=lambda kv: (-kv[1], kv[0]))[:top]
        ],
        "counted_on": list(PARTITIONS),
    }


def reviewed_conditions(views: Path, source: str, engine: Engine) -> dict[str, str]:
    """Each label of a source (training, validation and calibration cases), as the condition it is after the
    reviewed merges: the label's condition, followed through `diseases.redirected_to` to the one kept."""
    cases = pq.read_table(
        views / "model_cases.parquet",
        columns=["labels", "disease_ids"],
        filters=[("source", "=", source), ("partition", "in", list(PARTITIONS))],
    )
    condition: dict[str, str] = {}
    for labels, ids in zip(cases["labels"].to_pylist(), cases["disease_ids"].to_pylist(), strict=True):
        if labels and ids and ids[0]:
            condition.setdefault(labels[0], ids[0])
    with engine.connect() as connection:
        redirect: dict[str, str] = dict(
            connection.execute(
                text("SELECT disease_id, redirected_to FROM diseases WHERE redirected_to IS NOT NULL")
            ).all()
        )

    def kept(disease: str) -> str:
        seen: set[str] = set()
        while disease in redirect and disease not in seen:
            seen.add(disease)
            disease = redirect[disease]
        return disease

    return {label: kept(disease) for label, disease in condition.items()}


if __name__ == "__main__":
    sys.exit(main())
