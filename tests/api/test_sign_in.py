"""Signing in on a page of the web app (M6.4a3): the route that takes an email address and a password to the
identity provider. The provider is a stand-in here, answering as Zitadel v4.16.0 was measured to; the same
route is run against the real provider in `tests/identity`.

Nothing here reads a file of this machine: the service's token of the sign-in account is given in the settings
of each test, or the file is one the test names.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from typing import Any

import pytest
from feeltriva_api import sign_in
from feeltriva_api.identity_setup import IdentityError
from feeltriva_api.settings import Settings

PERSON = ("invented.person@example.test", "Invented-Password-41!")
REQUEST = "V2_402158132563804166"
RETURN = "http://localhost:5173/auth/callback"


class Provider:
    """Zitadel's session and sign-in-request calls, as far as the route uses them."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []
        self.tokens: list[str] = []
        self.sessions: set[str] = set()
        self.opened = 0
        self.requests: dict[str, str] = {REQUEST: "open"}
        self.callback = f"{RETURN}?code=one-time-code&state=the-browsers-state"
        self.fails_with: int | None = None
        self.unreachable = False

    def caller(self, base: str, token: str) -> Any:
        self.tokens.append(token)
        return self

    def __call__(self, method: str, path: str, body: dict[str, Any] | None = None) -> tuple[int, dict[str, Any]]:
        self.calls.append((method, path))
        if self.unreachable:
            raise IdentityError("the identity provider cannot be reached")
        if self.fails_with:
            return self.fails_with, {"message": "no"}
        if path == "/v2/sessions" and body is not None:
            asked = body["checks"]
            if asked["user"]["loginName"] != PERSON[0]:
                return 404, {"code": 5, "message": "User could not be found (QUERY-Dfbg2)"}
            if asked["password"]["password"] != PERSON[1]:
                return 400, {"code": 3, "message": "Password is invalid (COMMAND-3M0fs)"}
            self.opened += 1
            session = f"session-{self.opened}"
            self.sessions.add(session)
            return 201, {"sessionId": session, "sessionToken": "its-token"}
        if path.startswith("/v2/sessions/") and method == "DELETE":
            self.sessions.discard(path.rsplit("/", 1)[1])
            return 200, {}
        if path.startswith("/v2/oidc/auth_requests/") and body is not None:
            state = self.requests.get(path.rsplit("/", 1)[1])
            if state is None:
                return 404, {"code": 5, "message": "Auth Request does not exist (COMMAND-jae5P)"}
            if state == "handled":
                return 400, {"code": 9, "message": "Auth Request has already been handled (COMMAND-Sx208nt)"}
            assert body["session"]["sessionId"] in self.sessions and body["session"]["sessionToken"] == "its-token"
            self.requests[path.rsplit("/", 1)[1]] = "handled"
            return 200, {"callbackUrl": self.callback}
        raise AssertionError(f"a call the stand-in does not know: {method} {path}")


@pytest.fixture
def provider(client, monkeypatch) -> Iterator[Provider]:
    stand_in = Provider()
    settings = Settings(_env_file=None, app_env="test", auth_mode="mock", identity_sign_in_token="the-services-token")
    as_started = client.app.state.sign_in
    client.app.state.sign_in = sign_in.SignInClient(settings)
    monkeypatch.setattr(sign_in, "http_call", stand_in.caller)
    yield stand_in
    client.app.state.sign_in = as_started


def _post(client, email: str = PERSON[0], password: str = PERSON[1], request: str = REQUEST, **more: Any) -> Any:
    return client.post("/v1/auth/sign-in", json={"auth_request": request, "email": email, "password": password, **more})


def test_the_right_password_finishes_the_sign_in_and_says_where_the_browser_goes_next(
    client, provider, validate_contract
):
    answer = _post(client, email=f"  {PERSON[0]} ")  # a space typed beside the address does not matter
    assert answer.status_code == 200, answer.text
    validate_contract("SignInResult", answer.json())
    assert answer.json() == {"callback_url": provider.callback}
    assert answer.headers["Cache-Control"] == "no-store"
    # No token was needed to ask: this is how a person gets one. The service asked as its sign-in account.
    assert provider.tokens == ["the-services-token", "the-services-token"]
    assert provider.calls == [("POST", "/v2/sessions"), ("POST", f"/v2/oidc/auth_requests/{REQUEST}")]
    assert provider.requests[REQUEST] == "handled"


def test_an_address_nobody_has_and_a_wrong_password_get_the_same_answer(client, provider, validate_contract):
    unknown = _post(client, email="nobody@example.test")
    wrong = _post(client, password="not-the-password")
    assert unknown.status_code == wrong.status_code == 401
    validate_contract("Error", unknown.json())

    def said(answer: Any) -> dict[str, Any]:
        return {name: value for name, value in answer.json().items() if name != "request_id"}

    assert said(unknown) == said(wrong)
    assert said(wrong) == {
        "code": "sign_in_refused",
        "message": "The email address or the password is not right.",
        "retryable": False,
    }
    # Nothing was finished and nobody is signed in at the provider.
    assert provider.requests[REQUEST] == "open" and provider.sessions == set()


