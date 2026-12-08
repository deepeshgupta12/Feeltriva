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
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import numpy as np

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
    args = parser.parse_args()
    found = {}
    for source in args.sources:
        found[source] = ceiling(load_source(args.views, source, PARTITIONS))
        c = found[source]
        print(
            f"{source}: ceiling {100 * c['ceiling_first_choice']:.2f} % over {c['cases']} cases in {c['profiles']} "
            f"profiles; {c['profiles_with_more_than_one_label']} profiles carry more than one label "
            f"({c['cases_in_them']} cases)"
        )
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "ceiling.json").write_text(json.dumps(found, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
