"""The identity provider as this repository sets it up (M6.4a1), against a real Zitadel.

Run with the Zitadel of the compose file:

    docker compose -f infra/docker-compose.yml up -d zitadel
    TEST_IDENTITY_URL=http://localhost:8085 uv run pytest tests/identity

The tests set the provider up with the command's own function, which changes nothing when it has been done
before, and they make one invented machine account, which they remove again. Nothing else is changed.
"""

from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request
import uuid
from collections.abc import Iterator
from typing import Any

import jwt
import pytest
from feeltriva_api import identity_setup as setup
from feeltriva_api.settings import Settings

pytestmark = pytest.mark.identity
REVIEW_ROUTE = "/internal/v1/review/overview"


@pytest.fixture(scope="module")
def provider() -> tuple[Settings, setup.Call, dict[str, str]]:
    settings = Settings(
        _env_file=None,
        app_env="test",
        auth_mode="mock",
        identity_url=os.environ.get("TEST_IDENTITY_URL", "http://localhost:8085"),
        identity_setup_token=os.environ.get("TEST_IDENTITY_SETUP_TOKEN", ""),
    )
    setup.wait_until_ready(settings, 120)
    call = setup.http_call(settings.identity_url, setup.setup_token(settings))
    _, known = setup.apply(settings, call)
    return settings, call, known


def _get(url: str) -> dict[str, Any]:
    with urllib.request.urlopen(url, timeout=20) as response:  # noqa: S310  # the stack's own address
        return json.loads(response.read())


def test_set_up_again_changes_nothing(provider):
    settings, call, known = provider
    done, again = setup.apply(settings, call)
    assert done == ["nothing to do: sign-in, the two projects, the roles and the web client are as they should be"]
    assert again == known and all(known.values())
    assert setup.apply(settings, call, check=True)[0] == done
    # A token for the API is not a token for the MCP server.
    assert known["api_project_id"] != known["mcp_project_id"]


def test_sign_in_is_by_email_and_password_only(provider):
    _, call, _ = provider
    status, answer = call("GET", "/admin/v1/policies/login", None)
    policy = answer["policy"]
    assert status == 200 and policy["allowUsernamePassword"] is True
    # Zitadel leaves out what is false or switched off: these are not there.
    for off in ("allowExternalIdp", "allowRegister", "forceMfa", "passwordlessType"):
        assert off not in policy, off
    assert policy["hidePasswordReset"] is True and policy["ignoreUnknownUsernames"] is True
    for kind in ("second_factors", "multi_factors"):
        assert not call("POST", f"/admin/v1/policies/login/{kind}/_search", {})[1].get("result"), kind


def test_the_provider_publishes_what_the_service_and_the_web_app_need(provider):
    settings, _, known = provider
    found = _get(settings.identity_url.rstrip("/") + "/.well-known/openid-configuration")
    assert found["issuer"] == known["issuer"] == settings.identity_url.rstrip("/")
    assert found["jwks_uri"] == known["jwks_url"]
    assert "S256" in found["code_challenge_methods_supported"]  # the proof key the web app signs in with
    assert "RS256" in found["id_token_signing_alg_values_supported"]
    assert "authorization_code" in found["grant_types_supported"] and "refresh_token" in found["grant_types_supported"]
    assert found["end_session_endpoint"].startswith(known["issuer"])


@pytest.fixture
def machine(provider) -> Iterator[tuple[str, str, str]]:
    """An invented machine account that is given signed tokens, with a secret; removed after the test."""
    _, call, _ = provider
    name = f"feeltriva-test-{uuid.uuid4().hex[:10]}"
    body = {"userName": name, "name": "Invented for a test", "accessTokenType": "ACCESS_TOKEN_TYPE_JWT"}
    status, made = call("POST", "/management/v1/users/machine", body)
    assert status == 200, made
    user_id = made["userId"]
    try:
        status, secret = call("PUT", f"/management/v1/users/{user_id}/secret", {})
        assert status == 200, secret
        yield user_id, secret["clientId"], secret["clientSecret"]
    finally:
        call("DELETE", f"/management/v1/users/{user_id}", None)


