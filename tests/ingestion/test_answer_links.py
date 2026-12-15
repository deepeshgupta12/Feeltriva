"""How often each answer of a question with several answers was given for each condition (E2E1f1).

Uses the crafted release and archive of test_release.py: of its patients only one of the publisher's train set
answered the question with several answers; one of its validation set and one of its test set did too."""

from __future__ import annotations

import pytest
from feeltriva_ingestion.answer_links import EVIDENCE_TYPE, RELATIONSHIP, check, link_answers
from feeltriva_ingestion.evidence import whole_file_record_id
from feeltriva_ingestion.load import source_id
from feeltriva_ingestion.release import load_release
from feeltriva_ingestion.release_answers import load_answers
from sqlalchemy import text

from tests.ingestion.test_release import crafted  # noqa: F401 - a fixture, used by name


def test_every_kind_of_gap_is_reported():
    assert check({"ready": False}) == ["no answer of the publisher's train set is stored; run load-answers first"]
    whole = {"ready": True, "pairs": 3, "stored_rows": 3, "answers": 7, "stored_cases": 7, "cases_without_one_label": 0}
    assert check(whole) == []
    assert check({**whole, "stored_rows": 2, "stored_cases": 5, "cases_without_one_label": 1}) == [
        "3 answer and condition pairs counted, 2 stored",
        "7 answers of the train set counted, 5 stored in the rows",
        "1 cases of the train set carry no single condition",
    ]


@pytest.mark.postgres
def test_each_answer_of_the_train_set_is_counted_per_condition_and_stored_pending(crafted, owner_db):  # noqa: F811
    directory, url, entry, archive, tag = (crafted[key] for key in ("dir", "url", "entry", "archive", "tag"))
    load_release(directory, url, [entry])
    load_answers(directory, url, [entry])
    result = link_answers(url)
    assert check(result) == []
    with owner_db.transaction(None) as tx:
        rows = tx.execute(
            text(
                """SELECT d.preferred_name, e.feature_id, e.relationship, e.status::text, e.record_id, e.frequency,
                          e.frequency_denominator, e.context
                   FROM disease_feature_evidence e JOIN diseases d USING (disease_id)
                   WHERE e.evidence_type = :t AND e.feature_id LIKE :f"""
            ),
            {"t": EVIDENCE_TYPE, "f": f"feat_{tag}_%"},
        ).all()
    # Only the train set is read: the validation and test answers (another of Flu's, and one of each) are not.
    assert len(rows) == 1
    name, feature, relationship, status, record, frequency, denominator, context = rows[0]
    assert (name, feature, relationship, status) == ("flu", f"feat_{tag}_4", RELATIONSHIP, "pending")
    assert record == whole_file_record_id(source_id(archive, "train.csv"))
    assert (float(frequency), denominator) == (1.0, 1)
    assert context == {
        "source": f"{archive}/train.csv",
        "question": "Characterize your pain:",
        "question_code": "E_5",
        "answer": "V_20",
        "answer_text": "sharp",
        "publisher_default": False,
        "cases_with_answer": 1,
        "cases_answering_question": 1,
        "release_split": "train",
        "simulated_patients": True,
        "sample_count_not_prevalence": True,
        "sources_pooled": False,
    }
    again = link_answers(url)
    assert check(again) == [] and again["inserted"] == 0
