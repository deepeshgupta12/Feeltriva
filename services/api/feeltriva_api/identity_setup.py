"""Set-up of the identity provider for sign-in (M6.4a1; owner decision E120, decision E128).

Zitadel runs as one container of this repository's stack (`infra/docker-compose.yml`) and keeps accounts and
passwords. This command makes, in a Zitadel that has just started, what Feeltriva needs of it, and changes
nothing when it is run again:

    docker compose -f infra/docker-compose.yml up -d zitadel
    uv run python -m feeltriva_api.identity_setup --wait 120     # sets up what is missing
    uv run python -m feeltriva_api.identity_setup --check        # says what it would do, changes nothing

What it makes:

1. **Sign-in by email and password only** (the owner, 2026-12-01; decisions E128 and E129). Sign-in through
   another provider and sign-in without a password are switched off, and no second factor is offered. A
   person cannot register themselves and is not offered a password reset: an account is made, and a forgotten
   password set anew, by whoever administers Zitadel. The sign-in does not say whether an address has an
   account.
2. **The project "Feeltriva API"** with the roles `user` and `reviewer`. Its number is what a token for the
   service is issued for (the audience); a token says which of the roles its holder has.
3. **The client "Feeltriva web"** in that project: the web app, signing a person in in the browser with a
   one-time code and a proof key (PKCE), no client secret, and a signed (JWT) access token.
4. **The project "Feeltriva MCP"**: a project of its own, so that a token issued for the API is not a token
   for the MCP server over HTTP.

It works as the account `feeltriva-setup`, whose token Zitadel writes on its first start into
`data/derived/identity/` (outside Git); anywhere else the token is given in `IDENTITY_SETUP_TOKEN`. It speaks
only to the Zitadel of the settings, which is part of this stack: no outside service is contacted.

What it guards (M6.4a1a). That token can change everything in this Zitadel, so on a developer's machine its
file is made readable by its owner only, and `--retire-token` removes the token at Zitadel and the file once
the set-up is done: after that nothing on disk can change the provider, and a later set-up needs a new token
from the administrator. Outside development and test the command refuses a provider that is reached over
plain http, and refuses one whose administrator still has the development password of the compose file. On a
developer's machine it says so and goes on.

What the service and the web app need to know afterwards (the issuer, the audience, the client) is printed
and written beside the token, in `identity.json`. Nothing in the service uses it yet: that is M6.4a2.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .settings import Settings, get_settings

Call = Callable[[str, str, dict[str, Any] | None], tuple[int, dict[str, Any]]]

API_PROJECT = "Feeltriva API"
MCP_PROJECT = "Feeltriva MCP"
WEB_CLIENT = "Feeltriva web"
MCP_CLIENT = "Feeltriva MCP client"
ROLES = {
    "user": "A person using Feeltriva",
    "reviewer": "A reviewer of the stored knowledge",
}
# The first administrator as the compose file makes them: the account's name before the organisation's domain,
# and the development password. Used for one thing: to find out whether that password is still in force.
DEV_ADMIN = ("admin", "Feeltriva-Dev-Admin-1!")
# Sign-in by email and password only. Each line is a field of Zitadel's sign-in policy and the value it is
# held at; fields that are not named keep whatever they are.
SIGN_IN = {
    "allowUsernamePassword": True,
    "allowExternalIdp": False,  # no sign-in through another provider
    "passwordlessType": "PASSWORDLESS_TYPE_NOT_ALLOWED",
    "forceMfa": False,
    "ignoreUnknownUsernames": True,  # the page does not say whether an address has an account
    # Off by the owner's decision (E129): accounts are made, and passwords set anew, by the administrator.
    "allowRegister": False,
    "hidePasswordReset": True,
}
# Zitadel leaves a field out of its answer when it is false, or the first value of its kind. This is what a
# field that is left out stands for (found by the second run of this command, which was refused: "has not been
# changed").
LEFT_OUT = {"passwordlessType": "PASSWORDLESS_TYPE_NOT_ALLOWED"}
# What a second run compares of the policy beside the fields above, so that an unchanged policy is not sent.
POLICY_FIELDS = (
    "allowUsernamePassword",
    "allowRegister",
    "allowExternalIdp",
    "forceMfa",
    "passwordlessType",
    "hidePasswordReset",
    "ignoreUnknownUsernames",
    "defaultRedirectUri",
    "passwordCheckLifetime",
    "externalLoginCheckLifetime",
    "mfaInitSkipLifetime",
    "secondFactorCheckLifetime",
    "multiFactorCheckLifetime",
    "allowDomainDiscovery",
    "disableLoginWithEmail",
    "disableLoginWithPhone",
    "forceMfaLocalOnly",
)


class IdentityError(RuntimeError):
    """The identity provider cannot be set up as asked. The message says why, in words."""


def web_client(settings: Settings) -> dict[str, Any]:
    """The web app as Zitadel is to know it. In development the app is served over plain http, which Zitadel
    allows only in its development mode; anywhere else the address has to be https and that mode is off."""
    origin = settings.identity_web_origin.rstrip("/")
    if not settings.is_local and not origin.startswith("https://"):
        raise IdentityError("IDENTITY_WEB_ORIGIN must be an https address outside development and test")
    return {
        "redirectUris": [f"{origin}/auth/callback"],
        "postLogoutRedirectUris": [f"{origin}/"],
        "responseTypes": ["OIDC_RESPONSE_TYPE_CODE"],
        "grantTypes": ["OIDC_GRANT_TYPE_AUTHORIZATION_CODE", "OIDC_GRANT_TYPE_REFRESH_TOKEN"],
        "appType": "OIDC_APP_TYPE_USER_AGENT",
        "authMethodType": "OIDC_AUTH_METHOD_TYPE_NONE",  # no client secret: a browser cannot keep one
        "devMode": origin.startswith("http://"),
        "accessTokenType": "OIDC_TOKEN_TYPE_JWT",  # signed, so that the service can check it by itself
        "accessTokenRoleAssertion": True,
        "idTokenRoleAssertion": True,
        # Sign-in is on a page of the web app (M6.4a3): Zitadel sends the browser to `<this>/login` with the
        # number of the sign-in request, and its own sign-in page is not used for this client.
        "loginVersion": {"loginV2": {"baseUri": f"{origin}/sign-in"}},
    }


def mcp_client(settings: Settings) -> dict[str, Any]:
    """A client for MCP callers on a person's own machine (M6.4a5): a native app with a proof key and no secret,
    returning to a loopback address on any port (RFC 8252). Zitadel cannot register clients by themselves
    (measured: no registration endpoint), so an MCP caller is given this client's number. Sign-in is on the web
    app's page, as for the web app."""
    origin = settings.identity_web_origin.rstrip("/")
    return {
        "redirectUris": ["http://127.0.0.1/callback", "http://localhost/callback"],
        "responseTypes": ["OIDC_RESPONSE_TYPE_CODE"],
        "grantTypes": ["OIDC_GRANT_TYPE_AUTHORIZATION_CODE"],
        "appType": "OIDC_APP_TYPE_NATIVE",
        "authMethodType": "OIDC_AUTH_METHOD_TYPE_NONE",
        "accessTokenType": "OIDC_TOKEN_TYPE_JWT",
        "accessTokenRoleAssertion": True,
        "idTokenRoleAssertion": True,
        "loginVersion": {"loginV2": {"baseUri": f"{origin}/sign-in"}},
    }


