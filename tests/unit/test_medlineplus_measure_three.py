"""E2E1g3d1 (E182): the development measurement of rules version 3 refuses a missing or unreproduced reading of
version 3, as the measurement of E179 does for versions 1 and 2. Invented rows and page; nothing read or sent."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from feeltriva_ingestion import medlineplus_audit, medlineplus_measure_three, medlineplus_rules_three
from feeltriva_ingestion.medlineplus_audit import CONFIGURATIONS
from feeltriva_ingestion.medlineplus_evidence import Topic
from feeltriva_ingestion.medlineplus_measure import IncompleteMeasurement
from feeltriva_ingestion.medlineplus_rules_three import sentences


def _measure(monkeypatch, stored: str | None):
    import feeltriva_api.condition_aliases

    page = Topic(
        "Other",
        "https://example.org/o",
        (),
        tuple(sentences("<p>Pollen can trigger a type of delta called gamma.</p>")),
    )
    row = {"review_id": "R001", "set": "evaluation", "stratum": "s", "relationship_id": "rel_1", "relation": "subtype_of",
           "left_id": "dis_g", "right_id": "dis_d", "label": "Directly supported", "passages": "",
           **dict.fromkeys(CONFIGURATIONS, "no_evidence_found")}  # fmt: skip
    context = {"names": {"dis_g": ["gamma"], "dis_d": ["delta"]}, "aliases": {}, "topics": [page]}
    reading = None if stored is None else SimpleNamespace(status=stored)
    found = (SimpleNamespace(relationship_id="rel_1"), {CONFIGURATIONS[2]: reading})
    monkeypatch.setattr(medlineplus_measure_three, "load", lambda db: ([row], {"source_version": "v"}, context))
    monkeypatch.setattr(medlineplus_measure_three, "check", lambda rows, context: None)
    monkeypatch.setattr(feeltriva_api.condition_aliases, "approved", lambda db: {})
    monkeypatch.setattr(medlineplus_rules_three, "parse", lambda path: {})
    monkeypatch.setattr(medlineplus_audit, "readings", lambda db, version, aliases, methods: [found])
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
