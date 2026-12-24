"""Saved history (M3.10): a conversation is listed only when the person chose to keep it; the list is the
caller's own and holds no health content; a title can be given; a deleted conversation is gone from it; a kept
conversation can be read after it has ended, and not changed."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from tests.conftest import CONSENT, DEFAULT_ANSWERS, Api, restamp, stored

SECRET_TITLE = "Tuesday evening PRIVATE-TITLE"


def start(api: Api, **body: Any) -> dict[str, Any]:
    started = api.client.post("/v1/sessions", headers=api.headers(), json={"consent_version": CONSENT, **body})
    assert started.status_code == 201, started.text
    return started.json()


def listed(api: Api) -> list[dict[str, Any]]:
    answer = api.client.get("/v1/sessions", headers=api.headers(None))
    assert answer.status_code == 200, answer.text
    return answer.json()["sessions"]


def change(api: Api, sid: str, **body: Any) -> Any:
    return api.client.patch(f"/v1/sessions/{sid}", headers=api.headers(None), json=body)


def end(container, api: Api, sid: str) -> None:
    """The time in which the conversation could be changed is put in the past, as it is a day after its start."""
    restamp(container, api, sid, ends=datetime.now(UTC) - timedelta(minutes=1))


def test_a_conversation_is_listed_only_when_the_person_chose_to_keep_it(api: Api, client, validate_contract):
    assert client.get("/v1/sessions").status_code == 401
    assert listed(api) == []
    plain = start(api, demographics={"age_years": 30})
    assert plain["saved"] is False and "title" not in plain
    assert listed(api) == []  # nothing is kept unless it was chosen

    before = datetime.now(UTC)
    kept = start(api, saved=True, demographics={"age_years": 30})
    validate_contract("Session", kept)
    assert kept["saved"] is True
    answer = client.get("/v1/sessions", headers=api.headers(None)).json()
    validate_contract("SessionList", answer)
    (item,) = answer["sessions"]
    assert set(item) == {"session_id", "started_at", "state", "ended", "summary_available"}  # no title was given
    assert (item["session_id"], item["state"], item["ended"], item["summary_available"]) == (
        kept["session_id"],
        "intake",
        False,
        False,
    )
    assert before - timedelta(seconds=5) <= datetime.fromisoformat(item["started_at"]) <= datetime.now(UTC)

    # A conversation that was not kept can be kept later, and one that is kept can be taken out again.
    assert change(api, plain["session_id"], saved=True).json()["saved"] is True
    assert {entry["session_id"] for entry in listed(api)} == {plain["session_id"], kept["session_id"]}
    assert change(api, kept["session_id"], saved=False).json()["saved"] is False
    assert [entry["session_id"] for entry in listed(api)] == [plain["session_id"]]


def test_the_list_is_newest_first_and_holds_no_health_content(api: Api, container):
    first, second, third = (start(api, saved=True)["session_id"] for _ in range(3))
    # Starts a minute apart, so that the order is by the start and not by chance.
    for minutes, sid in enumerate((first, second, third)):
        restamp(container, api, sid, started=datetime.now(UTC) - timedelta(minutes=10 - minutes))
    assert [entry["session_id"] for entry in listed(api)] == [third, second, first]

    api.confirm_all(api.text(first, 0, "I have alpha, private words").json())
    (entry,) = [entry for entry in listed(api) if entry["session_id"] == first]
    assert entry["state"] == "clarifying"
    assert "alpha" not in str(entry) and "private words" not in str(entry)
    assert set(entry) <= {"session_id", "title", "started_at", "state", "ended", "summary_available"}


def test_another_caller_sees_nothing_and_can_change_nothing(api: Api, other: Api):
    sid = start(api, saved=True)["session_id"]
    assert change(api, sid, title="Mine").status_code == 200
    assert listed(other) == []
    refused = change(other, sid, title="Theirs")
    assert (refused.status_code, refused.json()["code"]) == (404, "session_not_found")
    assert change(other, sid, saved=False).status_code == 404
    assert [(entry["session_id"], entry["title"]) for entry in listed(api)] == [(sid, "Mine")]


def test_a_title_is_the_persons_own_text_and_is_kept_encrypted(api: Api, container, validate_contract):
    sid = start(api, saved=True)["session_id"]
    titled = change(api, sid, title=f"  {SECRET_TITLE}  ")
    assert titled.status_code == 200
    validate_contract("Session", titled.json())
    assert titled.json()["title"] == SECRET_TITLE  # as given, without the spaces around it
    assert api.get(sid).json()["title"] == SECRET_TITLE
    assert listed(api)[0]["title"] == SECRET_TITLE
    kept = stored(container, api, sid).session.title_encrypted
    assert kept and SECRET_TITLE.encode() not in kept and b"PRIVATE-TITLE" not in kept

    for body in ({"title": "x" * 81}, {}, {"saved": None}, {"title": "ok", "state": "closed"}):
        refused = change(api, sid, **body)
        assert refused.status_code == 422, body
        assert SECRET_TITLE not in refused.text
    assert api.get(sid).json()["title"] == SECRET_TITLE  # a refused change changed nothing

    # A change of the title alone leaves the choice to keep it as it was; a blank or null title takes it away.
    assert change(api, sid, title="Second").json()["saved"] is True
    assert "title" not in change(api, sid, title="   ").json()
    assert change(api, sid, title="Third").json()["title"] == "Third"
    assert "title" not in change(api, sid, title=None).json()
    assert "title" not in listed(api)[0]


def test_a_deleted_conversation_is_gone_from_the_list_with_its_title(api: Api, container):
    keep, gone = (start(api, saved=True)["session_id"] for _ in range(2))
    change(api, gone, title=SECRET_TITLE)
    assert {entry["session_id"] for entry in listed(api)} == {keep, gone}
    assert api.delete(gone).status_code == 200
    assert [entry["session_id"] for entry in listed(api)] == [keep]
    assert change(api, gone, saved=True).status_code == 404  # it cannot be brought back
    # Nothing of it is left where conversations are kept: not the conversation, so not its title either.
    assert container.conversations.load(f"dev:{api.subject}", uuid.UUID(gone)) is None
    assert [k.session.session_id for k in container.conversations.kept(f"dev:{api.subject}", 10)] == [uuid.UUID(keep)]


def test_a_summary_is_available_while_the_result_is_of_the_details_as_they_stand(api: Api):
    session = start(api, saved=True, demographics={"age_years": 30})
    sid = session["session_id"]
    session = api.answer_all(api.confirm_all(api.text(sid, 0, "I have alpha").json()), DEFAULT_ANSWERS)
    assert listed(api)[0]["summary_available"] is False  # no result yet
    assert api.assess(sid, session["observation_version"]).json()["status"] == "provisional"
    entry = listed(api)[0]
    assert (entry["state"], entry["summary_available"]) == ("result_ready", True)
    # A detail is corrected: the result is of earlier details, and is not offered as the conversation's result.
    current = api.get(sid).json()
    first = next(o for o in current["observations"] if o["feature_id"] == "fx.signal_alpha")
    corrected = api.observe(
        sid,
        current["observation_version"],
        [
            {
                "feature_id": first["feature_id"],
                "presence": "absent",
                "confirmed": True,
                "supersedes": first["observation_id"],
            }
        ],
    )
    assert corrected.status_code == 200, corrected.text
    assert listed(api)[0]["summary_available"] is False


def test_a_kept_conversation_can_be_read_after_it_has_ended_and_not_changed(api: Api, container):
    session = start(api, saved=True, demographics={"age_years": 30})
    sid = session["session_id"]
    session = api.answer_all(api.confirm_all(api.text(sid, 0, "I have alpha").json()), DEFAULT_ANSWERS)
    version = session["observation_version"]
    result = api.assess(sid, version).json()
    end(container, api, sid)

    entry = listed(api)[0]
    assert (entry["session_id"], entry["ended"], entry["summary_available"]) == (sid, True, True)
    # Reading: the conversation, its result, a summary of it; and there is no further question.
    assert api.get(sid).json()["observation_version"] == version
    assert api.client.get(f"/v1/sessions/{sid}/assessment", headers=api.headers(None)).json() == result
    assert api.summary(sid, version).status_code == 200
    assert api.next_question(sid, version).status_code == 204
    # Changing: refused as for any conversation that has ended.
    for refused in (
        api.text(sid, version, "and beta"),
        api.assess(sid, version),
        api.answer(sid, version, "fx.q.beta", "yes"),
    ):
        assert (refused.status_code, refused.json()["code"]) == (403, "session_expired")
    assert api.get(sid).json()["observation_version"] == version
    # Its title and its place in the list are the person's to change, and it can be deleted.
    assert change(api, sid, title="An old one").json()["title"] == "An old one"
    assert api.delete(sid).status_code == 200
    assert listed(api) == []


def test_a_conversation_that_was_not_kept_cannot_be_read_after_it_has_ended(api: Api, container):
    sid = start(api, demographics={"age_years": 30})["session_id"]
    api.text(sid, 0, "I have alpha")
    end(container, api, sid)
    for refused in (api.get(sid), api.next_question(sid, 1), api.summary(sid, 1)):
        assert (refused.status_code, refused.json()["code"]) == (403, "session_expired")
    # Taking a kept conversation out of the list after its end closes it in the same way.
    kept = start(api, saved=True)["session_id"]
    end(container, api, kept)
    assert api.get(kept).status_code == 200
    assert change(api, kept, saved=False).status_code == 200
    assert api.get(kept).json()["code"] == "session_expired"


def test_changing_a_conversation_needs_a_caller_and_a_real_id(client, api: Api):
    sid = start(api, saved=True)["session_id"]
    assert client.patch(f"/v1/sessions/{sid}", json={"title": "x"}).status_code == 401
    assert client.patch("/v1/sessions/not-a-uuid", headers=api.headers(None), json={"title": "x"}).status_code == 422
    missing = change(api, str(uuid.uuid4()), title="x")
    assert (missing.status_code, missing.json()["code"]) == (404, "session_not_found")


def test_the_same_holds_over_mcp(container, api: Api):
    from tests.mcp.test_mcp_parity import Mcp

    mcp = Mcp(container, subject=f"dev:{api.subject}")
    assert mcp.call("list_saved_sessions") == {"sessions": []}
    plain = mcp.call("start_assessment", consent_version=CONSENT)
    assert plain["saved"] is False and mcp.call("list_saved_sessions") == {"sessions": []}
    kept = mcp.call("start_assessment", consent_version=CONSENT, saved=True)
    titled = mcp.call("update_saved_session", session_id=kept["session_id"], title="Over MCP")
    assert (titled["saved"], titled["title"]) == (True, "Over MCP")
    # One service: what was kept over MCP is listed over REST, in the same words.
    assert mcp.call("list_saved_sessions")["sessions"] == listed(api)
    assert [(entry["session_id"], entry["title"]) for entry in listed(api)] == [(kept["session_id"], "Over MCP")]
    assert mcp.error("update_saved_session", session_id=kept["session_id"])["code"] == "validation_error"
    stranger = Mcp(container)
    assert stranger.call("list_saved_sessions") == {"sessions": []}
    assert stranger.error("update_saved_session", session_id=kept["session_id"], saved=False)["code"] == (
        "session_not_found"
    )
    # The list is read with the read scope and a conversation is changed with the write scope, as elsewhere.
    reader = Mcp(container, subject=f"dev:{api.subject}", scopes={"assessment:read"})
    assert len(reader.call("list_saved_sessions")["sessions"]) == 1
    assert reader.error("update_saved_session", session_id=kept["session_id"], saved=False)["code"] == (
        "insufficient_scope"
    )
    writer = Mcp(container, subject=f"dev:{api.subject}", scopes={"assessment:write"})
    assert writer.error("list_saved_sessions")["code"] == "insufficient_scope"
    assert mcp.call("update_saved_session", session_id=kept["session_id"], saved=False)["saved"] is False
    assert listed(api) == []


def test_every_conversation_of_the_caller_can_be_found_for_deletion_kept_or_not(api: Api, other: Api, validate_contract):
    """BUG-080 (milestone 3): the terms let a person delete a conversation at any time, also one they did not keep in
    their list. Asked for, the list gives every conversation of the caller; the person's list stays as they chose."""
    plain = start(api)["session_id"]
    kept = start(api, saved=True)["session_id"]
    others = start(other)["session_id"]
    assert [entry["session_id"] for entry in listed(api)] == [kept]
    answer = api.client.get("/v1/sessions", params={"include_unsaved": "true"}, headers=api.headers(None))
    assert answer.status_code == 200, answer.text
    validate_contract("SessionList", answer.json())
    assert {entry["session_id"] for entry in answer.json()["sessions"]} == {plain, kept}  # never another's
    for sid in (plain, kept):
        assert api.delete(sid).status_code == 200
    again = api.client.get("/v1/sessions", params={"include_unsaved": "true"}, headers=api.headers(None)).json()
    assert again == {"sessions": []}
    assert others in {entry["session_id"] for entry in
                      other.client.get("/v1/sessions", params={"include_unsaved": "true"},
                                       headers=other.headers(None)).json()["sessions"]}  # fmt: skip