def http_call(base_url: str, token: str) -> Call:
    """Calls to one Zitadel as the set-up account. An answer that is not JSON is an error of the provider."""
    base = base_url.rstrip("/")

    def call(method: str, path: str, body: dict[str, Any] | None = None) -> tuple[int, dict[str, Any]]:
        request = urllib.request.Request(  # noqa: S310  # the address is the stack's own, from the settings
            base + path, method=method, data=json.dumps(body).encode() if body is not None else None
        )
        request.add_header("Authorization", f"Bearer {token}")
        request.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310
                return response.status, json.loads(response.read() or b"{}")
        except urllib.error.HTTPError as error:
            raw = error.read() or b"{}"
            try:
                return error.code, json.loads(raw)
            except ValueError:
                return error.code, {"message": raw.decode("utf-8", "replace")[:200]}
        except urllib.error.URLError as error:
            raise IdentityError(f"the identity provider at {base} cannot be reached: {error.reason}") from error

    return call


def address(settings: Settings) -> str:
    """Where the provider is reached. Outside development and test it has to be an https address: the set-up
    account's token travels to it, and so will what a person enters to sign in."""
    base = settings.identity_url.rstrip("/")
    if not settings.is_local and not base.startswith("https://"):
        raise IdentityError("IDENTITY_URL must be an https address outside development and test")
    return base


