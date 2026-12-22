"""E2E1g3d2b (E185): the unseen MONDO batch, its sample and the blinded review files, on invented terms, conditions and
pages. Nothing is read from the database and nothing is sent."""

from __future__ import annotations

import csv
import random

from feeltriva_ingestion.medlineplus_evaluation import CONFIGS, pairs, sample, write_files
from feeltriva_ingestion.medlineplus_evidence import Topic
from feeltriva_ingestion.medlineplus_rules_three import sentences

TERMS = {"T:top": ("top", ()), "T:a": ("a", ("T:top",)), "T:c": ("c", ("T:d",)), "T:d": ("d", ("T:c",)),
         "T:x": ("x", ("T:top",)), "T:g": ("g", ("T:x",))}  # fmt: skip


def test_the_batch_has_one_candidate_per_pair_and_counts_what_it_leaves_out():
    names = {
        d: d.removeprefix("dis_")
        for d in ("dis_a", "dis_b", "dis_c", "dis_d", "dis_e", "dis_f", "dis_g", "dis_h", "dis_o")
    }
    links = {
        "dis_a": {("T:a", "close")},
        "dis_b": {("T:top", "close")},  # a under b
        "dis_c": {("T:c", "close")},
        "dis_d": {("T:d", "close")},  # each under the other: proposed twice
        "dis_e": {("T:x", "close")},
        "dis_f": {("T:x", "exact_label")},  # one term
        "dis_g": {("T:g", "close"), ("T:x", "close")},
        "dis_h": {("T:x", "close")},  # one term, and g under h
        "dis_o": {("T:a", "close")},
    }  # o and a: one term; o under b, already among the catalogue
    found, left_out = pairs(names, links, TERMS, existing={frozenset(("dis_o", "dis_b"))})
    said = {(c["left_id"], c["relation"], c["right_id"]) for c in found}
    assert ("dis_a", "subtype_of", "dis_b") in said and ("dis_e", "exact_synonym", "dis_f") in said
    assert not {frozenset((a, b)) for a, _, b in said} & {frozenset(("dis_c", "dis_d")), frozenset(("dis_g", "dis_h")),
                                                           frozenset(("dis_o", "dis_b"))}  # fmt: skip
    assert left_out["already among the 376 relationships"] == 1
    assert left_out["proposed more than once (both directions, or by hierarchy and one term)"] >= 2
    assert len({frozenset((c["left_id"], c["right_id"])) for c in found}) == len(found)  # one per pair


def _row(n: int, status: str = "no_evidence_found", coverage: str = "topic_for_one") -> dict:
    return {"id": f"r{n:03d}", "left_id": "dis_g", "relation": "subtype_of", "right_id": "dis_d", "left_label": "gamma",
            "right_label": "delta", "readings": {c: {"status": status, "coverage": coverage} for c in CONFIGS}}  # fmt: skip


def test_every_positive_reading_is_drawn_and_the_rest_by_stratum_with_its_probability():
    rows = (
        [_row(0, "directly_supported")]
        + [_row(n) for n in range(1, 61)]
        + [_row(n, coverage="topics_for_both") for n in range(61, 81)]
    )
    rows[5]["readings"]["rules-1"]["status"] = "partially_supported"  # positive for one version only: drawn too
    drawn = sample(rows, random.Random(1), size=8)
    assert {r["id"] for r in drawn if r["probability"] == 1.0} == {"r000", "r005"}
    by = {}
    for r in drawn:
        by.setdefault(r["stratum"], []).append(r["probability"])
    assert len(by["topic_for_one"]) == 6 and set(by["topic_for_one"]) == {6 / 59}  # 59 of the 79 negatives
    assert len(by["topics_for_both"]) == 2 and set(by["topics_for_both"]) == {2 / 20}
    assert [r["id"] for r in sample(rows, random.Random(1), size=8)] == [r["id"] for r in drawn]  # the seed decides


