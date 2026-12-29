"""E2E1g4 (the owner's audit of 2026-12-28; E194 (3)): descriptions prepared from the MedlinePlus file already held, each
kept pending: the match of a condition to a topic and the text are for a person to confirm. Nothing is served or stored in
the database; nothing is sent. Invented topics only."""

from __future__ import annotations

import csv
import hashlib
import os
import zipfile
from pathlib import Path

import pytest
from feeltriva_ingestion.medlineplus_descriptions import check_review, keep_history, prepare, replace_sheet, write

XML = """<?xml version="1.0"?><health-topics date="2026-12-19">
<health-topic title="Glaucoma" url="https://medlineplus.gov/glaucoma.html" language="English">
<also-called>Open-angle glaucoma</also-called>
<full-summary>&lt;p&gt;Glaucoma is a group of invented eye diseases. It is used in tests.&lt;/p&gt;&lt;h3&gt;Causes&lt;/h3&gt;&lt;p&gt;Later text.&lt;/p&gt;</full-summary>
</health-topic>
<health-topic title="Anaphylaxis" url="https://medlineplus.gov/anaphylaxis.html" language="English">
<full-summary>&lt;h3&gt;What is it?&lt;/h3&gt;&lt;p&gt;An invented opening under a heading.&lt;/p&gt;</full-summary></health-topic>
<health-topic title="Ear Infections" url="https://medlineplus.gov/earinfections.html" language="English">
<full-summary>&lt;p&gt;An invented ear text.&lt;/p&gt;</full-summary></health-topic>
<health-topic title="Otitis" url="https://medlineplus.gov/otitis.html" language="English">
<also-called>Ear infection</also-called><full-summary>&lt;p&gt;Another ear text.&lt;/p&gt;</full-summary></health-topic>
</health-topics>"""


def _file(tmp_path: Path) -> Path:
    path = tmp_path / "mplus_topics_compressed_2026-12-19.zip"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("mplus_topics.xml", XML)
    return path


ROWS = [
    {"Condition ID": "dis_g", "Condition": "glaucoma", "Other names": "", "Names in the sources": "archive 16: glaucoma",
     "Possible explanation": "yes", "Why not": ""},
    {"Condition ID": "dis_e", "Condition": "ear infection", "Other names": "", "Names in the sources": "",
     "Possible explanation": "no", "Why not": "no reviewed description"},
    {"Condition ID": "dis_a", "Condition": "anaphylaxis", "Other names": "", "Names in the sources": "",
     "Possible explanation": "no", "Why not": "no reviewed description"},
    {"Condition ID": "dis_x", "Condition": "invented nothing", "Other names": "", "Names in the sources": "",
     "Possible explanation": "no", "Why not": "no reviewed description"},
]  # fmt: skip


def test_one_matching_topic_gives_a_pending_description_with_its_provenance(tmp_path):
    proposals = {p["Condition ID"]: p for p in prepare(ROWS, _file(tmp_path))}
    g = proposals["dis_g"]
    assert g["Proposed description"] == "Glaucoma is a group of invented eye diseases. It is used in tests."
    assert (g["Topic"], g["Topic page"]) == ("Glaucoma", "https://medlineplus.gov/glaucoma.html")
    assert (
        g["File"] == "mplus_topics_compressed_2026-12-19.zip" and g["File date"] == "2026-12-19" and g["File SHA-256"]
    )
    assert g["Status"] == "pending" and g["Match confirmed by"] == "" and "MedlinePlus" in g["Attribution"]
    assert g["Shown now"] == "yes"  # a condition already shown: the proposal would replace its source after review


def test_several_matching_topics_give_no_text_and_no_match_gives_no_row(tmp_path):
    proposals = {p["Condition ID"]: p for p in prepare(ROWS, _file(tmp_path))}
    e = proposals["dis_e"]
    assert e["Proposed description"] == "" and e["Topic"] == "Ear Infections | Otitis"
    assert "several topics" in e["Why no text"]
    assert "dis_x" not in proposals


def test_the_review_sheet_is_written_outside_the_database(tmp_path):
    out = tmp_path / "proposals.csv"
    write(prepare(ROWS, _file(tmp_path)), out)
    rows = list(csv.DictReader(out.open(encoding="utf-8-sig")))
    assert {r["Condition ID"] for r in rows} == {"dis_g", "dis_e", "dis_a"}
    assert {"Match is right (yes/no)", "Fit to show a person (yes/no)", "Reviewer", "Date", "Note"} <= set(rows[0])


def test_a_summary_that_opens_with_a_heading_still_gives_its_first_paragraph(tmp_path):
    proposals = {p["Condition ID"]: p for p in prepare(ROWS, _file(tmp_path))}
    assert proposals["dis_a"]["Proposed description"] == "An invented opening under a heading."