# Zitadel stores a new secret before it can read it back: a token asked for at once is refused with this error
# about one time in ten, and given a quarter of a second later (measured on v4.16.0; BUG-046).
NOT_YET = "Errors.User.Machine.Secret.NotExisting"


def _token(settings: Settings, client_id: str, client_secret: str, scope: str) -> dict[str, Any]:
    import time

    form = urllib.parse.urlencode(
        {"grant_type": "client_credentials", "client_id": client_id, "client_secret": client_secret, "scope": scope}
    ).encode()
    deadline = time.monotonic() + 5
    while True:
        request = urllib.request.Request(settings.identity_url.rstrip("/") + "/oauth/v2/token", data=form)  # noqa: S310
        try:
            with urllib.request.urlopen(request, timeout=20) as response:  # noqa: S310
                return json.loads(response.read())
        except urllib.error.HTTPError as refused:
            said = refused.read().decode("utf-8", "replace")
            if NOT_YET in said and time.monotonic() < deadline:
                time.sleep(0.25)
                continue
            raise AssertionError(f"the provider refused a token: {refused.code} {said[:300]}") from refused


def test_a_token_is_signed_by_the_published_keys_and_says_whom_it_is_for(provider, machine):
    settings, call, known = provider
    user_id, client_id, client_secret = machine
    api, mcp = known["api_project_id"], known["mcp_project_id"]
    assert (
        call("POST", f"/management/v1/users/{user_id}/grants", {"projectId": api, "roleKeys": ["reviewer"]})[0] == 200
    )

    # A machine account asks for its roles by name; the web app's tokens carry them without being asked
    # (`accessTokenRoleAssertion`, checked in the browser test, `pnpm e2e:identity`).
    asked = f"openid urn:zitadel:iam:org:project:id:{api}:aud urn:zitadel:iam:org:projects:roles"
    for_api = _token(settings, client_id, client_secret, asked)
    key = jwt.PyJWKClient(known["jwks_url"]).get_signing_key_from_jwt(for_api["access_token"])
    claims = jwt.decode(
        for_api["access_token"],
        key.key,
        algorithms=["RS256"],
        audience=api,
        issuer=known["issuer"],
        options={"require": ["exp", "iss", "aud", "sub"]},
    )
    assert claims["sub"] == user_id and api in claims["aud"] and mcp not in claims["aud"]
    # The role, as Zitadel says it: under a claim that carries the project's number, as a mapping from the role
    # to the organisation that gave it. Measured on this version: a machine account's token has it under this
    # name only; a person's token from the web client has it under this name and under a general one. The
    # service is taught to read this in M6.4a2; today it reads a list under `roles` and would see no role here.
    assert set(claims[f"urn:zitadel:iam:org:project:{api}:roles"]) == {"reviewer"}
    assert "roles" not in claims and "scope" not in claims

    # The same token is refused where the audience asked for is the MCP server's.
    with pytest.raises(jwt.InvalidAudienceError):
        jwt.decode(for_api["access_token"], key.key, algorithms=["RS256"], audience=mcp, issuer=known["issuer"])
    # A token asked for the MCP server names that project and not the API's.
    for_mcp = _token(settings, client_id, client_secret, f"openid urn:zitadel:iam:org:project:id:{mcp}:aud")
    other = jwt.decode(for_mcp["access_token"], options={"verify_signature": False})
    assert mcp in other["aud"] and api not in other["aud"]
    # A token that was changed is refused by the same keys.
    head, payload, signature = for_api["access_token"].split(".")
    forged = ".".join((head, payload, signature[:-4] + ("AAAA" if not signature.endswith("AAAA") else "BBBB")))
    with pytest.raises(jwt.InvalidSignatureError):
        jwt.decode(forged, key.key, algorithms=["RS256"], audience=api, issuer=known["issuer"])


