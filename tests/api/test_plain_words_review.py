"""E2E1c2 (E165): a reviewer sees and changes the everyday words of a detail. Invented names."""

from __future__ import annotations

import uuid

import pytest
from feeltriva_api.models import Feature, PlainWords

from tests.conftest import Api

LIST = "/internal/v1/review/plain-words"


@pytest.fixture
def reviewer(client) -> Api:
    name = f"rev-{uuid.uuid4().hex[:8]}"
    return Api(client, subject=name, token=f"dev-reviewer:{name}")


@pytest.fixture
def details(owner_db):
    tag = uuid.uuid4().hex[:10]
    ids = {"worded": f"feat_{tag}_w", "bare": f"feat_{tag}_b"}
    with owner_db.transaction(None, role="migration") as tx:
        tx.add(Feature(feature_id=ids["worded"], preferred_name=f"pretendophagia {tag}", kind="symptom",
                       value_type="boolean", status="approved"))  # fmt: skip
        tx.add(Feature(feature_id=ids["bare"], preferred_name=f"pretend ache {tag}", kind="symptom",
                       value_type="boolean", status="approved"))  # fmt: skip
        tx.flush()
        tx.add(PlainWords(feature_id=ids["worded"], name="pretending to be hungry", question="Do you pretend to be hungry?",
                          written_by="anthropic:stand-in", instructions_sha256="sha"))  # fmt: skip
    yield tag, ids
    with owner_db.transaction(None, role="migration") as tx:
        for feature_id in ids.values():
            if (row := tx.get(PlainWords, feature_id)) is not None:
                tx.delete(row)
        tx.flush()
        for feature_id in ids.values():
            tx.delete(tx.get(Feature, feature_id))


def test_only_a_reviewer_sees_or_changes_the_everyday_words(client, api: Api, details):
    _, ids = details
    assert client.get(LIST, headers=api.headers(None)).status_code == 403
    body = {"name": "x", "question": "x?", "note": "Because."}
    assert client.post(f"{LIST}/{ids['bare']}", json=body, headers=api.headers(None)).status_code == 403


def test_the_list_shows_the_stored_name_beside_the_everyday_words_and_can_be_searched(client, reviewer: Api, details):
    tag, ids = details
    found = client.get(LIST, params={"q": tag}, headers=reviewer.headers(None)).json()
    rows = {row["feature_id"]: row for row in found["items"]}
    assert found["total"] == 2 and set(rows) == set(ids.values())
    worded, bare = rows[ids["worded"]], rows[ids["bare"]]
    assert (worded["stored_name"], worded["everyday_name"], worded["question"]) == (
        f"pretendophagia {tag}",
        "pretending to be hungry",
        "Do you pretend to be hungry?",
    )
    assert worded["written_by"] == "anthropic:stand-in" and worded["review_status"] == "approved"
    assert (bare["everyday_name"], bare["question"], bare["written_by"]) == (None, None, None)


def test_a_change_is_checked_for_its_form_and_kept_with_who_made_it_and_why(client, reviewer: Api, details):
    _, ids = details
    url = f"{LIST}/{ids['bare']}"
    for bad, code in (
        ({"name": "an ache?", "question": "Do you ache?", "note": "Why."}, "wording_refused"),  # a name is no question
        ({"name": "an ache", "question": "Do you ache", "note": "Why."}, "wording_refused"),
        ({"name": "an ache HP:0012531", "question": "Do you ache?", "note": "Why."}, "wording_refused"),  # E63
        ({"name": "an ache", "question": "Do you ache?", "note": "  "}, "note_required"),
    ):
        answer = client.post(url, json=bad, headers=reviewer.headers(None))
        assert (answer.status_code, answer.json()["code"]) == (422, code), answer.json()
    good = {"name": "a pretend ache", "question": "Do you have a pretend ache?", "note": "Clearer for a patient."}
    changed = client.post(url, json=good, headers=reviewer.headers(None))
    assert changed.status_code == 200, changed.json()
    row = changed.json()
    assert (row["everyday_name"], row["question"], row["written_by"], row["note"]) == (
        "a pretend ache",
        "Do you have a pretend ache?",
        f"dev-reviewer:{reviewer.subject}",  # the subject as the service records it
        "Clearer for a patient.",
    )
    # A second change replaces the first; the one who made it and the reason are kept with it.
    again = client.post(
        url, json={**good, "name": "a made-up ache", "note": "Shorter."}, headers=reviewer.headers(None)
    )
    assert (again.json()["everyday_name"], again.json()["note"]) == ("a made-up ache", "Shorter.")
    assert client.post(f"{LIST}/feat_not_there", json=good, headers=reviewer.headers(None)).status_code == 404