def development_password_in_force(call: Call) -> str | None:
    """The sign-in name of the administrator, if they still have the development password of the compose
    file; otherwise None. Found out by one sign-in as them, which is ended at once. (When the password has
    been changed, this is one refused sign-in on their account.)"""
    org = _ok(call("GET", "/management/v1/orgs/me", None), "reading the organisation").get("org") or {}
    if not org.get("primaryDomain"):
        return None
    name = f"{DEV_ADMIN[0]}@{org['primaryDomain']}"
    checks = {"user": {"loginName": name}, "password": {"password": DEV_ADMIN[1]}}
    status, made = call("POST", "/v2/sessions", {"checks": checks})
    if status >= 300:  # no such account, or it has another password
        return None
    if made.get("sessionId"):
        call("DELETE", f"/v2/sessions/{made['sessionId']}", {})
    return name


def retire_token(settings: Settings, call: Call) -> list[str]:
    """Remove the set-up account's tokens at the provider, and the token's file on a developer's machine.
    After this the set-up cannot be run again until the administrator makes a new token."""
    me = _ok(call("GET", "/auth/v1/users/me", None), "reading the set-up account").get("user") or {}
    if not me.get("id"):
        raise IdentityError("the provider did not say which account the set-up token belongs to")
    path = f"/management/v1/users/{me['id']}/pats"
    tokens = _ok(call("POST", f"{path}/_search", {}), "listing the set-up account's tokens").get("result") or []
    for token in tokens:
        _ok(call("DELETE", f"{path}/{token['id']}", None), "removing a token of the set-up account")
    said = [f"removed {len(tokens)} token(s) of the set-up account at the provider"]
    file = Path(settings.identity_setup_token_file)
    if settings.is_local and not settings.identity_setup_token and file.is_file():
        file.unlink()
        said.append(f"removed {file}")
    return said


def keep_private(path: Path) -> None:
    """Make a file readable by its owner only, where this user may. Zitadel writes the token's file readable by
    everyone on the machine."""
    try:
        path.chmod(0o600)
    except OSError:
        pass  # written by the container as another user: its folder is this machine's matter


def setup_token(settings: Settings) -> str:
    if settings.identity_setup_token:
        return settings.identity_setup_token
    if not settings.is_local:
        raise IdentityError("IDENTITY_SETUP_TOKEN has to be given outside development and test")
    path = Path(settings.identity_setup_token_file)
    if not path.is_file():
        raise IdentityError(
            f"no set-up token at {path}: start Zitadel first (docker compose -f infra/docker-compose.yml up -d "
            "zitadel); or, if the token was retired, the administrator makes a new one for the account "
            "feeltriva-setup and it is given in IDENTITY_SETUP_TOKEN"
        )
    return path.read_text().strip()


def _ok(answer: tuple[int, dict[str, Any]], what: str) -> dict[str, Any]:
    status, body = answer
    if status >= 400:
        raise IdentityError(f"{what}: the identity provider answered {status}: {body.get('message', body)}")
    return body


def _named(call: Call, path: str, name: str, key: str = "name") -> dict[str, Any] | None:
    """The one entry of a list with this name, or none. Zitadel's searches match more loosely than this."""
    found = _ok(call("POST", path, {}), f"listing {path}").get("result") or []
    matching = [entry for entry in found if entry.get(key) == name]
    if len(matching) > 1:
        raise IdentityError(f"{len(matching)} entries are named {name!r}: one is expected, and none is removed here")
    return matching[0] if matching else None


def _sign_in_policy(call: Call, check: bool, done: list[str]) -> None:
    policy = _ok(call("GET", "/admin/v1/policies/login", None), "reading the sign-in policy").get("policy") or {}
    wanted = {name: policy.get(name) for name in POLICY_FIELDS if name in policy} | SIGN_IN
    if any(policy.get(name, LEFT_OUT.get(name, False)) != value for name, value in SIGN_IN.items()):
        if check:
            done.append("would set sign-in to email and password only")
        else:
            _ok(call("PUT", "/admin/v1/policies/login", wanted), "setting the sign-in policy")
            done.append("set sign-in to email and password only")
    # No second factor is offered: with one on offer the sign-in page asks every person to set one up.
    for kind in ("second_factors", "multi_factors"):
        offered = (
            _ok(call("POST", f"/admin/v1/policies/login/{kind}/_search", {}), f"listing {kind}").get("result") or []
        )
        for factor in offered:
            if check:
                done.append(f"would stop offering {factor}")
            else:
                _ok(call("DELETE", f"/admin/v1/policies/login/{kind}/{factor}", None), f"removing {factor}")
                done.append(f"stopped offering {factor}")


