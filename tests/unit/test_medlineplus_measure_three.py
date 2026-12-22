"""E2E1g3d1 (E182) and E2E1g3d1.1 (E183): the development measurement of rules version 3 and 3.1 refuses a missing or
unreproduced reading, reads the other names pinned for its report whatever was decided since, and requires a stored
reading for every relationship it counts. Invented rows and page; nothing read or sent."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from feeltriva_ingestion import medlineplus_audit, medlineplus_measure_three, medlineplus_rules_three
from feeltriva_ingestion.medlineplus_audit import CONFIGURATIONS
from feeltriva_ingestion.medlineplus_evidence import Topic
from feeltriva_ingestion.medlineplus_measure import IncompleteMeasurement
from feeltriva_ingestion.medlineplus_rules_three import sentences


def _measure(monkeypatch, stored: str | None, outside: str | None = "no_evidence_found", approved_since: bool = False):
    import feeltriva_api.condition_aliases

    text = "<p>Pollen can trigger a type of delta called gamma.</p>"
    page = Topic("Other", "https://example.org/o", (), tuple(sentences(text)))
    row = {"review_id": "R001", "set": "evaluation", "stratum": "s", "relationship_id": "rel_1", "relation": "subtype_of",
           "left_id": "dis_g", "right_id": "dis_d", "label": "Directly supported", "passages": "",
           **dict.fromkeys(CONFIGURATIONS, "no_evidence_found")}  # fmt: skip
    context = {
        "names": {"dis_g": ["gamma"], "dis_d": ["delta"]},
        "aliases": {},
        "topics": [page],
        "catalogue": {"rel_1": None, "rel_2": None},
    }  # fmt: skip  (the frozen relationships, E184)
    pinned = [("ali_1", "dis_x", "epsilon", "x")]  # the pinned other names, whatever their decision now
    monkeypatch.setattr(medlineplus_measure_three, "load", lambda db: ([row], {"source_version": "v"}, context))
    monkeypatch.setattr(medlineplus_measure_three, "check", lambda rows, context: None)
    monkeypatch.setattr(medlineplus_measure_three, "reviewer_pages", lambda: {"R001": ""})
    monkeypatch.setattr(medlineplus_measure_three, "other_names", lambda db, pin: pinned, raising=False)
    monkeypatch.setattr(feeltriva_api.condition_aliases, "approved",  # a name approved after the report was written
                        lambda db: {"dis_d": ["zeta"]} if approved_since else {"dis_x": ["epsilon"]})  # fmt: skip
    monkeypatch.setattr(medlineplus_rules_three, "parse", lambda path: {})

    def readings(db, version, aliases, methods):  # the stored rows exist only for the names they were read with
        def reading(status):
            return (
                SimpleNamespace(status=status, coverage="topic_for_one")
                if status and aliases == {"dis_x": ["epsilon"]}
                else None
            )

        def rel(rid):
            return SimpleNamespace(relationship_id=rid, left_label="a", right_label="b", relation="subtype_of")

        return [
            (rel("rel_1"), {CONFIGURATIONS[2]: reading(stored)}),
            (rel("rel_2"), {CONFIGURATIONS[2]: reading(outside)}),
        ]

    monkeypatch.setattr(medlineplus_audit, "readings", readings)
    return medlineplus_measure_three.measure(None)


def test_version_three_is_measured_only_on_complete_and_reproduced_readings(monkeypatch):
    rows, _, _ = _measure(monkeypatch, "directly_supported")
    assert rows[0][medlineplus_measure_three.V3] == "directly_supported"
    with pytest.raises(
        IncompleteMeasurement, match="R001 .rel_1. rules-3 with approved other names: no stored reading"
    ):
        _measure(monkeypatch, None)
    with pytest.raises(IncompleteMeasurement, match="stored no_evidence_found, re-read directly_supported"):
        _measure(monkeypatch, "no_evidence_found")


def test_a_name_approved_after_the_report_does_not_move_it(monkeypatch):
    """The owner's finding (E183): approving "skin disease" made three reference readings unavailable."""
    rows, _, context = _measure(monkeypatch, "directly_supported", approved_since=True)
    assert rows[0][medlineplus_measure_three.V3] == "directly_supported" and context["approved"] == {
        "dis_x": ["epsilon"]
    }


