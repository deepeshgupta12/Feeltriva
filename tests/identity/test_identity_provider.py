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


def _token(settings: Settings, client_id: str, client_secret: str, scope: str) -> dict[str, Any]:
    form = urllib.parse.urlencode(
        {"grant_type": "client_credentials", "client_id": client_id, "client_secret": client_secret, "scope": scope}
    ).encode()
    request = urllib.request.Request(settings.identity_url.rstrip("/") + "/oauth/v2/token", data=form)  # noqa: S310
    with urllib.request.urlopen(request, timeout=20) as response:  # noqa: S310
        return json.loads(response.read())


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