def test_a_sign_in_request_that_ran_out_or_was_used_is_said_so_and_leaves_nobody_signed_in(
    client, provider, validate_contract
):
    assert _post(client).status_code == 200
    used = _post(client)  # the same request a second time
    gone = _post(client, request="V2_1")  # one the provider does not have
    for answer in (used, gone):
        assert answer.status_code == 400 and answer.json()["code"] == "sign_in_expired"
        validate_contract("Error", answer.json())
    # The password was right both times; the sessions that were opened for nothing were ended again.
    assert provider.sessions == {"session-1"}
    assert [call for call in provider.calls if call[0] == "DELETE"] == [
        ("DELETE", "/v2/sessions/session-2"),
        ("DELETE", "/v2/sessions/session-3"),
    ]


def test_the_browser_is_sent_to_the_web_apps_return_address_and_nowhere_else(client, provider):
    provider.callback = "https://elsewhere.example/auth/callback?code=one-time-code"
    answer = _post(client)
    assert answer.status_code == 503 and "elsewhere" not in answer.text
    assert provider.sessions == set()  # ended again


def test_what_is_sent_has_to_be_a_sign_in_request_an_address_and_a_password_and_nothing_else(client, provider):
    for bad in (
        {"request": "402158132563804166"},  # not the provider's form of a request
        {"request": "V2_1/../../admin"},
        {"email": ""},
        {"password": ""},
        {"password": "x" * 257},
        {"remember_me": True},
    ):
        answer = _post(client, **bad)
        assert answer.status_code == 422, (bad, answer.text)
        assert PERSON[1] not in answer.text  # what was entered is not sent back
    assert client.post("/v1/auth/sign-in", json={"email": PERSON[0], "password": PERSON[1]}).status_code == 422
    assert provider.calls == []  # the provider was not asked


def test_when_the_provider_cannot_be_asked_the_answer_is_try_again_later(client, provider, tmp_path):
    provider.unreachable = True
    down = _post(client)
    assert (down.status_code, down.json()["code"], down.json()["retryable"]) == (503, "sign_in_unavailable", True)
    provider.unreachable = False
    for status in (401, 403, 500):  # the service's own account refused, or the provider failing
        provider.fails_with = status
        assert _post(client).status_code == 503
    provider.fails_with = None
    # A service that was given no token of the sign-in account asks nobody.
    provider.calls.clear()
    without = Settings(
        _env_file=None, app_env="test", auth_mode="mock", identity_sign_in_token_file=str(tmp_path / "none.pat")
    )
    client.app.state.sign_in = sign_in.SignInClient(without)
    assert _post(client).status_code == 503 and provider.calls == []
    # The token can come from the file the set-up command writes.
    (tmp_path / "none.pat").write_text("written-by-the-set-up\n")
    assert _post(client).status_code == 200 and provider.tokens[-1] == "written-by-the-set-up"


def test_the_password_and_the_address_are_in_no_log_line_and_no_answer(client, provider, caplog):
    caplog.set_level(logging.DEBUG)
    answers = [
        _post(client),
        _post(client),  # the request is used now
        _post(client, password="Another-Wrong-Password-7!"),
        _post(client, email="nobody@example.test"),
        _post(client, request="not a request"),
    ]
    provider.unreachable = True
    answers.append(_post(client))
    written = caplog.text + "".join(answer.text for answer in answers[1:])
    for secret in (PERSON[1], "Another-Wrong-Password-7!", PERSON[0], "nobody@example.test"):
        assert secret not in written
    assert "sign-in: made" in caplog.text and "sign-in: refused" in caplog.text
    # The body's own description of itself does not show the password either.
    body = sign_in.SignIn(auth_request=REQUEST, email=PERSON[0], password=PERSON[1])
    assert PERSON[1] not in repr(body) and PERSON[1] not in body.model_dump_json()


def test_an_mcp_caller_on_the_persons_own_machine_is_sent_back_to_it(client, provider):
    # M6.4a5: the MCP client's return address is a loopback address on any port; nothing else but the web app's.
    provider.callback = "http://127.0.0.1:53111/callback?code=one-time-code&state=s"
    assert _post(client).json() == {"callback_url": provider.callback}
    for elsewhere in (
        "http://127.0.0.1.evil.example/callback?code=c",
        "http://127.0.0.1:53111/other?code=c",
        "https://127.0.0.1:53111/callback?code=c",
    ):
        provider.requests[REQUEST] = "open"
        provider.callback = elsewhere
        assert _post(client).status_code == 503, elsewhere
