"""The product's MCP server over Streamable HTTP, for a client that is not on this machine (M3.11).

The tools are the ones of the stdio server (`server.build_server`): one set of tools, two transports.

What differs is how the caller is known. Here every request carries a bearer token, and this server is an OAuth
resource server: it issues no tokens, it says where they come from (`/.well-known/oauth-protected-resource`,
RFC 9728), and it accepts a token only when

- its signature, issuer and expiry hold, and
- it was issued for this server: its audience names this server's own address (RFC 8707), or, with the
  identity provider of the stack (M6.4a5), this server's own project there. A token for the REST API or for any
  other service is refused, so a token cannot be carried from one service to another.

The caller of a tool is the token's subject with the scopes the token carries. Each tool needs its own scope,
checked by the service exactly as for REST. The token goes no further than this check: the service is called
inside this process with the subject and the scopes, and the token is not kept.

Every request is checked on its own (no session is held between requests), so a token that has expired stops
working at once.

With the development sign-in (`AUTH_MODE=mock`, permitted only in development and test) a `dev:<name>` token
is accepted. Such a token has no audience, so that check does not exist there.

    uv run python -m feeltriva_mcp.remote        # http://127.0.0.1:8100/mcp
"""

from __future__ import annotations

import asyncio
from urllib.parse import urlparse

import jwt
import uvicorn
from feeltriva_api.auth import ASSESSMENT_SCOPES, Authenticator, Principal, granted
from feeltriva_api.container import Container, build_container
from feeltriva_api.errors import ApiError
from feeltriva_api.settings import Settings, get_settings
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken
from mcp.server.auth.settings import AuthSettings
from mcp.server.transport_security import TransportSecuritySettings
from starlette.applications import Starlette

from .server import build_server


class ResourceTokenVerifier:
    """Says whether a bearer token is a valid token for this server, and whose it is."""

    def __init__(self, settings: Settings, resource_url: str, jwk_client: jwt.PyJWKClient | None = None) -> None:
        self._settings = settings
        self._resource = resource_url
        self._jwks = jwk_client
        if settings.auth_mode == "jwt" and jwk_client is None and settings.auth_jwks_url:
            self._jwks = jwt.PyJWKClient(settings.auth_jwks_url)
        self._development = Authenticator(settings) if settings.auth_mode == "mock" else None
        # Issued for this server: with the provider, its audience is this server's project there (M6.4a5);
        # otherwise this server's own address (RFC 8707), with or without a closing slash.
        self._audience = (
            [settings.mcp_auth_audience]
            if settings.mcp_auth_audience
            else [resource_url.rstrip("/"), resource_url.rstrip("/") + "/"]
        )
        # The roles and scopes are read as the API reads them, with this server's own claim and roles.
        self._grants = settings.model_copy(
            update={
                "auth_roles_claim": settings.mcp_auth_roles_claim,
                "auth_scope_roles": settings.mcp_auth_scope_roles,
            }
        )

    async def verify_token(self, token: str) -> AccessToken | None:
        # Reading the issuer's keys can mean a request to it, so the check runs off the event loop.
        return await asyncio.to_thread(self._verify, token)

    def _verify(self, token: str) -> AccessToken | None:
        if self._development is not None:
            try:
                caller = self._development.authenticate(f"Bearer {token}")
            except ApiError:
                return None
            return self._accepted("development", caller.subject, caller.scopes, None, None)
        if self._jwks is None:
            return None  # no issuer is configured: nothing can be verified, so nothing is accepted
        try:
            key = self._jwks.get_signing_key_from_jwt(token).key
            claims = jwt.decode(
                token,
                key,
                algorithms=["RS256", "ES256"],
                audience=self._audience,
                issuer=self._settings.auth_issuer,
                options={"require": ["exp", "iss", "aud", "sub"]},
            )
        except jwt.PyJWTError:
            return None
        scopes, _ = granted(self._grants, claims)
        client = claims.get("client_id") or claims.get("azp") or ""
        return self._accepted(str(client), str(claims["sub"]), scopes, int(claims["exp"]), str(claims["iss"]))

    def _accepted(
        self, client: str, subject: str, scopes: frozenset[str], expires_at: int | None, issuer: str | None
    ) -> AccessToken:
        return AccessToken(
            token="",  # the token itself is not kept: nothing after this check needs it
            client_id=client,
            scopes=sorted(scopes & ASSESSMENT_SCOPES),
            expires_at=expires_at,
            resource=self._resource,
            subject=subject,
            claims={"iss": issuer} if issuer else None,
        )


def caller() -> Principal:
    """The caller of the tool call in hand: the subject and scopes of the token the transport verified."""
    verified = get_access_token()
    if verified is None or not verified.subject:
        raise ApiError(401, "unauthenticated", "Authentication is required.")
    return Principal(verified.subject, frozenset(verified.scopes) & ASSESSMENT_SCOPES)


def _host_checks(settings: Settings) -> TransportSecuritySettings:
    """Which Host and Origin headers a request may carry: the local ones, and those the settings name."""
    named = [host.strip() for host in settings.mcp_allowed_hosts.split(",") if host.strip()]
    resource_host = urlparse(settings.mcp_resource_url).netloc
    hosts = [f"{host}:*" for host in ("127.0.0.1", "localhost", "[::1]")] + named
    if resource_host and resource_host not in hosts:
        hosts.append(resource_host)
    origins = [f"http://{host}:*" for host in ("127.0.0.1", "localhost", "[::1]")] + [
        f"https://{host}" for host in named
    ]
    return TransportSecuritySettings(enable_dns_rebinding_protection=True, allowed_hosts=hosts, allowed_origins=origins)


def build_remote_app(
    container: Container, settings: Settings, *, jwk_client: jwt.PyJWKClient | None = None
) -> Starlette:
    resource = settings.mcp_resource_url
    address = urlparse(resource)
    if address.scheme not in ("http", "https") or not address.netloc:
        raise ValueError("MCP_RESOURCE_URL must be the http(s) address of this server")
    if not settings.is_local and address.scheme != "https":
        raise ValueError("MCP_RESOURCE_URL must be an https address outside development/test")
    # With the development sign-in there is no issuer; the metadata then names this server's own address, where
    # nothing issues tokens. Outside development the settings require an issuer.
    issuer = settings.auth_issuer or f"{address.scheme}://{address.netloc}"
    # Given as text, so that the issuer's address stays letter for letter what the settings say: an issuer is
    # compared as written.
    auth = AuthSettings.model_validate(
        {"issuer_url": issuer, "resource_server_url": resource, "validate_token_resource": True}
    )
    server = build_server(
        container, caller, token_verifier=ResourceTokenVerifier(settings, resource, jwk_client), auth=auth
    )
    return server.streamable_http_app(
        streamable_http_path=address.path or "/mcp",
        json_response=True,
        stateless_http=True,
        host=settings.mcp_host,
        transport_security=_host_checks(settings),
    )


def main() -> None:
    settings = get_settings()
    app = build_remote_app(build_container(settings), settings)
    uvicorn.run(app, host=settings.mcp_host, port=settings.mcp_port, log_level="info")


if __name__ == "__main__":
    main()