# ---- the service accepts this provider's tokens (M6.4a2) --------------------------------------------------
def _as_the_service_is_told(known: dict[str, str]) -> Settings:
    """The settings the set-up command prints for the service."""
    return Settings(
        _env_file=None,
        app_env="test",
        auth_mode="jwt",
        auth_issuer=known["issuer"],
        auth_jwks_url=known["jwks_url"],
        auth_audience=known["api_project_id"],
        auth_roles_claim=known["roles_claim"],
        auth_scope_roles="user,reviewer",
        conversation_store="memory",
    )


def test_the_service_reads_a_real_token_of_the_provider(provider, machine):
    from feeltriva_api.auth import ASSESSMENT_SCOPES, Authenticator
    from feeltriva_api.errors import ApiError

    settings, call, known = provider
    user_id, client_id, client_secret = machine
    api, mcp = known["api_project_id"], known["mcp_project_id"]
    service = Authenticator(_as_the_service_is_told(known))
    asked = f"openid urn:zitadel:iam:org:project:id:{api}:aud urn:zitadel:iam:org:projects:roles"

    # Signed in and without a role: the service knows who it is and lets them do nothing.
    nobody_yet = service.authenticate(f"Bearer {_token(settings, client_id, client_secret, asked)['access_token']}")
    assert nobody_yet.subject == user_id and nobody_yet.scopes == frozenset() and nobody_yet.roles == frozenset()

    # Given the role of a user: every assessment scope, and no reviewer's role.
    assert call("POST", f"/management/v1/users/{user_id}/grants", {"projectId": api, "roleKeys": ["user"]})[0] == 200
    person = service.authenticate(f"Bearer {_token(settings, client_id, client_secret, asked)['access_token']}")
    assert (person.subject, person.scopes, person.roles) == (user_id, ASSESSMENT_SCOPES, {"user"})

    # A token issued for the MCP server is not a token for the API.
    elsewhere = _token(settings, client_id, client_secret, f"openid urn:zitadel:iam:org:project:id:{mcp}:aud")
    with pytest.raises(ApiError) as refused:
        service.authenticate(f"Bearer {elsewhere['access_token']}")
    assert refused.value.status == 401
    # The set-up account's own token is not a signed token at all, and opens nothing in the service.
    with pytest.raises(ApiError):
        service.authenticate(f"Bearer {setup.setup_token(settings)}")


def test_a_person_signed_in_at_the_provider_uses_the_api_and_only_a_reviewer_the_review_routes(provider, machine, db):
    from feeltriva_api.container import build_container
    from feeltriva_api.main import create_app
    from starlette.testclient import TestClient

    from tests.conftest import CONSENT

    settings, call, known = provider
    user_id, client_id, client_secret = machine
    api = known["api_project_id"]
    told = _as_the_service_is_told(known)
    client = TestClient(create_app(told, build_container(told, db)), raise_server_exceptions=False)
    asked = f"openid urn:zitadel:iam:org:project:id:{api}:aud urn:zitadel:iam:org:projects:roles"

    def bearer() -> dict[str, str]:
        return {"Authorization": f"Bearer {_token(settings, client_id, client_secret, asked)['access_token']}"}

    assert client.get("/v1/consent").status_code == 401  # no token
    assert client.get("/v1/consent", headers={"Authorization": "Bearer dev:local-user"}).status_code == 401
    # Signed in, no role yet: the terms can be read (they need no permission), nothing else can be done.
    assert client.get("/v1/consent", headers=bearer()).status_code == 200
    without_role = client.get("/v1/sessions", headers=bearer())
    assert (without_role.status_code, without_role.json()["code"]) == (403, "insufficient_scope")

    assert call("POST", f"/management/v1/users/{user_id}/grants", {"projectId": api, "roleKeys": ["user"]})[0] == 200
    assert client.get("/v1/sessions", headers=bearer()).status_code == 200
    started = client.post(
        "/v1/sessions",
        headers={**bearer(), "Idempotency-Key": uuid.uuid4().hex},
        json={"consent_version": CONSENT, "saved": True},
    )
    assert started.status_code == 201, started.text
    # The conversation belongs to the person's number at the provider.
    listed = client.get("/v1/sessions", headers=bearer()).json()["sessions"]
    assert [entry["session_id"] for entry in listed] == [started.json()["session_id"]]
    # A user is no reviewer: the review workspace's routes stay closed.
    assert client.get(REVIEW_ROUTE, headers=bearer()).status_code == 403
    # Given the reviewer's role at the provider, the same account opens them: the role is read on every request.
    assert (
        call(
            "PUT",
            f"/management/v1/users/{user_id}/grants/{_grant(call, user_id, api)}",
            {"roleKeys": ["user", "reviewer"]},
        )[0]
        == 200
    )
    assert client.get(REVIEW_ROUTE, headers=bearer()).status_code == 200