def test_a_reopened_conversation_gives_back_the_persons_words_and_answers_in_order(
    api: Api, other: Api, validate_contract
):
    """BUG-084 and BUG-081 (milestone 3): a conversation opened again shows what the person wrote and the follow-up
    answers they gave, in the words of the question and of the answer, oldest first; to its owner only."""
    sid = start(api)["session_id"]
    session = api.confirm_all(api.text(sid, 0, "I have alpha, PRIVATE words").json())
    version = session["observation_version"]
    question = api.next_question(sid, version).json()
    assert api.answer(sid, version, question["question_id"], DEFAULT_ANSWERS[question["question_id"]]).status_code == 200
    got = api.client.get(f"/v1/sessions/{sid}/transcript", headers=api.headers(None))
    assert got.status_code == 200, got.text
    validate_contract("Transcript", got.json())
    entries = got.json()["entries"]
    assert [(e["kind"], e.get("question"), e["text"]) for e in entries] == [
        ("message", None, "I have alpha, PRIVATE words"),
        ("answer", question["wording"], "Yes"),
    ]
    assert datetime.fromisoformat(entries[0]["created_at"]) <= datetime.fromisoformat(entries[1]["created_at"])
    # Another caller learns nothing, not even that the conversation exists; a caller with no token is refused.
    stranger = other.client.get(f"/v1/sessions/{sid}/transcript", headers=other.headers(None))
    assert stranger.status_code == 404 and "PRIVATE" not in stranger.text
    assert api.client.get(f"/v1/sessions/{sid}/transcript").status_code == 401
    assert api.client.get(f"/v1/sessions/{uuid.uuid4()}/transcript", headers=api.headers(None)).status_code == 404


