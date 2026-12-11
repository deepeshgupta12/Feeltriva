from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

import jwt

from .errors import ApiError
from .settings import Settings

ASSESSMENT_SCOPES = frozenset(
    {"assessment:read", "assessment:write", "assessment:export", "assessment:delete", "knowledge:read"}
)
_DEV_TOKEN = re.compile(r"^(dev|dev-reviewer):([A-Za-z0-9_.@-]{1,128})$")


@dataclass(frozen=True)
class Principal:
    subject: str
    scopes: frozenset[str] = field(default_factory=frozenset)
    roles: frozenset[str] = field(default_factory=frozenset)

    def require_scope(self, scope: str) -> None:
        if scope not in self.scopes:
            raise ApiError(403, "insufficient_scope", f"This action requires the {scope} permission.")

    def require_role(self, role: str) -> None:
        if role not in self.roles:
            raise ApiError(403, "forbidden", "You do not have access to this resource.")


def _unauthenticated() -> ApiError:
    return ApiError(401, "unauthenticated", "Authentication is required.")


class Authenticator:
    """Turns a bearer token into a Principal. The subject always comes from the verified
    token, never from a request body or a model-produced argument."""

    def __init__(self, settings: Settings, jwk_client: jwt.PyJWKClient | None = None) -> None:
        self._settings = settings
        self._jwks = jwk_client
        if settings.auth_mode == "jwt" and jwk_client is None and settings.auth_jwks_url:
            self._jwks = jwt.PyJWKClient(settings.auth_jwks_url)

    def authenticate(self, authorization: str | None) -> Principal:
        if not authorization or not authorization.startswith("Bearer "):
            raise _unauthenticated()
        token = authorization[len("Bearer ") :].strip()
        if self._settings.auth_mode == "mock":
            if not self._settings.is_local:  # defence in depth; Settings already refuses this
                raise _unauthenticated()
            match = _DEV_TOKEN.match(token)
            if not match:
                raise _unauthenticated()
            kind, name = match.groups()
            roles = frozenset({"reviewer"}) if kind == "dev-reviewer" else frozenset()
            return Principal(f"{kind}:{name}", ASSESSMENT_SCOPES, roles)
        if self._jwks is None:
            raise ApiError(503, "auth_not_configured", "Authentication is not configured.", retryable=False)
        try:
            key = self._jwks.get_signing_key_from_jwt(token).key
            claims = jwt.decode(
                token,
                key,
                algorithms=["RS256", "ES256"],
                audience=self._settings.auth_audience,
                issuer=self._settings.auth_issuer,
                options={"require": ["exp", "iss", "aud", "sub"]},
            )
        except jwt.PyJWTError as exc:
            raise _unauthenticated() from exc
        scopes, roles = granted(self._settings, claims)
        return Principal(str(claims["sub"]), scopes, roles)


def granted(settings: Settings, claims: dict[str, Any]) -> tuple[frozenset[str], frozenset[str]]:
    """What a verified token allows its holder: the scopes and the roles, read as the settings say (M6.4a2).

    Roles are read from the claim named in `AUTH_ROLES_CLAIM`. Two shapes are understood: a list of role names,
    and a mapping whose keys are the role names, which is how Zitadel says them (each role mapped to the
    organisation that gave it). Anything else is no role.

    Scopes: `AUTH_SCOPE_ROLES=*` gives every verified token the assessment scopes (the owner, 2026-12-11: every
    signed-in person may use Feeltriva). When it names roles, a holder of one of them has the assessment scopes and nobody
    else has any; a `scope` claim in the token is then not read at all, so a token cannot give itself more than
    its role does. When it names none, the scopes are the token's `scope` claim, as before M6.4a2. Either way
    only scopes this service knows are kept."""
    held = claims.get(settings.auth_roles_claim, [])
    if isinstance(held, dict):
        held = list(held)
    roles = frozenset(r for r in held if isinstance(r, str)) if isinstance(held, list) else frozenset()
    giving = frozenset(name.strip() for name in settings.auth_scope_roles.split(",") if name.strip())
    if (
        "*" in giving
    ):  # M6.4a6: every verified account of this sign-in may use the assessment; roles still say who reviews
        return ASSESSMENT_SCOPES, roles
    if giving:
        return (ASSESSMENT_SCOPES if roles & giving else frozenset()), roles
    said = claims.get("scope", "")
    scopes = frozenset(said.split()) if isinstance(said, str) else frozenset()
    return scopes & ASSESSMENT_SCOPES, roles
