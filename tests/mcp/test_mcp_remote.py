"""The MCP server over Streamable HTTP (M3.11), asked over a real local socket with tokens signed by a key made
here (no identity provider): a token is accepted only when it was issued for this server, every tool needs its
own scope, and the parity tests of the stdio server hold over this transport too."""

from __future__ import annotations

import asyncio
import inspect
import json
import socket
import threading
import time
import uuid
from collections.abc import Awaitable, Callable, Iterator
from typing import Any

import httpx2
import jwt
import pytest
import uvicorn
from cryptography.hazmat.primitives.asymmetric import rsa
from feeltriva_api.auth import ASSESSMENT_SCOPES, Principal
from feeltriva_api.settings import Settings
from feeltriva_mcp.remote import ResourceTokenVerifier, _host_checks, build_remote_app
from mcp import Client
from mcp.client.streamable_http import streamable_http_client
from mcp.server.auth.provider import AccessToken

from tests.conftest import CONSENT, Api
from tests.mcp import test_mcp_parity as parity

ISSUER = "https://issuer.test"
REST_AUDIENCE = "feeltriva-api"
READS = ("get_assessment_session", "get_next_question", "get_condition_information")


class _Keys:
    """Stands for the issuer's published keys."""

    def __init__(self, public_key: Any) -> None:
        self._public = public_key

    def get_signing_key_from_jwt(self, token: str) -> Any:
        return type("Key", (), {"key": self._public})()


