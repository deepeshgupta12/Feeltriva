"""The set-up of the identity provider (M6.4a1), against a stand-in for Zitadel that keeps what it is told in
memory. No service is needed. The same set-up is run against the real Zitadel in `tests/identity`.

The stand-in answers as the real one was seen to: it leaves a field out of an answer when the field is false
or the first value of its kind, and it refuses a change that changes nothing.
"""

from __future__ import annotations

import copy
from typing import Any

import pytest
from feeltriva_api import identity_setup as setup
from feeltriva_api.settings import Settings


def _settings(**overrides) -> Settings:
    # The service is given a token of the sign-in account here, so that no test writes one to this machine's
    # `data/` folder; the tests of that token give a file of their own.
    values = {"app_env": "test", "auth_mode": "mock", "identity_sign_in_token": "given-to-the-service"}
    return Settings(_env_file=None, **{**values, **overrides})


class StandIn:
    """Zitadel's management calls, as far as the set-up uses them."""

    def __init__(self) -> None:
        self.policy: dict[str, Any] = {
            "allowUsernamePassword": True,
            "allowRegister": True,
            "allowExternalIdp": True,
            "passwordlessType": "PASSWORDLESS_TYPE_ALLOWED",
            "passwordCheckLifetime": "864000s",
            "mfaInitSkipLifetime": "2592000s",
            "allowDomainDiscovery": True,
        }
        self.factors = {
            "second_factors": ["SECOND_FACTOR_TYPE_OTP", "SECOND_FACTOR_TYPE_U2F"],
            "multi_factors": ["MULTI_FACTOR_TYPE_U2F_WITH_VERIFICATION"],
        }
        self.projects: dict[str, dict[str, Any]] = {"1": {"id": "1", "name": "ZITADEL", "roles": {}, "apps": {}}}
        self.calls: list[tuple[str, str]] = []
        self._next = 100
        # The administrator's password, the sessions that are open, and the set-up account's tokens.
        self.admin_password = "Feeltriva-Dev-Admin-1!"
        self.sessions: set[str] = set()
        self.tokens = ["token-1"]
        # Machine accounts by number, who may do what in the instance, and the tokens made for accounts.
        self.machines: dict[str, str] = {}
        self.members: dict[str, list[str]] = {}
        self.made_tokens: list[str] = []

    def _id(self) -> str:
        self._next += 1
        return str(self._next)

    @staticmethod
    def _shown(values: dict[str, Any]) -> dict[str, Any]:
        # Left out when false, empty, or the first value of its kind.
        return {
            k: v
            for k, v in values.items()
            if v not in (False, None, [], "PASSWORDLESS_TYPE_NOT_ALLOWED") and k not in ("roles", "apps")
        }

    def __call__(self, method: str, path: str, body: dict[str, Any] | None = None) -> tuple[int, dict[str, Any]]:
        self.calls.append((method, path))
        parts = path.strip("/").split("/")
        if path == "/management/v1/orgs/me":
            return 200, {"org": {"id": "9", "name": "Feeltriva", "primaryDomain": "feeltriva.localhost"}}
        if path == "/v2/sessions" and body is not None:
            asked = body["checks"]
            if asked["user"]["loginName"] != "admin@feeltriva.localhost":
                return 404, {"message": "User could not be found"}
            if asked["password"]["password"] != self.admin_password:
                return 400, {"message": "Password is invalid"}
            session = self._id()
            self.sessions.add(session)
            return 201, {"sessionId": session, "sessionToken": "t"}
        if path.startswith("/v2/sessions/"):
            self.sessions.discard(parts[2])
            return 200, {}
        if path == "/auth/v1/users/me":
            return 200, {"user": {"id": "77", "userName": "feeltriva-setup"}}
        if path == "/management/v1/users/77/pats/_search":
            return 200, {"result": [{"id": token} for token in self.tokens]} if self.tokens else {}
        if path.startswith("/management/v1/users/77/pats/"):
            self.tokens.remove(parts[-1])
            return 200, {}
        if path == "/management/v1/users/_search" and body is not None:
            wanted = body["queries"][0]["userNameQuery"]["userName"]
            found = [{"id": i, "userName": name} for i, name in self.machines.items() if name == wanted]
            return 200, {"result": found} if found else {}
        if path == "/management/v1/users/machine" and body is not None:
            new = self._id()
            self.machines[new] = body["userName"]
            return 200, {"userId": new}
        if path == "/admin/v1/members/_search" and body is not None:
            user = body["queries"][0]["userIdQuery"]["userId"]
            return 200, {"result": [{"userId": user, "roles": self.members[user]}]} if user in self.members else {}
        if path == "/admin/v1/members" and body is not None:
            if body["userId"] in self.members:
                return 409, {"message": "Errors.Instance.Member.AlreadyExists (INSTA-pFDwe)"}
            self.members[body["userId"]] = list(body["roles"])
            return 200, {}
        if path.startswith("/admin/v1/members/") and method == "PUT" and body is not None:
            self.members[parts[-1]] = list(body["roles"])
            return 200, {}
        if path.startswith("/management/v1/users/") and path.endswith("/pats") and parts[3] in self.machines:
            self.made_tokens.append(f"token-of-{parts[3]}-{len(self.made_tokens) + 1}")
            return 200, {"tokenId": self._id(), "token": self.made_tokens[-1]}
        if path == "/admin/v1/policies/login":
            if method == "GET":
                return 200, {"policy": self._shown(self.policy)}
            assert body is not None
            changed = {**self.policy, **body}
            if self._shown(changed) == self._shown(self.policy):
                return 400, {"message": "Default Login Policy has not been changed (INSTANCE-5M9vdd)"}
            self.policy = changed
            return 200, {}
        if path.startswith("/admin/v1/policies/login/"):
            kind = parts[4]
            if method == "POST":
                return 200, {"result": list(self.factors[kind])} if self.factors[kind] else {}
            self.factors[kind].remove(parts[5])
            return 200, {}
        if path == "/management/v1/projects/_search":
            return 200, {"result": [self._shown(p) for p in self.projects.values()]}
        if path == "/management/v1/projects" and body is not None:
            new = {"id": self._id(), "roles": {}, "apps": {}, **body}
            self.projects[new["id"]] = new
            return 200, {"id": new["id"]}
        project = self.projects[parts[3]]
        if len(parts) == 4 and method == "PUT" and body is not None:
            project.update(body)
            return 200, {}
        if parts[4] == "roles":
            if parts[-1] == "_search":
                return 200, {"result": [{"key": key, "displayName": name} for key, name in project["roles"].items()]}
            assert body is not None
            project["roles"][body["roleKey"]] = body["displayName"]
            return 200, {}
        if parts[4] == "apps":
            if parts[-1] == "_search":
                return 200, {
                    "result": [
                        {"id": i, "name": a["name"], "oidcConfig": self._shown(a["config"])}
                        for i, a in project["apps"].items()
                    ]
                }
            assert body is not None
            if parts[-1] == "oidc":
                app_id = self._id()
                config = {k: v for k, v in body.items() if k != "name"} | {"clientId": f"client-{app_id}"}
                project["apps"][app_id] = {"name": body["name"], "config": config}
                return 200, {"appId": app_id, "clientId": config["clientId"]}
            if parts[-1] == "oidc_config":
                project["apps"][parts[5]]["config"].update(body)
                return 200, {}
        raise AssertionError(f"the set-up made a call the stand-in does not know: {method} {path}")

    def writes(self) -> list[tuple[str, str]]:
        return [(m, p) for m, p in self.calls if m != "GET" and not p.endswith("_search")]