def _delete_all(api: Api) -> Any:
    return api.client.delete("/v1/sessions", headers=api.headers(None))


def _everything(api: Api) -> list[str]:
    answer = api.client.get("/v1/sessions", params={"include_unsaved": "true"}, headers=api.headers(None))
    return [entry["session_id"] for entry in answer.json()["sessions"]]


def test_deleting_everything_deletes_every_conversation_of_the_caller_and_no_one_elses(
    api: Api, other: Api, validate_contract
):
    """The owner's audit of 2026-12-24: "Delete all" deleted only what a list of 100 gave. The service now deletes every
    conversation of the caller itself, kept or not; another caller's are untouched; a repeat deletes what is left."""
    nothing = _delete_all(api)
    assert nothing.status_code == 200, nothing.text
    validate_contract("DeletionOfAll", nothing.json())
    assert nothing.json() == {"status": "deletion_scheduled", "deleted": 0}
    one = start(api)["session_id"]
    assert _delete_all(api).json()["deleted"] == 1 and api.get(one).status_code == 404
    mine = [start(api, saved=index % 2 == 0)["session_id"] for index in range(101)]
    theirs = start(other)["session_id"]
    assert _delete_all(api).json()["deleted"] == 101
    assert _everything(api) == [] and all(api.get(sid).status_code == 404 for sid in mine)
    assert other.get(theirs).status_code == 200
    assert _delete_all(api).json()["deleted"] == 0
    assert api.client.delete("/v1/sessions").status_code == 401