class Remote:
    """The running server and the means to sign a token for it."""

    def __init__(self, port: int, private_key: Any) -> None:
        self.origin = f"http://127.0.0.1:{port}"
        self.url = f"{self.origin}/mcp"
        self._private = private_key

    def token(self, key: Any = None, **overrides: Any) -> str:
        claims: dict[str, Any] = {
            "sub": f"dev:user-{uuid.uuid4().hex[:12]}",
            "iss": ISSUER,
            "aud": self.url,
            "exp": int(time.time()) + 300,
            "scope": " ".join(sorted(ASSESSMENT_SCOPES)),
            "client_id": "test-client",
        }
        claims.update(overrides)
        return jwt.encode({k: v for k, v in claims.items() if v is not None}, key or self._private, algorithm="RS256")

    def post(self, token: str | None, **headers: str) -> httpx2.Response:
        """One request to the MCP endpoint as a client would send it, to see what the transport itself answers."""
        sent = {"Accept": "application/json, text/event-stream", **headers}
        if token is not None:
            sent["Authorization"] = f"Bearer {token}"
        return httpx2.post(self.url, json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"}, headers=sent)


@pytest.fixture(scope="module")
def remote(container) -> Iterator[Remote]:
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    settings = Settings(
        _env_file=None,
        app_env="test",
        auth_mode="jwt",
        auth_issuer=ISSUER,
        auth_audience=REST_AUDIENCE,
        mcp_resource_url=f"http://127.0.0.1:{port}/mcp",
        mcp_port=port,
    )
    app = build_remote_app(container, settings, jwk_client=_Keys(private.public_key()))  # type: ignore[arg-type]
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.time() + 10
    while not server.started and time.time() < deadline:
        time.sleep(0.02)
    assert server.started, "the remote MCP server did not start"
    yield Remote(port, private)
    server.should_exit = True
    thread.join(timeout=10)


class RemoteMcp:
    """A caller of the tools over HTTP, with the interface of the in-process helper of the parity tests."""

    def __init__(self, remote: Remote, subject: str | None = None, scopes: Any = ASSESSMENT_SCOPES) -> None:
        self.subject = subject or f"dev:user-{uuid.uuid4().hex[:12]}"
        self._url = remote.url
        self._token = remote.token(sub=self.subject, scope=" ".join(sorted(scopes)))
        self.server = self  # `server.list_tools()` of the in-process helper

    async def _ask[T](self, question: Callable[[Client], Awaitable[T]]) -> T:
        async with httpx2.AsyncClient(headers={"Authorization": f"Bearer {self._token}"}, timeout=30) as http:
            async with Client(streamable_http_client(self._url, http_client=http)) as client:
                return await question(client)

    async def list_tools(self) -> list[Any]:
        return list((await self._ask(lambda client: client.list_tools())).tools)

    def _result(self, tool: str, arguments: dict[str, Any]) -> Any:
        if tool not in READS:
            arguments.setdefault("idempotency_key", uuid.uuid4().hex)
        return asyncio.run(self._ask(lambda client: client.call_tool(tool, arguments)))

    def call(self, tool: str, **arguments: Any) -> Any:
        result = self._result(tool, arguments)
        assert result.is_error is False, result.content
        return result.structured_content

    def error(self, tool: str, **arguments: Any) -> dict[str, Any]:
        result = self._result(tool, arguments)
        assert result.is_error is True, result.structured_content
        text = result.content[0].text
        return json.loads(text[text.index("{") :])


def test_no_token_is_answered_with_where_tokens_come_from(remote: Remote):
    refused = remote.post(None)
    assert refused.status_code == 401
    challenge = refused.headers["www-authenticate"]
    metadata_url = f"{remote.origin}/.well-known/oauth-protected-resource/mcp"
    assert challenge.startswith("Bearer ") and f'resource_metadata="{metadata_url}"' in challenge
    # The metadata is public (a client reads it before it has a token) and names this server and its issuer.
    metadata = httpx2.get(metadata_url)
    assert metadata.status_code == 200
    assert metadata.json()["resource"] == remote.url
    assert metadata.json()["authorization_servers"] == [ISSUER]
    assert metadata.json()["bearer_methods_supported"] == ["header"]


def test_a_token_is_accepted_only_when_it_was_issued_for_this_server(remote: Remote):
    assert remote.post(remote.token()).status_code == 200
    assert remote.post(remote.token(aud=[REST_AUDIENCE, remote.url])).status_code == 200  # one of several audiences
    stranger_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    refused = {
        "issued for the REST API": remote.token(aud=REST_AUDIENCE),
        "issued for another MCP server": remote.token(aud="https://other.example/mcp"),
        "issued for an address that only begins like this one": remote.token(aud=remote.url + "/x"),
        "no audience": remote.token(aud=None),
        "another issuer": remote.token(iss="https://evil.test"),
        "expired": remote.token(exp=int(time.time()) - 10),
        "no expiry": remote.token(exp=None),
        "no subject": remote.token(sub=None),
        "signed with another key": remote.token(key=stranger_key),
        "not a token": "not-a-token",
        "a development token": "dev:someone",
    }
    for why, token in refused.items():
        answer = remote.post(token)
        assert answer.status_code == 401, why
        assert "resource_metadata=" in answer.headers["www-authenticate"], why
        assert token not in answer.text, why  # the refusal does not repeat the token


def test_a_request_under_another_host_name_is_refused(remote: Remote):
    assert remote.post(remote.token()).status_code == 200
    rebound = remote.post(remote.token(), Host="attacker.example")
    assert rebound.status_code in (400, 403, 421)
    assert "tools" not in rebound.text


def test_each_tool_needs_its_own_scope(remote: Remote, api: Api):
    sid = api.start({"age_years": 30}).json()["session_id"]
    subject = f"dev:{api.subject}"
    reader = RemoteMcp(remote, subject, {"assessment:read"})
    assert reader.call("get_assessment_session", session_id=sid)["session_id"] == sid
    for tool, arguments, needed in (
        ("submit_observations", {"session_id": sid, "observation_version": 0, "text": "alpha"}, "assessment:write"),
        ("assess_session", {"session_id": sid, "observation_version": 0}, "assessment:write"),
        ("create_consultation_summary", {"session_id": sid, "observation_version": 0}, "assessment:export"),
        ("delete_session", {"session_id": sid, "confirm_delete": True}, "assessment:delete"),
        ("update_saved_session", {"session_id": sid, "saved": True}, "assessment:write"),
        ("start_assessment", {"consent_version": CONSENT}, "assessment:write"),
    ):
        refused = reader.error(tool, **arguments)
        assert refused["code"] == "insufficient_scope" and needed in refused["message"], tool
    assert api.get(sid).json()["observation_version"] == 0  # nothing above changed the session

    writer = RemoteMcp(remote, subject, {"assessment:write"})
    assert writer.call("submit_observations", session_id=sid, observation_version=0, text="alpha")
    assert writer.error("get_assessment_session", session_id=sid)["code"] == "insufficient_scope"
    assert writer.error("delete_session", session_id=sid, confirm_delete=True)["code"] == "insufficient_scope"
    # A scope the product does not know gives nothing.
    unknown = RemoteMcp(remote, subject, {"admin:everything"})
    assert unknown.error("get_assessment_session", session_id=sid)["code"] == "insufficient_scope"
    # The caller is the token's subject: another subject, with every scope, does not see the session.
    assert RemoteMcp(remote).error("get_assessment_session", session_id=sid)["code"] == "session_not_found"


def test_the_token_goes_no_further_than_the_check(remote: Remote, container, monkeypatch):
    seen: list[Principal] = []
    real = container.assessments.get_session

    def watched(principal: Principal, session_id: uuid.UUID) -> Any:
        seen.append(principal)
        return real(principal, session_id)

    monkeypatch.setattr(container.assessments, "get_session", watched)
    caller = RemoteMcp(remote)
    sid = caller.call("start_assessment", consent_version=CONSENT)["session_id"]
    caller.call("get_assessment_session", session_id=sid)
    (principal,) = seen
    # What reaches the service is the subject and the scopes. The token is in neither.
    assert principal == Principal(caller.subject, ASSESSMENT_SCOPES)
    assert caller._token not in repr(principal)

    verifier = ResourceTokenVerifier(
        Settings(_env_file=None, app_env="test", auth_mode="jwt", auth_issuer=ISSUER, auth_audience=REST_AUDIENCE),
        remote.url,
        jwk_client=_Keys(remote._private.public_key()),  # type: ignore[arg-type]
    )
    kept = asyncio.run(verifier.verify_token(caller._token))
    assert isinstance(kept, AccessToken)
    assert kept.token == "" and caller._token not in kept.model_dump_json()
    assert (kept.subject, kept.resource, kept.client_id) == (caller.subject, remote.url, "test-client")


def test_the_development_sign_in_is_for_development_only(remote: Remote):
    local = Settings(_env_file=None, app_env="test", auth_mode="mock")
    dev = asyncio.run(ResourceTokenVerifier(local, remote.url).verify_token("dev:someone"))
    assert dev is not None and (dev.subject, dev.token) == ("dev:someone", "")
    assert asyncio.run(ResourceTokenVerifier(local, remote.url).verify_token("anything-else")) is None
    # With no issuer's keys configured nothing can be verified, so nothing is accepted.
    unconfigured = Settings(_env_file=None, app_env="test", auth_mode="jwt")
    assert asyncio.run(ResourceTokenVerifier(unconfigured, remote.url).verify_token(remote.token())) is None
    # Outside development the server's address must be an https address.
    production = Settings(
        _env_file=None,
        app_env="production",
        auth_mode="jwt",
        auth_issuer=ISSUER,
        auth_audience=REST_AUDIENCE,
        auth_jwks_url="https://issuer.test/keys",
        session_encryption_key="k" * 44,
        learning_code_key="a-learning-key",
        cassandra_replication="{'class': 'NetworkTopologyStrategy', 'dc1': 3}",
        mcp_resource_url="http://mcp.example/mcp",
    )
    with pytest.raises(ValueError, match="https"):
        build_remote_app(None, production)  # type: ignore[arg-type]
    # The server answers to the local names, to its own address, and to the names the settings add.
    named = _host_checks(production.model_copy(update={"mcp_allowed_hosts": "mcp.example, alt.example:8443"}))
    assert named.enable_dns_rebinding_protection is True
    assert {"127.0.0.1:*", "localhost:*", "mcp.example", "alt.example:8443"} <= set(named.allowed_hosts)
    assert "attacker.example" not in named.allowed_hosts


PARITY = [
    parity.test_tool_surface_matches_the_contract,
    parity.test_full_flow_gives_identical_results_over_rest_and_mcp,
    parity.test_a_session_started_over_rest_continues_over_mcp_for_the_same_caller,
    parity.test_mcp_cannot_bypass_ownership_versions_question_validation_or_scopes,
    parity.test_urgent_state_is_identical_and_pauses_questions_over_mcp,
]


@pytest.mark.parametrize("flow", PARITY, ids=lambda flow: flow.__name__.removeprefix("test_"))
def test_parity_holds_over_the_remote_transport(flow, remote: Remote, container, api: Api, monkeypatch):
    """The parity tests themselves, with every MCP call going over HTTP instead of into the process."""

    def over_http(_container: Any, subject: str | None = None, scopes: Any = ASSESSMENT_SCOPES) -> RemoteMcp:
        return RemoteMcp(remote, subject, scopes)

    monkeypatch.setattr(parity, "Mcp", over_http)
    wanted = inspect.signature(flow).parameters
    flow(**{name: value for name, value in (("container", container), ("api", api)) if name in wanted})


# ---- tokens of the identity provider of the stack (M6.4a5) ----------------------------------------------------
MCP_PROJECT = "402029601288617989"
API_PROJECT = "402029600953073669"
ROLES = f"urn:zitadel:iam:org:project:{MCP_PROJECT}:roles"


@pytest.fixture(scope="module")
def zitadel_shaped(container) -> Iterator[Remote]:
    """The server as the set-up command tells it to run with Zitadel: the audience is its project's number, the
    roles are in that project's claim, and the role "user" gives the assessment scopes."""
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    settings = Settings(
        _env_file=None,
        app_env="test",
        auth_mode="jwt",
        auth_issuer=ISSUER,
        auth_audience=API_PROJECT,
        mcp_resource_url=f"http://127.0.0.1:{port}/mcp",
        mcp_port=port,
        mcp_auth_audience=MCP_PROJECT,
        mcp_auth_roles_claim=ROLES,
        mcp_auth_scope_roles="user",
    )
    app = build_remote_app(container, settings, jwk_client=_Keys(private.public_key()))  # type: ignore[arg-type]
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.time() + 10
    while not server.started and time.time() < deadline:
        time.sleep(0.02)
    assert server.started
    yield Remote(port, private)
    server.should_exit = True
    thread.join(timeout=10)


def test_a_token_of_the_provider_for_this_servers_project_is_read_as_the_api_reads_its_own(zitadel_shaped: Remote):
    # The shape measured on Zitadel v4.16.0: audience = [the client, the project], roles under the project's claim.
    person = {ROLES: {"user": {"org": "feeltriva.localhost"}}}
    mcp_token = zitadel_shaped.token(aud=["mcp-client", MCP_PROJECT], scope=None, **person)
    assert zitadel_shaped.post(mcp_token).status_code == 200
    # The metadata names the provider as where tokens come from.
    metadata = httpx2.get(f"{zitadel_shaped.origin}/.well-known/oauth-protected-resource/mcp").json()
    assert metadata["authorization_servers"] == [ISSUER] and metadata["resource"] == zitadel_shaped.url
    refused = {
        "issued for the API (the web app's token)": zitadel_shaped.token(
            aud=["web-client", API_PROJECT], scope=None, **{f"urn:zitadel:iam:org:project:{API_PROJECT}:roles": {}}
        ),
        "issued for this server's address, not its project": zitadel_shaped.token(aud=zitadel_shaped.url),
    }
    for why, token in refused.items():
        assert zitadel_shaped.post(token).status_code == 401, why


def test_with_the_provider_a_tool_needs_the_role_and_a_scope_claim_gives_nothing(zitadel_shaped: Remote):
    holder = RemoteMcp.__new__(RemoteMcp)
    holder.subject = f"zitadel-{uuid.uuid4().hex[:8]}"
    holder._url = zitadel_shaped.url
    holder.server = holder

    def as_(token: str) -> RemoteMcp:
        holder._token = token
        return holder

    user = zitadel_shaped.token(
        sub=holder.subject, aud=["mcp-client", MCP_PROJECT], scope=None, **{ROLES: {"user": {"o": "d"}}}
    )
    names = {tool.name for tool in asyncio.run(as_(user).list_tools())}
    assert "start_assessment" in names
    started = as_(user).call("start_assessment", consent_version=CONSENT)
    assert started["session_id"]
    # Signed in but without a role: the token is valid, and no tool may be used, whatever its scope claim says.
    nobody = zitadel_shaped.token(
        sub=holder.subject, aud=["mcp-client", MCP_PROJECT], scope=" ".join(sorted(ASSESSMENT_SCOPES))
    )
    assert as_(nobody).error("start_assessment", consent_version=CONSENT)["code"] == "insufficient_scope"
