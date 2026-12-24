from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import cast
from weakref import WeakKeyDictionary

from feeltriva_clinical import ReleaseBundle, load_bundle, load_fixture_bundle
from feeltriva_clinical.engine import standing_groups
from feeltriva_inference import BundleCandidateProvider
from feeltriva_llm import Explainer, Extractor, MockExtractor
from feeltriva_retrieval import BundleEvidenceProvider

from .auth import Authenticator
from .conversations import ConversationStore
from .conversations_cassandra import CassandraConversationStore
from .conversations_memory import MemoryConversationStore
from .crypto import FieldCipher
from .db import Database
from .ordering_model import OrderingModel
from .rate_limit import RateLimiter
from .review import KnowledgeService, ReviewService
from .service import AssessmentService
from .settings import Settings


@dataclass
class Container:
    settings: Settings
    db: Database
    bundle: ReleaseBundle
    assessments: AssessmentService
    conversations: ConversationStore
    review: ReviewService
    knowledge: KnowledgeService
    authenticator: Authenticator
    limiter: RateLimiter


def load_release(settings: Settings) -> ReleaseBundle:
    """Fixture bundle unless clinical mode is on; clinical mode only loads a fully approved,
    non-synthetic bundle and refuses to start otherwise."""
    if not settings.clinical_mode_enabled:
        return load_fixture_bundle()
    if settings.llm_provider == "mock":
        raise RuntimeError("clinical mode cannot run with the mock extraction provider")
    return load_bundle(Path(settings.rule_bundle_path), clinical_mode=True)


def build_container(settings: Settings, db: Database | None = None) -> Container:
    if not settings.database_url and db is None:
        raise RuntimeError("DATABASE_URL is required")
    db = db or Database(settings.database_url)
    bundle = load_release(settings)
    clinical = settings.clinical_mode_enabled
    if clinical:
        # Clinical mode serves only what was published: the rules loaded must be the current release (M2.5b).
        # ... and the whole bundle must be what the current releases give (M2.5f).
        from .releases import verify_published
        from .serving_bundle import verify_serving

        verify_published(db, bundle)
        verify_serving(db, bundle)
    cipher = FieldCipher(settings)
    conversations = conversation_store(settings, db, cipher)
    extractor = build_extractor(settings)
    assessments = AssessmentService(
        db=db,
        store=conversations,
        settings=settings,
        cipher=cipher,
        bundle=bundle,
        extractor=extractor,
        # Milestone 4B: concepts shown in the same words count once towards a condition.
        candidates=BundleCandidateProvider(bundle, clinical_mode=clinical, alike=standing_groups(bundle)),
        evidence=BundleEvidenceProvider(bundle, clinical_mode=clinical),
        # The Anthropic provider also writes explanations (M5.3); the mock writes none.
        explainer=cast(Explainer, extractor) if settings.llm_provider == "anthropic" else None,
        ordering=ordering_model(settings, db),
    )
    return Container(
        settings,
        db,
        bundle,
        assessments,
        conversations,
        ReviewService(db),
        KnowledgeService(db),
        Authenticator(settings),
        RateLimiter(settings.rate_limit_requests, settings.rate_limit_window_seconds),
    )


# The store in memory belongs to the database object it was asked for with, so that two services built over
# one database see the same conversations, as they would with a real store.
_IN_MEMORY: WeakKeyDictionary[Database, MemoryConversationStore] = WeakKeyDictionary()


# One connection to a Cassandra keyspace for the whole process, whoever asks for it. The driver closes it when
# the process ends.
_ON_CASSANDRA: dict[tuple[str, int, str, str], CassandraConversationStore] = {}


def conversation_store(settings: Settings, db: Database, cipher: FieldCipher) -> ConversationStore:
    """Where conversations are kept: Cassandra (step C). The store in memory forgets everything when the
    process ends; the settings allow it in tests only.

    The connection to Cassandra is made when a conversation is first read or written, not here: a command that
    only works on PostgreSQL (the review commands, the set-up of the database) does not need the node."""
    if settings.conversation_store == "memory":
        return _IN_MEMORY.setdefault(db, MemoryConversationStore())
    where = (
        settings.cassandra_contact_points,
        settings.cassandra_port,
        settings.cassandra_keyspace,
        settings.cassandra_username,
    )
    if where not in _ON_CASSANDRA:
        _ON_CASSANDRA[where] = CassandraConversationStore.later(settings, cipher)
    return _ON_CASSANDRA[where]


def build_extractor(settings: Settings) -> Extractor:
    """The mock unless the Anthropic provider is chosen; chosen but not allowed, the service does not start (M5.1)."""
    if settings.llm_provider == "mock":
        return MockExtractor()
    from feeltriva_llm.anthropic_provider import AnthropicProvider, ProviderConfig

    config = ProviderConfig(
        api_key=settings.llm_api_key,
        model=settings.llm_model_id,
        allow_external_health_data=settings.allow_external_health_data_processing,
        data_terms_record=settings.llm_data_terms_record,
        timeout_seconds=settings.llm_timeout_seconds,
        max_retries=settings.llm_max_retries,
    )
    return AnthropicProvider(config)  # raises ProviderNotAllowed (a RuntimeError) when a setting is missing


def ordering_model(settings: Settings, db: Database) -> OrderingModel | None:
    """E2E1f3c2 (E171): the classifier that orders possible explanations a person's details tie, when one is named;
    its labels are resolved through the current mapping release. A file that does not check stops the service."""
    if not settings.ordering_model_path:
        return None
    from . import publishing
    from .models import PublishedMapping
    from .ordering_model import load

    with db.transaction(None) as tx:
        mapping = publishing.current(tx, PublishedMapping)
        if mapping is None:
            raise RuntimeError("ORDERING_MODEL_PATH needs a current mapping release to resolve the model's labels")
        content = mapping.content
    return load(settings.ordering_model_path, settings.ordering_model_sha256, content)
