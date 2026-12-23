"""E2E1g3d2d2 (E190): HPO as a third population, on invented terms, conditions and pages. Nothing is read from the
database and nothing is sent."""

from __future__ import annotations

import csv
import io
import os
import random

import pytest
from feeltriva_ingestion.medlineplus_evaluation import CONFIGS
from feeltriva_ingestion.medlineplus_evaluation_hpo import GROUPS, candidates, packages, sheet_name, summary
from feeltriva_ingestion.medlineplus_evidence import Topic
from feeltriva_ingestion.medlineplus_rules_three import sentences

TERMS = {"H:top": ("top", ()), "H:a": ("a", ("H:top",)), "H:x": ("x", ("H:top",))}


def test_the_hierarchy_and_the_shared_terms_stay_apart_and_known_pairs_are_left_out_and_counted():
    names = {d: d.removeprefix("dis_") for d in ("dis_a", "dis_b", "dis_e", "dis_f", "dis_m", "dis_o")}
    links = {"dis_a": {("H:a", "exact_label")}, "dis_b": {("H:top", "exact_label")},  # a under b
             "dis_e": {("H:x", "exact_label")}, "dis_f": {("H:x", "exact_label")},  # one term: e and f
             "dis_m": {("H:a", "exact_label")},  # m under b, already in the MONDO batch
             "dis_o": {("H:x", "exact_label")}}  # o under b, already among the 376  # fmt: skip
    found, left_out = candidates(names, links, TERMS, taken={frozenset(("dis_o", "dis_b"))},
                                 mondo_pairs={frozenset(("dis_m", "dis_b"))})  # fmt: skip
    said = {(c["left_id"], c["relation"], c["right_id"], c["group"]) for c in found}
    assert ("dis_a", "subtype_of", "dis_b", "HPO hierarchy") in said
    assert ("dis_e", "exact_synonym", "dis_f", "HPO shared term") in said
    assert not any({c["left_id"], c["right_id"]} in ({"dis_m", "dis_b"}, {"dis_o", "dis_b"}) for c in found)
    assert left_out["already among the 376 relationships"] == 1 and left_out["already in the MONDO batch"] == 1
    assert {c["group"] for c in found} <= set(GROUPS)


def _row(n: int, group: str, status: str = "no_evidence_found") -> dict:
    return {"id": f"cand_{n}", "candidate_id": f"cand_{n}", "left_id": "dis_g", "relation": "subtype_of",
            "right_id": "dis_d", "left_label": "gamma", "right_label": "delta", "group": group, "population": group,
            "stratum": "topic_for_one", "probability": 0.5,
            "readings": {c: {"status": status, "coverage": "topic_for_one", "citations": []} for c in CONFIGS}}  # fmt: skip


def test_the_counts_are_by_group_and_the_packages_hold_only_the_sheet_instructions_and_the_source(tmp_path):
    rows = [_row(1, "HPO hierarchy", "directly_supported"), _row(2, "HPO hierarchy"), _row(3, "HPO shared term")]
    counts = summary(rows)
    assert counts["HPO hierarchy"]["size"] == 2 and counts["HPO shared term"]["statuses"]["rules-3.1"] == {
        "no_evidence_found": 1
    }
    page = Topic("Delta", "https://example.org/d", (), tuple(sentences("<p>Gamma is a type of delta.</p>")))
    sums = packages(rows, {"dis_g": ["gamma"], "dis_d": ["delta"]}, [page], b"Delta (https://example.org/d)",
                    random.Random(1), tmp_path / "packages_hpo")  # fmt: skip
    assert len(sums) == 6
    for role in ("primary", "secondary"):
        folder = tmp_path / "packages_hpo" / role
        assert sorted(p.name for p in folder.iterdir()) == sorted(
            ["INSTRUCTIONS.md", sheet_name(role), "mplus_topics_2026-12-19.txt"]
        )
        assert all(not os.access(p, os.W_OK) for p in folder.iterdir())
        text = (folder / sheet_name(role)).read_text()
        for said in ("HPO", "directly_supported", "cand_", "topic_for_one", "probability", "Set"):
            assert said not in text
        assert [r["Review ID"] for r in csv.DictReader(io.StringIO(text))] == ["H001", "H002", "H003"]
    with pytest.raises(SystemExit, match="exist"):
        packages(rows, {}, [page], b"", random.Random(1), tmp_path / "packages_hpo")
