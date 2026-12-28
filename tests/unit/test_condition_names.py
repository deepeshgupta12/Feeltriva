"""Milestone 5 (the owner's audit of 2026-12-28): condition names and description sources as a person reads them; the stored
names and sources are not changed, and the casing never changes a name's letters."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from feeltriva_api.condition_names import CASING, casing, expansion_pending, shown_name, source_title

WIKI = "https://en.wikipedia.org/wiki/"
SERVING = Path(__file__).resolve().parents[2] / "data" / "derived" / "serving_bundle.json"


@pytest.mark.parametrize(
    ("name", "page", "shown"),
    [
        ("irritable bowel syndrome", "Irritable_bowel_syndrome", "Irritable bowel syndrome"),
        ("chronic constipation", "Constipation", "Chronic constipation"),  # the title's own first capital is not copied
        ("von willebrand disease", "Von_Willebrand_disease", "Von Willebrand disease"),
        ("de quervain disease", "De_Quervain_syndrome", "De Quervain disease"),
        ("hepatitis b", "Hepatitis_B", "Hepatitis B"),
        ("vitamin b12 deficiency", "Vitamin_B12_deficiency", "Vitamin B12 deficiency"),
        ("hiv/aids", "HIV/AIDS", "HIV/AIDS"),
        ("covid-19", "COVID-19", "COVID-19"),
        ("ards", "Acute_respiratory_distress_syndrome", "ARDS"),
        ("pvcs", "Premature_ventricular_contraction", "PVCs"),
        ("gout", "Gout", "Gout"),
        ("pacs", "Long_COVID", "PACS"),  # from the casing file: the title does not settle it
        ("gerd", "Gastroesophageal_reflux_disease", "GERD"),
    ],
)
def test_a_name_is_shown_in_the_casing_its_cited_page_settles(name, page, shown):
    assert shown_name(name, WIKI + page) == shown


def test_without_a_cited_page_only_the_first_letter_changes():
    assert shown_name("open wound of the hand", None) == "Open wound of the hand"


def test_the_casing_file_changes_casing_only():
    entries = json.loads(CASING.read_text(encoding="utf-8"))["names"]
    assert entries and all(entry["shown"].lower() == name and entry["why"] for name, entry in entries.items())
    assert casing() == {name: entry["shown"] for name, entry in entries.items()}
    # E207: approved for display formatting only; an expansion is prepared and stays pending, never shown.
    assert expansion_pending("pacs") and not expansion_pending("gerd") and shown_name("pacs", None) == "PACS"


@pytest.mark.parametrize(
    ("stored", "url", "shown"),
    [
        ("archive(16).zip/symptom_Description_820_verified_v5.csv", WIKI + "Irritable_bowel_syndrome",
         "Wikipedia: Irritable bowel syndrome"),
        ("archive(13).zip/*.txt", None, "The source data set"),
        ("data.csv", "https://www.example.org/page", "example.org"),
        ("MedlinePlus", "https://medlineplus.gov/gerd.html", "MedlinePlus"),
        (None, None, "The source data set"),
    ],
)  # fmt: skip
def test_a_source_is_never_shown_by_its_file_name(stored, url, shown):
    assert source_title(stored, url) == shown


@pytest.mark.skipif(not SERVING.exists(), reason="the serving bundle is written outside Git (data/derived)")
def test_every_condition_of_the_serving_bundle_keeps_its_letters_and_no_source_is_a_file():
    bundle = json.loads(SERVING.read_text(encoding="utf-8"))
    for candidate in bundle["candidates"]:
        assert candidate["name"][:1].isupper() and candidate["name"] == candidate["name"].strip()
    for item in bundle["evidence"]:
        assert ".zip" not in item["source_title"] and ".csv" not in item["source_title"], item["source_title"]


def test_names_with_capitals_keep_the_order_of_the_stored_names():
    """Ties are broken by the name (E153); "ARDS" sorts before "Acne" by its capitals, "acne" before "ards" as stored."""
    from feeltriva_clinical import Facts
    from feeltriva_clinical.bundle import CandidateDef
    from feeltriva_inference import BundleCandidateProvider

    def one(disease_id: str, name: str) -> CandidateDef:
        return CandidateDef(disease_id=disease_id, name=name, explanation="x", evidence_ids=["e"], status="approved",
                            condition_ast={"op": "present", "feature": "f"})  # fmt: skip

    provider = BundleCandidateProvider.__new__(BundleCandidateProvider)
    provider._defs, provider._alike = [one("d.ards", "ARDS"), one("d.acne", "Acne")], {}
    provider._clinical_mode = True
    order = [m.name for m in provider.candidates(Facts({"f": "present"}))]
    assert order == ["Acne", "ARDS"]
