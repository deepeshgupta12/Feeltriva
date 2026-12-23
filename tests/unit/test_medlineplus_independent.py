"""E2E1g3d2c2 (E187): the independent labels received, checked, kept and measured, on invented sheets, pages and
readings. Nothing is read from the database and nothing is sent."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import os

import pytest
from feeltriva_ingestion.medlineplus_independent import FILLED, accepted, check, evaluate, kappa, pages_of, receive

HEADER = ["Review ID", "Left condition", "The proposal reads", *FILLED]
TEXT = (
    "Delta (https://example.org/delta)\nGamma is a type of delta.\n\n\nOmega (https://example.org/omega)\nOmega is rare."
    "\n\n\nBeta (https://example.org/beta)\nTypes of beta include:\n  - Alpha beta\n  - Kappa beta"
)


def _sheet(rows: list[dict[str, str]]) -> bytes:
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=HEADER)
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue().encode()


def _blank() -> list[dict[str, str]]:
    return [{"Review ID": f"V00{n}", "Left condition": "gamma", "The proposal reads": "gamma is a subtype of delta",
             **dict.fromkeys(FILLED, "")} for n in (1, 2)]  # fmt: skip


def _labelled() -> list[dict[str, str]]:
    rows = _blank()
    rows[0].update({"Your label": "Directly supported", "The passage your label rests on": "Gamma is a type of delta.",
                    "Its page": "https://example.org/delta", "Reviewer": "Dr Invented", "Reviewed on": "2026-12-30"})  # fmt: skip
    rows[1].update({"Your label": "No evidence found", "Notes": "searched for gamma", "Reviewer": "Dr Invented",
                    "Reviewed on": "2026-12-30"})  # fmt: skip
    return rows


def test_a_complete_sheet_is_accepted_and_every_fault_is_named():
    sheet, pages = _sheet(_blank()), pages_of(TEXT)
    assert set(pages) == {"https://example.org/delta", "https://example.org/omega", "https://example.org/beta"}
    rows, problems = check(_sheet(_labelled()), sheet, pages)
    assert problems == [] and set(rows) == {"V001", "V002"}

    def faults(change) -> list[str]:
        rows = _labelled()
        rows = change(rows) or rows
        return check(_sheet(rows), sheet, pages)[1]

    assert faults(lambda r: [*r, r[0]]) == ["V001: the row appears more than once"]
    assert faults(lambda r: r[:1]) == ["V002: missing"]
    assert faults(lambda r: [*r, {**r[0], "Review ID": "V009"}]) == ["V009: not a row of the sheet"]
    assert faults(lambda r: r[0].update({"Left condition": "omega"})) == ["V001: changed: Left condition"]
    assert faults(lambda r: r[0].update({"Your label": "Supported"})) == [
        "V001: the label 'Supported' is not one of the six"
    ]
    assert faults(lambda r: r[0].update({"Its page": ""})) == [
        "V001: a passage and its page are needed with this label"
    ]
    assert faults(lambda r: r[1].update({"The passage your label rests on": "Omega is rare."})) == [
        "V002: No evidence found has no passage and no page (say in Notes where you looked)"]  # fmt: skip
    assert faults(lambda r: r[0].update({"Its page": "https://example.org/gamma"})) == [
        "V001: https://example.org/gamma is not a page of the MedlinePlus file"]  # fmt: skip
    assert faults(lambda r: r[0].update({"Reviewed on": "30/12/2026"})) == [
        "V001: Reviewed on is not a date written as 2026-12-30"]  # fmt: skip
    assert faults(lambda r: r[1].update({"Reviewer": " "})) == ["V002: Reviewer is empty"]
    renamed = _sheet(_labelled()).replace(b"Left condition", b"Left", 1)
    assert check(renamed, sheet, pages)[1][0].startswith("the columns are not the sheet's")
    windows = _sheet(_labelled()).replace(b"\n", b"\r\n")  # a spreadsheet's line ends change nothing
    assert check(windows, sheet, pages)[1] == []


def _packages(tmp_path) -> str:
    sums = {}
    for role in ("primary", "secondary"):
        folder = tmp_path / "packages" / role
        folder.mkdir(parents=True)
        for name, data in ((f"blinded_{role}_review_2026-12-19.csv", _sheet(_blank())),
                           ("mplus_topics_2026-12-19.txt", TEXT.encode())):  # fmt: skip
            (folder / name).write_bytes(data)
            sums[f"{role}/{name}"] = hashlib.sha256(data).hexdigest()
    (tmp_path / "packages" / "checksums.json").write_text(json.dumps(sums))
    return hashlib.sha256((tmp_path / "packages" / "checksums.json").read_bytes()).hexdigest()


def test_every_file_is_kept_as_it_arrived_and_only_the_first_accepted_one_is_frozen(tmp_path):
    from feeltriva_ingestion.medlineplus_measure import FrozenFileChanged

    pin = _packages(tmp_path)
    sent = tmp_path / "returned.csv"
    rows = _labelled()
    rows[0]["Your label"] = "Supported"
    sent.write_bytes(_sheet(rows))
    first = receive("primary", sent, tmp_path, pin)
    assert not first["accepted"] and accepted("primary", tmp_path) is None
    sent.write_bytes(_sheet(_labelled()))
    second = receive("primary", sent, tmp_path, pin)
    rows = _labelled()
    rows[1]["Notes"] = "read again"
    sent.write_bytes(_sheet(rows))
    third = receive("primary", sent, tmp_path, pin)
    assert second["accepted"] and third["problems"] == ["a file of the primary reviewer is already accepted and frozen"]
    kept = sorted((tmp_path / "submissions").glob("primary_*.csv"))
    assert len(kept) == 3 and all(not os.access(p, os.W_OK) for p in kept)
    log = [json.loads(x) for x in (tmp_path / "submissions" / "submissions.jsonl").read_text().splitlines()]
    assert [r["accepted"] for r in log] == [False, True, False]
    assert accepted("primary", tmp_path)["V002"]["Notes"] == "searched for gamma"  # the first accepted file
    assert accepted("secondary", tmp_path) is None
    frozen_file = tmp_path / "submissions" / second["file"]
    frozen_file.chmod(0o644)
    frozen_file.write_bytes(_sheet(rows))
    with pytest.raises(FrozenFileChanged):
        accepted("primary", tmp_path)
    with pytest.raises(FrozenFileChanged):
        receive("primary", sent, tmp_path, "0" * 64)


def test_precision_and_recall_each_need_ten_cases_and_f1_needs_both():
    from feeltriva_ingestion.medlineplus_measure import scores

    said = [{"label": "Directly supported" if n < 3 else "No evidence found", "stratum": "s",
             "c": "directly_supported"} for n in range(10)]  # fmt: skip
    s = scores(said, "direct relationship identification", "c")
    assert s["precision"] == pytest.approx(0.3) and s["recall"] is None and s["f1"] is None
    true = [{"label": "Directly supported", "stratum": "s", "c": "directly_supported" if n < 3 else "no_evidence_found"}
            for n in range(10)]  # fmt: skip
    t = scores(true, "direct relationship identification", "c")
    assert t["precision"] is None and t["recall"] == pytest.approx(0.3) and t["f1"] is None


def test_kappa():
    assert kappa(["a", "b", "a", "b"], ["a", "b", "a", "b"]) == 1.0
    assert kappa(["a", "a"], ["a", "a"]) is None  # all one label: chance agreement complete
    assert kappa(["a", "b", "a", "b"], ["a", "a", "b", "b"]) == 0.0


def test_the_populations_are_measured_apart_with_passages_errors_and_agreement():
    """Twelve invented rows in the existing population (precision and recall available) and ten in the batch (precision
    only); the secondary reviewer differs on one row; no reviewer's name reaches the report."""
    from feeltriva_ingestion.medlineplus_evaluation import CONFIGS

    keys, primary, cited = [], {}, {}
    for n in range(22):
        population = "existing" if n < 12 else "MONDO batch"
        read = "no_evidence_found" if n == 11 else "directly_supported"
        label = "Directly supported" if (n < 10 or 12 <= n < 15) else "No evidence found"
        rid = f"V{n:03d}"
        keys.append({"review_id": rid, "population": population, "stratum": "s" if n % 2 else "t",
                     "probability": 0.5 if n % 2 else 1.0, "relation": "subtype_of", "readings": dict.fromkeys(CONFIGS, read)})  # fmt: skip
        primary[rid] = {"The proposal reads": f"gamma{n} is a subtype of delta", "Your label": label,
                        "The passage your label rests on": "Gamma is a type of delta." if label != "No evidence found" else "",
                        "Its page": "https://example.org/delta" if label != "No evidence found" else "",
                        "Reviewer": "Dr Invented"}  # fmt: skip
        passage = "Gamma is a type of delta." if n % 2 else "Gamma is a type"  # complete, or a short extract only
        cited[rid] = dict.fromkeys(CONFIGS, [{"url": "https://example.org/delta", "passage": passage, "lead": "",
                                              "stance": "supports"}] if read != "no_evidence_found" else [])  # fmt: skip
    secondary = {rid: dict(row) for rid, row in primary.items()}
    secondary["V000"]["Your label"] = "Partially supported"
    lines = evaluate(keys, primary, secondary, cited)
    text = "\n".join(lines)
    assert "## Population: existing" in lines and "## Population: MONDO batch" in lines
    existing = text[: text.index("## Population: MONDO batch")]
    batch = text[text.index("## Population: MONDO batch") : text.index("## The two reviewers' agreement")]
    assert "| rules-3.1 | direct relationship identification | 90.9 % (11) | 100.0 % (10) | 95.2 % |" in existing
    assert "| rules-3.1 | direct relationship identification | 30.0 % (10) | unavailable (3) | unavailable |" in batch
    assert "FP V010 gamma10 is a subtype of delta: label No evidence found, read directly supported" in existing
    assert "| rules-3.1 | 5 | 5 | 5 | 5 | 5 | 0 | 10 | 10 | 10 |" in existing  # 5 complete, 5 partial only, of 10
    assert "- V000 gamma0 is a subtype of delta: primary Directly supported, secondary Partially supported" in lines
    assert "Dr Invented" not in text


