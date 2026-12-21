"""E2E1g3c1 (E176): the reference sample is drawn by stratum, keeps the regression cases out of the draw, covers the
owner's relationships, and the review file says nothing the extractor concluded. Invented entries and pages."""

from __future__ import annotations

from feeltriva_ingestion.medlineplus_evidence import Topic, _sentences
from feeltriva_ingestion.medlineplus_review import LABELS, REGRESSION, draw, review_rows, stratum

STRATA = ["directly supported"] * 30 + ["partially supported"] * 9 + ["no evidence, pages name both"] * 60 + \
         ["no evidence, other"] * 300  # fmt: skip
ENTRIES = [{"id": f"rel_{i:04d}", "left_id": "l", "right_id": "r", "stratum": s, "owner": i % 50 == 0,
            "key": (f"left {i}", "subtype_of", f"right {i}")} for i, s in enumerate(STRATA)]  # fmt: skip
ENTRIES.append({"id": "rel_x", "left_id": "l", "right_id": "r", "stratum": "no evidence, pages name both",
                "owner": False, "key": ("cervical cancer", "subtype_of", "cancer")})  # fmt: skip


def test_the_draw_is_by_stratum_repeatable_and_keeps_the_known_misses_apart():
    chosen = draw(ENTRIES)
    evaluation = [e for e in chosen if e["set"] == "evaluation"]
    assert {s: sum(e["stratum"] == s for e in evaluation) for s in dict.fromkeys(STRATA)} == {
        "directly supported": 27, "partially supported": 9, "no evidence, pages name both": 40,
        "no evidence, other": 44}  # fmt: skip
    assert [e["id"] for e in chosen if e["set"] == "regression"] == ["rel_x"]
    assert {e["key"] for e in evaluation} & REGRESSION == set()
    owners = {e["id"] for e in ENTRIES if e["owner"]}
    assert owners <= {e["id"] for e in chosen}  # every one of the owner's is in a set
    assert draw(ENTRIES) == chosen  # the same seed, the same sample
    assert [e["review_id"] for e in chosen] == [f"R{i:03d}" for i in range(1, len(chosen) + 1)]


def test_the_stratum_follows_the_first_reading():
    assert (
        stratum("no_evidence_found", [{"stance": "names both, states no relation"}]) == "no evidence, pages name both"
    )
    assert stratum("no_evidence_found", []) == "no evidence, other"


def test_the_review_file_is_blinded_and_gives_the_whole_text():
    page = Topic("Angina", "https://example.org/angina", (), tuple(_sentences(
        "<p>There are three types of angina:</p><ul><li>Unstable angina is the most dangerous.</li></ul>")))  # fmt: skip
    chosen = [{"id": "rel_1", "left_id": "a", "right_id": "b", "set": "evaluation", "stratum": "directly supported",
               "owner": True, "key": ("unstable angina", "subtype_of", "angina"), "review_id": "R001"}]  # fmt: skip
    (row,) = review_rows(chosen, {"a": ["unstable angina"], "b": ["angina"]}, [page])
    assert row["The proposal reads"] == "unstable angina is a subtype of angina"
    assert "Unstable angina is the most dangerous." in row["Text of the right condition's pages"]
    said = " ".join(row.values()).lower()
    assert not any(word in said for word in ("supported", "contradict", "stratum", "status", "rel_1"))
    assert row["Your label"] == "" and len(LABELS) == 6
