"""Signing a person in on a page of the web app (M6.4a3; the owner's decision E129).

The web app shows the page: an email address and a password. What was entered comes here, and this module
takes it to the identity provider as the provider's sign-in client. The provider checks the password. If it is
right, the sign-in request the browser began is finished at the provider, and the answer is the address the
browser goes to next, which carries a one-time code. The web app changes that code for the tokens at the
provider itself, with the proof key only that browser has. So:

- the tokens are the provider's, as before (M6.4a2 is unchanged), and they do not pass through this service;
- the password passes through and is not kept: it is not stored, not logged and not put into an error;
- an address nobody has and a wrong password get the same answer (E129);
- a person may create their own account with an address and a password, without a confirmation of the address
  (`/v1/auth/sign-up`, M6.4a7, the owner's decision E157); there is no password reset and no second factor here.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, SecretStr

from .errors import ApiError
from .identity_setup import IdentityError, http_call
from .settings import Settings

log = logging.getLogger("feeltriva.sign_in")

# The provider's number of a sign-in request, as it puts it into the address of the sign-in page.
AUTH_REQUEST = r"^V2_[0-9]{1,40}$"
# The return address of an MCP client on the person's own machine (M6.4a5): the loopback addresses the set-up
# command registers for the MCP client, on any port (RFC 8252). The provider sends a client only to an address
# registered for it; this is a second check that the browser is sent nowhere else.
LOOPBACK = re.compile(r"^http://(127\.0\.0\.1|localhost)(:[0-9]{1,5})?/callback\?")


class SignIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    auth_request: str = Field(pattern=AUTH_REQUEST)
    email: str = Field(min_length=3, max_length=320)
    password: SecretStr = Field(min_length=1, max_length=256)


def refused() -> ApiError:
    # One answer for an address nobody has and for a wrong password: it is not said who has an account.
    return ApiError(401, "sign_in_refused", "The email address or the password is not right.")


def expired() -> ApiError:
    return ApiError(400, "sign_in_expired", "This sign-in has run out or was already used. Start again.")


def unavailable() -> ApiError:
    return ApiError(503, "sign_in_unavailable", "Sign-in is not available at the moment.", retryable=True)


class SignUp(SignIn):
    """M6.4a7: the same fields; the provider's password rules are checked there and said when it refuses."""


def taken() -> ApiError:
    # Creating an account has to say that the address is in use: there is no other way to tell the person.
    return ApiError(409, "account_exists", "There is already an account with this email address. Sign in instead.")


def weak() -> ApiError:
    # The rules of the provider's password policy, measured on 2026-12-11 (Zitadel's default for this stack).
    return ApiError(
        400,
        "password_not_accepted",
        "Choose a password of at least 8 characters, with an upper-case letter, a lower-case letter, a number and a "
        "symbol.",
    )


def unusable() -> ApiError:
    return ApiError(400, "address_not_accepted", "This email address cannot be used. Check it and try again.")


class SignInClient:
    """The provider, as far as signing a person in needs it."""

    def __init__(self, settings: Settings) -> None:
        self._base = settings.identity_url.rstrip("/")
        self._given = settings.identity_sign_in_token
        self._file = Path(settings.identity_sign_in_token_file)
        # Where a finished sign-in may send the browser: the web app's own return address, nowhere else.
        self._return = settings.identity_web_origin.rstrip("/") + "/auth/callback"
        self._sign_up = settings.sign_up_enabled

    def _token(self) -> str:
        if self._given:
            return self._given
        try:
            return self._file.read_text().strip()
        except OSError:
            return ""

    def call(self, method: str, path: str, body: dict[str, Any] | None = None) -> tuple[int, dict[str, Any]]:
        token = self._token()
        if not token:
            log.error("sign-in: the service has no token of the sign-in account (run the set-up command)")
            raise unavailable()
        try:
            return http_call(self._base, token)(method, path, body)
        except IdentityError:
            log.error("sign-in: the identity provider cannot be reached")
            raise unavailable() from None

    def sign_in(self, auth_request: str, email: str, password: str) -> str:
        """Check the password at the provider and finish the sign-in request. Returns the address the browser
        goes to next. Measured on Zitadel v4.16.0: an unknown address is answered 404, a wrong password 400."""
        checks = {"user": {"loginName": email}, "password": {"password": password}}
        status, made = self.call("POST", "/v2/sessions", {"checks": checks})
        if status in (401, 403) or status >= 500:  # the service's own account was refused, or the provider failed
            log.error("sign-in: the provider answered %s to the sign-in account", status)
            raise unavailable()
        if status >= 300 or not made.get("sessionId"):
            log.info("sign-in: refused")
            raise refused()
        session = {"sessionId": made["sessionId"], "sessionToken": made.get("sessionToken", "")}
        status, done = self.call("POST", f"/v2/oidc/auth_requests/{auth_request}", {"session": session})
        callback = str(done.get("callbackUrl", "")) if status < 300 else ""
        if not (callback.startswith(self._return + "?") or LOOPBACK.match(callback)):
            # Nothing stays signed in at the provider for a sign-in that did not finish.
            self.call("DELETE", f"/v2/sessions/{session['sessionId']}", {})
            if status in (400, 404):
                log.info("sign-in: the request had run out or was used")
                raise expired()
            log.error("sign-in: the request could not be finished (status %s)", status)
            raise unavailable()
        log.info("sign-in: made")
        return callback

    def sign_up(self, auth_request: str, email: str, password: str) -> str:
        """Create the person's account at the provider (E157: the address counted as confirmed, the password theirs,
        a neutral name), then sign them in as `sign_in` does. Measured on Zitadel v4.16.0: an address in use is
        answered 409, a password the policy refuses 400 with a message about the password."""
        if not self._sign_up:  # the pilot's accounts are by invitation only (E196)
            raise ApiError(403, "sign_up_disabled", "Accounts are created by invitation only. Ask whoever invited you.")
        account = {
            "username": email,
            "profile": {"givenName": "Feeltriva", "familyName": "user"},
            "email": {"email": email, "isVerified": True},
            "password": {"password": password, "changeRequired": False},
        }
        status, made = self.call("POST", "/v2/users/human", account)
        if status in (401, 403) or status >= 500:
            log.error("sign-up: the provider answered %s to the sign-in account", status)
            raise unavailable()
        if status == 409:
            log.info("sign-up: the address is in use")
            raise taken()
        if status >= 300:
            log.info("sign-up: refused (%s)", status)
            raise weak() if "password" in str(made.get("message", "")).lower() else unusable()
        log.info("sign-up: made")
        return self.sign_in(auth_request, email, password)


def register(app: FastAPI, settings: Settings) -> None:
    """Add the route. It needs no token: it is how a person gets one."""
    app.state.sign_in = SignInClient(settings)

    @app.post("/v1/auth/sign-in", operation_id="signIn")
    def sign_in(body: SignIn, request: Request) -> JSONResponse:
        client: SignInClient = request.app.state.sign_in
        callback = client.sign_in(body.auth_request, body.email.strip(), body.password.get_secret_value())
        return JSONResponse({"callback_url": callback})

    @app.post("/v1/auth/sign-up", operation_id="signUp")
    def sign_up(body: SignUp, request: Request) -> JSONResponse:
        client: SignInClient = request.app.state.sign_in
        callback = client.sign_up(body.auth_request, body.email.strip(), body.password.get_secret_value())
        return JSONResponse({"callback_url": callback})