def test_e2e1g3d2d1_notes_quotations_pages_and_order_are_checked_as_the_instructions_ask():
    """E2E1g3d2d1 (E189), the owner's verification: these were accepted. Each quotation must be on the page given
    beside it (word for word: case, spaces, line ends, punctuation and list marks set aside; a list item may follow the
    line that leads its list), one page for each quotation; Notes where the instructions ask for them; the rows in the
    sheet's order."""
    sheet, pages = _sheet(_blank()), pages_of(TEXT)

    def faults(change) -> list[str]:
        rows = _labelled()
        rows = change(rows) or rows
        return check(_sheet(rows), sheet, pages)[1]

    assert faults(lambda r: r[1].update({"Notes": ""})) == [
        "V002: No evidence found needs Notes saying where you looked"
    ]
    assert faults(lambda r: r[1].update({"Your label": "Unable to determine", "Notes": ""})) == [
        "V002: Unable to determine needs Notes saying why"
    ]
    assert faults(lambda r: r[0].update({"Your label": "Ambiguous"})) == [
        "V001: Ambiguous needs Notes saying how the passages can be read or which page says what"
    ]
    assert faults(lambda r: r[0].update({"The passage your label rests on": "Gamma is a kind of delta."})) == [
        "V001: passage 1 is not on https://example.org/delta (compared word for word)"
    ]
    assert faults(lambda r: r[0].update({"Its page": "https://example.org/omega"})) == [
        "V001: passage 1 is not on https://example.org/omega (compared word for word)"
    ]
    assert faults(
        lambda r: r[0].update({"The passage your label rests on": "Gamma is a type of delta. || Omega is rare."})
    ) == ["V001: 2 passages and 1 page: give one page for each passage, separated by ||"]
    assert faults(lambda r: [r[1], r[0]]) == ["the rows are not in the sheet's order"]
    assert (
        faults(
            lambda r: r[0].update(
                {
                    "The passage your label rests on": "gamma is a type of delta || Omega, is rare",
                    "Its page": "https://example.org/delta || https://example.org/omega",
                }
            )
        )
        == []
    )
    assert (
        faults(
            lambda r: r[0].update(
                {
                    "The passage your label rests on": "Types of beta include: Kappa beta",
                    "Its page": "https://example.org/beta",
                }
            )
        )
        == []
    )  # the list line and its item
    assert (
        faults(
            lambda r: r[0].update(
                {"The passage your label rests on": "include: Alpha beta Kappa", "Its page": "https://example.org/beta"}
            )
        )
        == []
    )  # the text as it runs
    assert (
        faults(
            lambda r: r[0].update(
                {
                    "The passage your label rests on": "Types of beta include: Kappa",
                    "Its page": "https://example.org/beta",
                }
            )
        )
        == []
    )  # words in order, a part of a line


