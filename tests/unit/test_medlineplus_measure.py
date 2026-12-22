"""E2E1g3c4 (E179): the measurement's arithmetic, its refusal of a changed frozen file, and the cause it gives a missed
passage. Invented rows and pages; nothing read from the database and nothing sent."""

from __future__ import annotations

import pytest
from feeltriva_ingestion.medlineplus_evidence import Topic, _sentences
from feeltriva_ingestion.medlineplus_measure import FrozenFileChanged, cause, confusion, frozen, scores
from feeltriva_ingestion.medlineplus_review import page_text

C = "rules-2 with approved other names"


def _row(label: str, status: str, stratum: str = "s") -> dict[str, str]:
    return {"label": label, C: status, "stratum": stratum}


def test_scores_count_the_cases_and_keep_unsure_labels_out():
    rows = [_row("Directly supported", "directly_supported")] * 12 + [
        _row("Directly supported", "no_evidence_found")
    ] * 4
    rows += [_row("No evidence found", "directly_supported"), _row("Ambiguous", "directly_supported")]
    s = scores(rows, "direct relationship identification", C)
    assert (s["tp"], s["fp"], s["fn"], s["n"], s["said"], s["true"]) == (12, 1, 4, 17, 13, 16)
    assert round(s["precision"], 4) == round(12 / 13, 4) and s["recall"] == 0.75
    assert scores(rows[:5], "direct relationship identification", C)["precision"] is None  # fewer than 10 behind it
    weighted = scores([_row("Directly supported", "no_evidence_found", "rare")] + rows[:12],
                      "direct relationship identification", C, {"s": 1.0, "rare": 10.0})  # fmt: skip
    assert weighted["recall"] == 12 / 22
    assert confusion(rows, C)[0][0] == 12  # labels down, statuses across


def test_a_changed_frozen_file_stops_the_measurement(tmp_path):
    path = tmp_path / "labels.csv"
    path.write_text("a,b\n1,2\n")
    with pytest.raises(FrozenFileChanged):
        frozen(path, "0" * 64)


def test_a_missed_passage_is_given_its_cause_in_the_text_the_reviewer_read():
    page = Topic("Liver Diseases", "https://example.org/liver", (), tuple(_sentences(
        "<p>There are many kinds of liver diseases:</p><ul><li>Diseases caused by viruses, such as hepatitis A.</li>"
        "<li>Liver cancer.</li></ul><p>Hay fever is a type of allergy that pollen triggers. Pollen can trigger a type "
        "of allergy called hay fever.</p>")))  # fmt: skip
    text, longer = page_text(page), frozenset()
    names = ({"hepatitis a"}, {"liver disease"})
    quoted = (
        "There are many kinds of liver diseases:\n  - Diseases caused by viruses, such as hepatitis A."  # multi-line
    )
    assert cause(quoted, names, text, longer) == "structure"
    assert cause(quoted + " || Liver cancer.", names, text, longer) == "context"
    assert cause("Pollen can trigger a type of allergy called hay fever.", ({"pollen allergy"}, {"allergy"}), text,
                 longer) == "terminology"  # fmt: skip
    assert cause("A sentence nowhere in the file.", names, text, longer) == "not found"


def test_f1_is_zero_when_nothing_said_is_true_and_unavailable_only_when_a_part_is():
    """E2E1g3d0 (E180), the owner's case: 24 rows, 0 true positives, 12 false positives, 12 false negatives."""
    rows = [_row("No evidence found", "directly_supported")] * 12 + [
        _row("Directly supported", "no_evidence_found")
    ] * 12
    s = scores(rows, "direct relationship identification", C)
    assert (s["tp"], s["fp"], s["fn"], s["precision"], s["recall"], s["f1"]) == (0, 12, 12, 0.0, 0.0, 0.0)
    assert scores(rows[:12], "direct relationship identification", C)["f1"] is None  # recall has no case behind it


def test_the_pinned_source_file_is_read_and_a_newer_or_changed_one_is_not(tmp_path):
    from feeltriva_ingestion.medlineplus_measure import PINNED, pinned

    (tmp_path / "mplus_topics_compressed_2099-01-01.zip").write_bytes(b"newer")  # a later download is ignored
    with pytest.raises(FrozenFileChanged, match="missing"):
        pinned(None, PINNED, tmp_path)  # the pinned file is checked before anything else is read
    (tmp_path / PINNED["source_file"]).write_bytes(b"changed")
    with pytest.raises(FrozenFileChanged, match="SHA-256"):
        pinned(None, PINNED, tmp_path)


