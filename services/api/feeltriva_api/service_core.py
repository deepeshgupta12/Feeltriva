"""Shared machinery of the assessment service: construction, idempotent execution, owner-scoped
session loading, observation versions and audit.

Since C3 a conversation is read and written through `conversations.ConversationStore` only: the service
loads a conversation, decides, and commits one change. Which database keeps it is the store's matter. The
audit record stays in PostgreSQL and holds no content."""

from __future__ import annotations

import hashlib
import json
import logging
import uuid
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any, cast

from feeltriva_clinical import (
    Facts,
    ReleaseBundle,
    answer_in_words,
    referenced_features,
    screen,
)
from feeltriva_inference import CandidateProvider
from feeltriva_llm import Explainer, Extractor, VocabularyTerm
from feeltriva_retrieval import EvidenceProvider

from . import schemas as sc
from .alike import with_twins
from .auth import Principal
from .conversations import (
    Change,
    Conversation,
    ConversationStore,
    Replay,
    StoredObservation,
    StoredSession,
)
from .crypto import FieldCipher
from .db import Database
from .description_checks import withdraw
from .errors import ApiError, not_found, stale_version
from .learning import code_of, learning_key
from .models import AuditEvent, LearningEvent
from .ordering_model import OrderingModel
from .scope import fields, with_scope
from .settings import Settings

log = logging.getLogger(__name__)
REASSESS_STATES = {"result_ready", "insufficient_information", "system_unavailable", "assessing"}
CONTEXT = "clinically_relevant_context"  # the part of a session's demographics that holds context answers
# What is known about a symptom beside its presence: kept with the observation, returned as given (M3.12).
ATTRIBUTES = ("location", "pattern", "triggers", "relieving_factors")
PAUSED_STATES = {"urgent_handoff", "out_of_scope", "closed"}
# How long an Idempotency-Key is held for a request that has not finished. A request takes milliseconds; one
# that died without giving its key back stops blocking its own retry after this.
HOLD = timedelta(minutes=2)


def aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=UTC)


class ProviderFailure(Exception):
    pass