def test_the_first_run_makes_everything_and_a_second_run_changes_nothing():
    zitadel, settings = StandIn(), _settings()
    done, known = setup.apply(settings, zitadel)
    assert done == [
        "set sign-in to email and password only",
        "stopped offering SECOND_FACTOR_TYPE_OTP",
        "stopped offering SECOND_FACTOR_TYPE_U2F",
        "stopped offering MULTI_FACTOR_TYPE_U2F_WITH_VERIFICATION",
        "made the project 'Feeltriva API'",
        "added the role 'user' to 'Feeltriva API'",
        "added the role 'reviewer' to 'Feeltriva API'",
        "made the client 'Feeltriva web'",
        "made the project 'Feeltriva MCP'",
        "added the role 'user' to 'Feeltriva MCP'",
        "made the client 'Feeltriva MCP client'",
        "made the sign-in account 'feeltriva-sign-in'",
        "gave the sign-in account the role that lets it sign people in",
    ]
    by_name = {p["name"]: p for p in zitadel.projects.values()}
    api, mcp = by_name["Feeltriva API"], by_name["Feeltriva MCP"]
    # A token for the API is not a token for the MCP server: two projects, two numbers.
    assert known["api_project_id"] == api["id"] != mcp["id"] == known["mcp_project_id"]
    assert (known["issuer"], known["jwks_url"]) == ("http://localhost:8085", "http://localhost:8085/oauth/v2/keys")
    assert set(api["roles"]) == {"user", "reviewer"} and set(mcp["roles"]) == {"user"}
    assert api["projectRoleAssertion"] is True  # a token says which roles its holder has
    (client,) = api["apps"].values()
    assert known["web_client_id"] == client["config"]["clientId"]

    before = copy.deepcopy((zitadel.policy, zitadel.factors, zitadel.projects, zitadel.machines, zitadel.members))
    zitadel.calls.clear()
    again, known_again = setup.apply(settings, zitadel)
    assert again == ["nothing to do: sign-in, the two projects, the roles and the web client are as they should be"]
    assert known_again == known and zitadel.writes() == []  # it only read
    assert (zitadel.policy, zitadel.factors, zitadel.projects, zitadel.machines, zitadel.members) == before


