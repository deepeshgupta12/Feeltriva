"""E2E1g2 (E172 (2)): the coverage audit, on clearly synthetic conditions built over the fixture bundle."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from feeltriva_api.coverage_audit import NOT_CHECKED, PLACE, PLACE_AFTER, SPECIFIC, audit, totals
from feeltriva_clinical import load_fixture_bundle
from feeltriva_clinical.bundle import CandidateDef

NOW = datetime(2026, 12, 17, tzinfo=UTC)


def _candidate(disease: str, links: dict[str, list[str]]) -> CandidateDef:
    return CandidateDef(
        disease_id=disease, name=disease, explanation=f"{disease} described (synthetic).",
        condition_ast={"op": "at_least", "n": 3, "features": sorted(links)}, evidence_ids=[f"st.{disease}", f"{disease}.links"],
        link_sources=links, counts_against=sorted(links), status="approved",
    )  # fmt: skip


def _releases() -> tuple[Any, dict[str, Any], dict[str, Any]]:
    """A: three links. B: the same three and one more, from two sources. C: two links and the escalation marker.
    D: described, too few links. E: no description."""
    bundle = load_fixture_bundle().model_copy(update={"candidates": [
        _candidate("A", {"fx.signal_alpha": ["s1"], "fx.signal_beta": ["s1"], "fx.signal_gamma": ["s1"]}),
        _candidate("B", {"fx.signal_alpha": ["s1", "s2"], "fx.signal_beta": ["s1"], "fx.signal_gamma": ["s1"],
                         "fx.signal_epsilon": ["s2"]}),
        _candidate("C", {"fx.signal_alpha": ["s1"], "fx.signal_beta": ["s1"], "fx.escalation_marker": ["s1"]}),
    ]})  # fmt: skip
    mapping = {
        "sources": [{"source_id": "s1", "source_name": "archive(12).zip/data.csv"},
                    {"source_id": "s2", "source_name": "a reviewed text"}],
        "diseases": [{"disease_id": d, "preferred_name": d, "synonyms": ["also " + d] if d == "A" else [],
                      "merged_labels": []} for d in "ABCDE"],
        "disease_mappings": [{"source_id": "s1", "resolves_to": d, "original_label": d.lower()} for d in "ABCDE"],
    }  # fmt: skip
    statement = {"statement_type": "description", "sources": [{"source_id": "s2", "source_url": "https://example.org"}],
                 "reviewed_at": "2026-11-26T04:00:00+00:00"}  # fmt: skip
    knowledge = {"sources": [], "statements": [
        {**statement, "statement_id": f"st.{d}", "resolves_to": d, "text": f"{d} described (synthetic)."} for d in "ABCD"
    ]}  # fmt: skip
    return bundle, mapping, knowledge


class Reverses:
    """Stands for the classifier: knows A and B, and puts the matches in the reverse order."""

    run_id = "stand-in"
    disease_of_label = {0: "A", 1: "B", 2: "not a condition here"}

    def order(self, matches: list[Any], current: Any, demographics: Any) -> list[Any]:
        return list(reversed(matches))


def test_each_condition_is_described_with_why_it_is_or_is_not_a_possible_explanation():
    rows = {r["Condition"]: r for r in audit(*_releases(), None, NOW)}
    assert [rows[d]["Possible explanation"] for d in "ABCDE"] == ["yes", "yes", "yes", "no", "no"]
    assert rows["D"]["Why not"] == "fewer than 3 linked symptoms" and rows["E"]["Why not"] == "no reviewed description"
    assert rows["A"]["Names in the sources"] == "archive 12: a" and rows["A"]["Other names"] == "also A"
    assert rows["A"]["Linked symptoms"] == "3" and rows["A"]["Description reviewed on"] == "2026-11-26"
    assert "alpha (sample) (a reviewed text, archive 12)" in rows["B"]["Linked symptoms, with their sources"]
    assert rows["A"]["Classifier knows it"] == rows["A"][PLACE_AFTER] == NOT_CHECKED


def test_urgency_coverage_and_the_place_with_all_symptoms_said():
    rows = {r["Condition"]: r for r in audit(*_releases(), None, NOW)}
    assert rows["C"]["Urgency rules its symptoms can satisfy"] == "escalate (urgent)"
    assert rows["C"]["All its symptoms said: urgent message shown"] == "escalate (urgent)"
    assert (
        rows["A"]["Urgency rules its symptoms can satisfy"] == rows["A"]["Urgency rules sharing some of its symptoms"]
    )
    assert rows["A"]["All its symptoms said: urgent message shown"] == "none"
    # A's three symptoms are all B's too, and B's come from more sources: B first, A second, C does not match.
    assert (rows["A"]["All its symptoms said: possible explanations that match"], rows["A"][PLACE]) == ("2", "2")
    assert rows["B"][PLACE] == "1"


def test_the_classifier_columns_and_the_totals():
    rows = audit(*_releases(), Reverses(), NOW)  # type: ignore[arg-type]
    by = {r["Condition"]: r for r in rows}
    assert [by[d]["Classifier knows it"] for d in "ABC"] == ["yes", "yes", "no"]
    assert (by["A"][PLACE], by["A"][PLACE_AFTER]) == ("2", "1")
    lines = totals(rows, Reverses())  # type: ignore[arg-type]
    assert "possible explanations: 3" in lines and "links between a possible explanation and a symptom: 10" in lines
    assert "classifier stand-in: 3 labels, 2 conditions" in lines
    assert "    ordered without the classifier: 1" in lines
    assert "urgency: its symptoms can satisfy a rule 1, share signs only 0, no sign in common 2" in lines


def test_what_a_person_reads_what_is_missing_and_what_review_remains():
    """Milestone 5 (the owner's audit of 2026-12-28): the coverage table across every condition."""
    rows = {r["Condition"]: r for r in audit(*_releases(), None, NOW)}
    assert rows["E"]["Missing information"] == "no reviewed description"
    assert rows["E"]["Remaining review"].startswith("a sourced description to be prepared")
    assert rows["D"]["Remaining review"].startswith("links to at least 3 symptoms")
    assert rows["A"]["Missing information"] == "" and "(E102)" in rows["A"]["Remaining review"]
    assert all(r["Name shown"][:1].isupper() for r in rows.values())
    lines = totals(list(rows.values()), None)
    assert "description sources shown as a file name: 0" in lines and "remaining review:" in lines


def test_how_specific_each_description_source_is():
    """The owner's audit of 2026-12-28: 750 linked descriptions are not 750 condition-specific sources."""
    from feeltriva_api.coverage_audit import SPECIFIC, _specificity

    def row(name: str, page: str, other: str = "") -> dict[str, str]:
        return {"Condition": name, "Possible explanation": "yes", "Description source": f"https://en.wikipedia.org/wiki/{page}",
                "Other names": other, "Names in the sources": "", "Remaining review": "r"}  # fmt: skip

    rows = [row("glaucoma", "Glaucoma"), row("acute glaucoma", "Glaucoma"), row("chronic constipation", "Constipation"),
            row("dvt", "DVT_(disambiguation)"), row("reflux", "Gastroesophageal_reflux_disease", "gastroesophageal reflux disease"),
            {"Condition": "none", "Possible explanation": "no", "Description source": "", "Remaining review": "r"}]  # fmt: skip
    _specificity(rows)
    assert [r[SPECIFIC] for r in rows] == [
        "a page shared with other conditions (2 cite it)", "a page shared with other conditions (2 cite it)",
        "a broader page", "a disambiguation page", "condition-specific", ""]  # fmt: skip
    assert rows[2]["Remaining review"].endswith("whether the source is specific to this condition")
    assert rows[4]["Remaining review"] == "r"


def test_a_condition_whose_description_is_withheld_is_audited_without_it():
    """E208: a possible explanation whose description is withheld cites only its linked-details note; the audit gives no
    description and says why, and the checks of a shown description are reported."""
    bundle, mapping, knowledge = _releases()
    kept = _candidate("A", {"fx.signal_alpha": ["s1"], "fx.signal_beta": ["s1"], "fx.signal_gamma": ["s1"]})
    bundle = bundle.model_copy(update={"candidates": [
        kept.model_copy(update={"explanation": "", "evidence_ids": ["A.links"]}), *bundle.candidates[1:]]})  # fmt: skip
    rows = {r["Condition"]: r for r in audit(bundle, mapping, knowledge, None, NOW)}
    assert rows["A"]["Possible explanation"] == "yes" and rows["A"]["Description"] == ""
    assert rows["A"]["Description withheld"] == "by the description checks"
    assert rows["B"]["Description withheld"] == "" and rows["B"]["Description checks"] == ""
    assert rows["A"][SPECIFIC] == "no description shown"  # not counted as sharing an empty page with the others
