"""Independent offline regression tests for Feeltriva E210 at f6964ce.

From the Feeltriva root run the project interpreter with
python -m pytest /path/to/test_feeltriva_e210.py -q -p no:cacheprovider
All input, output and history paths use pytest's temporary directory.
No real reviews, patient records, services or network access are needed.
"""

import csv
import json
import sys
import zipfile

import pytest
from feeltriva_ingestion import medlineplus_descriptions as sheet


@pytest.fixture
def reviewed_sheet(tmp_path, monkeypatch):
    monkeypatch.setattr(sheet, "CACHE", tmp_path)
    topics = ("Example Alpha", "Example Beta")
    xml = (
        '<health-topics date="2026-12-19">'
        + "".join(
            f'<health-topic title="{title}" url="https://example.org/{i}" language="English">'
            f"<full-summary>&lt;p&gt;Invented text about {title}.&lt;/p&gt;</full-summary></health-topic>"
            for i, title in enumerate(topics)
        )
        + "</health-topics>"
    )
    with zipfile.ZipFile(tmp_path / "mplus_topics_compressed_2026-12-19.zip", "w") as archive:
        archive.writestr("mplus_topics.xml", xml)
    audit = tmp_path / "conditions.csv"
    with audit.open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            ["Condition ID", "Condition", "Other names", "Names in the sources", "Possible explanation", "Why not"]
        )
        for i, title in enumerate(topics):
            writer.writerow([f"dis_{i}", title, "", "", "yes", ""])
    decisions = [
        dict(
            code=f"M{i + 1:03}",
            condition_id=f"dis_{i}",
            action=action,
            source=topics[i],
            url=f"https://example.org/{i}",
            topic_fit="test",
            reason="Synthetic",
            flags=[],
        )
        for i, action in enumerate(("Candidate", "Hold"))
    ]
    out = tmp_path / "proposals.csv"
    review = tmp_path / "review.json"

    def run(rows, version=None):
        argv = ["medlineplus_descriptions", "--audit", str(audit), "--out", str(out)]
        if rows is not None:
            review.write_text(json.dumps({"rows": rows}))
            argv.extend(["--review", str(review)])
        if version:
            argv.extend(["--new-version", version])
        monkeypatch.setattr(sys, "argv", argv)
        return sheet.main()

    assert run(decisions) == 0
    with out.open(encoding="utf-8-sig") as stream:
        assert [r["Review action"] for r in csv.DictReader(stream)] == ["Candidate", "Hold"]
    return run, decisions, out


@pytest.mark.parametrize("variant", ["omitted", "empty", "missing_hold", "missing_first", "conflicting_duplicate"])
def test_incomplete_or_conflicting_review_cannot_replace_active_sheet(reviewed_sheet, variant):
    run, decisions, out = reviewed_sheet
    old = out.read_bytes()
    rows = {
        "omitted": None,
        "empty": [],
        "missing_hold": decisions[:1],
        "missing_first": decisions[1:],
        "conflicting_duplicate": decisions + [dict(decisions[1], action="Candidate")],
    }[variant]
    try:
        with pytest.raises(SystemExit) as error:
            run(rows, "trial")
        assert error.value.code not in (0, None)
    finally:
        assert out.exists() and out.read_bytes() == old, "Active sheet changed after invalid input"
        assert not list((out.parent / "history").glob("*")), "Invalid input consumed a version"


def test_complete_review_can_be_versioned(reviewed_sheet):
    run, decisions, out = reviewed_sheet
    old = out.read_bytes()
    assert run(decisions, "trial") == 0
    backup = out.parent / "history" / "proposals.trial.csv"
    assert backup.read_bytes() == old
    assert not backup.stat().st_mode & 0o222
    with out.open(encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))
    assert [r["Review action"] for r in rows] == ["Candidate", "Hold"]
    assert rows[1]["Text for review"] == ""


def test_interrupted_write_preserves_active_sheet(reviewed_sheet, monkeypatch):
    run, decisions, out = reviewed_sheet
    old = out.read_bytes()

    def interrupted(rows, destination):
        destination.write_bytes(b"incomplete")
        raise OSError("synthetic failure while writing the new sheet")

    monkeypatch.setattr(sheet, "write", interrupted)
    with pytest.raises((OSError, SystemExit)):
        run(decisions, "trial")
    assert out.exists() and out.read_bytes() == old


@pytest.mark.parametrize(
    "codes",
    [("M001", "M001"), ("M999", "M002"), ("M002", "M001")],
    ids=["duplicate_code", "unknown_code", "swapped_codes"],
)
def test_preserve_review_code_identity_on_unchanged_topics(reviewed_sheet, codes):
    """A review code should still identify the same condition in the same catalogue."""
    run, decisions, out = reviewed_sheet
    old = out.read_bytes()
    items = [dict(row, code=code) for row, code in zip(decisions, codes, strict=True)]
    with pytest.raises(SystemExit) as refused:
        run(items, "trial")
    assert refused.value.code not in (None, 0)
    assert out.read_bytes() == old


def test_readback_catches_wrong_decision_before_swap(reviewed_sheet, monkeypatch):
    """Simulate a write bug that leaves all IDs present but changes a Hold."""
    run, decisions, out = reviewed_sheet
    old = out.read_bytes()
    writer = sheet.write

    def altered(rows, destination):
        changed = [dict(row) for row in rows]
        assert changed[1]["Review action"] == "Hold"
        changed[1]["Review action"] = "Candidate"
        writer(changed, destination)

    monkeypatch.setattr(sheet, "write", altered)
    with pytest.raises(SystemExit) as refused:
        run(decisions, "trial")
    assert refused.value.code not in (None, 0)
    assert out.read_bytes() == old