def test_sign_in_is_by_email_and_password_only():
    zitadel = StandIn()
    setup.apply(_settings(), zitadel)
    policy = zitadel.policy
    assert policy["allowUsernamePassword"] is True
    assert policy["allowExternalIdp"] is False  # not through another provider
    assert policy["passwordlessType"] == "PASSWORDLESS_TYPE_NOT_ALLOWED"  # not without a password
    assert policy["forceMfa"] is False and zitadel.factors == {"second_factors": [], "multi_factors": []}
    # Until a mail can be sent: nothing that needs one is offered.
    assert policy["allowRegister"] is False and policy["hidePasswordReset"] is True
    assert policy["ignoreUnknownUsernames"] is True  # the page does not say whether an address has an account
    # What the set-up does not decide stays as it was.
    assert (policy["passwordCheckLifetime"], policy["mfaInitSkipLifetime"]) == ("864000s", "2592000s")


def test_the_web_app_signs_in_with_a_proof_key_and_no_secret_and_gets_a_signed_token():
    zitadel = StandIn()
    setup.apply(_settings(), zitadel)
    api = next(p for p in zitadel.projects.values() if p["name"] == "Feeltriva API")
    (client,) = api["apps"].values()
    config = client["config"]
    assert config["appType"] == "OIDC_APP_TYPE_USER_AGENT" and config["authMethodType"] == "OIDC_AUTH_METHOD_TYPE_NONE"
    assert config["responseTypes"] == ["OIDC_RESPONSE_TYPE_CODE"]
    assert config["accessTokenType"] == "OIDC_TOKEN_TYPE_JWT" and config["accessTokenRoleAssertion"] is True
    assert config["redirectUris"] == ["http://localhost:5173/auth/callback"]
    assert config["postLogoutRedirectUris"] == ["http://localhost:5173/"]
    assert config["devMode"] is True  # plain http, on a developer's machine only
    # Sign-in is on a page of the web app, not on the provider's (M6.4a3).
    assert config["loginVersion"] == {"loginV2": {"baseUri": "http://localhost:5173/sign-in"}}


def test_asking_what_would_be_done_changes_nothing():
    zitadel = StandIn()
    before = copy.deepcopy((zitadel.policy, zitadel.factors, zitadel.projects))
    said, known = setup.apply(_settings(), zitadel, check=True)
    assert said[0] == "would set sign-in to email and password only"
    assert "would make the project 'Feeltriva API' with the roles user, reviewer" in said
    assert "would make the client 'Feeltriva web'" in said and all(line.startswith("would ") for line in said)
    assert known["api_project_id"] == "" and zitadel.writes() == []
    assert (zitadel.policy, zitadel.factors, zitadel.projects) == before