def _measured(monkeypatch, capsys, stored: dict[str, str | None], outside: dict | None = None) -> tuple[int, str]:
    """The command run on one invented reference row whose stored readings are `stored`, its page read in memory."""
    import sys

    import feeltriva_api.db
    from feeltriva_ingestion import medlineplus_measure
    from feeltriva_ingestion.medlineplus_audit import CONFIGURATIONS

    page = Topic("Alpha Condition", "https://example.org/a", (), tuple(_sentences(
        "<p>There are two types of alpha condition:</p><ul><li>Gamma condition is the rarer one.</li></ul>")))  # fmt: skip
    row = {"review_id": "R001", "set": "evaluation", "stratum": "s", "relationship_id": "rel_1", "relation": "subtype_of",
           "left_id": "dis_c", "right_id": "dis_a", "says": "gamma — subtype of — alpha", "label": "Directly supported",
           "passages": "Gamma condition is the rarer one.", **dict(zip(CONFIGURATIONS, stored.values(), strict=True))}  # fmt: skip
    catalogue = {"rel_1": (None, dict(zip(CONFIGURATIONS, stored.values(), strict=True))), **(outside or {})}
    context = {"names": {"dis_a": ["alpha condition"], "dis_c": ["gamma condition"]}, "aliases": {}, "topics": [page],
               "catalogue": catalogue}  # fmt: skip
    monkeypatch.setattr(medlineplus_measure, "load", lambda db: ([row], {}, context))
    monkeypatch.setattr(feeltriva_api.db, "Database", lambda url: None)
    monkeypatch.setattr(sys, "argv", ["medlineplus_measure"])
    code = medlineplus_measure.main()
    return code, capsys.readouterr().out


def test_a_missing_stored_reading_stops_the_measurement_and_is_named(monkeypatch, capsys):
    """E2E1g3d0 follow-up (E181), the owner's finding: a row without a reading was left out and the rest measured."""
    full = dict.fromkeys(("first", "plain", "current"), "directly_supported")
    assert _measured(monkeypatch, capsys, full)[0] == 0
    code, out = _measured(monkeypatch, capsys, {**full, "plain": None})
    assert code == 1 and "R001 (rel_1) rules-2 without other names: no stored reading" in out and "precision" not in out


def test_a_stored_reading_the_code_does_not_reproduce_stops_the_measurement_and_is_named(monkeypatch, capsys):
    """E2E1g3d0 follow-up (E181), the owner's finding: 119 of 120 reproduced was reported and the measurement went on."""
    stored = {"first": "directly_supported", "plain": "no_evidence_found", "current": "directly_supported"}
    code, out = _measured(monkeypatch, capsys, stored)
    assert code == 1 and "precision" not in out
    assert "R001 (rel_1) rules-2 without other names: stored no_evidence_found, re-read directly_supported" in out


def test_a_relationship_of_the_catalogue_without_a_stored_reading_stops_the_measurement(monkeypatch, capsys):
    """E2E1g3d1.1 (E183), the owner's finding: one reading outside the 133 removed, and 375 relationships were counted."""
    from feeltriva_ingestion.medlineplus_audit import CONFIGURATIONS

    full = dict.fromkeys(("first", "plain", "current"), "directly_supported")
    missing = {"rel_2": (None, {**dict.fromkeys(CONFIGURATIONS, "no_evidence_found"), CONFIGURATIONS[2]: None})}
    code, out = _measured(monkeypatch, capsys, full, missing)
    assert code == 1 and "rel_2 (of the 2 relationships) rules-2 with approved other names: no stored reading" in out


def test_a_measurement_counts_the_frozen_catalogue_and_refuses_a_relationship_missing_or_changed(tmp_path):
    """E2E1g3d2a (E184), the owner's finding: a relationship removed from the input left 375 counted, and relationships
    added later (the evaluation batch) must not move a past measurement."""
    import hashlib
    import json
    from types import SimpleNamespace

    from feeltriva_ingestion.medlineplus_measure import IncompleteMeasurement, in_catalogue

    frozen_rows = [{"relationship_id": f"rel_{n}", "left_id": "dis_a", "relation": "subtype_of", "right_id": f"dis_{n}"}
                   for n in (1, 2)]  # fmt: skip
    path = tmp_path / "catalogue.json"
    path.write_text(json.dumps({"relationships": frozen_rows}))
    sha = hashlib.sha256(path.read_bytes()).hexdigest()

    def found(*rows):
        return {r["relationship_id"]: (SimpleNamespace(**{k: v for k, v in r.items() if k != "relationship_id"}), "x")
                for r in rows}  # fmt: skip

    added = {
        **found(*frozen_rows),
        **found({"relationship_id": "rel_9", "left_id": "a", "relation": "x", "right_id": "b"}),
    }
    assert list(in_catalogue(added, path, sha)) == ["rel_1", "rel_2"]  # the one added since is left out
    with pytest.raises(IncompleteMeasurement, match="rel_2: a relationship of the frozen catalogue is missing"):
        in_catalogue(found(frozen_rows[0]), path, sha)
    with pytest.raises(IncompleteMeasurement, match="rel_2: changed since it was frozen"):
        in_catalogue(found(frozen_rows[0], {**frozen_rows[1], "relation": "broader_than"}), path, sha)
    with pytest.raises(FrozenFileChanged):
        in_catalogue(added, path, "0" * 64)