class ServiceCore:
    def __init__(
        self,
        *,
        db: Database,
        store: ConversationStore,
        settings: Settings,
        cipher: FieldCipher,
        bundle: ReleaseBundle,
        extractor: Extractor,
        candidates: CandidateProvider,
        evidence: EvidenceProvider,
        clock: Callable[[], datetime] | None = None,
        explainer: Explainer | None = None,
        ordering: OrderingModel | None = None,
    ) -> None:
        self._db, self._settings, self._cipher = db, settings, cipher
        # The intended use's exclusions (E196), which name no symptom; and each urgency sign also met by a concept shown in
        # the same words (E200).
        self._bundle = with_twins(with_scope(bundle))
        self._store = store
        self._extractor, self._candidates, self._evidence = extractor, candidates, evidence
        self._now = clock or (lambda: datetime.now(UTC))
        self._explainer = explainer  # M5.3: writes the explanation of a possible explanation; None with the mock
        self._ordering = ordering  # E2E1f3c2 (E171): orders possible explanations the person's details tie; or None
        self._vocabulary = [VocabularyTerm(f.feature_id, tuple(f.aliases)) for f in bundle.features]
        # BUG-058 (E2E1g1): the word matcher also reads, in the everyday words the app shows, the details an urgency
        # rule names; only those, so that nothing else a message says changes.
        signs = {feature for rule in self._bundle.rules for feature in referenced_features(rule.condition_ast)}
        self._matcher_vocabulary = [
            VocabularyTerm(f.feature_id, tuple(dict.fromkeys([*f.aliases, f.preferred_name])))
            if f.feature_id in signs
            else term
            for f, term in zip(bundle.features, self._vocabulary, strict=True)
        ]

    # ------------------------------------------------------------------ helpers
    def _idempotent(
        self,
        principal: Principal,
        key: str,
        operation: str,
        session_id: uuid.UUID | None,
        payload: Any,
        fn: Callable[[uuid.UUID, Callable[[dict[str, Any]], Replay]], dict[str, Any]],
    ) -> dict[str, Any]:
        """Run a request once for its Idempotency-Key. `fn` is given the conversation the request is about
        (for a start, the number of the one it will create) and `seal`, which turns the answer into the record
        a retry is answered from; `fn` hands that record to the store together with its change, so that the
        two are stored together or not at all."""
        if not isinstance(key, str) or not 1 <= len(key) <= 128:
            raise ApiError(400, "invalid_idempotency_key", "Idempotency-Key must be 1 to 128 characters.")
        request_hash = hashlib.sha256(
            json.dumps([operation, str(session_id), payload], sort_keys=True, default=str).encode()
        ).hexdigest()
        owner, now, about = principal.subject, self._now(), session_id or uuid.uuid4()
        kept_until = now + timedelta(minutes=self._settings.idempotency_ttl_minutes)
        earlier = self._store.reserve(owner, key, request_hash, operation, about, now, now + HOLD)
        if earlier is not None:
            if earlier.request_hash != request_hash:
                raise ApiError(
                    409,
                    "idempotency_key_conflict",
                    "This Idempotency-Key was already used for a different request.",
                )
            if earlier.response is not None:
                body = cast(dict[str, Any], json.loads(self._cipher.decrypt(earlier.response)))
                # The owner's audit of 006e065: an assessment answered again shows only what is served now.
                return self._as_served_now(body) if operation == "assess_session" else body
            raise ApiError(409, "request_in_progress", "This request is still being processed.", retryable=True)
        try:
            return fn(about, lambda body: Replay(key, self._cipher.encrypt(json.dumps(body)), kept_until))
        except BaseException:
            # Nothing was stored for this request: the key is given back so that it can be sent again.
            self._store.release(owner, key)
            raise

    def _load(
        self,
        principal: Principal,
        session_id: uuid.UUID,
        *,
        allow_expired: bool = False,
        reading: bool = False,
    ) -> Conversation:
        conversation = self._store.load(principal.subject, session_id)
        if conversation is None:
            raise not_found()
        session = conversation.session
        if not allow_expired and aware(session.expires_at) <= self._now():
            # A conversation the person chose to keep can still be read after it has ended (M3.10). It cannot
            # be changed: only an operation that reads says `reading`.
            if not (reading and session.saved):
                raise ApiError(403, "session_expired", "This session has ended. Start a new symptom check.")
        return conversation

    def _commit(
        self, session: StoredSession, expected: int, change: Change | None = None, replay: Replay | None = None
    ) -> None:
        """Store what a request changed, if the conversation is still at the version the request read."""
        if not self._store.commit(session, expected, change or Change(), replay):
            raise stale_version(expected + 1)  # lost a race with another tab / MCP client

    def _facts(self, current: list[StoredObservation], demographics: dict[str, Any], *, confirmed_only: bool) -> Facts:
        presence = {
            # An item the word matcher found stated as present counts as present until the person confirms or
            # corrects it (M5.4, E149); the person's own record carries no such mark, so their word wins.
            o.feature_id: "present" if (o.modifiers or {}).get("matcher") == "present" else o.presence
            for o in current
            if o.feature_id and (o.confirmed or not confirmed_only)
        }
        # What the person answered about clinically relevant context (M3.9), for the context questions of the rule
        # set only. It is kept apart from what they report, and the self-described gender is never read: nothing
        # about a person is concluded from it.
        context = (demographics or {}).get(CONTEXT) or {}
        for question in self._bundle.questions:
            entry = context.get(question.feature_id) if question.stores == "context" else None
            if isinstance(entry, dict) and entry.get("presence") in ("present", "absent", "uncertain"):
                presence[question.feature_id] = entry["presence"]
        return Facts(
            presence,
            {"demographics.age_years": (demographics or {}).get("age_years"), **fields(demographics or {})},
            same_expression(current),
        )

    def _record(self, o: StoredObservation, unshown: frozenset[str] = frozenset()) -> sc.ObservationRecord:
        mods = o.modifiers or {}
        item = self._bundle.feature(o.feature_id) if o.feature_id else None
        return sc.ObservationRecord(
            feature_id=o.feature_id,
            presence=cast(sc.PresenceT, o.presence),
            value=o.value,
            onset=mods.get("onset"),
            duration=mods.get("duration"),
            severity=mods.get("severity"),
            **{name: mods.get(name) for name in ATTRIBUTES},
            display_name=item.preferred_name if item else None,
            value_label=self._in_words(o),
            said_when=None if "said_when" in unshown else mods.get("said_when"),
            said_how=None if "said_how" in unshown else mods.get("said_how"),
            confirmed=o.confirmed,
            supersedes=o.supersedes,
            observation_id=o.observation_id,
            observation_version=o.observation_version,
            raw_phrase=self._cipher.decrypt(o.raw_phrase_encrypted) if o.raw_phrase_encrypted else None,
        )

    def _in_words(self, o: StoredObservation) -> str | None:
        """The stored answer of an observation as a person reads it: the words of the option that was chosen, a
        number with its unit, a date written out. None when there is nothing to say, and never a stored internal
        value (M3.12; the same words the summary uses)."""
        asked: list[dict[str, Any] | None] = [
            q.answer_schema for q in self._bundle.questions if q.feature_id == o.feature_id
        ] or [None]
        return next((said for said in (answer_in_words(schema, o.value) for schema in asked) if said), None)

    def _session_out(self, session: StoredSession, current: list[StoredObservation]) -> dict[str, Any]:
        demographics = sc.Demographics(**session.demographics) if session.demographics else None
        unshown = overshadowed(current)
        return sc.dump(
            sc.SessionOut(
                session_id=session.session_id,
                observation_version=session.observation_version,
                state=session.state,
                expires_at=aware(session.expires_at),
                observations=[self._record(o, unshown.get(o.observation_id, frozenset())) for o in current],
                demographics=demographics,
                # What the person agreed to when the session was started, and when (M3.16).
                consent_version=session.consent_version,
                consent_accepted_at=aware(session.created_at) if session.created_at else None,
                training_consent=bool(session.training_consent),
                # Whether it is kept in the person's list, and the title they gave it (M3.10).
                saved=bool(session.saved),
                title=self._title(session),
            )
        )

    def _state_after_change(self, previous: str, facts: Facts) -> str:
        screening = screen(self._bundle, facts)
        if screening.escalation:
            return "urgent_handoff"
        if screening.scope_exclusion:
            return "out_of_scope"
        return "assessing" if previous in REASSESS_STATES else "clarifying"

    def _audit(self, principal: Principal, session_id: uuid.UUID | None, event: str, **meta: Any) -> None:
        # Metadata is counts/versions/identifiers only. Never symptom text.
        # Written after the conversation's change is stored, in a transaction of its own: the record of what
        # was done is in PostgreSQL whichever database keeps the conversation.
        with self._db.transaction(principal.subject) as tx:
            tx.add(
                AuditEvent(
                    event_id=uuid.uuid4(),
                    session_id=session_id,
                    actor_subject=principal.subject,
                    event_type=event,
                    redacted_metadata=meta,
                )
            )

    def _title(self, session: StoredSession) -> str | None:
        """The title the person gave a conversation, or none. It is their own text and is stored encrypted."""
        return self._cipher.decrypt(session.title_encrypted) if session.title_encrypted else None

    def _follow_ups_asked(self, conversation: Conversation) -> int:
        """How many follow-ups that narrow the possible explanations were answered in this conversation (E154)."""
        return sum(1 for a in conversation.answers if (q := self._bundle.question(a.question_id)) and q.narrows)

    def _learn(self, session: StoredSession, kind: str, payload: dict[str, Any]) -> None:
        """L1b (E156): copy what happened into the learning copy, for a conversation with training consent only. The
        copy names neither the person nor the conversation and stays when the conversation is deleted."""
        if not session.training_consent or self._excluded(session):
            return  # E197: a conversation the intended use excludes adds nothing to the learning copy
        with self._db.transaction(None) as tx:
            tx.add(
                LearningEvent(
                    event_id=uuid.uuid4(),
                    conversation_code=code_of(session.session_id, learning_key(self._settings)),
                    kind=kind,
                    payload=payload,
                    consent_version=session.consent_version,
                    rule_bundle_id=self._bundle.bundle_id,
                )
            )

    def _excluded(self, session: StoredSession) -> bool:
        """Whether the intended use excludes the person, from the context they gave (E196, E197)."""
        return (
            screen(self._bundle, self._facts([], session.demographics, confirmed_only=False)).scope_exclusion
            is not None
        )

    def _as_served_now(self, body: dict[str, Any]) -> dict[str, Any]:
        """A stored result with the current withdrawal decisions applied (`withdraw`); the stored copy is unchanged."""
        cited = {e for c in body.get("candidates") or [] for e in [*(c.get("evidence_ids") or []),
                                                                    c.get("description_evidence_id")] if e}  # fmt: skip
        return withdraw(body, self._evidence.get_many(sorted(cited)))