def test_what_was_changed_by_hand_is_brought_back_and_only_that():
    zitadel, settings = StandIn(), _settings()
    setup.apply(settings, zitadel)
    api = next(p for p in zitadel.projects.values() if p["name"] == "Feeltriva API")
    (client,) = api["apps"].values()
    # Someone opens the door a little: another redirect address, tokens that are no longer signed, self-registration.
    client["config"]["redirectUris"] = ["http://localhost:5173/auth/callback", "https://elsewhere.example/cb"]
    client["config"]["accessTokenType"] = "OIDC_TOKEN_TYPE_BEARER"
    zitadel.policy["allowRegister"] = True
    api["projectRoleAssertion"] = False
    del api["roles"]["reviewer"]
    assert setup.apply(settings, zitadel, check=True)[0] == [
        "would set sign-in to email and password only",
        "would make the project 'Feeltriva API' say a person's roles in their token",
        "would add the role 'reviewer' to 'Feeltriva API'",
        "would bring the client 'Feeltriva web' back to its settings (accessTokenType, redirectUris)",
    ]
    done, _ = setup.apply(settings, zitadel)
    assert done[-1] == "brought the client 'Feeltriva web' back to its settings (accessTokenType, redirectUris)"
    assert client["config"]["redirectUris"] == ["http://localhost:5173/auth/callback"]
    assert client["config"]["accessTokenType"] == "OIDC_TOKEN_TYPE_JWT"
    assert zitadel.policy["allowRegister"] is False and api["projectRoleAssertion"] is True
    assert setup.apply(settings, zitadel)[0][0].startswith("nothing to do")


def test_two_entries_of_one_name_are_reported_and_none_is_removed():
    zitadel = StandIn()
    for number in ("7", "8"):
        zitadel.projects[number] = {"id": number, "name": "Feeltriva API", "roles": {}, "apps": {}}
    with pytest.raises(setup.IdentityError, match="2 entries are named 'Feeltriva API'"):
        setup.apply(_settings(), zitadel)
    assert {"7", "8"} <= set(zitadel.projects)


def test_an_answer_that_is_an_error_stops_the_set_up_and_says_what_was_being_done():
    def refusing(method: str, path: str, body: dict[str, Any] | None = None) -> tuple[int, dict[str, Any]]:
        return 401, {"message": "invalid token"}

    with pytest.raises(setup.IdentityError, match="reading the sign-in policy: the identity provider answered 401"):
        setup.apply(_settings(), refusing)


def test_outside_development_nothing_is_taken_from_a_developers_machine(tmp_path):
    production = Settings(
        _env_file=None,
        app_env="production",
        auth_mode="jwt",
        auth_issuer="https://issuer.test",
        auth_audience="feeltriva-api",
        auth_jwks_url="https://issuer.test/keys",
        session_encryption_key="k" * 44,
        learning_code_key="a-learning-key",
        cassandra_replication="{'class': 'NetworkTopologyStrategy', 'dc1': 3}",
    )
    # The token is not read from a file of the working folder, and the web app is not served over plain http.
    with pytest.raises(setup.IdentityError, match="IDENTITY_SETUP_TOKEN has to be given"):
        setup.setup_token(production)
    with pytest.raises(setup.IdentityError, match="https address"):
        setup.web_client(production)
    given = production.model_copy(
        update={"identity_setup_token": "a-token", "identity_web_origin": "https://app.example"}
    )
    assert setup.setup_token(given) == "a-token"
    client = setup.web_client(given)
    assert client["devMode"] is False and client["redirectUris"] == ["https://app.example/auth/callback"]

    # In development the token is the one Zitadel wrote on its first start; without it the set-up says what to do.
    missing = _settings(identity_setup_token_file=str(tmp_path / "setup.pat"))
    with pytest.raises(setup.IdentityError, match="start Zitadel first"):
        setup.setup_token(missing)
    (tmp_path / "setup.pat").write_text("written-by-zitadel\n")
    assert setup.setup_token(missing) == "written-by-zitadel"


