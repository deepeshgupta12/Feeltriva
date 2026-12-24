"""E200 and milestone 4A (the owner's audit of 2026-12-24): concepts shown to the person in the same words as an urgency
sign are screened as that sign, and only the rule's "present" of the sign is widened; the audit groups what is shown alike
and lists, never merges, what may mean the same. Invented fixture concepts only."""

from __future__ import annotations

from feeltriva_api.alike import twins, with_twins
from feeltriva_api.concept_audit import audit
from feeltriva_clinical import Facts, load_fixture_bundle, screen


def _bundle_with_twin(name_of_twin: str = "Fixture escalation marker (sample)"):
    bundle = load_fixture_bundle()
    epsilon = bundle.feature("fx.signal_epsilon")
    features = [f.model_copy(update={"preferred_name": name_of_twin}) if f.feature_id == "fx.signal_epsilon" else f
                for f in bundle.features]  # fmt: skip
    assert epsilon is not None
    return bundle.model_copy(update={"features": features})


def test_a_concept_shown_with_the_name_of_a_sign_is_its_twin_and_meets_the_rule():
    bundle = _bundle_with_twin()
    assert twins(bundle) == {"fx.escalation_marker": ["fx.signal_epsilon"]}
    widened = with_twins(bundle)
    assert screen(widened, Facts({"fx.signal_epsilon": "present"}, {})).escalation is not None
    assert (
        screen(bundle, Facts({"fx.signal_epsilon": "present"}, {})).escalation is None
    )  # the stored rule is unchanged
    assert screen(widened, Facts({"fx.signal_epsilon": "absent"}, {})).escalation is None


def test_nothing_changes_when_no_concept_is_shown_like_a_sign():
    bundle = load_fixture_bundle()
    assert twins(bundle) == {} and with_twins(bundle) is bundle


def test_only_a_present_is_widened_never_an_absence_or_a_count():
    bundle = _bundle_with_twin()
    rule = bundle.rules[0].model_copy(update={"condition_ast": {"op": "and", "args": [
        {"op": "absent", "feature": "fx.escalation_marker"},
        {"op": "at_least", "n": 1, "features": ["fx.escalation_marker"]}]}})  # fmt: skip
    widened = with_twins(bundle.model_copy(update={"rules": [rule, *bundle.rules[1:]]}))
    assert widened.rules[0].condition_ast == rule.condition_ast


def test_the_audit_groups_what_is_shown_alike_and_only_lists_what_may_be_alike():
    found = audit(_bundle_with_twin())
    (group,) = [g for g in found["groups"] if any(c["feature_id"] == "fx.signal_epsilon" for c in g["concepts"])]
    assert group["kinds"] == ["same name", "shared name or alias"] and group["differ_in_urgency"]
    assert found["twins"] == {"fx.escalation_marker": ["fx.signal_epsilon"]}
    assert all({"a", "b", "differ_in_urgency", "conditions_linked_to_both"} == set(p) for p in found["possibly_alike"])


def test_the_twins_the_service_screens_alike_are_the_recorded_version():
    """E200, the owner's audit of 2026-12-24: the urgency equivalences are versioned behaviour. If the bundle gives other
    twins, this fails until the new set is recorded as a new version and reviewed."""
    import json
    from pathlib import Path

    import pytest
    from feeltriva_clinical import ReleaseBundle

    serving = Path("data/derived/serving_bundle.json")
    if not serving.exists():
        pytest.skip("the serving bundle is written outside Git (data/derived)")
    recorded = json.loads(Path("packages/clinical/feeltriva_clinical/drafts/urgency_twins.json").read_text())
    bundle = ReleaseBundle.model_validate(json.loads(serving.read_text(encoding="utf-8")))
    found = {(sign, twin) for sign, ts in twins(bundle).items() for twin in ts}
    assert found == {(p["sign"], p["twin"]) for p in recorded["pairs"]}, recorded["version"]
    assert recorded["status"].startswith("pending")