def _grant(call, user_id: str, project_id: str) -> str:
    found = call("POST", "/management/v1/users/grants/_search", {"queries": [{"userIdQuery": {"userId": user_id}}]})[1]
    return next(grant["id"] for grant in found.get("result", []) if grant.get("projectId") == project_id)


# ---- a person signs in on the web app's own page (M6.4a3) --------------------------------------------------
class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args: Any, **kwargs: Any) -> None:
        return None


def _begin_sign_in(settings: Settings, known: dict[str, str]) -> tuple[str, str, str]:
    """What the web app does first: ask the provider to sign someone in, with a proof key. Returns where the
    provider sends the browser, the number of the sign-in request, and the proof key's secret half."""
    import base64
    import hashlib
    import secrets

    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    asked = {
        "client_id": known["web_client_id"],
        "redirect_uri": f"{settings.identity_web_origin}/auth/callback",
        "response_type": "code",
        "scope": "openid",
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "state": "the-browsers-state",
    }
    url = f"{settings.identity_url}/oauth/v2/authorize?{urllib.parse.urlencode(asked)}"
    try:
        urllib.request.build_opener(_NoRedirect).open(url, timeout=20)  # noqa: S310  # the stack's own address
    except urllib.error.HTTPError as sent:
        location = sent.headers["Location"]
    else:
        raise AssertionError("the provider did not send the browser anywhere")
    number = urllib.parse.parse_qs(urllib.parse.urlparse(location).query)["authRequest"][0]
    return location, number, verifier


