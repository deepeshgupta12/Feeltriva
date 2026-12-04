"""M4.3: how cases are put into training, validation, calibration and test, without a profile on both sides.

A *group* is the set of cases that must stay in one partition:

- in one source, the cases with the same profile (`profile_cluster_id` of M1.7: every cell but the label and the
  patient's identifier; for archive 15 it is shared by the publisher's train and test files, which is how the
  leak between them is seen);
- across archives 12 and 16, which are not independent sources (E134): the cases with the same items present
  among the items both sources have (`cross_group`). A case of archive 12 and a case of archive 16 with the same
  answers there are one group.

A group goes to a partition by a hash of the seed and the group's key, so the same seed gives the same
partitions. Archive 15 keeps the publisher's split (E55): its train cases are trained on, its validation cases
are shared between validation and calibration by group, and its test cases are tested on. Where a profile of the
publisher's split is in more than one partition, its cases in the later partition are left out of that
partition and counted: an evaluation never sees a profile that was trained on.

Everything here is pure: rows in, assignments out. Reading the database and writing files is `model_views`.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field

PARTITIONS = ("train", "validation", "calibration", "test")
# Where a group goes, by its hash mod 100, when the source has no split of its own.
SHARES = (("train", 70), ("validation", 80), ("calibration", 85), ("test", 100))
# Archive 15's publisher split and our partitions: validation cases are shared between validation and calibration.
PUBLISHER = {"train": ("train",), "validate": ("validation", "calibration"), "test": ("test",)}


@dataclass(frozen=True)
class Case:
    case_id: str
    source: str  # the archive, as on its data card ("archive 12")
    group: str  # the key of the group it must stay with
    publisher_split: str | None = None  # archive 15 only: train, validate or test


@dataclass
class Assignment:
    partition: dict[str, str] = field(default_factory=dict)  # case_id -> partition
    left_out: dict[str, str] = field(default_factory=dict)  # case_id -> why it is in no partition


def cross_group(items_present: Iterable[str], shared: frozenset[str]) -> str:
    """The group of a case of archive 12 or 16: the items present among those both sources have."""
    kept = sorted(set(items_present) & shared)
    return "x_" + hashlib.sha256("\x1f".join(kept).encode()).hexdigest()[:32]


def _bucket(seed: int, group: str) -> int:
    return int(hashlib.sha256(f"{seed}:{group}".encode()).hexdigest()[:8], 16) % 100


def partition_of(seed: int, group: str) -> str:
    bucket = _bucket(seed, group)
    return next(name for name, below in SHARES if bucket < below)


def assign(cases: Sequence[Case], seed: int) -> Assignment:
    """Every case to a partition, or left out with the reason. A group is never in two partitions."""
    found = Assignment()
    for case in cases:
        if case.publisher_split is None:
            found.partition[case.case_id] = partition_of(seed, case.group)
            continue
        choices = PUBLISHER.get(case.publisher_split)
        if choices is None:
            found.left_out[case.case_id] = f"the publisher's split {case.publisher_split!r} is not known"
            continue
        # Within the publisher's validation set, a group goes to validation or calibration as a whole.
        found.partition[case.case_id] = choices[0] if len(choices) == 1 else choices[_bucket(seed, case.group) % 2]
    # A group in more than one partition (possible only within the publisher's split): it stays where it comes
    # first in the order train, validation, calibration, test, and its cases elsewhere are left out.
    by_group: dict[str, set[str]] = defaultdict(set)
    for case in cases:
        if case.case_id in found.partition:
            by_group[case.group].add(found.partition[case.case_id])
    first = {group: min(parts, key=PARTITIONS.index) for group, parts in by_group.items() if len(parts) > 1}
    for case in cases:
        part = found.partition.get(case.case_id)
        if case.group in first and part != first[case.group]:
            del found.partition[case.case_id]
            found.left_out[case.case_id] = (
                f"the same profile is in {first[case.group]} (the publisher's split puts it on both sides)"
            )
    return found


def straddling(cases: Sequence[Case], assignment: Assignment) -> int:
    """How many groups have cases in more than one partition. Has to be 0."""
    seen: dict[str, set[str]] = defaultdict(set)
    for case in cases:
        if case.case_id in assignment.partition:
            seen[case.group].add(assignment.partition[case.case_id])
    return sum(1 for parts in seen.values() if len(parts) > 1)


def manifest_id(seed: int, sources: Sequence[str], assignment: Assignment) -> str:
    """The content hash of a manifest: the seed, the sources, and every case's partition or reason."""
    digest = hashlib.sha256(json.dumps({"seed": seed, "sources": sorted(sources)}).encode())
    for case_id in sorted(assignment.partition):
        digest.update(f"{case_id}\x1f{assignment.partition[case_id]}\n".encode())
    for case_id in sorted(assignment.left_out):
        digest.update(f"{case_id}\x1f-\x1f{assignment.left_out[case_id]}\n".encode())
    return digest.hexdigest()


def counts(cases: Sequence[Case], assignment: Assignment) -> dict[str, dict[str, int]]:
    """Cases per source and partition, and those left out."""
    table: dict[str, Counter[str]] = defaultdict(Counter)
    for case in cases:
        table[case.source][assignment.partition.get(case.case_id, "left out")] += 1
    return {source: dict(sorted(found.items())) for source, found in sorted(table.items())}


def publisher_leak(cases: Sequence[Case]) -> dict[str, int]:
    """Archive 15 as the publisher split it: how many of its test cases have a profile that is also in its train
    or validation set. Reported apart from our partitions, as the contamination of the original split."""
    places: dict[str, set[str]] = defaultdict(set)
    for case in cases:
        if case.publisher_split:
            places[case.group].add(case.publisher_split)
    tests = [c for c in cases if c.publisher_split == "test"]
    shared = [c for c in tests if places[c.group] & {"train", "validate"}]
    return {
        "publisher_test_cases": len(tests),
        "with_a_profile_also_in_train_or_validation": len(shared),
        "profiles_on_both_sides": sum(1 for parts in places.values() if "test" in parts and len(parts) > 1),
    }