def _project(call: Call, name: str, roles: dict[str, str], check: bool, done: list[str]) -> str | None:
    project = _named(call, "/management/v1/projects/_search", name)
    if project is None:
        if check:
            done.append(f"would make the project {name!r} with the roles {', '.join(roles)}")
            return None
        body = {"name": name, "projectRoleAssertion": True}
        project = {"id": _ok(call("POST", "/management/v1/projects", body), f"making the project {name!r}")["id"]}
        project["projectRoleAssertion"] = True
        done.append(f"made the project {name!r}")
    elif not project.get("projectRoleAssertion"):
        # Without it a token does not say which roles its holder has.
        if check:
            done.append(f"would make the project {name!r} say a person's roles in their token")
        else:
            body = {"name": name, "projectRoleAssertion": True}
            _ok(call("PUT", f"/management/v1/projects/{project['id']}", body), f"changing the project {name!r}")
            done.append(f"made the project {name!r} say a person's roles in their token")
    project_id = str(project["id"])
    there = {
        role.get("key")
        for role in _ok(call("POST", f"/management/v1/projects/{project_id}/roles/_search", {}), "listing roles").get(
            "result"
        )
        or []
    }
    for key, described in roles.items():
        if key in there:
            continue
        if check:
            done.append(f"would add the role {key!r} to {name!r}")
        else:
            body = {"roleKey": key, "displayName": described}
            _ok(call("POST", f"/management/v1/projects/{project_id}/roles", body), f"adding the role {key!r}")
            done.append(f"added the role {key!r} to {name!r}")
    return project_id


def _client(
    call: Call, project_id: str, wanted: dict[str, Any], check: bool, done: list[str], name: str = WEB_CLIENT
) -> str | None:
    path = f"/management/v1/projects/{project_id}/apps"
    app = _named(call, f"{path}/_search", name)
    if app is None:
        if check:
            done.append(f"would make the client {name!r}")
            return None
        made = _ok(call("POST", f"{path}/oidc", {"name": name, **wanted}), f"making the client {name!r}")
        done.append(f"made the client {name!r}")
        return str(made["clientId"])
    config = app.get("oidcConfig") or {}
    # A field Zitadel leaves out of its answer is false or empty.
    differs = [key for key, value in wanted.items() if config.get(key, type(value)()) != value]
    if differs:
        if check:
            done.append(f"would bring the client {name!r} back to its settings ({', '.join(sorted(differs))})")
        else:
            _ok(call("PUT", f"{path}/{app['id']}/oidc_config", wanted), f"changing the client {name!r}")
            done.append(f"brought the client {name!r} back to its settings ({', '.join(sorted(differs))})")
    return str(config.get("clientId")) if config.get("clientId") else None


def apply(settings: Settings, call: Call, *, check: bool = False) -> tuple[list[str], dict[str, str]]:
    """Make what is missing. Returns what was done, line by line (with `check`: what would be done, and nothing
    is changed), and what the service and the web app need to know of the result."""
    done: list[str] = []
    wanted = web_client(settings)
    _sign_in_policy(call, check, done)
    api_project = _project(call, API_PROJECT, ROLES, check, done)
    client_id = _client(call, api_project, wanted, check, done) if api_project else None
    if api_project is None and check:
        done.append(f"would make the client {WEB_CLIENT!r}")
    mcp_project = _project(call, MCP_PROJECT, {"user": ROLES["user"]}, check, done)
    mcp_client_id = _client(call, mcp_project, mcp_client(settings), check, done, MCP_CLIENT) if mcp_project else None
    if mcp_project is None and check:
        done.append(f"would make the client {MCP_CLIENT!r}")
    _sign_in_account(settings, call, check, done)
    if not done:
        done.append("nothing to do: sign-in, the two projects, the roles and the web client are as they should be")
    base = settings.identity_url.rstrip("/")
    known = {
        "issuer": base,
        "jwks_url": f"{base}/oauth/v2/keys",
        # Where a token says its holder's roles in the API's project (measured on Zitadel v4.16.0).
        "roles_claim": f"urn:zitadel:iam:org:project:{api_project}:roles" if api_project else "",
        "api_project_id": api_project or "",
        "web_client_id": client_id or "",
        "mcp_project_id": mcp_project or "",
        "mcp_client_id": mcp_client_id or "",
        "mcp_roles_claim": f"urn:zitadel:iam:org:project:{mcp_project}:roles" if mcp_project else "",
    }
    return done, known


