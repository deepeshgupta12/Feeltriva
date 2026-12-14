"""M5.7: "at least n of these details" in the rule grammar, and the order of possible explanations (decision E153)."""

from __future__ import annotations

import pytest
from feeltriva_clinical.bundle import CandidateDef
from feeltriva_clinical.rules import Facts, RuleValidationError, evaluate, referenced_features, validate_ast
from feeltriva_inference import BundleCandidateProvider

THREE = {"op": "at_least", "n": 3, "features": ["a", "b", "c", "d"]}


@pytest.mark.parametrize(
    ("presence", "expected"),
    [
        ({"a": "present", "b": "present", "c": "present"}, True),
        ({"a": "present", "b": "present", "c": "absent", "d": "absent"}, False),  # cannot reach three any more
        ({"a": "present", "b": "present", "c": "uncertain"}, None),  # not sure is not yet known
        ({"a": "present", "b": "present"}, None),
        ({}, None),
    ],
)
def test_at_least_counts_what_is_present_and_unknown_stays_unknown(presence, expected):
    assert evaluate(THREE, Facts(presence)) is expected


def test_at_least_names_its_details_and_is_validated():
    assert referenced_features(THREE) == ["a", "b", "c", "d"]
    validate_ast(THREE, {"a", "b", "c", "d"})
    for bad in (
        {"op": "at_least", "n": 0, "features": ["a"]},
        {"op": "at_least", "n": 2, "features": ["a"]},
        {"op": "at_least", "n": 1, "features": ["a", "a"]},
        {"op": "at_least", "n": 1, "features": ["z"]},
        {"op": "at_least", "n": True, "features": ["a"]},
    ):
        with pytest.raises(RuleValidationError):
            validate_ast(bad, {"a", "b", "c", "d"})


def _candidate(disease_id, name, features, sources):
    return CandidateDef(
        disease_id=disease_id,
        name=name,
        explanation="An invented description.",
        condition_ast={"op": "at_least", "n": 3, "features": features},
        evidence_ids=[f"{disease_id}.text"],
        link_sources=sources,
        status="approved",
    )


def test_possible_explanations_are_ordered_by_details_then_contradictions_then_sources_then_name():
    bundle = type("B", (), {})()
    bundle.candidates = [
        _candidate("d1", "zeta", ["a", "b", "c"], {"a": ["s1"], "b": ["s1"], "c": ["s1"]}),
        _candidate("d2", "eta", ["a", "b", "c", "d"], {"a": ["s1"], "b": ["s2"], "c": ["s1"], "d": ["s1"]}),
        _candidate("d3", "theta", ["a", "b", "c", "e"], {}),
        _candidate("d4", "alpha", ["a", "b", "c"], {"a": ["s1"], "b": ["s1"], "c": ["s1"]}),
        _candidate("d5", "beta", ["a", "b", "c", "f", "g"], {}),
    ]
    facts = Facts({"a": "present", "b": "present", "c": "present", "d": "present", "e": "absent"})
    found = BundleCandidateProvider(bundle, clinical_mode=True).candidates(facts)  # type: ignore[arg-type]
    # d2: four details. Then three each: d4, d1 and d5 have nothing against them, d3 has one detail the person said
    # is not there, so it comes last; of the three, more sources first (d4 and d1 one each, d5 none), then the name.
    assert [m.disease_id for m in found] == ["d2", "d4", "d1", "d5", "d3"]
    assert found[-1].conflicting_features == ("e",)


def test_a_no_counts_against_a_condition_only_where_its_counted_sources_link_the_detail():
    """E160: a 'no' pushes down a condition only for details that a source other than archives 11 and 14 links to it;
    a 'yes' still counts for every linked detail."""
    bundle = type("B", (), {})()
    broad = _candidate("d1", "broad", ["a", "b", "c", "x"], {})
    broad = broad.model_copy(update={"counts_against": ["a", "b", "c"]})  # x is linked only by archive 11 or 14
    narrow = _candidate("d2", "narrow", ["a", "b", "c", "y"], {})  # no list: every linked detail counts, as before
    bundle.candidates = [broad, narrow]
    facts = Facts({"a": "present", "b": "present", "c": "present", "x": "absent", "y": "absent"})
    found = BundleCandidateProvider(bundle, clinical_mode=True).candidates(facts)  # type: ignore[arg-type]
    assert [(m.disease_id, m.conflicting_features) for m in found] == [("d1", ()), ("d2", ("y",))]


def test_among_equals_more_details_a_reliable_source_links_come_first():
    """E2E1e (E162): with as many matching details, more of them linked by a source other than archives 11 and 14 comes
    first, before fewer contradictions; archives 11 and 14 still count for a "yes"."""
    bundle = type("B", (), {})()
    broad = _candidate("d1", "alpha", ["a", "b", "c"], {}).model_copy(update={"counts_against": ["a"]})
    reliable = _candidate("d2", "zeta", ["a", "b", "c", "x"], {}).model_copy(update={"counts_against": ["a", "b", "x"]})
    bundle.candidates = [broad, reliable]
    facts = Facts({"a": "present", "b": "present", "c": "present", "x": "absent"})
    found = BundleCandidateProvider(bundle, clinical_mode=True).candidates(facts)  # type: ignore[arg-type]
    # Both have three details; zeta has two of them from a reliable source (and one "no" against it), alpha one.
    assert [m.disease_id for m in found] == ["d2", "d1"]