LISTED = """<?xml version="1.0"?><health-topics date="2026-12-19">
<health-topic title="Invented Pain" url="https://medlineplus.gov/inventedpain.html" language="English">
<full-summary>&lt;p&gt;Invented pain can cause:&lt;/p&gt;&lt;ul&gt;&lt;li&gt;An invented ache&lt;/li&gt;&lt;li&gt;An invented sting&lt;/li&gt;&lt;/ul&gt;&lt;p&gt;Invented pain is a made-up condition.&lt;/p&gt;</full-summary>
</health-topic></health-topics>"""


def _listed(tmp_path: Path) -> Path:
    path = tmp_path / "mplus_topics_compressed_2026-12-19.zip"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("mplus_topics.xml", LISTED)
    return path


def test_the_review_chooses_a_text_only_from_the_file_and_everything_stays_pending(tmp_path):
    """E208: the owner's review of 2026-12-29 merged into the sheet. A later passage it points to is used only when that
    block of the file says the same words; an opening that ends in a colon is given its list; a held row gets no text;
    every row stays pending. Nothing is reworded."""
    from feeltriva_ingestion.medlineplus_descriptions import apply_review

    path = _listed(tmp_path)
    rows = [{"Condition ID": "dis_p", "Condition": "invented pain", "Other names": "", "Names in the sources": "",
             "Possible explanation": "yes", "Why not": ""}]  # fmt: skip
    (proposal,) = prepare(rows, path)
    assert proposal["Proposed description"] == "Invented pain can cause:"

    def reviewed(**review):
        base = {"code": "M1", "condition_id": "dis_p", "action": "Edit", "topic_fit": "Direct", "reason": "Why.",
                "flags": ["Missing list"], "next_block": None, "passage_to_check": ""}  # fmt: skip
        (row,) = apply_review([dict(proposal)], [base | review], path)
        return row

    edit = reviewed()
    assert edit["Text for review"] == "Invented pain can cause:\n- An invented ache\n- An invented sting"
    assert edit["Status"] == "pending" and edit["Review action"] == "Edit" and edit["Review code"] == "M1"
    later = reviewed(
        action="Reselect", flags=[], next_block=4, passage_to_check="Invented pain is a made-up condition."
    )
    assert (
        later["Text for review"] == "Invented pain is a made-up condition." and "block 4" in later["Text: how chosen"]
    )
    wrong = reviewed(action="Reselect", flags=[], next_block=4, passage_to_check="Words the file does not hold.")
    assert wrong["Text for review"] == edit["Text for review"] and "differs" in wrong["Text: how chosen"]
    held = reviewed(action="Hold", flags=[])
    assert held["Text for review"] == "" and held["Status"] == "pending"


# The owner's audit of 006e065 (P1): a sheet already there, enriched by the review or filled in by a person, is never
# written over without a word; a new version keeps the old one in history, read-only.


def _sheet(tmp_path, **extra):
    out = tmp_path / "descriptions" / "proposals.csv"
    write([{"Condition ID": "dis_g", "Reviewer": "", **extra}], out)
    return out


def test_a_sheet_already_there_is_not_written_over_without_a_new_version(tmp_path):
    out = _sheet(tmp_path)
    before = out.read_bytes()
    with pytest.raises(SystemExit, match="--new-version"):
        keep_history(out, None, merging=False)
    assert out.read_bytes() == before


def test_a_sheet_with_the_review_merged_is_not_replaced_by_one_without_it(tmp_path):
    out = _sheet(tmp_path, **{"Review action": "Edit"})
    with pytest.raises(SystemExit, match="--review"):
        keep_history(out, "v2", merging=False)
    assert keep_history(out, "v2", merging=True) is not None


def test_a_new_version_keeps_the_old_sheet_in_history_read_only_and_refuses_a_label_twice(tmp_path):
    out = _sheet(tmp_path, **{"Reviewer": "a reviewer"})
    before = out.read_bytes()
    kept = keep_history(out, "2026-12-29", merging=False)
    assert kept == out.parent / "history" / "proposals.2026-12-29.csv" and kept.read_bytes() == before
    assert not os.access(kept, os.W_OK) and out.read_bytes() == before  # copied: the active sheet is never missing
    assert (kept.parent / (kept.name + ".sha256")).read_text().split()[0] == hashlib.sha256(before).hexdigest()
    with pytest.raises(SystemExit, match="already in history"):
        keep_history(out, "2026-12-29", merging=False)


def test_the_first_sheet_needs_no_version(tmp_path):
    assert keep_history(tmp_path / "proposals.csv", None, merging=False) is None


# The owner's audit of cc8b383 (P0): a review is checked whole before any file is changed, and the sheet is replaced in one
# step from a complete, checked file. Invented rows only.