def test_a_person_signs_in_on_the_web_apps_page_and_the_service_accepts_their_token(provider, db):
    import urllib.error

    from feeltriva_api.auth import ASSESSMENT_SCOPES, Authenticator
    from feeltriva_api.container import build_container
    from feeltriva_api.main import create_app
    from starlette.testclient import TestClient

    settings, call, known = provider
    told = _as_the_service_is_told(known).model_copy(update={"identity_url": settings.identity_url})
    client = TestClient(create_app(told, build_container(told, db)), raise_server_exceptions=False)
    tag = uuid.uuid4().hex[:10]
    email, password = f"invented.{tag}@example.test", f"Invented-{tag}-Pw1!"
    made = call(
        "POST",
        "/v2/users/human",
        {
            "username": email,
            "profile": {"givenName": "Invented", "familyName": "Person"},
            "email": {"email": email, "isVerified": True},
            "password": {"password": password, "changeRequired": False},
        },
    )
    assert made[0] < 300, made
    person = made[1]["userId"]
    try:
        granted = call(
            "POST",
            f"/management/v1/users/{person}/grants",
            {"projectId": known["api_project_id"], "roleKeys": ["user"]},
        )
        assert granted[0] == 200
        # The provider sends the browser to the web app's page, not to a page of its own.
        location, number, verifier = _begin_sign_in(settings, known)
        assert location.startswith(f"{settings.identity_web_origin}/sign-in/login?authRequest=V2_")

        def enter(address: str, word: str) -> Any:
            return client.post("/v1/auth/sign-in", json={"auth_request": number, "email": address, "password": word})

        # An address nobody has and a wrong password: one answer, and the request stays open.
        unknown, wrong = enter(f"nobody.{tag}@example.test", password), enter(email, "Not-The-Password-1!")
        assert unknown.status_code == wrong.status_code == 401
        assert unknown.json()["message"] == wrong.json()["message"]

        done = enter(email, password)
        assert done.status_code == 200, done.text
        back = urllib.parse.urlparse(done.json()["callback_url"])
        returned = urllib.parse.parse_qs(back.query)
        assert done.json()["callback_url"].startswith(f"{settings.identity_web_origin}/auth/callback?")
        assert returned["state"] == ["the-browsers-state"] and returned["code"]

        # The web app changes the one-time code for the tokens at the provider itself, with its proof key.
        form = urllib.parse.urlencode(
            {
                "grant_type": "authorization_code",
                "code": returned["code"][0],
                "redirect_uri": f"{settings.identity_web_origin}/auth/callback",
                "client_id": known["web_client_id"],
                "code_verifier": verifier,
            }
        ).encode()
        with urllib.request.urlopen(f"{settings.identity_url}/oauth/v2/token", data=form, timeout=20) as answer:  # noqa: S310
            tokens = json.loads(answer.read())
        signed_in = Authenticator(told).authenticate(f"Bearer {tokens['access_token']}")
        assert (signed_in.subject, signed_in.scopes, signed_in.roles) == (person, ASSESSMENT_SCOPES, {"user"})
        # With the token the person's own list opens; the review workspace does not.
        bearer = {"Authorization": f"Bearer {tokens['access_token']}"}
        assert client.get("/v1/sessions", headers=bearer).status_code == 200
        assert client.get(REVIEW_ROUTE, headers=bearer).status_code == 403

        # The same sign-in request cannot be used a second time, and the code cannot either.
        assert enter(email, password).json()["code"] == "sign_in_expired"
        with pytest.raises(urllib.error.HTTPError):
            urllib.request.urlopen(f"{settings.identity_url}/oauth/v2/token", data=form, timeout=20)  # noqa: S310
    finally:
        call("DELETE", f"/v2/users/{person}", None)


# ---- the reviewer signs in (M6.4a4) ---------------------------------------------------------------------------
from tests.api.test_review import seeded  # noqa: E402, F401  # the review tests' synthetic rows, as a fixture


def _person(call, known: dict[str, str], roles: list[str]) -> tuple[str, str, str]:
    """An invented person with these roles at the provider: their number, address and password."""
    tag = uuid.uuid4().hex[:10]
    email, password = f"invented.{tag}@example.test", f"Invented-{tag}-Pw1!"
    made = call(
        "POST",
        "/v2/users/human",
        {
            "username": email,
            "profile": {"givenName": "Invented", "familyName": "Reviewer"},
            "email": {"email": email, "isVerified": True},
            "password": {"password": password, "changeRequired": False},
        },
    )
    assert made[0] < 300, made
    person = made[1]["userId"]
    granted = call(
        "POST", f"/management/v1/users/{person}/grants", {"projectId": known["api_project_id"], "roleKeys": roles}
    )
    assert granted[0] == 200, granted
    return person, email, password


