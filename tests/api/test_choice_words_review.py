"""E2E1f2b (E168): a reviewer sees and changes the wording of a question with several answers. Invented questions."""

from __future__ import annotations

import uuid

import pytest
from feeltriva_api.models import ChoiceWords, Feature, FeatureMapping, MappingRelease, Source

from tests.conftest import Api

LIST = "/internal/v1/review/choice-words"
PAIN = {
    "code": "E_1",
    "question": "Characterize your pain:",
    "answer_type": "several_of_several",
    "values": {"V_71": "heartbreaking", "V_181": "burning"},
}
SCALE = {"code": "E_2", "question": "How intense is the pain?", "answer_type": "one_of_several",
         "values": {str(n): "" for n in range(11)}}  # fmt: skip


@pytest.fixture
def reviewer(client) -> Api:
    name = f"rev-{uuid.uuid4().hex[:8]}"
    return Api(client, subject=name, token=f"dev-reviewer:{name}")


@pytest.fixture
def worded(owner_db):
    tag = uuid.uuid4().hex[:10]
    ids = {"pain": f"feat_{tag}_p", "scale": f"feat_{tag}_s"}
    release, source = f"rel_{tag}", f"src_{tag}"
    with owner_db.transaction(None, role="migration") as tx:
        tx.add(MappingRelease(release_id=release, version=f"test-{tag}"))
        tx.add(Source(source_id=source, source_name=f"pretend.zip/{tag}.csv", version="t", sha256="0"))
        for feature_id in ids.values():
            tx.add(Feature(feature_id=feature_id, preferred_name=f"{feature_id} question", kind="symptom",
                           value_type="boolean"))  # fmt: skip
        tx.flush()
        for n, (key, dictionary) in enumerate((("pain", PAIN), ("scale", SCALE))):
            tx.add(FeatureMapping(mapping_id=f"fm_{tag}_{n}", release_id=release, source_id=source, file_path="x.csv",
                                  column_index=n, original_term=dictionary["question"], feature_id=ids[key],
                                  transformation={"source_dictionary": dictionary}))  # fmt: skip
            tx.add(ChoiceWords(feature_id=ids[key], question=f"{key} in a doctor's words {tag}?",
                               answers={"V_71": "tearing", "V_181": "burning"} if key == "pain" else {},
                               written_by="anthropic:stand-in", instructions_sha256="sha"))  # fmt: skip
    yield tag, ids
    with owner_db.transaction(None, role="migration") as tx:
        for model, key in ((ChoiceWords, "feature_id"), (FeatureMapping, "feature_id")):
            for row in tx.query(model).filter(getattr(model, key).in_(list(ids.values()))).all():
                tx.delete(row)
        tx.flush()
        for feature_id in ids.values():
            tx.delete(tx.get(Feature, feature_id))
        tx.delete(tx.get(Source, source))
        tx.delete(tx.get(MappingRelease, release))


def test_only_a_reviewer_sees_or_changes_the_wording(client, api: Api, worded):
    _, ids = worded
    assert client.get(LIST, headers=api.headers(None)).status_code == 403
    body = {"question": "x?", "answers": {}, "note": "Because."}
    assert client.post(f"{LIST}/{ids['pain']}", json=body, headers=api.headers(None)).status_code == 403


def test_the_list_shows_the_source_beside_the_wording_and_can_be_searched(client, reviewer: Api, worded):
    tag, ids = worded
    found = client.get(LIST, params={"q": tag}, headers=reviewer.headers(None)).json()
    rows = {row["feature_id"]: row for row in found["items"]}
    assert found["total"] == 2 and set(rows) == set(ids.values())
    pain, scale = rows[ids["pain"]], rows[ids["scale"]]
    assert (pain["source_question"], pain["question"], pain["answer_kind"]) == (
        "Characterize your pain:",
        f"pain in a doctor's words {tag}?",
        "choices",
    )
    assert pain["answers"] == [
        {"answer": "V_71", "source": "heartbreaking", "words": "tearing"},
        {"answer": "V_181", "source": "burning", "words": "burning"},
    ]
    assert (scale["answer_kind"], scale["answers"], scale["written_by"]) == ("number", [], "anthropic:stand-in")


def test_a_change_is_checked_for_its_form_and_kept_with_who_made_it_and_why(client, reviewer: Api, worded):
    tag, ids = worded
    url = f"{LIST}/{ids['pain']}"
    for bad, code in (
        ({"question": "How does it feel", "answers": {}, "note": "Why."}, "wording_refused"),
        ({"question": "How does it feel? Sharp?", "answers": {}, "note": "Why."}, "wording_refused"),
        ({"question": "How does it feel?", "answers": {"V_71": "tearing?"}, "note": "Why."}, "wording_refused"),
        (
            {
                "question": "How does it feel?",
                "answers": {"V_71": "a pain that tears like paper all day"},
                "note": "Why.",
            },
            "wording_refused",
        ),  # fmt: skip
        ({"question": "How does it feel (HP:0012531)?", "answers": {}, "note": "Why."}, "wording_refused"),  # E63
        ({"question": "How does it feel?", "answers": {"V_99": "odd"}, "note": "Why."}, "answer_not_found"),
        ({"question": "How does it feel?", "answers": {}, "note": "  "}, "note_required"),
    ):
        answer = client.post(url, json=bad, headers=reviewer.headers(None))
        assert (answer.status_code, answer.json()["code"]) == (422, code), answer.json()
    assert client.post(f"{LIST}/feat_none", json={"question": "x?", "answers": {}, "note": "Why."},
                       headers=reviewer.headers(None)).status_code == 404  # fmt: skip
    good = {"question": "How does the pain feel?", "answers": {"V_71": "a tearing pain"}, "note": "As the French says."}
    changed = client.post(url, json=good, headers=reviewer.headers(None))
    assert changed.status_code == 200, changed.json()
    row = changed.json()
    assert (row["question"], row["written_by"], row["note"]) == (
        "How does the pain feel?",
        f"dev-reviewer:{reviewer.subject}",
        "As the French says.",
    )
    # The answer changed; the other keeps its words.
    assert [a["words"] for a in row["answers"]] == ["a tearing pain", "burning"]
