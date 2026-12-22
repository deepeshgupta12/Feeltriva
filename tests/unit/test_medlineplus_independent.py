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
TEXT = "Delta (https://example.org/delta)\nGamma is a type of delta.\n\n\nOmega (https://example.org/omega)\nOmega is rare."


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
    assert pages == {"https://example.org/delta", "https://example.org/omega"}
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
                     "probability": 0.5 if n % 2 else 1.0, "readings": dict.fromkeys(CONFIGS, read)})  # fmt: skip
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