def test_the_two_review_files_are_the_same_rows_and_say_nothing_a_rule_read(tmp_path):
    page = Topic("Delta", "https://example.org/d", (), tuple(sentences("<p>Gamma is a type of delta.</p>")))
    chosen = [dict(_row(1, "directly_supported"), population="MONDO batch", stratum="a positive reading", probability=1.0),
              dict(_row(2), population="existing", stratum="topic_for_one", probability=0.1)]  # fmt: skip
    sums = write_files(chosen, {"dis_g": ["gamma"], "dis_d": ["delta"]}, [page], random.Random(2), tmp_path)
    primary, secondary = (
        tmp_path / "blinded_primary_review_2026-12-19.csv",
        tmp_path / "blinded_secondary_review_2026-12-19.csv",
    )
    assert primary.read_bytes() == secondary.read_bytes() and set(sums) == {primary.name, secondary.name}
    text = primary.read_text()
    for said in (
        "directly_supported",
        "MONDO batch",
        "existing",
        "positive reading",
        "topic_for_one",
        "probability",
        "Set",
    ):
        assert said not in text
    assert [r["Review ID"] for r in csv.DictReader(primary.open())] == ["V001", "V002"]
    assert "primary reviewer, a qualified medical reviewer" in (tmp_path / "INSTRUCTIONS_primary.md").read_text()


def _drawn(tmp_path):
    """Two invented blinded sheets and a key that holds their checksums, as `draw` leaves them."""
    import hashlib
    import json

    sheets = {}
    for role in ("primary", "secondary"):
        sheet = tmp_path / f"blinded_{role}_review_2026-12-19.csv"
        sheet.write_text("Review ID,Your label\nV001,\n", encoding="utf-8")
        sheets[sheet.name] = hashlib.sha256(sheet.read_bytes()).hexdigest()
    key = tmp_path / "evaluation_key_2026-12-19.json"
    key.write_text(json.dumps({"sheets": sheets, "rows": [{"review_id": "V001", "readings": {"rules-3.1": "x"}}]}))
    return hashlib.sha256(key.read_bytes()).hexdigest()


def test_each_package_holds_only_its_sheet_instructions_and_the_source_and_is_frozen(tmp_path):
    """E2E1g3d2c (E186): a reviewer gets the sheet, the instructions and the whole MedlinePlus text, nothing of the
    key, the batch, earlier labels or any reading; every file read-only; a second run writes nothing."""
    import os

    import pytest
    from feeltriva_ingestion.medlineplus_evaluation import package

    key_sha = _drawn(tmp_path)
    sums = package(tmp_path, b"Delta (https://example.org/d)\nGamma is a type of delta.", key_sha)
    for role in ("primary", "secondary"):
        folder = tmp_path / "packages" / role
        assert sorted(p.name for p in folder.iterdir()) == sorted(
            ["INSTRUCTIONS.md", f"blinded_{role}_review_2026-12-19.csv", "mplus_topics_2026-12-19.txt"]
        )
        assert all(not os.access(p, os.W_OK) for p in folder.iterdir())
        text = "".join(p.read_text() for p in folder.iterdir())
        for said in ("evaluation_key", "mondo_batch", "rules-3", "cand_", "rel_", "directly_supported"):
            assert said not in text
        instructions = (folder / "INSTRUCTIONS.md").read_text()
        for clarified in ("No evidence found**: leave", " || ", "Pages that disagree", "Change nothing else"):
            assert clarified in instructions
    assert set(sums) == {f"{r}/{n}" for r in ("primary", "secondary") for n in
                         ("INSTRUCTIONS.md", f"blinded_{r}_review_2026-12-19.csv", "mplus_topics_2026-12-19.txt")}  # fmt: skip
    with pytest.raises(SystemExit, match="exist"):
        package(tmp_path, b"anything", key_sha)


def test_no_package_is_made_from_a_changed_sheet_or_key(tmp_path):
    import pytest
    from feeltriva_ingestion.medlineplus_evaluation import package
    from feeltriva_ingestion.medlineplus_measure import FrozenFileChanged

    key_sha = _drawn(tmp_path)
    with pytest.raises(FrozenFileChanged):
        package(tmp_path, b"text", "0" * 64)
    (tmp_path / "blinded_secondary_review_2026-12-19.csv").write_text("Review ID,Your label\nV001,Ambiguous\n")
    with pytest.raises(FrozenFileChanged):
        package(tmp_path, b"text", key_sha)
    assert not (tmp_path / "packages").exists()
