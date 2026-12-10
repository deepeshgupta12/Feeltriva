"""M4.2: the data cards, the check that a training configuration names only eligible sources, and the parts
of the archive-11 investigation, on invented data. Nothing here reads a file outside Git: the investigation
on the real archives is in `tests/ingestion/test_archive11_investigation_run.py`."""

from __future__ import annotations

import csv
import io
import sys
import zipfile
from collections import Counter
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
from feeltriva_training import archive11 as a11
from feeltriva_training import eligibility as cards

ROOT = Path(__file__).resolve().parents[2]


def test_only_the_source_with_documented_labels_rights_and_meanings_may_train_a_model():
    # Since the owner's answer on label origin (E135): the sources whose labels are as published on Kaggle too.
    # Since the owner's decision to add archive 11 and measure it (E154): archive 11 too, alone.
    assert cards.eligible_sources() == ["archive 11", "archive 12", "archive 14", "archive 15", "archive 16"]
    assert set(cards.CARDS) == {f"archive {n}" for n in range(11, 17)}
    for name in ("archive 12", "archive 14", "archive 16"):
        origin = cards.CARDS[name].label_origin
        assert origin.documented and "E135" in origin.basis and "not stated" in origin.said, name
    # Archive 11: its labels' origin is still not known; the owner's decision is on record, and what M4.2 measured is
    # kept on the card and reported beside every score, and it is trained only alone.
    eleven = cards.CARDS["archive 11"]
    assert (
        eleven.label_origin.documented
        and "E154" in eleven.label_origin.basis
        and "not known" in eleven.label_origin.said
    )
    assert any("median rank 76" in note for note in eleven.notes)
    assert any("alone" in condition for condition in eleven.conditions)
    assert cards.CARDS["archive 13"].reasons() == ["it holds no case rows: texts only, no label with what was observed"]
    # What archive 15 may be used for, it may be used for only under its conditions.
    assert any("simulated" in condition for condition in cards.CARDS["archive 15"].conditions)


def test_a_training_configuration_naming_an_ineligible_or_unknown_source_is_refused():
    assert cards.check_training_sources(["archive 15"]) == ["archive 15"]
    assert cards.check_training_sources(["archive 15", "archive 12"]) == ["archive 15", "archive 12"]
    assert cards.check_training_sources(["archive 11"]) == ["archive 11"]
    for refused in (["archive 13"], ["archive 15", "archive 13"], ["archive 99"], []):
        with pytest.raises(cards.IneligibleSource):
            cards.check_training_sources(refused)
    with pytest.raises(cards.IneligibleSource) as said:
        cards.check_training_sources(["archive 15", "archive 99", "archive 13"])
    assert (
        "archive 99:" in str(said.value) and "archive 13:" in str(said.value) and "archive 15:" not in str(said.value)
    )


def test_a_source_becomes_eligible_only_when_every_point_is_on_record():
    card = replace(cards.CARDS["archive 12"], label_origin=cards.Fact("not known", False, "none"))
    assert not card.eligible
    answered = cards.Fact("assigned by a clinician", True, "an owner's decision")
    assert replace(card, label_origin=answered).eligible
    assert not replace(card, label_origin=answered, rights=cards.Fact("unknown", False, "none")).eligible
    assert not replace(card, label_origin=answered, evidence_against=("a finding",)).eligible  # a measurement excludes


def test_the_data_cards_document_is_written_from_the_module():
    assert (ROOT / "docs" / "DATA_CARDS.md").read_text() == cards.markdown(), (
        "run: uv run python -m feeltriva_training.eligibility --write docs/DATA_CARDS.md"
    )


def test_column_headings_become_terms_that_other_sources_can_share():
    assert a11.term("rare_symptom_renal_cysts_rare") == "renal cysts"
    assert a11.term("symptom_weight_gain_symptom") == "weight gain"
    assert a11.term("Dry_Cough") == "dry cough"
    assert a11.label_name(" Irritable_Bowel_Syndrome ") == "irritable bowel syndrome"


def _profiles(patterns: dict[str, list[float]], terms: list[str]) -> a11.Profiles:
    return (
        {name: dict(zip(terms, shares, strict=True)) for name, shares in patterns.items()},
        Counter(dict.fromkeys(patterns, 100)),
        set(terms),
    )


