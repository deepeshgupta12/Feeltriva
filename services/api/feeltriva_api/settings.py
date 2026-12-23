from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: Literal["development", "test", "staging", "production"] = "development"
    clinical_mode_enabled: bool = False
    auth_mode: Literal["mock", "jwt"] = "jwt"
    auth_issuer: str = ""
    auth_audience: str = ""
    auth_jwks_url: str = ""
    # How a token says what its holder may do (M6.4a2). The roles are read from this claim, as a list of names or
    # as a mapping whose keys are the names. When the second setting names roles (comma-separated), a holder of one
    # of them has the assessment scopes and a `scope` claim is not read; left empty, the scopes are the token's
    # `scope` claim. For the Zitadel of this stack the set-up command prints both values.
    auth_roles_claim: str = "roles"
    auth_scope_roles: str = ""
    database_url: str = ""
    migration_database_url: str = ""
    session_encryption_key: str = ""
    # L1b: the key of the one-way code that stands for a conversation in the learning copy (E156).
    learning_code_key: str = ""
    # E2E1d (E163): who is responsible for the data and the address for questions and complaints, shown in the
    # privacy details; set in .env by the owner, never written in the repository.
    privacy_responsible_name: str = ""
    privacy_contact_email: str = ""
    session_ttl_minutes: int = 1440
    idempotency_ttl_minutes: int = 1440
    # The service deletes conversations older than 30 days by itself, when it starts and then at this interval
    # (M3.16b). Switched off only where the command is run on a schedule instead. A backup file of a
    # conversation table in the backup folder goes the same way.
    retention_purge_enabled: bool = True
    retention_purge_interval_hours: int = 24
    backup_directory: str = "data/derived/backups"
    # How many requests one caller may make to the assessment routes in a window (M3.13); 0 switches the limit off.
    rate_limit_requests: int = 300
    rate_limit_window_seconds: int = 60
    cors_allowed_origins: str = ""
    # The product's MCP server over HTTP (M3.11). The resource URL is the server's own address as its callers
    # know it: a token is accepted only when it was issued for that address. Further Host names are
    # comma-separated; the local ones are always accepted.
    mcp_resource_url: str = "http://127.0.0.1:8100/mcp"
    mcp_host: str = "127.0.0.1"
    mcp_port: int = 8100
    mcp_allowed_hosts: str = ""
    # How the MCP server over HTTP reads a token of the identity provider (M6.4a5), as the API does (M6.4a2): the
    # audience it must name (the MCP project's number at Zitadel; left empty, the resource URL above), the claim its
    # roles are in, and the roles that give the assessment scopes. The set-up command prints the three values.
    mcp_auth_audience: str = ""
    mcp_auth_roles_claim: str = "roles"
    mcp_auth_scope_roles: str = ""
    # The identity provider for sign-in (M6.4a1): the Zitadel of this stack, at the address a browser and the
    # service reach it under. The set-up command works as an account of its own, whose token Zitadel writes into
    # the file below on its first start; outside development and test the token is given here instead. The web
    # origin is where the web app is served: a person is sent back there after signing in.
    identity_url: str = "http://localhost:8085"
    identity_setup_token: str = ""
    identity_setup_token_file: str = "data/derived/identity/setup.pat"
    identity_web_origin: str = "http://localhost:5173"
    # The service's own account at the provider for signing people in on the web app's page (M6.4a3): what a
    # person enters there is taken to the provider as this account, and nothing of it is stored. The set-up
    # command makes the account and writes its token into the file; a token given here is used instead.
    identity_sign_in_token: str = ""
    # Milestone 2 (E196): people may create their own account; off for the pilot (invitation-only accounts).
    sign_up_enabled: bool = True
    identity_sign_in_token_file: str = "data/derived/identity/sign-in.pat"
    # Where conversations are kept (step C). "cassandra": the conversation keyspace of the settings below; nothing
    # of a conversation is in PostgreSQL since C9. "memory": in the process, gone when it ends; allowed in tests only.
    conversation_store: Literal["cassandra", "memory"] = "cassandra"
    # Conversations on Cassandra (step C, owner decision E47). Nothing in the service uses it before C3 to C5;
    # C2 builds the node, the roles, the keyspace and the tables. Two roles: the application's, which may read
    # and write in the conversation keyspace and nothing else, and the schema owner's, used by the migration
    # command only. Left empty in development and test, the development names of `conversation_schema` are
    # used; anywhere else they have to be given.
    cassandra_contact_points: str = "127.0.0.1"
    cassandra_port: int = 9043
    cassandra_local_dc: str = "datacenter1"
    cassandra_keyspace: str = "feeltriva_conversations"
    cassandra_replication: str = "{'class': 'SimpleStrategy', 'replication_factor': 1}"
    cassandra_username: str = ""
    cassandra_password: str = ""
    cassandra_migration_username: str = ""
    cassandra_migration_password: str = ""
    llm_provider: Literal["mock", "anthropic"] = "mock"
    # The Anthropic provider (M5.1) is refused at start unless all four are set: the key, the model,
    # ALLOW_EXTERNAL_HEALTH_DATA_PROCESSING and the record of the owner's review of the provider's data terms.
    llm_model_id: str = ""
    llm_api_key: str = ""
    llm_data_terms_record: str = ""
    llm_timeout_seconds: float = 20.0
    llm_max_retries: int = 2
    # Search (M5.2). `voyage` is refused unless the key, both models, ALLOW_EXTERNAL_HEALTH_DATA_PROCESSING and the
    # record of the owner's review of Voyage's data terms are all set; a command uses it only with --online (E98).
    embedding_provider: Literal["mock", "voyage"] = "mock"
    embedding_model_id: str = ""
    embedding_api_key: str = ""
    rerank_model_id: str = ""
    embedding_data_terms_record: str = ""
    rule_bundle_path: str = ""
    # E2E1f3c2 (E171): the classifier that orders possible explanations a person's details tie; off when empty. The file
    # (outside Git) is read only when its SHA-256 is this one.
    ordering_model_path: str = ""
    ordering_model_sha256: str = ""
    allow_external_health_data_processing: bool = False
    raw_prompt_logging: bool = False

    @property
    def is_local(self) -> bool:
        return self.app_env in ("development", "test")

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.cors_allowed_origins.split(",") if o.strip()]

    @model_validator(mode="after")
    def _guard(self) -> Settings:
        if not self.is_local:
            if self.auth_mode == "mock":
                raise ValueError("mock auth is only permitted in development/test")
            if not self.session_encryption_key:
                raise ValueError("SESSION_ENCRYPTION_KEY is required outside development/test")
            if not self.learning_code_key:
                raise ValueError("LEARNING_CODE_KEY is required outside development/test")
            if self.raw_prompt_logging:
                raise ValueError("RAW_PROMPT_LOGGING must stay false outside development/test")
        if self.auth_mode == "jwt" and not self.is_local:
            if not (self.auth_issuer and self.auth_audience and self.auth_jwks_url):
                raise ValueError("AUTH_ISSUER, AUTH_AUDIENCE and AUTH_JWKS_URL are required for jwt auth")
            # The keys a token is checked with are fetched from this address. Over plain http whoever sits
            # between could hand the service keys of their own (M6.4a1a).
            if not (self.auth_issuer.startswith("https://") and self.auth_jwks_url.startswith("https://")):
                raise ValueError("AUTH_ISSUER and AUTH_JWKS_URL must be https addresses outside development/test")
        if not self.is_local and "NetworkTopologyStrategy" not in self.cassandra_replication:
            # One copy on one node is what a laptop has. Anywhere else a conversation must survive the loss
            # of a node: the keyspace names its datacentres and how many copies each keeps (C11).
            raise ValueError(
                "CASSANDRA_REPLICATION must use NetworkTopologyStrategy outside development/test, "
                "for example {'class': 'NetworkTopologyStrategy', 'dc1': 3}"
            )
        if self.conversation_store == "memory" and self.app_env != "test":
            raise ValueError("CONVERSATION_STORE=memory keeps nothing and is only permitted in tests")
        if self.ordering_model_path and len(self.ordering_model_sha256) != 64:
            raise ValueError("ORDERING_MODEL_PATH needs ORDERING_MODEL_SHA256, the file's SHA-256")
        if self.clinical_mode_enabled and not self.rule_bundle_path:
            raise ValueError("clinical mode requires RULE_BUNDLE_PATH pointing at an approved release bundle")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