def test_a_relationship_outside_the_reference_rows_without_a_stored_reading_stops_it(monkeypatch):
    """The owner's finding (E183): one reading outside the 133 removed, and 375 relationships were counted."""
    with pytest.raises(IncompleteMeasurement, match="rel_2 .of the 2 relationships. rules-3 with approved other names"):
        _measure(monkeypatch, "directly_supported", outside=None)


def test_passages_found_lost_and_gained_are_tracked_beside_the_statuses():
    """E2E1g3d2a (E184), the owner's finding: rules-3.1 lost the supporting passage "There is no cure for most types of
    dementia, including Alzheimer's disease ..." while the status stayed, so no measure of statuses showed it."""
    from feeltriva_ingestion.medlineplus_measure_three import V3, V31, agreement, cited, passages

    def reading(*said):
        return SimpleNamespace(citations=[{"url": u, "passage": p, "stance": "supports"} for u, p in said])

    kept_passage, lost_passage = ("https://example.org/a", "Gamma is a type of delta."), ("https://example.org/b", "There is no cure for most types of delta, including gamma.")  # fmt: skip
    three, three_one = reading(kept_passage, lost_passage), reading(kept_passage)
    assert agreement("Gamma is a type of delta.", "", "Directly supported", three_one.citations)["No overlap"] is False
    assert agreement("Something else.", "", "Directly supported", three_one.citations)["No overlap"] is True
    assert len(cited(three)) == 2 and len(cited(three_one)) == 1
    rel = SimpleNamespace(left_label="gamma", right_label="delta", relation="subtype_of")
    row = {"set": "evaluation", "label": "Directly supported", "relationship_id": "rel_1",
           "passages": "There is no cure for most types of delta, including gamma.", "pages": "https://example.org/b"}  # fmt: skip
    context = {
        "catalogue": {"rel_1": (rel, {CONFIGURATIONS[2]: three})},
        "kept": {V3: {"rel_1": three}, V31: {"rel_1": three_one}},
    }
    lines = passages([row], context)
    assert "| rules-3.1 with approved other names | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 1 |" in lines
    assert "| rules-3 with approved other names | 1 | 1 | 1 | 1 | 0 | 0 | 1 | 1 | 1 |" in lines
    assert any(x.startswith("- Lost: 1 passage(s) in 1 relationship(s); gained: 0") for x in lines)
    assert any(x.startswith('- lost: gamma — subtype of — delta (supports): "There is no cure') for x in lines)


def test_a_short_passage_is_a_partial_overlap_not_a_complete_quotation():
    """E2E1g3d2c2 (E187), the owner's finding: "either contains the other" counted a short passage as the reviewer's
    longer quotation (57 of 87, of which 40 complete)."""
    from feeltriva_ingestion.medlineplus_measure_three import agreement

    def cite(passage, lead="", stance="supports", url="https://example.org/d"):
        return {"url": url, "passage": passage, "lead": lead, "stance": stance}

    quote = "Types of delta include: Gamma, a common kind."
    short = agreement(quote, "https://example.org/d", "Directly supported", [cite("Gamma")])
    assert short["Partial overlap only"] and not short["One quotation complete, with its list line"]
    listed = agreement(quote, "https://example.org/d", "Directly supported",
                       [cite("Gamma, a common kind.", lead="Types of delta include:")])  # fmt: skip
    assert listed["One quotation complete, with its list line"] and not listed["One quotation complete, passage alone"]
    two = agreement("Gamma is a type of delta. || Delta has types.", "https://example.org/d || https://example.org/e",
                    "Directly supported", [cite("Gamma is a type of delta.")])  # fmt: skip
    assert two["One quotation complete, passage alone"] and not two["Every quotation complete, passage alone"]
    assert not two["Every page given among the version's"]
    against = agreement("Gamma is not a type of delta.", "", "Directly supported",
                        [cite("Gamma is not a type of delta.", stance="contradicts")])  # fmt: skip
    assert against["One quotation complete, passage alone"] and not against["Stance agrees"]
    assert agreement("Gamma", "", "Directly supported", [cite("Gammaglobulin is a protein.")])["No overlap"]  # words
