"""Consent before a session starts (M3.16): the terms and their version, no session without the current version,
the separate choice about improving the product, taking the agreement back, and the 30 days conversations are kept."""

from __future__ import annotations

import hashlib
import json
import time
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from feeltriva_api import consent
from feeltriva_api.container import build_container
from feeltriva_api.main import create_app
from starlette.testclient import TestClient

from tests.conftest import CONSENT, STORE, Api

# The wording each version stands for. A change of the wording without a new version fails here: a person who
# agreed to a version agreed to exactly these words. A version that was once served stays on file.
WORDING = {
    "consent-in-en-draft-1": "398581eafc00e4c999eb2ee4748a05dd68c48af062070bb829dc7ab7efd00d4f",
    "consent-in-en-1": "eb41bef8c26a9c0bd368adc1acc532ec3dba095d1a8458d0fade7b0c723dc6be",
    "consent-in-en-2": "69185b2c243892d853df4afb53960f2d21116f13f5a8835541884a61d3fae4ea",
}


def _fingerprint(shown: dict) -> str:
    return hashlib.sha256(json.dumps(shown, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def test_the_terms_are_served_with_their_version_and_without_the_writers_notes(client, api: Api, validate_contract):
    assert client.get("/v1/consent").status_code == 401
    served = client.get("/v1/consent", headers=api.headers(None))
    assert served.status_code == 200
    terms = served.json()
    validate_contract("Consent", terms)
    assert terms["version"] == CONSENT == consent.current().version
    assert "note" not in terms
    # Version 2 (the owner, 2026-12-11, E156): improving the product is part of the terms, agreed by continuing.
    assert terms["status"] == "approved" and terms["training"]["label"] and terms["acknowledgement"]
    assert terms["training_included"] is True and "By continuing" in json.dumps(terms["sections"])
    assert WORDING[terms["version"]] == _fingerprint(terms), "the wording changed: give the terms a new version"


def test_every_version_that_was_served_stays_on_file_with_its_wording(client, api: Api):
    on_file = consent.versions()
    assert set(on_file) == set(WORDING), "a version was added or removed: pin its wording here"
    for version, text in on_file.items():
        assert WORDING[version] == _fingerprint(text.shown()), f"{version} was edited: a version is never edited"
    # What the owner accepted is the draft's wording, unchanged: only the version and the status differ.
    draft, accepted = on_file["consent-in-en-draft-1"].shown(), on_file["consent-in-en-1"].shown()
    assert {key for key in draft if draft[key] != accepted[key]} == {"version", "status"}
    assert (draft["status"], accepted["status"]) == ("draft", "approved")
    # An earlier version is a record, not something a session can still be started with.
    earlier = client.post("/v1/sessions", headers=api.headers(), json={"consent_version": "consent-in-en-draft-1"})
    assert (earlier.status_code, earlier.json()["code"]) == (409, "consent_version_not_current")


def test_no_session_is_started_without_an_agreement_to_the_current_terms(client, api: Api, validate_contract):
    def start(**body):
        return client.post("/v1/sessions", headers=api.headers(), json=body)

    refused = start(consent_version="an-earlier-version")
    assert (refused.status_code, refused.json()["code"]) == (409, "consent_version_not_current")
    validate_contract("Error", refused.json())
    assert start().status_code == 422  # no version at all
    before = datetime.now(UTC)
    started = start(consent_version=CONSENT, demographics={"age_years": 30})
    assert started.status_code == 201
    session = started.json()
    validate_contract("Session", session)
    # What was agreed to, and when, is kept with the session.
    accepted = datetime.fromisoformat(session["consent_accepted_at"])
    assert session["consent_version"] == CONSENT and before - timedelta(seconds=5) <= accepted <= datetime.now(UTC)
    # Under version 2 agreeing to the terms is agreeing to the conversation improving the product (E156): it is
    # recorded with every session started under them, whatever a caller sends.
    assert session["training_consent"] is True
    declined = start(consent_version=CONSENT, training_consent=False).json()
    assert declined["training_consent"] is True
    assert client.get(f"/v1/sessions/{declined['session_id']}", headers=api.headers(None)).json()["training_consent"]


def test_taking_the_agreement_back_removes_the_conversation(api: Api, container):
    session = api.start({"age_years": 30}).json()
    sid = session["session_id"]
    api.text(sid, 0, "I have alpha")
    receipt = api.delete(sid)
    assert receipt.status_code == 200 and receipt.json()["receipt_id"].startswith("del_")
    assert api.get(sid).status_code == 404
    assert container.conversations.load(f"dev:{api.subject}", uuid.UUID(sid)) is None


@pytest.mark.skipif(STORE != "cassandra", reason="it is the Cassandra node that removes a conversation after 30 days")
def test_a_conversation_is_gone_when_it_is_older_than_thirty_days(settings, db, api: Api, container):
    # A service whose clock is four seconds short of 30 days behind starts the old conversation: that is how old
    # it is. Nothing below deletes it. The terms say 30 days, and the node keeps them (C8).
    behind = build_container(settings, db)
    behind.assessments._now = lambda: datetime.now(UTC) - timedelta(days=30) + timedelta(seconds=4)
    then = Api(TestClient(create_app(settings, behind), raise_server_exceptions=False), subject=api.subject)
    old = then.start({"age_years": 30}).json()["session_id"]
    assert then.text(old, 0, "I have alpha").status_code == 200
    recent = api.start({"age_years": 30}).json()["session_id"]
    assert container.conversations.load(f"dev:{api.subject}", uuid.UUID(old)) is not None  # still there, for seconds

    deadline = time.monotonic() + 30
    while api.get(old).status_code != 404 and time.monotonic() < deadline:
        time.sleep(0.5)
    time.sleep(1.5)  # the rows of one conversation end within the same second or the next
    assert api.get(old).status_code == 404 and api.get(recent).status_code == 200
    owner = f"dev:{api.subject}"
    assert container.conversations.load(owner, uuid.UUID(old)) is None
    assert container.conversations.transcript(owner, uuid.UUID(old)) == []


def test_the_same_holds_over_mcp(container):
    from tests.mcp.test_mcp_parity import Mcp

    mcp = Mcp(container)
    assert mcp.call("get_consent") == consent.current().shown()
    refused = mcp.error("start_assessment", consent_version="an-earlier-version")
    assert refused["code"] == "consent_version_not_current"
    started = mcp.call("start_assessment", consent_version=CONSENT, training_consent=True)
    assert (started["consent_version"], started["training_consent"]) == (CONSENT, True)
