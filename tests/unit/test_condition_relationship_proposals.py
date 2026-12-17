"""E2E1g3a (E174): relationships between conditions proposed from the owner's pairs and MONDO's hierarchy. Invented
MONDO terms; no database, nothing read from disk."""

from __future__ import annotations

from feeltriva_ingestion.condition_relationships import OWNER, propose

TERMS = {
    "T_root": ("disease", ()),
    "T_lung": ("lung disorder", ("T_root",)),
    "T_pneu": ("pneumothorax", ("T_lung",)),
    "T_fsp": ("familial spontaneous pneumothorax", ("T_pneu",)),
    "T_inf": ("infectious disease", ("T_root",)),
    "T_meas": ("measles", ("T_inf",)),
}
NAMES = {"d1": "spontaneous pneumothorax", "d2": "pneumothorax", "d3": "lung disease", "d4": "yeast infection",
         "d5": "measles"}  # fmt: skip
LINKS = {  # d1 and d4 are linked loosely (a person confirmed a near term), the others by an exact name
    "d1": {("T_fsp", "reviewer_confirmed")},
    "d2": {("T_pneu", "exact_label")},
    "d3": {("T_lung", "exact_synonym")},
    "d4": {("T_inf", "reviewer_confirmed")},
    "d5": {("T_meas", "exact_label")},
}
PAIRS = (
    ("spontaneous pneumothorax", "subtype_of", "pneumothorax", "Parent-child relationship", None, False),
    ("nowhere", "stage_of", "pneumothorax", "Invented", "An invented reason.", True),
)


def test_the_owners_pair_carries_the_owners_words_and_what_mondo_says_through_any_link():
    proposals, missing = propose(NAMES, LINKS, TERMS, "2026-11-03", PAIRS)
    assert missing == ["nowhere"]
    owner = proposals[0]
    assert (owner["left"], owner["relation"], owner["right"], owner["by"], owner["implication"]) == (
        "d1", "subtype_of", "d2", OWNER, None)  # fmt: skip
    # The loose link shows: the term MONDO places under pneumothorax is not the condition's own name.
    assert [e["says"] for e in owner["evidence"]] == [
        "The owner: Parent-child relationship.",
        "MONDO 2026-11-03: our 'spontaneous pneumothorax' is linked to its term 'familial spontaneous pneumothorax', "
        "our 'pneumothorax' to 'pneumothorax'; 'familial spontaneous pneumothorax' stands 1 level(s) under "
        "'pneumothorax'",
    ]


def test_mondo_proposes_a_subtype_only_through_links_that_match_a_conditions_own_name():
    proposals, _ = propose(NAMES, LINKS, TERMS, "2026-11-03", PAIRS)
    mondo = [(p["left"], p["relation"], p["right"], p["implication"]) for p in proposals if p["by"].startswith("MONDO")]
    # Pneumothorax under lung disease: both linked by their own names. Measles is not made a subtype of "yeast
    # infection" through that name's loose link to "infectious disease", and the owner's pair is not proposed twice.
    assert mondo == [("d2", "subtype_of", "d3", None)]
    assert "stands 1 level(s) under 'lung disorder'" in proposals[-1]["evidence"][0]["says"]


def test_a_pair_the_owner_proposed_is_not_proposed_again_by_mondo_in_either_direction():
    pairs = (("lung disease", "broader_than", "pneumothorax", "Invented", None, False),)
    proposals, _ = propose(NAMES, LINKS, TERMS, "2026-11-03", pairs)
    assert [(p["left"], p["relation"], p["right"]) for p in proposals] == [("d3", "broader_than", "d2")]
    assert "'pneumothorax' stands 1 level(s) under 'lung disorder'" in proposals[0]["evidence"][1]["says"]