def test_e2e1g3d2d1_binary_kappa_is_on_rows_both_labelled_determinately_with_the_others_counted():
    """The owner's case: two of four labels the same, and a binary kappa of 1.00, because Ambiguous and Unable to
    determine counted as no evidence."""
    from feeltriva_ingestion.medlineplus_independent import _agreement

    labels = [
        ("Directly supported", "Directly supported"),
        ("No evidence found", "No evidence found"),
        ("Ambiguous", "No evidence found"),
        ("Unable to determine", "Directly supported"),
    ]
    rows = [
        {"review_id": f"V{n}", "population": "existing", "says": "x", "label": a} for n, (a, _) in enumerate(labels)
    ]
    secondary = {f"V{n}": {"Your label": b} for n, (_, b) in enumerate(labels)}
    table = [x for x in _agreement(rows, secondary) if x.startswith("| both |")]
    assert table == ["| both | 4 | 2 | 0.33 | 2 of 4 (2 left out) | 1.00 |"]


def test_e2e1g3d2d2_the_hpo_review_is_received_and_frozen_apart_from_the_first(tmp_path):
    """E190: the HPO packages have their own sheet and record; an accepted HPO file is not the first review's."""
    sums = {}
    for role in ("primary", "secondary"):
        folder = tmp_path / "packages_hpo" / role
        folder.mkdir(parents=True)
        for name, data in ((f"blinded_{role}_review_hpo_2026-12-19.csv", _sheet(_blank())),
                           ("mplus_topics_2026-12-19.txt", TEXT.encode())):  # fmt: skip
            (folder / name).write_bytes(data)
            sums[f"{role}/{name}"] = hashlib.sha256(data).hexdigest()
    (tmp_path / "packages_hpo" / "checksums.json").write_text(json.dumps(sums))
    pin = hashlib.sha256((tmp_path / "packages_hpo" / "checksums.json").read_bytes()).hexdigest()
    sent = tmp_path / "returned.csv"
    sent.write_bytes(_sheet(_labelled()))
    record = receive("primary", sent, tmp_path, pin, review="hpo")
    assert record["accepted"] and record["review"] == "hpo"
    assert accepted("primary", tmp_path) is None and set(accepted("primary", tmp_path, review="hpo")) == {
        "V001",
        "V002",
    }
    assert receive("primary", sent, tmp_path, pin, review="hpo")["problems"] == [
        "a file of the primary reviewer is already accepted and frozen"
    ]