def test_a_provider_that_is_not_there_is_said_to_be_unreachable():
    call = setup.http_call("http://127.0.0.1:9", "a-token")  # nothing listens on this port
    with pytest.raises(setup.IdentityError, match="cannot be reached"):
        call("GET", "/admin/v1/policies/login", None)
    with pytest.raises(setup.IdentityError, match="was not ready after"):
        setup.wait_until_ready(_settings(identity_url="http://127.0.0.1:9"), 0)


def test_waiting_goes_on_until_the_set_up_account_is_answered_not_only_until_the_provider_says_ready():
    # BUG-043: on a first start Zitadel says it is ready before it has made the set-up account. A call in
    # between was answered 503 and the set-up stopped (seen in CI, where every run is a first start).
    reasons = iter(
        [
            "it cannot be reached (Connection refused)",
            "no set-up token at data/derived/identity/setup.pat: start Zitadel first",
            "it answers 503 to the set-up account (connection error)",
            None,
        ]
    )
    asked: list[int] = []

    def answer(_: Settings) -> str | None:
        asked.append(1)
        return next(reasons)

    setup.wait_until_ready(_settings(), 30, pause=0, asked=answer)
    assert len(asked) == 4  # it went on through all three reasons

    # When the time is up, it says the last reason and does not go on.
    with pytest.raises(
        setup.IdentityError, match="was not ready after 0 seconds: it answers 503 to the set-up account"
    ):
        setup.wait_until_ready(_settings(), 0, pause=0, asked=lambda _: "it answers 503 to the set-up account (x)")


def test_a_provider_is_not_ready_while_its_token_is_missing_or_it_refuses_the_account(tmp_path, monkeypatch):
    settings = _settings(identity_setup_token_file=str(tmp_path / "setup.pat"))

    class Up:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

    monkeypatch.setattr(setup.urllib.request, "urlopen", lambda *a, **k: Up())  # its readiness address answers
    assert "start Zitadel first" in (setup.not_ready(settings) or "")  # but the token is not written yet
    (tmp_path / "setup.pat").write_text("a-token")
    answers = iter([(503, {"message": "connection error"}), (401, {"message": "invalid token"}), (200, {"policy": {}})])
    monkeypatch.setattr(setup, "http_call", lambda base, token: lambda method, path, body: next(answers))
    assert setup.not_ready(settings) == "it answers 503 to the set-up account (connection error)"
    assert setup.not_ready(settings) == "it answers 401 to the set-up account (invalid token)"
    assert setup.not_ready(settings) is None


# ---- what a program can close of "development only" (M6.4a1a) ---------------------------------------------
def test_the_development_password_of_the_administrator_is_noticed_and_the_trial_sign_in_is_ended():
    zitadel = StandIn()
    assert setup.development_password_in_force(zitadel) == "admin@feeltriva.localhost"
    assert zitadel.sessions == set()  # the sign-in that found it out was ended at once
    zitadel.admin_password = "Changed-By-The-Administrator-9!"
    assert setup.development_password_in_force(zitadel) is None


def _production(**overrides) -> Settings:
    values = {
        "app_env": "production",
        "auth_mode": "jwt",
        "auth_issuer": "https://id.example",
        "auth_audience": "1",
        "auth_jwks_url": "https://id.example/oauth/v2/keys",
        "session_encryption_key": "k" * 44,
        "learning_code_key": "a-learning-key",
        "cassandra_replication": "{'class': 'NetworkTopologyStrategy', 'dc1': 3}",
        "identity_url": "https://id.example",
        "identity_setup_token": "a-token",
        "identity_web_origin": "https://app.example",
        "identity_sign_in_token": "given-to-the-service",
    }
    return Settings(_env_file=None, **{**values, **overrides})