def same_expression(current: list[StoredObservation]) -> dict[str, str]:
    """The owner's audit of 2026-12-24: each present concept read from words lying inside another present concept's words in
    the same message, mapped to the concept with the longest such words ("abdominal pain" inside "burning abdominal pain").
    For counting evidence once; nothing is merged and screening is not affected."""
    spans: list[tuple[str, Any, int, int]] = []
    for o in current:
        span = (o.modifiers or {}).get("span")
        if o.feature_id and o.presence == "present" and o.message_id and isinstance(span, list) and len(span) == 2:
            spans.append((o.feature_id, o.message_id, int(span[0]), int(span[1])))
    out: dict[str, str] = {}
    for feature, message, start, end in spans:
        around = [(e - s, f) for f, m, s, e in spans
                  if f != feature and m == message and s <= start and end <= e and (e - s) > (end - start)]  # fmt: skip
        if around:
            out[feature] = max(around)[1]
    return out


def overshadowed(current: list[StoredObservation]) -> dict[Any, frozenset[str]]:
    """The owner's audit of 2026-12-28: the words read for a concept ("for three days", "worse after eating") that are not
    shown because another concept read from overlapping words of the same message now states that explicitly (a duration
    or onset, a severity or an attribute the person gave). By observation; the words stay stored, nothing is copied from
    one concept to another and nothing is merged. Concepts from words that do not overlap keep their own."""

    def where(o: StoredObservation) -> tuple[Any, int, int] | None:
        span = (o.modifiers or {}).get("span")
        ok = o.message_id and isinstance(span, list) and len(span) == 2
        return (o.message_id, int(span[0]), int(span[1])) if ok and span else None

    out: dict[Any, frozenset[str]] = {}
    for o in current:
        here = where(o)
        hidden: set[str] = set()
        for other in current:
            there = where(other) if other is not o and other.presence == "present" else None
            if here is None or there is None or there[0] != here[0] or not (there[1] < here[2] and here[1] < there[2]):
                continue
            mods = other.modifiers or {}
            if mods.get("onset") or mods.get("duration"):
                hidden.add("said_when")
            if any(mods.get(name) for name in ("severity", *ATTRIBUTES)):
                hidden.add("said_how")
        if hidden:
            out[o.observation_id] = frozenset(hidden)
    return out
