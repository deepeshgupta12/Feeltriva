"""L1b (E156): what a conversation with training consent leaves in the learning copy, through the running service.

Checked: a check started, a message, an answer and a result each give one event under the conversation's one-way
code; the copy names neither the person nor the conversation; the typed words are copied only as the model gave them
back with identifiers replaced; the copy stays when the conversation is deleted; a conversation without training
consent leaves nothing. Invented texts; nothing is sent anywhere.
"""

from __future__ import annotations

import uuid

from feeltriva_api import consent
from feeltriva_api.container import build_container
from feeltriva_api.learning import code_of, learning_key
from feeltriva_api.main import create_app
from feeltriva_api.models import LearningEvent
from feeltriva_llm import ExtractedObservation, ExtractionResult
from sqlalchemy import select
from starlette.testclient import TestClient

from tests.conftest import DEFAULT_ANSWERS, Api


def _events(owner_db, settings, session_id: str) -> list[LearningEvent]:
    code = code_of(uuid.UUID(session_id), learning_key(settings))
    with owner_db.transaction(None, role="migration") as tx:
        rows = tx.scalars(
            select(LearningEvent).where(LearningEvent.conversation_code == code).order_by(LearningEvent.created_at)
        ).all()
        tx.expunge_all()
        return list(rows)


class Reader:
    """Stands in for the model: finds alpha, and gives the message back with the name replaced."""

    version = "stand-in"

    def extract(self, message, vocabulary):
        start = message.index("alpha")
        found = ExtractedObservation("fx.signal_alpha", start, start + 5, "alpha", "present")
        return ExtractionResult((found,), self.version, None, message.replace("Asha", "[name]"))


def test_a_conversation_with_training_consent_is_copied_as_it_happens(settings, db, owner_db, api: Api):
    container = build_container(settings, db)
    container.assessments._extractor = Reader()
    served = Api(TestClient(create_app(settings, container)), subject=api.subject)
    demographics = {"age_years": 34, "gender_identity": "woman", "clinically_relevant_context": {"pregnant": "no"}}
    session = served.start(demographics).json()
    sid = session["session_id"]
    session = served.text(sid, 0, "I'm Asha and I have alpha").json()
    session = served.confirm_all(session)
    session = served.answer_all(session, DEFAULT_ANSWERS)
    assert served.assess(sid, session["observation_version"]).status_code == 200

    events = _events(owner_db, settings, sid)
    kinds = [e.kind for e in events]
    assert kinds[0] == "started" and "message" in kinds and "answer" in kinds and kinds[-1] == "result"
    started = events[0].payload
    assert started["age_range"] == "30-39" and started["gender_identity"] == "woman"
    assert started["clinically_relevant_context"] == {"pregnant": "no"} and "age_years" not in started
    message = next(e.payload for e in events if e.kind == "message")
    assert message["text"] == "I'm [name] and I have alpha"
    assert {"feature_id": "fx.signal_alpha", "presence": "present", "experiencer": "self"}.items() <= message[
        "details"
    ][0].items()
    result = events[-1].payload
    assert result["status"] and "candidates" in result and "versions" in result
    # Nothing in the copy names the person or the conversation.
    for event in events:
        flat = repr((event.conversation_code, event.kind, event.payload))
        assert sid not in flat and uuid.UUID(sid).hex not in flat and api.subject not in flat and "Asha" not in flat
        assert event.consent_version == consent.CURRENT

    # Deleting the conversation leaves the copy (E156).
    assert served.delete(sid).status_code == 200
    assert len(_events(owner_db, settings, sid)) == len(events)


def test_without_the_models_redaction_the_typed_words_are_not_copied(settings, db, owner_db, api: Api):
    session = api.start({"age_years": 51}).json()
    api.text(session["session_id"], 0, "I have alpha")
    message = next(e.payload for e in _events(owner_db, settings, session["session_id"]) if e.kind == "message")
    assert message["text"] is None and message["details"]  # the word matcher gives no redaction


def test_a_conversation_without_training_consent_leaves_nothing(settings, db, owner_db, api: Api, monkeypatch):
    monkeypatch.setattr(consent, "CURRENT", "consent-in-en-1")  # terms without training: a separate choice
    started = api.client.post(
        "/v1/sessions", headers=api.headers(), json={"consent_version": "consent-in-en-1", "training_consent": False}
    ).json()
    assert started["training_consent"] is False
    api.text(started["session_id"], 0, "I have alpha")
    assert _events(owner_db, settings, started["session_id"]) == []