def test_labels_that_sit_where_the_same_names_sit_elsewhere_are_found_and_shifted_labels_are_not():
    rng = np.random.default_rng(5)
    terms = [f"t{i}" for i in range(30)]
    names = [f"condition {c}" for c in "abcdef"]
    patterns = {name: rng.random(30).tolist() for name in names}
    elsewhere = _profiles(patterns, terms)
    same = a11.summary(a11.name_matches(_profiles(patterns, terms), elsewhere, set(terms)))
    assert (same["same_name_closest"], same["names"], same["median_rank_of_the_same_name"]) == (6, 6, 1.0)
    # The same patterns, each under the next condition's name.
    shifted = {names[i]: patterns[names[(i + 1) % 6]] for i in range(6)}
    moved = a11.summary(a11.name_matches(_profiles(shifted, terms), elsewhere, set(terms)))
    assert moved["same_name_closest"] == 0 and all(m["closest"] != m["name"] for m in moved["matches"])
    # A name with too few rows in either source is not compared.
    few = _profiles(patterns, terms)
    few[1]["condition a"] = 3
    assert "condition a" not in {m["name"] for m in a11.name_matches(few, elsewhere, set(terms))}


def test_hiding_columns_moves_the_baseline_towards_naming_the_most_common_label():
    rng = np.random.default_rng(11)
    y = rng.choice(5, size=4000, p=[0.4, 0.15, 0.15, 0.15, 0.15])
    # The most common label has no pattern of its own; each other label is a little more often 1 on its columns.
    share = np.full((5, 40), 0.3)
    for label in range(1, 5):
        share[label, label * 8 : label * 8 + 8] = 0.45
    X = (rng.random((4000, 40)) < share[y]).astype(float)
    cases = a11.Cases([f"l{i}" for i in range(5)], y, X, [f"c{i}" for i in range(40)])
    train, test = np.arange(3000), np.arange(3000, 4000)
    found = a11.towards_the_prior(cases, train, test)
    named = [row["named_the_most_common_label"] for row in found]
    assert named == sorted(named) and named[-1] == 1.0 and named[0] < 0.9
    # With no column seen, the baseline is the prior: it names the most common label, and is right as often.
    assert found[-1]["accuracy"] == pytest.approx(float((y[test] == 0).mean()))


def test_the_split_is_the_supplied_scripts():
    import hashlib

    X = np.array([[0, 1, 1], [1, 0, 0], [1, 1, 1], [0, 0, 0]], dtype=float)
    train, validation, test = a11.supplied_split(X)
    part = [int(hashlib.sha256(bytes(int(v) for v in row)).hexdigest()[:8], 16) % 100 for row in X]
    assert [i for i, p in enumerate(part) if p < 70] == train.tolist()
    assert [i for i, p in enumerate(part) if p >= 85] == test.tolist()
    assert len(train) + len(validation) + len(test) == 4


def test_label_patterns_are_read_from_an_archive_with_repeated_headings(tmp_path):
    rows = [
        ["diseases", "Cough", "cough", "symptom_fever"],
        ["Flu_x", "1", "0", "1"],
        ["flu x", "0", "1", "0"],
        ["Cold y", "0", "0", "0"],
        ["broken", "1"],  # a row of the wrong length is left out
    ]
    text = io.StringIO()
    csv.writer(text).writerows(rows)
    with zipfile.ZipFile(tmp_path / "invented.zip", "w") as z:
        z.writestr("small.csv", "x\n")
        z.writestr("matrix.csv", text.getvalue())
    profiles, counts, terms = a11.label_profiles(tmp_path / "invented.zip")
    assert terms == {"cough", "fever"} and counts == Counter({"flu x": 2, "cold y": 1})
    # "Cough" and "cough" are one term, present when either column is 1.
    assert profiles["flu x"] == {"cough": 1.0, "fever": 0.5} and profiles["cold y"] == {"cough": 0.0, "fever": 0.0}


def test_the_investigation_says_what_is_missing_and_writes_nothing(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["archive11", "--sources", str(tmp_path), "--output", str(tmp_path / "o.json")])
    assert a11.main() == 2 and not (tmp_path / "o.json").exists()
    assert "archive(11).zip" in capsys.readouterr().err
