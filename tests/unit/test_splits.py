"""M4.3: the split of cases into training, validation, calibration and test, on invented cases."""

from __future__ import annotations

from collections import Counter

from feeltriva_training import splits
from feeltriva_training.splits import Case


def _cases(n: int = 4000) -> list[Case]:
    # Groups of 1 to 4 cases, as identical profiles come.
    return [Case(f"c{i}", "archive 14", f"g{i // (1 + i % 4)}") for i in range(n)]


def test_no_group_is_in_two_partitions_and_the_same_seed_gives_the_same_manifest():
    cases = _cases()
    first, again, other = splits.assign(cases, 42), splits.assign(cases, 42), splits.assign(cases, 7)
    assert splits.straddling(cases, first) == 0 and splits.straddling(cases, other) == 0
    assert first.partition == again.partition and not first.left_out
    ids = {splits.manifest_id(seed, ["archive 14"], found) for seed, found in ((42, first), (42, again), (7, other))}
    assert len(ids) == 2  # the same seed, the same manifest; another seed, another
    # A change of a single case's partition changes the identity.
    moved = splits.Assignment(dict(first.partition), {})
    moved.partition["c0"] = "test" if moved.partition["c0"] != "test" else "train"
    assert splits.manifest_id(42, ["archive 14"], moved) != splits.manifest_id(42, ["archive 14"], first)


def test_the_partitions_take_their_shares_by_group():
    cases = [Case(f"c{i}", "archive 14", f"g{i}") for i in range(20000)]
    shares = Counter(splits.assign(cases, 42).partition.values())
    for name, expected in (("train", 0.70), ("validation", 0.10), ("calibration", 0.05), ("test", 0.15)):
        assert abs(shares[name] / 20000 - expected) < 0.015, (name, shares[name])


def test_archive_15_keeps_the_publishers_split_and_a_profile_on_both_sides_is_left_out_of_the_later_one():
    cases = [
        Case("t1", "archive 15", "p1", "train"),
        Case("t2", "archive 15", "p2", "train"),
        Case("v1", "archive 15", "p3", "validate"),
        Case("v2", "archive 15", "p3", "validate"),
        Case("x1", "archive 15", "p4", "test"),
        Case("x2", "archive 15", "p1", "test"),  # the same profile as a training case
        Case("x3", "archive 15", "p2", "validate"),  # the same profile as a training case
        Case("u1", "archive 15", "p9", "unheard-of"),
    ]
    found = splits.assign(cases, 42)
    assert found.partition["t1"] == found.partition["t2"] == "train" and found.partition["x1"] == "test"
    # The publisher's validation set is shared between validation and calibration, a profile as a whole.
    assert found.partition["v1"] == found.partition["v2"] in ("validation", "calibration")
    assert set(found.left_out) == {"x2", "x3", "u1"}
    assert "the same profile is in train" in found.left_out["x2"] and "not known" in found.left_out["u1"]
    assert splits.straddling(cases, found) == 0
    assert splits.publisher_leak(cases) == {
        "publisher_test_cases": 2,
        "with_a_profile_also_in_train_or_validation": 1,
        "profiles_on_both_sides": 1,
    }


def test_cases_of_archives_12_and_16_with_the_same_shared_items_are_one_group():
    shared = frozenset({"cough", "fever", "rash"})
    a = splits.cross_group(["fever", "cough", "only-in-16"], shared)
    assert a == splits.cross_group(["cough", "fever"], shared)  # order and items outside the shared ones do not count
    assert a != splits.cross_group(["cough"], shared)
    cases = [Case("a12", "archive 12", a), Case("a16", "archive 16", a)] + _cases(2000)
    found = splits.assign(cases, 42)
    assert found.partition["a12"] == found.partition["a16"]


def test_the_counts_name_every_case_once():
    cases = _cases(100) + [Case("x", "archive 15", "p", "test"), Case("y", "archive 15", "p", "train")]
    found = splits.assign(cases, 42)
    table = splits.counts(cases, found)
    assert sum(table["archive 14"].values()) == 100
    assert table["archive 15"] == {"left out": 1, "train": 1}
