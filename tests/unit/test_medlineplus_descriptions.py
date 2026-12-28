"""E2E1g4 (the owner's audit of 2026-12-28; E194 (3)): descriptions prepared from the MedlinePlus file already held, each
kept pending: the match of a condition to a topic and the text are for a person to confirm. Nothing is served or stored in
the database; nothing is sent. Invented topics only."""

from __future__ import annotations

import csv
import zipfile
from pathlib import Path

from feeltriva_ingestion.medlineplus_descriptions import prepare, write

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