def not_ready(settings: Settings) -> str | None:
    """Why this Zitadel cannot be set up yet, or None when it can. It can when three things hold: its own
    readiness address answers, the set-up account's token is there, and a call as that account is answered.

    The first alone is not enough (BUG-043): on a first start Zitadel says it is ready some seconds before it
    has made its first organisation and the set-up account, and a call in between is answered 503."""
    base = settings.identity_url.rstrip("/")
    try:
        with urllib.request.urlopen(base + "/debug/ready", timeout=5) as response:  # noqa: S310  # the stack's own
            if response.status != 200:
                return f"its readiness address answers {response.status}"
    except (urllib.error.URLError, OSError) as error:
        return f"it cannot be reached ({getattr(error, 'reason', error)})"
    try:
        status, body = http_call(base, setup_token(settings))("GET", "/admin/v1/policies/login", None)
    except IdentityError as error:  # the token is not written yet, or the connection was refused
        return str(error)
    if status != 200:
        return f"it answers {status} to the set-up account ({str(body.get('message', ''))[:80]})"
    return None


def wait_until_ready(
    settings: Settings,
    seconds: float,
    *,
    pause: float = 2.0,
    asked: Callable[[Settings], str | None] = not_ready,
) -> None:
    """Wait for a Zitadel that is still starting, until it can be set up. After `seconds` the last reason it
    could not be is said."""
    deadline = time.monotonic() + seconds
    while True:
        reason = asked(settings)
        if reason is None:
            return
        if time.monotonic() >= deadline:
            raise IdentityError(
                f"the identity provider at {settings.identity_url} was not ready after {seconds:.0f} seconds: {reason}"
            )
        time.sleep(pause)


def main() -> int:
    parser = argparse.ArgumentParser(prog="feeltriva_api.identity_setup")
    parser.add_argument("--check", action="store_true", help="say what would be done and change nothing")
    parser.add_argument("--wait", type=float, default=0, metavar="SECONDS", help="wait for a Zitadel that is starting")
    parser.add_argument(
        "--retire-token",
        action="store_true",
        help="after the set-up, remove the set-up account's token at the provider and its file",
    )
    args = parser.parse_args()
    if args.check and args.retire_token:
        parser.error("--check changes nothing; it cannot be combined with --retire-token")
    settings = get_settings()
    retired: list[str] = []
    try:
        base = address(settings)
        if args.wait:
            wait_until_ready(settings, args.wait)
        call = http_call(base, setup_token(settings))
        administrator = development_password_in_force(call)
        if administrator and not settings.is_local:
            raise IdentityError(
                f"the administrator {administrator} still has the development password of the compose file: "
                "change it before this provider is set up"
            )
        done, known = apply(settings, call, check=args.check)
        if args.retire_token:
            retired = retire_token(settings, call)
    except IdentityError as error:
        print(f"not done: {error}", file=sys.stderr)
        return 1
    print("\n".join(done))
    if administrator:
        print(
            f"note: the administrator {administrator} still has the development password; Zitadel asks for a new one at their first sign-in"
        )
    if settings.is_local and not settings.identity_setup_token and not retired:
        keep_private(Path(settings.identity_setup_token_file))
    print("\n".join(retired), end="\n" if retired else "")
    if args.check or not known["api_project_id"]:
        return 0
    if settings.is_local:
        beside = Path(settings.identity_setup_token_file).parent / "identity.json"
        try:
            beside.parent.mkdir(parents=True, exist_ok=True)
            beside.write_text(json.dumps(known, indent=2) + "\n")
        except OSError as error:  # a folder made by the container may not be this user's to write in
            print(f"not written to {beside} ({error.strerror}); what follows is the same")
    # Numbers of projects and of a public client, and addresses. No secret is printed.
    print("the service accepts this provider's tokens with these settings (M6.4a2):")
    print("  AUTH_MODE=jwt")
    print(f"  AUTH_ISSUER={known['issuer']}")
    print(f"  AUTH_JWKS_URL={known['jwks_url']}")
    print(f"  AUTH_AUDIENCE={known['api_project_id']}")
    print(f"  AUTH_ROLES_CLAIM={known['roles_claim']}")
    print("  AUTH_SCOPE_ROLES=*  # every signed-in account may use the app; the review workspace needs `reviewer`")
    print("the web app signs people in with these settings (M6.4a3; `pnpm dev:signin` reads them itself):")
    print(f"  VITE_IDENTITY_URL={known['issuer']}")
    print(f"  VITE_IDENTITY_CLIENT_ID={known['web_client_id']}")
    print("the MCP server over HTTP accepts this provider's tokens with these settings (M6.4a5), beside the")
    print("AUTH_MODE, AUTH_ISSUER and AUTH_JWKS_URL above:")
    print(f"  MCP_AUTH_AUDIENCE={known['mcp_project_id']}")
    print(f"  MCP_AUTH_ROLES_CLAIM={known['mcp_roles_claim']}")
    print("  MCP_AUTH_SCOPE_ROLES=*")
    print(f"an MCP caller signs in with the client {known['mcp_client_id']} (a proof key, no secret; it returns to")
    print("  http://127.0.0.1:<any port>/callback), asking for the scope")
    print(f"  openid urn:zitadel:iam:org:project:id:{known['mcp_project_id']}:aud urn:zitadel:iam:org:projects:roles")
    return 0