def _signed_in(settings: Settings, known: dict[str, str], client: Any, email: str, password: str) -> str:
    """The way the web app signs a person in: the provider's request, the service's route, the code exchanged."""
    _, number, verifier = _begin_sign_in(settings, known)
    done = client.post("/v1/auth/sign-in", json={"auth_request": number, "email": email, "password": password})
    assert done.status_code == 200, done.text
    code = urllib.parse.parse_qs(urllib.parse.urlparse(done.json()["callback_url"]).query)["code"][0]
    form = urllib.parse.urlencode(
        {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": f"{settings.identity_web_origin}/auth/callback",
            "client_id": known["web_client_id"],
            "code_verifier": verifier,
        }
    ).encode()
    with urllib.request.urlopen(f"{settings.identity_url}/oauth/v2/token", data=form, timeout=20) as answer:  # noqa: S310
        return str(json.loads(answer.read())["access_token"])


def test_a_signed_in_reviewer_records_a_decision_under_their_account_and_a_user_cannot(provider, db, seeded):  # noqa: F811  # the fixture imported above
    from feeltriva_api.container import build_container
    from feeltriva_api.main import create_app
    from starlette.testclient import TestClient

    settings, call, known = provider
    told = _as_the_service_is_told(known).model_copy(update={"identity_url": settings.identity_url})
    client = TestClient(create_app(told, build_container(told, db)), raise_server_exceptions=False)
    reviewer, r_email, r_password = _person(call, known, ["user", "reviewer"])
    user, u_email, u_password = _person(call, known, ["user"])
    try:
        as_reviewer = {"Authorization": f"Bearer {_signed_in(settings, known, client, r_email, r_password)}"}
        as_user = {"Authorization": f"Bearer {_signed_in(settings, known, client, u_email, u_password)}"}
        target = {"target_type": "feature_mapping", "target_id": seeded["fm_a"]}

        # The workspace opens for the reviewer, and a note is recorded under their account at the provider.
        assert client.get(REVIEW_ROUTE, headers=as_reviewer).status_code == 200
        noted = client.post(
            "/internal/v1/review/decisions", headers=as_reviewer, json={**target, "note": "Checked (invented note)."}
        )
        assert noted.status_code == 200, noted.text
        listed = client.get("/internal/v1/review/notes", params=target, headers=as_reviewer).json()["items"]
        assert [(item["note"], item["reviewer"]) for item in listed] == [("Checked (invented note).", reviewer)]

        # A signed-in user who is not a reviewer is refused, on every route and for a decision.
        assert client.get(REVIEW_ROUTE, headers=as_user).status_code == 403
        refused = client.post(
            "/internal/v1/review/decisions", headers=as_user, json={**target, "note": "Not mine to make."}
        )
        assert (refused.status_code, refused.json()["code"]) == (403, "forbidden")
        assert len(client.get("/internal/v1/review/notes", params=target, headers=as_reviewer).json()["items"]) == 1

        # The role is read from the token on every request: taken away at the provider, a new token is refused.
        assert (
            call(
                "PUT",
                f"/management/v1/users/{reviewer}/grants/{_grant(call, reviewer, known['api_project_id'])}",
                {"roleKeys": ["user"]},
            )[0]
            == 200
        )
        again = {"Authorization": f"Bearer {_signed_in(settings, known, client, r_email, r_password)}"}
        assert client.get(REVIEW_ROUTE, headers=again).status_code == 403
    finally:
        call("DELETE", f"/v2/users/{reviewer}", None)
        call("DELETE", f"/v2/users/{user}", None)


