"""E2E1d (E166): the privacy details the owner approved, with who is responsible and the contact taken from the
settings (E163: never written in the repository). Readable without an account. Invented name and address."""

from __future__ import annotations

import json

from feeltriva_api.main import create_app
from starlette.testclient import TestClient

NAME, CONTACT = "An Invented Person", "privacy@example.invalid"


def test_the_approved_privacy_details_are_given_with_who_is_responsible_and_the_contact(settings, container):
    configured = settings.model_copy(update={"privacy_responsible_name": NAME, "privacy_contact_email": CONTACT})
    client = TestClient(create_app(configured, container), raise_server_exceptions=False)
    answer = client.get("/v1/privacy")  # no token: it is read before an account exists
    assert answer.status_code == 200, answer.json()
    details = answer.json()
    assert (details["version"], details["title"]) == ("privacy-in-en-1", "Privacy details")
    words = json.dumps(details)
    assert NAME in words and CONTACT in words
    assert "{responsible}" not in words and "{contact}" not in words
    headings = [section["heading"] for section in details["sections"]]
    assert headings[0] == "Who is responsible" and "How long we keep it" in headings and "Your rights" in headings


def test_without_who_is_responsible_and_the_contact_no_privacy_details_are_given(settings, container):
    client = TestClient(create_app(settings.model_copy(update={"privacy_contact_email": ""}), container))
    answer = client.get("/v1/privacy")
    assert (answer.status_code, answer.json()["code"]) == (503, "privacy_details_unavailable")