def test_outside_development_the_set_up_refuses_plain_http_and_the_development_password(monkeypatch, capsys):
    with pytest.raises(setup.IdentityError, match="IDENTITY_URL must be an https address"):
        setup.address(_production(identity_url="http://id.example"))
    assert setup.address(_production()) == "https://id.example"
    assert setup.address(_settings()) == "http://localhost:8085"  # a developer's machine

    # The command itself: with the development password still in force it changes nothing and says why.
    zitadel = StandIn()
    monkeypatch.setattr(setup, "get_settings", _production)
    monkeypatch.setattr(setup, "http_call", lambda base, token: zitadel)
    monkeypatch.setattr(setup.sys, "argv", ["identity_setup"])
    assert setup.main() == 1
    assert "still has the development password" in capsys.readouterr().err
    assert zitadel.writes() == [("POST", "/v2/sessions"), ("DELETE", f"/v2/sessions/{101}")]  # the trial only
    assert {p["name"] for p in zitadel.projects.values()} == {"ZITADEL"}
    # Once the administrator has changed it, the same command sets the provider up.
    zitadel.admin_password = "Changed-By-The-Administrator-9!"
    assert setup.main() == 0
    assert {"Feeltriva API", "Feeltriva MCP"} <= {p["name"] for p in zitadel.projects.values()}


def test_on_a_developers_machine_it_says_so_goes_on_and_keeps_the_token_file_to_its_owner(
    tmp_path, monkeypatch, capsys
):
    token_file = tmp_path / "setup.pat"
    token_file.write_text("written-by-zitadel")
    token_file.chmod(0o644)  # as Zitadel writes it: readable by everyone on the machine
    zitadel = StandIn()
    monkeypatch.setattr(setup, "get_settings", lambda: _settings(identity_setup_token_file=str(token_file)))
    monkeypatch.setattr(setup, "http_call", lambda base, token: zitadel)
    monkeypatch.setattr(setup.sys, "argv", ["identity_setup"])
    assert setup.main() == 0
    said = capsys.readouterr().out
    assert "note: the administrator admin@feeltriva.localhost still has the development password" in said
    assert "made the project 'Feeltriva API'" in said
    assert token_file.stat().st_mode & 0o777 == 0o600
    assert (tmp_path / "identity.json").is_file() and "written-by-zitadel" not in said


def test_the_set_up_accounts_token_can_be_retired_and_then_nothing_on_disk_can_change_the_provider(
    tmp_path, monkeypatch, capsys
):
    token_file = tmp_path / "setup.pat"
    token_file.write_text("written-by-zitadel")
    zitadel = StandIn()
    zitadel.tokens = ["token-1", "token-2"]
    monkeypatch.setattr(setup, "get_settings", lambda: _settings(identity_setup_token_file=str(token_file)))
    monkeypatch.setattr(setup, "http_call", lambda base, token: zitadel)
    monkeypatch.setattr(setup.sys, "argv", ["identity_setup", "--retire-token"])
    assert setup.main() == 0
    said = capsys.readouterr().out
    assert "removed 2 token(s) of the set-up account at the provider" in said
    assert zitadel.tokens == [] and not token_file.exists()
    assert "made the project 'Feeltriva API'" in said  # the set-up was made first
    # Asking only what would be done never retires anything.
    monkeypatch.setattr(setup.sys, "argv", ["identity_setup", "--check", "--retire-token"])
    with pytest.raises(SystemExit):
        setup.main()


def test_the_keys_a_token_is_checked_with_are_not_fetched_over_plain_http_outside_development():
    for field in ("auth_issuer", "auth_jwks_url"):
        with pytest.raises(ValueError, match="must be https addresses"):
            _production(**{field: "http://id.example/x"})
    assert _production().auth_jwks_url.startswith("https://")
    # On a developer's machine the provider of this stack is reached over plain http.
    local = Settings(
        _env_file=None,
        app_env="test",
        auth_mode="jwt",
        auth_issuer="http://localhost:8085",
        auth_jwks_url="http://localhost:8085/oauth/v2/keys",
    )
    assert local.auth_issuer == "http://localhost:8085"