def test_e2e1g3d2d2_a_population_without_rows_is_not_reported_and_agreement_needs_both_labels():
    from feeltriva_ingestion.medlineplus_evaluation import CONFIGS

    keys, primary, cited = [], {}, {}
    for n, population in enumerate(["existing", "HPO shared term", "HPO shared term"]):
        rid = f"V{n}"
        keys.append({"review_id": rid, "population": population, "stratum": "s", "probability": 1.0, "relation": "subtype_of",
                     "readings": dict.fromkeys(CONFIGS, "no_evidence_found")})  # fmt: skip
        primary[rid] = {"The proposal reads": "x", "Your label": "No evidence found",
                        "The passage your label rests on": "", "Its page": ""}  # fmt: skip
        cited[rid] = dict.fromkeys(CONFIGS, [])
    lines = evaluate(keys, primary, {"V1": {"Your label": "No evidence found"}}, cited)
    assert "## Population: HPO shared term" in lines and "## Population: MONDO batch" not in lines
    assert [x for x in lines if x.startswith("| HPO shared term | 1 |")] and not [
        x for x in lines if x.startswith("| existing |")
    ]


def test_e2e1g3d2d3_one_parser_reads_the_separator_for_the_import_and_the_measurement():
    """E191, the owner's verification: the import split passages on `||` with or without spaces, the measurement only
    on ` || `, so "A.||B." was two quotations at import and one in the measurement."""
    from feeltriva_ingestion.medlineplus_measure_three import agreement, parts

    assert parts("Gamma is a type of delta.||Omega is rare. ||  Third ") == ["Gamma is a type of delta.", "Omega is rare.",
                                                                          "Third"]  # fmt: skip
    cites = [{"url": "https://example.org/delta", "passage": "Gamma is a type of delta.", "stance": "supports"},
             {"url": "https://example.org/omega", "passage": "Omega is rare.", "stance": "supports"}]  # fmt: skip
    found = agreement("Gamma is a type of delta.||Omega is rare.", "https://example.org/delta||https://example.org/omega",
                      "Directly supported", cites)  # fmt: skip
    assert found["Every quotation complete, passage alone"] and found["Every page given among the version's"]
    sheet, pages = _sheet(_blank()), pages_of(TEXT)
    rows = _labelled()
    rows[0].update({"The passage your label rests on": "Gamma is a type of delta.||Omega is rare.",
                    "Its page": "https://example.org/delta||https://example.org/omega"})  # fmt: skip
    assert check(_sheet(rows), sheet, pages)[1] == []