# Run this file as a script for the offline consultation audit.
# From the repository root, use PYTHONPATH=. .venv/bin/python PATH
# Add --all-capped to replay all routine cases ending at ten questions.
# No database credentials, paid models or running servers are needed.
NATURAL_SPANS = [
    ["stomach has been burning", "bloated"],
    ["headache", "sore throat"],
    ["coughing", "fever"],
    ["feel sick", "threw up"],
    ["diarrhea", "belly hurts low down"],
    ["burns when I pee"],
    ["back has been hurting"],
    ["itchy", "rash"],
    ["joints ache", "always tired"],
    ["dizzy"],
    ["sneezing", "nose is runny"],
    ["ear hurts"],
    ["can't sleep", "feel anxious"],
    ["ankles are swollen"],
    ["lost weight without trying", "sweating at night"],
    ["constipated", "bloated"],
]


def audit_consultations():
    import argparse
    import hashlib
    from collections import Counter

    from feeltriva_api.concept_audit import audit
    from feeltriva_clinical import engine
    from feeltriva_llm import ExtractedObservation, ExtractionResult

    from evaluations import consultation as q
    from evaluations import consultation_pairs as cp
    from evaluations.urgency import client, stack

    parser = argparse.ArgumentParser()
    parser.add_argument("--all-capped", action="store_true")
    args = parser.parse_args()
    run = json.loads((q.OUT / "withheld.json").read_text())
    assert run["frozen"]["bundle_sha256"] == hashlib.sha256(q.SERVING.read_bytes()).hexdigest()
    assert run["frozen"]["code_sha256"] == cp.code_sha256()
    items = list(zip(run["cases"], run["results"], strict=True))
    assert all(cp.case_id(c) == r["case_id"] for c, r in items)
    assert len(items) == 483
    old_limit = engine.MAX_FOLLOW_UPS
    assert old_limit == 10 and engine.REVIEW_AFTER is None
    bundle = q._bundle()
    settings, _, container = stack(bundle)
    groups = {}
    for group in audit(bundle)["groups"]:
        ids = {f["feature_id"] for f in group["concepts"]}
        for fid in ids:
            groups[fid] = ids - {fid}

    def replay(case, model, integrated=False):
        create = q._integrated if integrated else client
        http = create(settings, container, bundle, model)
        try:
            return q.journey(http, case, bundle, groups, model, integrated)
        finally:
            http.close()

    for label in ("withheld-E209", "withheld", "withheld-integrated-E209", "withheld-integrated"):
        frozen = json.loads((q.OUT / f"{label}.json").read_text())
        assert frozen["cases"] == run["cases"]
        results = frozen["results"]
        print(
            label,
            "target in raw top three by route",
            Counter(r["path"] for r in results if r.get("condition") and r["condition"] in r.get("top3", [])),
        )
    premature = [r for _, r in items if r.get("premature")]
    print("Premature stops, named details and details read", Counter((r["said"], r["read"]) for r in premature))

    # Only supply explicitly mentioned feature IDs with the original text spans.
    # The answer simulator still treats unlisted symptoms as absent.
    class NamedDetails(q.Reader):
        def __init__(self, case, phrases):
            super().__init__(bundle)
            self.pairs = list(zip(case["truth"], phrases, strict=True))

        def extract(self, message, vocabulary):
            self.asked += 1
            return ExtractionResult(
                tuple(
                    ExtractedObservation(fid, message.index(s), message.index(s) + len(s), s, "present")
                    for fid, s in self.pairs
                ),
                self.version,
            )

    natural = [c for c, _ in items if c["kind"] == "natural complaint"]
    rows = [replay(c, NamedDetails(c, words)) for c, words in zip(natural, NATURAL_SPANS, strict=True)]
    print(
        "Labelled first-message details supplied",
        sum(r["read"] for r in rows),
        "of",
        sum(r["said"] for r in rows),
        "questions",
        sum(len(r["questions"]) for r in rows),
        "nonempty shortlists",
        sum(bool(r["top3"]) for r in rows),
    )

    # This is a sensitivity analysis. Do not infer that the product should ask more questions.
    tally = Counter()
    try:
        for i, (c, base) in enumerate(items):
            if base["path"] != "routine" or base["stopped"] != "question limit":
                continue
            if not args.all_capped and i not in {222, 410}:
                continue
            engine.MAX_FOLLOW_UPS = 15
            result = replay(c, q.Reader(bundle))
            assert result["questions"][:10] == base["questions"], i
            tally["checked"] += 1
            tally["more details"] += int(result["captured"] > base["captured"])
            if result["path"] == "urgent":
                tally[result["urgency"]] += 1
                print(
                    i,
                    base["case_id"],
                    base["message"],
                    result["urgency"],
                    len(result["questions"]),
                    result["questions"][-1]["wording"],
                    flush=True,
                )
                # Verify with REST result construction and no external classifier or explainer.
                for limit, ref in ((10, base), (15, result)):
                    engine.MAX_FOLLOW_UPS = limit
                    again = replay(c, q.Reader(bundle), True)
                    assert (again["path"], again["urgency"], again["questions"]) == (
                        ref["path"],
                        ref["urgency"],
                        ref["questions"],
                    )
    finally:
        engine.MAX_FOLLOW_UPS = old_limit
    print(tally)


if __name__ == "__main__":
    audit_consultations()