def test_the_service_gets_an_account_of_its_own_to_sign_people_in_and_its_token_is_written_once(tmp_path):
    # M6.4a3. The account may sign people in and is not the set-up account, which may change everything.
    file = tmp_path / "identity" / "sign-in.pat"
    settings = _settings(identity_sign_in_token="", identity_sign_in_token_file=str(file))
    zitadel = StandIn()
    would, _ = setup.apply(settings, zitadel, check=True)
    assert "would make the sign-in account 'feeltriva-sign-in'" in would
    assert f"would write a token of the sign-in account to {file}" in would
    assert zitadel.machines == {} and not file.exists()  # asking changed nothing

    done, _ = setup.apply(settings, zitadel)
    assert done[-3:] == [
        "made the sign-in account 'feeltriva-sign-in'",
        "gave the sign-in account the role that lets it sign people in",
        f"wrote a token of the sign-in account to {file}",
    ]
    ((account, name),) = zitadel.machines.items()
    assert name == "feeltriva-sign-in" and zitadel.members == {account: ["IAM_LOGIN_CLIENT"]}
    assert file.read_text().strip() == zitadel.made_tokens[0] and file.stat().st_mode & 0o777 == 0o600
    assert not any(zitadel.made_tokens[0] in line for line in done)  # the token is not said

    # A second run makes no second account and no second token.
    zitadel.calls.clear()
    again, _ = setup.apply(settings, zitadel)
    assert again == ["nothing to do: sign-in, the two projects, the roles and the web client are as they should be"]
    assert zitadel.writes() == [] and len(zitadel.made_tokens) == 1
    # A token given in the settings is used and no file is written; a file that is lost is written again.
    elsewhere = _settings(identity_sign_in_token_file=str(tmp_path / "never.pat"))
    setup.apply(elsewhere, zitadel)
    assert not (tmp_path / "never.pat").exists() and len(zitadel.made_tokens) == 1
    file.unlink()
    assert setup.apply(settings, zitadel)[0] == [f"wrote a token of the sign-in account to {file}"]
    assert file.read_text().strip() == zitadel.made_tokens[1]


def test_a_sign_in_account_that_lost_its_role_gets_it_back_beside_what_it_has():
    zitadel = StandIn()
    setup.apply(_settings(), zitadel)
    (account,) = zitadel.machines
    zitadel.members[account] = ["IAM_ORG_USER_MANAGER"]  # changed by hand
    done, _ = setup.apply(_settings(), zitadel)
    assert done == ["gave the sign-in account the role that lets it sign people in"]
    assert zitadel.members[account] == ["IAM_ORG_USER_MANAGER", "IAM_LOGIN_CLIENT"]


def test_mcp_callers_get_a_client_of_their_own_that_returns_to_their_own_machine():
    # M6.4a5. A native client with a proof key and no secret, in the MCP server's project, so that its tokens
    # name that project and not the API's; it returns to a loopback address and signs in on the web app's page.
    zitadel = StandIn()
    _, known = setup.apply(_settings(), zitadel)
    mcp = next(p for p in zitadel.projects.values() if p["name"] == "Feeltriva MCP")
    (client,) = mcp["apps"].values()
    config = client["config"]
    assert client["name"] == "Feeltriva MCP client" and known["mcp_client_id"] == config["clientId"]
    assert config["appType"] == "OIDC_APP_TYPE_NATIVE" and config["authMethodType"] == "OIDC_AUTH_METHOD_TYPE_NONE"
    assert config["redirectUris"] == ["http://127.0.0.1/callback", "http://localhost/callback"]
    assert config["accessTokenType"] == "OIDC_TOKEN_TYPE_JWT" and config["accessTokenRoleAssertion"] is True
    assert config["loginVersion"] == {"loginV2": {"baseUri": "http://localhost:5173/sign-in"}}
    assert known["mcp_roles_claim"] == f"urn:zitadel:iam:org:project:{mcp['id']}:roles"
    # Changed by hand, it is brought back; the web app's client is not touched.
    config["redirectUris"] = ["http://elsewhere.example/callback"]
    done, _ = setup.apply(_settings(), zitadel)
    assert done == ["brought the client 'Feeltriva MCP client' back to its settings (redirectUris)"]
