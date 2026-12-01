from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from weakref import WeakKeyDictionary

from feeltriva_clinical import ReleaseBundle, load_bundle, load_fixture_bundle
from feeltriva_inference import BundleCandidateProvider
from feeltriva_llm import MockExtractor
from feeltriva_retrieval import BundleEvidenceProvider
from sqlalchemy import text

from .auth import Authenticator
from .conversations import ConversationStore
from .conversations_cassandra import CassandraConversationStore
from .conversations_memory import MemoryConversationStore
from .conversations_sql import SqlConversationStore
from .crypto import FieldCipher
from .db import Database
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
    assessments = AssessmentService(
        db=db,
        store=conversation_store(settings, db, cipher),
        settings=settings,
        cipher=cipher,
        bundle=bundle,
        extractor=MockExtractor(),
        candidates=BundleCandidateProvider(bundle, clinical_mode=clinical),
        evidence=BundleEvidenceProvider(bundle, clinical_mode=clinical),
    )
    return Container(
        settings,
        db,
        bundle,
        assessments,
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
    """Where conversations are kept (C3): the PostgreSQL tables of M3.3 unless the settings say otherwise.
    The store in memory forgets everything when the process ends; the settings allow it in tests only."""
    if settings.conversation_store == "memory":
        return _IN_MEMORY.setdefault(db, MemoryConversationStore())
    if settings.conversation_store == "cassandra":
        if db.is_postgres and _audit_needs_a_session_row(db):
            # Without this the conversation would be changed in Cassandra and the request would then fail on
            # its audit record, every time.
            raise RuntimeError(
                "CONVERSATION_STORE=cassandra cannot be used with this PostgreSQL yet: its audit records must "
                "point at a row of its own sessions table. The migration that removes the conversation tables "
                "(step C, C9) lifts this."
            )
        where = (
            settings.cassandra_contact_points,
            settings.cassandra_port,
            settings.cassandra_keyspace,
            settings.cassandra_username,
        )
        if where not in _ON_CASSANDRA:
            _ON_CASSANDRA[where] = CassandraConversationStore.open(settings, cipher)
        return _ON_CASSANDRA[where]
    return SqlConversationStore(db)


def _audit_needs_a_session_row(db: Database) -> bool:
    """Whether PostgreSQL still ties an audit record to a row of its own `sessions` table (until C9)."""
    with db.engine.connect() as connection:
        found = connection.execute(
            text("SELECT count(*) FROM pg_constraint WHERE conrelid = 'audit_events'::regclass AND contype = 'f'")
        ).scalar_one()
    return bool(found)
