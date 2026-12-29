"""The owner's source review of 2026-12-29, item 9 (E208): checks that a description describes the condition it is shown
for. A biography, a subject that is not a person's health, a medicine described instead of a condition, a qualifier the
text contradicts and a page listing several meanings are withheld by the serving bundle, the condition keeping its place;
a text cut off before the list it introduces is reported for review. Invented names, people and pages only; the last test
reads the serving bundle on this machine when it is there."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from feeltriva_api.description_checks import WITHHOLD, problems, withholds

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize(
    ("name", "text", "url", "found"),
    [
        ("injury to the elbow", "Zed Quorn is a Ruritanian professional chess player. He won a cup.", "", "a person's biography"),
        ("injury to the elbow", "Ann Vell was a Ruritanian homemaker, known as the mother of a singer.", "", "a person's biography"),
        ("injury to the trunk", "Frost crack is the splitting of bark after a cold night.", "", "a subject that is not a person's health"),
        ("acute wheezing", "Zorolol is a class of medications used to manage the heart rhythm.", "", "a medicine, not a condition"),
        ("noninfectious colitis", "Colitis, also known as infectious colitis, is an inflammation of the colon.", "", "says infectious, the name says noninfectious"),
        ("invented sclerosis", "Invented sclerosis may refer to:Sclerosis one Sclerosis two", "", "a page listing several meanings"),
        ("ivt", "IVT most often refers to invented vein thrombosis.", "https://en.wikipedia.org/wiki/IVT_(disambiguation)", "a page listing several meanings"),
        ("invented pain", "Invented pain can cause:", "", "ends before the list it introduces"),
    ],
)  # fmt: skip
def test_each_kind_of_wrong_description_is_found(name, text, url, found):
    assert found in problems(name, text, url)


@pytest.mark.parametrize(
    ("name", "text"),
    [
        ("invented arthritis", "Invented arthritis is a long-term disorder of the joints. Its names may refer to the knee."),
        ("invented stimulant use", "Invented coca is a stimulant drawn from the leaves of a plant."),
        ("infectious colitis", "Colitis, also known as infectious colitis, is an inflammation of the colon."),
        ("invented withdrawal", "Invented withdrawal is a set of symptoms after a drug is stopped."),
        ("invented hand injury", "A hand injury is damage to the hand from a fall or overuse."),
    ],
)  # fmt: skip
def test_a_description_of_the_condition_is_not_flagged(name, text):
    assert problems(name, text, "https://example.org/page") == []


def test_only_a_wrong_subject_is_withheld_and_a_cut_off_text_is_reported():
    assert "ends before the list it introduces" not in WITHHOLD
    assert {"a person's biography", "a page listing several meanings", "a medicine, not a condition"} <= WITHHOLD


def test_the_serving_bundle_serves_no_description_these_checks_withhold():
    """A regression guard on the bundle written on this machine: none of its descriptions has a problem that withholds."""
    path = ROOT / "data" / "derived" / "serving_bundle.json"
    if not path.exists():
        pytest.skip("no serving bundle on this machine")
    bundle = json.loads(path.read_text(encoding="utf-8"))
    evidence = {e["evidence_id"]: e for e in bundle["evidence"]}
    served = [
        (c["name"], evidence[c["description_evidence_id"]])
        for c in bundle["candidates"]
        if c.get("description_evidence_id")
    ]
    assert served, "the bundle cites no description"
    wrong = [(name, problems(name, e["excerpt"], e.get("source_url") or "")) for name, e in served
             if withholds(name.lower(), e["excerpt"], e.get("source_url") or "")]  # fmt: skip
    assert wrong == []


def test_a_definition_that_says_refers_to_is_not_a_page_of_several_meanings():
    """Measured: "Neurofibromatosis (NF) refers to a group of ..." and ten more right descriptions were caught by a rule
    that took "X refers to" for a page listing several meanings."""
    text = "Invented neuropathy refers to a group of invented conditions in which nerves are damaged."
    assert problems("invented neuropathy", text, "https://example.org/page") == []


def test_a_contradicted_qualifier_is_withheld():
    assert withholds("noninfectious colitis", "Colitis, also known as infectious colitis, is an inflammation.", "")