# ---- the MCP server over HTTP with the provider (M6.4a5) -----------------------------------------------------
def _mcp_sign_in(
    settings: Settings, known: dict[str, str], client: Any, email: str, password: str, port: int
) -> tuple[str, str]:
    """What an MCP caller on the person's machine does: ask the provider with the MCP client and a proof key, sign
    in on the web app's page (here: its route), come back to a loopback address, exchange the code. Returns where
    the provider first sent the browser and the access token."""
    import base64
    import hashlib
    import secrets

    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    back = f"http://127.0.0.1:{port}/callback"
    mcp = known["mcp_project_id"]
    asked = {
        "client_id": known["mcp_client_id"],
        "redirect_uri": back,
        "response_type": "code",
        "scope": f"openid urn:zitadel:iam:org:project:id:{mcp}:aud urn:zitadel:iam:org:projects:roles",
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "state": "the-mcp-callers-state",
    }
    try:
        urllib.request.build_opener(_NoRedirect).open(  # noqa: S310  # the stack's own address
            f"{settings.identity_url}/oauth/v2/authorize?{urllib.parse.urlencode(asked)}", timeout=20
        )
    except urllib.error.HTTPError as sent:
        location = sent.headers["Location"]
    number = urllib.parse.parse_qs(urllib.parse.urlparse(location).query)["authRequest"][0]
    done = client.post("/v1/auth/sign-in", json={"auth_request": number, "email": email, "password": password})
    assert done.status_code == 200, done.text
    assert done.json()["callback_url"].startswith(back + "?")
    code = urllib.parse.parse_qs(urllib.parse.urlparse(done.json()["callback_url"]).query)["code"][0]
    form = urllib.parse.urlencode(
        {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": back,
            "client_id": known["mcp_client_id"],
            "code_verifier": verifier,
        }
    ).encode()
    with urllib.request.urlopen(f"{settings.identity_url}/oauth/v2/token", data=form, timeout=20) as answer:  # noqa: S310
        return location, str(json.loads(answer.read())["access_token"])


def test_an_mcp_caller_signs_in_with_the_provider_and_a_token_for_the_api_is_refused_there(provider, db):
    import asyncio
    import socket
    import threading
    import time

    import httpx2
    import uvicorn
    from feeltriva_api.container import build_container
    from feeltriva_api.main import create_app
    from feeltriva_mcp.remote import build_remote_app
    from mcp import Client
    from mcp.client.streamable_http import streamable_http_client
    from starlette.testclient import TestClient

    from tests.conftest import CONSENT

    settings, call, known = provider
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    told = _as_the_service_is_told(known).model_copy(
        update={
            "identity_url": settings.identity_url,
            "mcp_resource_url": f"http://127.0.0.1:{port}/mcp",
            "mcp_port": port,
            "mcp_auth_audience": known["mcp_project_id"],
            "mcp_auth_roles_claim": known["mcp_roles_claim"],
            "mcp_auth_scope_roles": "user",
        }
    )
    container = build_container(told, db)
    api = TestClient(create_app(told, container), raise_server_exceptions=False)
    server = uvicorn.Server(uvicorn.Config(build_remote_app(container, told), host="127.0.0.1", port=port))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.time() + 10
    while not server.started and time.time() < deadline:
        time.sleep(0.02)
    assert server.started
    mcp_url = f"http://127.0.0.1:{port}/mcp"
    person, email, password = _person(call, known, ["user"])
    granted = call(
        "POST", f"/management/v1/users/{person}/grants", {"projectId": known["mcp_project_id"], "roleKeys": ["user"]}
    )
    assert granted[0] == 200, granted

    async def tools(token: str) -> tuple[set[str], Any]:
        async with httpx2.AsyncClient(headers={"Authorization": f"Bearer {token}"}, timeout=30) as http:
            async with Client(streamable_http_client(mcp_url, http_client=http)) as mcp:
                names = {tool.name for tool in (await mcp.list_tools()).tools}
                started = await mcp.call_tool(
                    "start_assessment", {"consent_version": CONSENT, "idempotency_key": uuid.uuid4().hex}
                )
                return names, started

    try:
        # Where an MCP caller learns where tokens come from: the server's metadata names the provider.
        metadata = httpx2.get(f"http://127.0.0.1:{port}/.well-known/oauth-protected-resource/mcp").json()
        assert metadata["authorization_servers"] == [settings.identity_url] and metadata["resource"] == mcp_url

        # The MCP client signs in on the web app's page and returns to a loopback address with a token.
        first, mcp_token = _mcp_sign_in(settings, known, api, email, password, 53111)
        assert first.startswith(f"{settings.identity_web_origin}/sign-in/login?authRequest=V2_")
        names, started = asyncio.run(tools(mcp_token))
        assert "start_assessment" in names and started.is_error is False, started.content
        assert started.structured_content["session_id"]

        # A token issued for the API (the web app's) is refused by the MCP server, and the MCP token by the API.
        web_token = _signed_in(settings, known, api, email, password)
        refused = httpx2.post(
            mcp_url,
            json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
            headers={"Authorization": f"Bearer {web_token}", "Accept": "application/json, text/event-stream"},
        )
        assert refused.status_code == 401
        assert api.get("/v1/sessions", headers={"Authorization": f"Bearer {mcp_token}"}).status_code == 401
        assert api.get("/v1/sessions", headers={"Authorization": f"Bearer {web_token}"}).status_code == 200
    finally:
        server.should_exit = True
        thread.join(timeout=10)
        call("DELETE", f"/v2/users/{person}", None)


