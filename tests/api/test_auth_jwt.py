"""JWT verification path, exercised with a locally generated key (no identity provider)."""

from __future__ import annotations

import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from feeltriva_api.auth import Authenticator
from feeltriva_api.errors import ApiError
from feeltriva_api.settings import Settings

ISSUER, AUDIENCE = "https://issuer.test/", "feeltriva-api"


class _Keys:
    def __init__(self, public_key):
        self._public = public_key

    def get_signing_key_from_jwt(self, token):
        return type("K", (), {"key": self._public})()


@pytest.fixture(scope="module")
def keypair():
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return private, private.public_key()


@pytest.fixture
def auth(keypair):
    settings = Settings(_env_file=None, app_env="test", auth_mode="jwt", auth_issuer=ISSUER, auth_audience=AUDIENCE)
    return Authenticator(settings, jwk_client=_Keys(keypair[1]))


def _token(private, **overrides):
    claims = {
        "sub": "user-1",
        "iss": ISSUER,
        "aud": AUDIENCE,
        "exp": int(time.time()) + 300,
        "scope": "assessment:read assessment:write admin:everything",
        "roles": ["reviewer"],
    }
    claims.update(overrides)
    return jwt.encode({k: v for k, v in claims.items() if v is not None}, private, algorithm="RS256")


def test_valid_token_yields_principal_with_only_known_scopes(auth, keypair):
    principal = auth.authenticate(f"Bearer {_token(keypair[0])}")
    assert principal.subject == "user-1"
    assert principal.scopes == {"assessment:read", "assessment:write"}  # unknown scope dropped
    assert principal.roles == {"reviewer"}
    with pytest.raises(ApiError) as denied:
        principal.require_scope("assessment:delete")
    assert denied.value.status == 403


@pytest.mark.parametrize(
    "overrides",
    [
        {"aud": "another-api"},
        {"iss": "https://evil.test/"},
        {"exp": int(time.time()) - 10},
        {"sub": None},
        {"exp": None},
    ],
)
def test_wrong_audience_issuer_expiry_or_missing_claims_are_rejected(auth, keypair, overrides):
    with pytest.raises(ApiError) as err:
        auth.authenticate(f"Bearer {_token(keypair[0], **overrides)}")
    assert err.value.status == 401


def test_token_signed_by_another_key_or_unsigned_is_rejected(auth):
    stranger = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    forged = jwt.encode(
        {"sub": "u", "iss": ISSUER, "aud": AUDIENCE, "exp": int(time.time()) + 300}, "s" * 32, algorithm="HS256"
    )
    for token in (_token(stranger), forged, "dev:someone", "garbage"):
        with pytest.raises(ApiError) as err:
            auth.authenticate(f"Bearer {token}")
        assert err.value.status == 401


def test_dev_tokens_are_not_accepted_in_jwt_mode_and_unconfigured_jwt_fails_closed(auth):
    with pytest.raises(ApiError):
        auth.authenticate("Bearer dev:someone")
    unconfigured = Authenticator(Settings(_env_file=None, app_env="test", auth_mode="jwt"))
    with pytest.raises(ApiError) as err:
        unconfigured.authenticate("Bearer anything")
    assert err.value.status == 503


def test_scopes_are_enforced_by_the_service(container, keypair):
    from feeltriva_api import schemas as sc
    from feeltriva_api.auth import Principal

    read_only = Principal("user-ro", frozenset({"assessment:read"}))
    with pytest.raises(ApiError) as err:
        container.assessments.start_session(read_only, sc.SessionCreate(consent_version="c"), "k1")
    assert (err.value.status, err.value.code) == (403, "insufficient_scope")


# ---- tokens as the identity provider of this stack issues them (M6.4a2) ----------------------------------
# Measured on Zitadel v4.16.0 (M6.4a1): `aud` holds the client and the project; the roles are a mapping under a
# claim that carries the project's number; there is no `scope` claim and no `roles` claim.
PROJECT, CLIENT, OTHER_PROJECT = "402029600953073669", "402029601221574661", "402029601288617989"
ROLES_CLAIM = f"urn:zitadel:iam:org:project:{PROJECT}:roles"
ALL_SCOPES = {"assessment:read", "assessment:write", "assessment:export", "assessment:delete", "knowledge:read"}


@pytest.fixture
def provider_auth(keypair):
    settings = Settings(
        _env_file=None,
        app_env="test",
        auth_mode="jwt",
        auth_issuer="http://localhost:8085",
        auth_audience=PROJECT,
        auth_roles_claim=ROLES_CLAIM,
        auth_scope_roles="user,reviewer",
    )
    return Authenticator(settings, jwk_client=_Keys(keypair[1]))


def _provider_token(private, roles=None, more=None, **overrides):
    claims = {
        "sub": "402028686745796613",
        "iss": "http://localhost:8085",
        "aud": [CLIENT, PROJECT],
        "exp": int(time.time()) + 300,
        "client_id": CLIENT,
    }
    if roles is not None:
        claims[ROLES_CLAIM] = {role: {"402029392211017733": "feeltriva.localhost"} for role in roles}
    claims.update(more or {})
    claims.update(overrides)
    return jwt.encode({k: v for k, v in claims.items() if v is not None}, private, algorithm="RS256")