SHEET = [{"Condition ID": f"dis_{n}", "Topic": f"Topic {n}", "Topic page": f"https://example.org/{n}"} for n in "abc"]


def _review(*actions):
    return [{"code": f"M00{i}", "condition_id": f"dis_{n}", "source": f"Topic {n}", "url": f"https://example.org/{n}",
             "action": a} for i, (n, a) in enumerate(zip("abc", actions, strict=False), 1)]  # fmt: skip


def _decided(*actions):
    return [{**row, "Review action": a} for row, a in zip(SHEET, actions, strict=True)]


def test_a_whole_review_that_keeps_every_decision_passes():
    check_review(SHEET, _review("Edit", "Hold", "Candidate"), _decided("Edit", "Hold", "Candidate"))


@pytest.mark.parametrize(
    ("review", "found"),
    [
        ([], "no MedlinePlus rows"),
        (_review("Edit", "Hold")[1:], "no decision for: dis_a"),  # the first row missing
        (_review("Edit", "Candidate", "Candidate"), None),  # the Hold changed by the reviewer: allowed
        ([*_review("Edit", "Hold", "Candidate"), {**_review("Reselect")[0]}], "twice: dis_a"),
        ([{**_review("Edit")[0], "condition_id": "dis_x"}, *_review("Edit", "Hold", "Candidate")[1:]], "not on the sheet: dis_x"),
        ([{**_review("Edit")[0], "url": "https://example.org/other"}, *_review("Edit", "Hold", "Candidate")[1:]],
         "another topic than the sheet: dis_a"),
        ([{**_review("Edit")[0], "code": "M1"}, *_review("Edit", "Hold", "Candidate")[1:]], "not a MedlinePlus code: M1"),
        ([{**_review("Edit")[0], "action": "Approve"}, *_review("Edit", "Hold", "Candidate")[1:]], "unknown action: Approve"),
    ],
)  # fmt: skip
def test_an_empty_incomplete_duplicate_or_mismatched_review_is_refused(review, found):
    previous = _decided("Edit", "Hold", "Candidate")
    if found is None:
        check_review(SHEET, review, previous)
        return
    with pytest.raises(SystemExit, match=found):
        check_review(SHEET, review, previous)


def test_a_review_without_the_holds_of_the_sheet_is_refused():
    review = [r for r in _review("Edit", "Hold", "Candidate") if r["action"] != "Hold"]
    with pytest.raises(SystemExit, match="no decision for: dis_b"):
        check_review(SHEET, review, _decided("Edit", "Hold", "Candidate"))


def test_the_sheet_is_replaced_in_one_step_and_the_old_one_kept_with_its_checksum(tmp_path):
    out = tmp_path / "descriptions" / "proposals.csv"
    write(SHEET, out)  # a sheet without the review
    before = out.read_bytes()
    rows = [dict(SHEET[0]), *_decided("Edit", "Hold", "Candidate")[1:]]  # the first row without review columns
    kept = replace_sheet(rows, out, "v2", merging=False, reviewed=False)
    assert kept is not None and kept.read_bytes() == before
    assert (kept.parent / (kept.name + ".sha256")).read_text().split()[0] == hashlib.sha256(before).hexdigest()
    written = list(csv.DictReader(out.open(encoding="utf-8-sig")))
    assert [r["Condition ID"] for r in written] == ["dis_a", "dis_b", "dis_c"] and "Review action" in written[0]
    assert sorted(p.name for p in out.parent.iterdir()) == ["history", "proposals.csv"]  # no temporary file left


def test_an_interrupted_write_leaves_the_active_sheet_and_history_as_they_were(tmp_path, monkeypatch):
    out = tmp_path / "descriptions" / "proposals.csv"
    write(_decided("Edit", "Hold", "Candidate"), out)
    before = out.read_bytes()

    def broken(self, rows):
        raise OSError("the disk is full (invented)")

    monkeypatch.setattr(csv.DictWriter, "writerows", broken)
    with pytest.raises(OSError):
        replace_sheet(_decided("Edit", "Hold", "Candidate"), out, "v2", merging=True, reviewed=True)
    assert out.read_bytes() == before
    assert sorted(p.name for p in out.parent.iterdir()) == ["proposals.csv"]


def test_a_merged_sheet_missing_a_decision_is_not_put_in_place(tmp_path):
    out = tmp_path / "descriptions" / "proposals.csv"
    rows = [dict(SHEET[0]), *_decided("Edit", "Hold", "Candidate")[1:]]
    with pytest.raises(SystemExit, match="without a review decision: dis_a"):
        replace_sheet(rows, out, None, merging=True, reviewed=True)
    assert not out.exists()