# ---- a person creates their own account (M6.4a7, E157) ------------------------------------------------------
def test_a_person_creates_their_own_account_and_uses_the_app_without_a_role(provider, db):
    from feeltriva_api.auth import ASSESSMENT_SCOPES, Authenticator
    from feeltriva_api.container import build_container
    from feeltriva_api.main import create_app
    from starlette.testclient import TestClient

    settings, call, known = provider
    told = _as_the_service_is_told(known).model_copy(
        update={"identity_url": settings.identity_url, "auth_scope_roles": "*"}
    )
    client = TestClient(create_app(told, build_container(told, db)), raise_server_exceptions=False)
    tag = uuid.uuid4().hex[:10]
    email, password = f"newcomer.{tag}@example.test", f"Newcomer-{tag}-Pw1!"
    try:
        _, number, verifier = _begin_sign_in(settings, known)
        weak = client.post("/v1/auth/sign-up", json={"auth_request": number, "email": email, "password": "short"})
        assert (weak.status_code, weak.json()["code"]) == (400, "password_not_accepted")
        done = client.post("/v1/auth/sign-up", json={"auth_request": number, "email": email, "password": password})
        assert done.status_code == 200, done.text
        returned = urllib.parse.parse_qs(urllib.parse.urlparse(done.json()["callback_url"]).query)
        form = urllib.parse.urlencode(
            {
                "grant_type": "authorization_code",
                "code": returned["code"][0],
                "redirect_uri": f"{settings.identity_web_origin}/auth/callback",
                "client_id": known["web_client_id"],
                "code_verifier": verifier,
            }
        ).encode()
        with urllib.request.urlopen(f"{settings.identity_url}/oauth/v2/token", data=form, timeout=20) as answer:  # noqa: S310
            tokens = json.loads(answer.read())
        signed_in = Authenticator(told).authenticate(f"Bearer {tokens['access_token']}")
        # No role was given to anybody: every account may use the app (E157), and it is no reviewer.
        assert (signed_in.scopes, signed_in.roles) == (ASSESSMENT_SCOPES, frozenset())
        bearer = {"Authorization": f"Bearer {tokens['access_token']}"}
        assert client.get("/v1/sessions", headers=bearer).status_code == 200
        assert client.get(REVIEW_ROUTE, headers=bearer).status_code == 403
        # The same address a second time: said so, and nobody is signed in.
        _, again_number, _ = _begin_sign_in(settings, known)
        again = client.post(
            "/v1/auth/sign-up", json={"auth_request": again_number, "email": email, "password": password}
        )
        assert (again.status_code, again.json()["code"]) == (409, "account_exists")
    finally:
        found = call(
            "POST",
            "/management/v1/users/_search",
            {"queries": [{"emailQuery": {"emailAddress": email, "method": "TEXT_QUERY_METHOD_EQUALS"}}]},
        )
        for user in found[1].get("result") or []:
            call("DELETE", f"/v2/users/{user['id']}", None)