def test_a_person_with_the_users_role_may_use_the_assessment_and_is_no_reviewer(provider_auth, keypair):
    principal = provider_auth.authenticate(f"Bearer {_provider_token(keypair[0], roles=['user'])}")
    assert principal.subject == "402028686745796613"  # the person's number at the provider, never a name
    assert principal.scopes == ALL_SCOPES and principal.roles == {"user"}
    with pytest.raises(ApiError) as denied:
        principal.require_role("reviewer")
    assert denied.value.status == 403


def test_a_reviewer_has_the_reviewers_role_from_the_same_claim(provider_auth, keypair):
    principal = provider_auth.authenticate(f"Bearer {_provider_token(keypair[0], roles=['reviewer'])}")
    assert principal.roles == {"reviewer"} and principal.scopes == ALL_SCOPES
    principal.require_role("reviewer")


def test_an_account_without_a_role_is_signed_in_and_may_do_nothing(provider_auth, keypair):
    for token in (
        _provider_token(keypair[0]),  # no role at all
        _provider_token(keypair[0], roles=[]),
        _provider_token(keypair[0], roles=["something-else"]),  # a role this service gives nothing for
    ):
        principal = provider_auth.authenticate(f"Bearer {token}")
        assert principal.scopes == frozenset(), token
        with pytest.raises(ApiError) as denied:
            principal.require_scope("assessment:read")
        assert (denied.value.status, denied.value.code) == (403, "insufficient_scope")


def test_a_token_cannot_give_itself_what_its_role_does_not(provider_auth, keypair):
    private = keypair[0]
    # A `scope` claim is not read when scopes follow from roles.
    wishful = _provider_token(private, scope="assessment:read assessment:write assessment:delete")
    assert provider_auth.authenticate(f"Bearer {wishful}").scopes == frozenset()
    # Nor is a `roles` list, which is not where this provider says roles.
    listed = _provider_token(private, more={"roles": ["reviewer", "user"]})
    assert provider_auth.authenticate(f"Bearer {listed}").roles == frozenset()
    # Nor a role in another project, under that project's claim.
    elsewhere = _provider_token(private, more={f"urn:zitadel:iam:org:project:{OTHER_PROJECT}:roles": {"reviewer": {}}})
    principal = provider_auth.authenticate(f"Bearer {elsewhere}")
    assert (principal.roles, principal.scopes) == (frozenset(), frozenset())
    # A claim of the right name and a wrong shape is no role.
    for shape in ("reviewer", 7, True, [["reviewer"]], [{"reviewer": True}]):
        odd = _provider_token(private, more={ROLES_CLAIM: shape})
        assert provider_auth.authenticate(f"Bearer {odd}").roles == frozenset(), shape


def test_a_token_for_another_project_or_from_another_issuer_is_refused(provider_auth, keypair):
    for overrides in (
        {"aud": [CLIENT, OTHER_PROJECT]},  # issued for the MCP server's project, not for the API
        {"aud": CLIENT},  # names the client only
        {"iss": "http://localhost:8086"},
        {"exp": int(time.time()) - 10},
    ):
        with pytest.raises(ApiError) as refused:
            provider_auth.authenticate(f"Bearer {_provider_token(keypair[0], roles=['user'], **overrides)}")
        assert refused.value.status == 401, overrides


def test_the_way_tokens_were_read_before_is_unchanged_when_no_role_gives_scopes(auth, keypair):
    # The defaults: roles as a list under `roles`, scopes from the `scope` claim.
    principal = auth.authenticate(f"Bearer {_token(keypair[0])}")
    assert (principal.scopes, principal.roles) == ({"assessment:read", "assessment:write"}, {"reviewer"})
    # A mapping under `roles` is understood as well: its keys are the roles.
    mapped = auth.authenticate(f"Bearer {_token(keypair[0], roles={'reviewer': {}, 'user': {}})}")
    assert mapped.roles == {"reviewer", "user"}


def test_with_every_account_allowed_a_person_without_a_role_may_use_the_assessment_and_is_no_reviewer(keypair):
    """M6.4a6 (the owner, 2026-12-11): every account of Feeltriva's sign-in may use the app (`AUTH_SCOPE_ROLES=*`);
    the review workspace still needs the reviewer role, and a token for another project is still refused."""
    settings = Settings(
        _env_file=None,
        app_env="test",
        auth_mode="jwt",
        auth_issuer="http://localhost:8085",
        auth_audience=PROJECT,
        auth_roles_claim=ROLES_CLAIM,
        auth_scope_roles="*",
    )
    everyone = Authenticator(settings, jwk_client=_Keys(keypair[1]))
    principal = everyone.authenticate(f"Bearer {_provider_token(keypair[0])}")
    assert principal.scopes == ALL_SCOPES and principal.roles == frozenset()
    with pytest.raises(ApiError) as denied:
        principal.require_role("reviewer")
    assert denied.value.status == 403
    with pytest.raises(ApiError) as refused:
        everyone.authenticate(f"Bearer {_provider_token(keypair[0], aud=['another-project'])}")
    assert refused.value.status == 401
