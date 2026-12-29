"""The owner's source review of 2026-12-29 (E208): a description whose page does not describe its condition is withheld
from the result card, from the evidence the explanation is written from and from the condition page. Every passage of
that page is withheld for that condition (otherwise the next passage of the same page would take its place, BUG-093);
a description of the condition from another page may still be cited, and a condition left with none is not a possible
explanation (E153 (3)). The stored rows are not changed. Invented names and pages."""

from __future__ import annotations

import json
from datetime import UTC, datetime

from feeltriva_api.description_checks import WITHHELD, withheld_sources
from feeltriva_api.serving_bundle import _possible_explanations

BAD, GOOD = "https://example.org/unrelated", "https://example.org/right"


def _knowledge() -> tuple[dict, dict]:
    def described(statement_id, url, start):
        return {"statement_id": statement_id, "resolves_to": "dis_x", "statement_type": "description",
                "text": f"Invented {statement_id}.", "sources": [{"source_id": "s1", "source_url": url,
                "text_span": {"char_start": start}}]}  # fmt: skip

    evidence = [{"feature_id": f"f_{n}", "resolves_to": "dis_x", "relationship": "co_occurs_in_source_sample",
                 "source_id": "s1", "statement_id": None} for n in "abc"]  # fmt: skip
    statements = [described("st_bad_open", BAD, 0), described("st_bad_later", BAD, 400), described("st_good", GOOD, 0)]
    mapping = {"features": [{"feature_id": f"f_{n}", "kind": "symptom"} for n in "abc"], "feature_mappings": [],
               "diseases": [{"disease_id": "dis_x", "preferred_name": "invented condition"}]}  # fmt: skip
    return {"statements": statements, "evidence": evidence, "sources": []}, mapping


def _cited(withheld):
    knowledge, mapping = _knowledge()
    candidates, evidence = _possible_explanations(knowledge, mapping, datetime.now(UTC), withheld)
    cited = {e.evidence_id for e in evidence}
    assert all(set(c.evidence_ids) <= cited for c in candidates)  # every citation resolves (E13)
    return [(c.description_evidence_id, c.explanation[:8], c.evidence_ids) for c in candidates]


def test_a_withheld_page_is_not_cited_by_any_of_its_passages():
    links = "dis_x.links"
    opening = [("st_bad_open", "Invented", ["st_bad_open", links])]
    assert _cited({}) == opening  # by itself the opening passage of the first page is cited
    # neither passage of the withheld page; the other page's is
    assert _cited({"dis_x": {BAD}}) == [("st_good", "Invented", ["st_good", links])]
    assert _cited({"dis_x": {BAD, GOOD}}) == [(None, "", [links])]  # kept, without a description or its citation
    assert _cited({"dis_other": {BAD}}) == opening  # withheld for one condition only


def test_the_withheld_list_names_conditions_and_pages_only():
    content = json.loads(WITHHELD.read_text(encoding="utf-8"))
    entries = content["withheld"]
    assert len(entries) == 87 and {e["action"] for e in entries} == {"Remove", "Too narrow"}
    assert all(set(e) == {"disease_id", "condition", "source_url", "review_code", "action", "reason"} for e in entries)
    assert len({(e["disease_id"], e["source_url"]) for e in entries}) == 87
    assert sum(len(urls) for urls in withheld_sources().values()) == 87


def test_a_page_the_checks_catch_is_withheld_by_all_its_passages():
    """A page listing several meanings is caught by its opening passage; its later passage is not cited either."""
    knowledge, mapping = _knowledge()
    knowledge["statements"][0]["text"] = "Invented condition may refer to:Invented one Invented two"
    candidates, _ = _possible_explanations(knowledge, mapping, datetime.now(UTC), {})
    assert [c.description_evidence_id for c in candidates] == ["st_good"]  # not st_bad_later, of the same page


def test_a_later_passage_the_checks_catch_does_not_withhold_the_page():
    """Only the passage that would be shown is checked (measured: a later passage naming a medicine withheld 26 right
    descriptions, breast cancer among them, when every passage was checked)."""
    knowledge, mapping = _knowledge()
    knowledge["statements"][1]["text"] = "Invented condition may refer to:Invented one Invented two"
    candidates, _ = _possible_explanations(knowledge, mapping, datetime.now(UTC), {})
    assert [c.description_evidence_id for c in candidates] == ["st_bad_open"]


def test_a_stored_result_loses_what_is_no_longer_served_and_keeps_the_rest():
    """The owner's audit of 006e065: a result reopened or answered again from its stored copy keeps the description, a
    generated explanation and their sources only while the cited evidence is still served and not withheld; the stored
    record itself is not changed. Invented evidence."""
    from types import SimpleNamespace as NS

    from feeltriva_api.description_checks import withdraw

    def candidate(disease, described):
        return {"disease_id": disease, "name": "Invented", "explanation": "Old words.", "description": "Old words.",
                "description_evidence_id": described, "evidence_ids": [described, f"{disease}.links"],
                "generated_explanation": {"text": "Why.", "evidence_ids": [described]}}  # fmt: skip

    body = {"candidates": [candidate("dis_old", "st_retired"), candidate("dis_ok", "st_ok")],
            "evidence_ids": ["st_retired", "dis_old.links", "st_ok", "dis_ok.links"],
            "evidence": [{"evidence_id": e, "source_url": None, "excerpt": "x"} for e in
                         ("st_retired", "dis_old.links", "st_ok", "dis_ok.links")]}  # fmt: skip
    served = {e: NS(source_url="https://example.org/" + e, excerpt="Served words.") for e in
              ("dis_old.links", "st_ok", "dis_ok.links")}  # fmt: skip
    out = withdraw(body, served)
    old, ok = out["candidates"]
    assert (old["description"], old["description_evidence_id"], old["explanation"], old["generated_explanation"]) == (
        None, None, "", None)  # fmt: skip
    assert old["evidence_ids"] == ["dis_old.links"]
    assert "st_retired" not in out["evidence_ids"] and all(e["evidence_id"] != "st_retired" for e in out["evidence"])
    assert ok == body["candidates"][1]  # still served: unchanged
    assert body["candidates"][0]["description"] == "Old words."  # the input is not changed


def test_a_stored_condition_left_with_no_evidence_is_not_shown_again():
    """No evidence, no claim: as a new result leaves out a condition whose evidence is unavailable."""
    from feeltriva_api.description_checks import withdraw

    body = {"candidates": [{"disease_id": "dis_gone", "name": "Invented", "evidence_ids": ["st_gone"]}],
            "evidence_ids": ["st_gone"], "evidence": [{"evidence_id": "st_gone"}]}  # fmt: skip
    out = withdraw(body, {})
    assert (out["candidates"], out["evidence_ids"], out["evidence"]) == ([], [], [])