# The account the service signs people in as (M6.4a3). Zitadel's role for a sign-in page of one's own: it may
# check a password, and finish a sign-in request with the result. (It may also make accounts; Zitadel has no
# narrower role for this.) Far less than the set-up account, which may change everything.
SIGN_IN_ACCOUNT = "feeltriva-sign-in"
SIGN_IN_ROLE = "IAM_LOGIN_CLIENT"


def _sign_in_account(settings: Settings, call: Call, check: bool, done: list[str]) -> None:
    """Make the sign-in account, give it its role, and write a token for it where the service reads it. A
    token is made only when the service has none: none in the settings and no file."""
    asked = {"queries": [{"userNameQuery": {"userName": SIGN_IN_ACCOUNT, "method": "TEXT_QUERY_METHOD_EQUALS"}}]}
    found = _ok(call("POST", "/management/v1/users/_search", asked), "looking for the sign-in account")
    account = next((user for user in found.get("result") or [] if user.get("userName") == SIGN_IN_ACCOUNT), None)
    file = Path(settings.identity_sign_in_token_file)
    has_token = bool(settings.identity_sign_in_token) or file.is_file()
    if check:
        if account is None:
            done.append(f"would make the sign-in account {SIGN_IN_ACCOUNT!r}")
        if not has_token:
            done.append(f"would write a token of the sign-in account to {file}")
        return
    if account is None:
        new = {"userName": SIGN_IN_ACCOUNT, "name": "Sign-in page", "accessTokenType": "ACCESS_TOKEN_TYPE_BEARER"}
        user_id = str(_ok(call("POST", "/management/v1/users/machine", new), "making the sign-in account")["userId"])
        done.append(f"made the sign-in account {SIGN_IN_ACCOUNT!r}")
    else:
        user_id = str(account["id"])
    of_user = {"queries": [{"userIdQuery": {"userId": user_id}}]}
    members = _ok(call("POST", "/admin/v1/members/_search", of_user), "reading the sign-in account's role")
    held = [role for member in members.get("result") or [] for role in member.get("roles") or []]
    if SIGN_IN_ROLE not in held:
        if members.get("result"):
            change = call("PUT", f"/admin/v1/members/{user_id}", {"roles": [*held, SIGN_IN_ROLE]})
        else:
            change = call("POST", "/admin/v1/members", {"userId": user_id, "roles": [SIGN_IN_ROLE]})
        _ok(change, "giving the sign-in account its role")
        done.append("gave the sign-in account the role that lets it sign people in")
    if not has_token:
        made = _ok(call("POST", f"/management/v1/users/{user_id}/pats", {}), "making a token of the sign-in account")
        try:
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(str(made["token"]) + "\n")
        except OSError as error:
            raise IdentityError(
                f"the sign-in account's token could not be written to {file}: {error.strerror}"
            ) from error
        keep_private(file)
        done.append(f"wrote a token of the sign-in account to {file}")


if __name__ == "__main__":
    sys.exit(main())