def test_deleting_everything_has_no_upper_limit(api: Api, container):
    """More conversations than any list or scan of the store holds at once (2,000 on Cassandra)."""
    from feeltriva_api.conversations import Replay, StoredSession

    owner, now = f"dev:{api.subject}", datetime.now(UTC)
    for _ in range(2001):
        sid = uuid.uuid4()
        session = StoredSession(sid, owner, "intake", 0, CONSENT, now, now + timedelta(days=1))
        container.conversations.create(session, Replay(uuid.uuid4().hex, b"", now + timedelta(hours=1)))
    assert _delete_all(api).json()["deleted"] == 2001
    assert list(container.conversations.conversations_of(owner)) == []


def test_a_deletion_that_fails_part_way_says_so_and_a_repeat_deletes_the_rest(api: Api, container, monkeypatch):
    sids = [start(api)["session_id"] for _ in range(3)]
    store = container.conversations
    real, calls = store.delete, []

    def flaky(*args: Any, **kwargs: Any) -> bool:
        calls.append(args[1])
        if len(calls) == 2:
            raise RuntimeError("the store did not answer")
        return real(*args, **kwargs)

    monkeypatch.setattr(store, "delete", flaky)
    failed = _delete_all(api)
    assert failed.status_code == 503 and failed.json()["code"] == "deletion_incomplete" and failed.json()["retryable"]
    assert len(_everything(api)) == 2  # the first is deleted; nothing is said to be deleted that is not
    monkeypatch.setattr(store, "delete", real)
    assert _delete_all(api).json()["deleted"] == 2
    assert _everything(api) == [] and all(api.get(sid).status_code == 404 for sid in sids)