def _population(probabilities: list[float]) -> list[dict]:
    from feeltriva_ingestion.medlineplus_evaluation import CONFIGS

    return [{"review_id": f"V{n}", "stratum": "all" if p == 1.0 else "drawn", "probability": p, "relation": "subtype_of",
             "label": "Directly supported" if n % 3 else "No evidence found", "says": f"x{n}",
             **dict.fromkeys(CONFIGS, "directly_supported")} for n, p in enumerate(probabilities)]  # fmt: skip


def test_e2e1g3d2d3_a_population_reviewed_in_full_has_no_sampling_interval():
    """E191, the owner's verification: the 92 shared-term relationships are a census, so a bootstrap interval is
    inapplicable; in a sampled population the strata reviewed in full are held fixed."""
    from feeltriva_ingestion.medlineplus_independent import _interval, _measures

    census = _population([1.0] * 30)
    lines = _measures(census, {"all": 1.0})
    assert all("–" not in x for x in lines[2:]) and any("census" in x for x in lines)
    assert not any("unavailable (census)" in x for x in lines)
    assert _interval(census, "direct relationship identification", "rules-3.1", {"all": 1.0}, "precision") is None
    mixed = _population([1.0] * 12 + [0.5] * 18)
    found = _interval(mixed, "direct relationship identification", "rules-3.1", {"all": 1.0, "drawn": 2.0}, "precision")
    assert found is not None and found[0] <= found[1]


def test_e2e1g3d2d3_missed_relationships_are_counted_by_proposed_relation():
    from feeltriva_ingestion.medlineplus_independent import _errors

    rows = _population([1.0] * 3)
    for r in rows:
        r["rules-3.1"] = "no_evidence_found"
    rows[2]["relation"] = "exact_synonym"
    lines = _errors(rows)
    assert "| rules-3.1 | subtype of | 1 |" in lines and "| rules-3.1 | exact synonym | 1 |" in lines
