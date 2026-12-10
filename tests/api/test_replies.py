"""M5.8 (E152), through the running service: the reply to a message. A reply the model wrote is shown when it passes the
check; otherwise a sentence made from the details found; in an urgent state none, so that the reviewed urgent message
stands alone. With stand-ins; nothing is sent anywhere."""

from __future__ import annotations

from feeltriva_api.container import build_container
from feeltriva_api.main import create_app
from feeltriva_llm import ExtractedObservation, ExtractionResult
from starlette.testclient import TestClient

from tests.conftest import Api

MADE = (
    "Thank you for telling me. I understood: Fixture signal alpha (sample). Please check these under "
    "“What you’ve shared” and correct anything that isn’t right."
)


class Reader:
    """Stands in for the model: finds alpha where the message says it, and gives back a prepared reply."""

    version = "stand-in"

    def __init__(self, reply):
        self.reply = reply

    def extract(self, message, vocabulary):
        start = message.index("alpha")
        found = ExtractedObservation("fx.signal_alpha", start, start + 5, "alpha", "present")
        return ExtractionResult((found,), self.version, self.reply)


def _served(settings, db, api: Api, reader=None) -> Api:
    container = build_container(settings, db)
    if reader is not None:
        container.assessments._extractor = reader
    return Api(TestClient(create_app(settings, container), raise_server_exceptions=False), subject=api.subject)


def _reply(served: Api, text: str):
    session = served.start({"age_years": 30}).json()
    return served.text(session["session_id"], 0, text).json()


def test_without_a_model_reply_the_sentence_made_from_the_details_found_is_given(settings, db, api: Api):
    assert _reply(_served(settings, db, api), "I have alpha")["reply"] == MADE


def test_a_model_reply_that_passes_the_check_is_given(settings, db, api: Api):
    written = "I'm sorry to hear about the alpha. Did I get that right?"
    assert _reply(_served(settings, db, api, Reader(written)), "I have alpha")["reply"] == written


def test_a_model_reply_naming_a_condition_or_giving_advice_is_replaced(settings, db, api: Api):
    for written in ("Alpha often points to illustrative possibility A.", "With alpha you should rest."):
        assert _reply(_served(settings, db, api, Reader(written)), "I have alpha")["reply"] == MADE


def test_in_an_urgent_state_no_reply_is_given(settings, db, api: Api):
    session = _reply(_served(settings, db, api), "I have alpha and an escalation marker")
    assert session["state"] == "urgent_handoff" and "reply" not in session
