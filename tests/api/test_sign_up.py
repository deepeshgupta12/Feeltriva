"""People create their own account on the web app's sign-in page (M6.4a7; the owner's decision E157: email and
password, no confirmation of the address). The provider is the stand-in of `test_sign_in.py`, with account creation
answering as Zitadel v4.16.0 was measured to on 2026-12-11 (created; 409 "User already exists"; 400 "Password is too
short")."""

from __future__ import annotations

import logging
from collections.abc import Iterator
from typing import Any

import pytest
from feeltriva_api import sign_in
from feeltriva_api.settings import Settings

from tests.api.test_sign_in import REQUEST, Provider

NEWCOMER = ("new.person@example.test", "Invented-Password-52!")


class WithAccounts(Provider):
    """The stand-in, with accounts that can be created and then signed in with."""

    def __init__(self) -> None:
        super().__init__()
        self.made: dict[str, dict[str, Any]] = {}

    def __call__(self, method: str, path: str, body: dict[str, Any] | None = None) -> tuple[int, dict[str, Any]]:
        if path == "/v2/users/human" and body is not None and not self.unreachable and not self.fails_with:
            self.calls.append((method, path))
            email = body["email"]["email"]
            if email in self.made:
                return 409, {"code": 6, "message": "User already exists (V3-DKcYh)"}
            if len(body["password"]["password"]) < 8:
                return 400, {"code": 3, "message": "Password is too short (COMMA-HuJf6)"}
            self.made[email] = body
            return 200, {"userId": f"user-{len(self.made)}"}
        if path == "/v2/sessions" and body is not None and body["checks"]["user"]["loginName"] in self.made:
            self.calls.append((method, path))
            asked = body["checks"]
            if asked["password"]["password"] != self.made[asked["user"]["loginName"]]["password"]["password"]:
                return 400, {"code": 3, "message": "Password is invalid (COMMAND-3M0fs)"}
            self.opened += 1
            self.sessions.add(f"session-{self.opened}")
            return 201, {"sessionId": f"session-{self.opened}", "sessionToken": "its-token"}
        return super().__call__(method, path, body)


def _sign_up(client, email: str = NEWCOMER[0], password: str = NEWCOMER[1]) -> Any:
    return client.post("/v1/auth/sign-up", json={"auth_request": REQUEST, "email": email, "password": password})


@pytest.fixture
def accounts(client, monkeypatch) -> Iterator[WithAccounts]:
    stand_in = WithAccounts()
    settings = Settings(_env_file=None, app_env="test", auth_mode="mock", identity_sign_in_token="the-services-token")
    as_started = client.app.state.sign_in
    client.app.state.sign_in = sign_in.SignInClient(settings)
    monkeypatch.setattr(sign_in, "http_call", stand_in.caller)
    yield stand_in
    client.app.state.sign_in = as_started


def test_a_new_person_creates_an_account_and_is_signed_in(client, accounts, validate_contract):
    provider = accounts
    answer = _sign_up(client, email=f" {NEWCOMER[0]} ")
    assert answer.status_code == 200, answer.text
    validate_contract("SignInResult", answer.json())
    assert answer.json() == {"callback_url": provider.callback}
    made = provider.made[NEWCOMER[0]]
    # No confirmation of the address (E157); the password is the person's, not one to change; a neutral name.
    assert made["email"] == {"email": NEWCOMER[0], "isVerified": True}
    assert made["password"] == {"password": NEWCOMER[1], "changeRequired": False}
    assert made["profile"] == {"givenName": "Feeltriva", "familyName": "user"} and made["username"] == NEWCOMER[0]
    assert provider.calls == [
        ("POST", "/v2/users/human"),
        ("POST", "/v2/sessions"),
        ("POST", f"/v2/oidc/auth_requests/{REQUEST}"),
    ]


def test_an_address_already_in_use_is_said_so_and_nobody_is_signed_in(client, accounts):
    provider = accounts
    assert _sign_up(client).status_code == 200
    provider.requests[REQUEST] = "open"
    again = _sign_up(client)
    assert (again.status_code, again.json()["code"]) == (409, "account_exists")
    assert "Sign in instead" in again.json()["message"]
    assert provider.calls[-1] == ("POST", "/v2/users/human")  # no sign-in was tried


def test_a_password_the_provider_refuses_is_said_with_its_rules(client, accounts):
    provider = accounts
    answer = client.post("/v1/auth/sign-up", json={"auth_request": REQUEST, "email": NEWCOMER[0], "password": "short"})
    assert (answer.status_code, answer.json()["code"]) == (400, "password_not_accepted")
    assert "8 characters" in answer.json()["message"] and not provider.made


def test_when_the_provider_cannot_be_asked_the_answer_is_try_again_later(client, accounts):
    provider = accounts
    provider.unreachable = True
    answer = _sign_up(client)
    assert (answer.status_code, answer.json()["code"]) == (503, "sign_in_unavailable")


def test_the_password_and_the_address_are_in_no_log_line_and_no_answer(client, accounts, caplog):
    with caplog.at_level(logging.DEBUG):
        answers = [_sign_up(client), _sign_up(client, password="short")]
    for text in (caplog.text, *(a.text for a in answers)):
        assert NEWCOMER[1] not in text and NEWCOMER[0] not in text


def test_with_sign_up_turned_off_no_account_is_made(client, monkeypatch):
    """Milestone 2 (E196): the pilot's accounts are by invitation only; the service refuses a sign-up itself."""
    stand_in = WithAccounts()
    settings = Settings(_env_file=None, app_env="test", auth_mode="mock", identity_sign_in_token="the-services-token",
                        sign_up_enabled=False)  # fmt: skip
    as_started = client.app.state.sign_in
    client.app.state.sign_in = sign_in.SignInClient(settings)
    monkeypatch.setattr(sign_in, "http_call", stand_in.caller)
    try:
        answer = _sign_up(client)
        assert answer.status_code == 403 and answer.json()["code"] == "sign_up_disabled"
        assert stand_in.made == {}
    finally:
        client.app.state.sign_in = as_started
