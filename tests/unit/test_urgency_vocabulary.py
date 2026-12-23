"""Milestone 1B (E195): the urgency vocabulary draft is complete against the rules and wholly pending."""

from __future__ import annotations

import json

import pytest
from feeltriva_clinical import ReleaseBundle, referenced_features
from feeltriva_clinical.urgency_vocabulary import SERVING, approved, check, load


def test_nothing_in_the_draft_is_approved_so_nothing_reaches_the_product():
    draft = load()
    assert all(p["status"] == "pending" for s in draft["signs"] for p in s["proposed"])
    assert not any(approved(draft).values())


def test_the_crushing_chest_pain_wording_is_among_the_proposals():
    proposed = {p["expression"] for s in load()["signs"] for p in s["proposed"]}
    assert {"pain in the middle of my chest", "crushing pain in my chest", "short of breath"} <= proposed


@pytest.mark.skipif(not SERVING.exists(), reason="the serving bundle is written outside Git (data/derived)")
def test_every_symptom_the_rules_read_belongs_to_a_sign_of_the_draft():
    bundle = ReleaseBundle.model_validate(json.loads(SERVING.read_text(encoding="utf-8")))
    draft = load()
    assert check(draft, bundle) == []
    read = {bundle.feature(f).preferred_name for r in bundle.rules if r.action.type == "escalate"
            for f in referenced_features(r.condition_ast)}  # fmt: skip
    assert read == {n for s in draft["signs"] for n in s["canonical_features"]}
