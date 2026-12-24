"""Where a conversation is kept (step C, sub-step C3).

The assessment service does not know which database holds a conversation. It works through the
`ConversationStore` written down here: it loads a whole conversation, decides what changes, and hands the
change back in one piece. A store applies that change entirely or not at all, and only when the conversation
is still at the version the service read it at.

Three things follow from that shape, and they are what a store has to keep:

1. One conversation is one unit. A change never spans two conversations, so a store that can only change one
   partition at a time (Cassandra) can apply it whole.
2. The caller is part of every address. No method finds a conversation without the caller's name, so a
   conversation of someone else is simply not there.
3. The answer of a request is kept with the change it made (`Replay`). A request sent twice finds its first
   answer; a change and its answer are never stored one without the other.

Stores: `conversations_cassandra` (the service) and `conversations_memory` (tests). Until C9 there was a third,
over the PostgreSQL tables of M3.3; those tables are gone.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Protocol


@dataclass
class StoredSession:
    """The head of a conversation: who it belongs to, where it stands, what the person agreed to."""

    session_id: uuid.UUID
    owner_subject: str
    state: str
    observation_version: int
    consent_version: str
    created_at: datetime  # the time of the agreement
    expires_at: datetime
    training_consent: bool = False
    saved: bool = False
    title_encrypted: bytes | None = None
    demographics: dict[str, Any] = field(default_factory=dict)


@dataclass
class StoredMessage:
    """What the person wrote, or what they were asked. The content is encrypted before it reaches a store."""

    message_id: uuid.UUID
    role: str
    encrypted_content: bytes
    created_at: datetime


@dataclass
class StoredObservation:
    observation_id: uuid.UUID
    feature_id: str | None
    presence: str
    observation_version: int
    created_at: datetime
    confirmed: bool = False
    value: Any = None
    modifiers: dict[str, Any] = field(default_factory=dict)
    raw_phrase_encrypted: bytes | None = None
    supersedes: uuid.UUID | None = None  # the observation this one corrects
    message_id: uuid.UUID | None = None
    # The rule set in force when it was written: the item named above is an item of that rule set (C12).
    rule_bundle_id: str | None = None


@dataclass
class StoredAnswer:
    answer_id: uuid.UUID
    question_id: str
    value: Any
    observation_version: int
    created_at: datetime
    # The rule set in force when it was given: the question named above is a question of that rule set (C12).
    rule_bundle_id: str | None = None


@dataclass
class StoredAssessment:
    assessment_id: uuid.UUID
    observation_version: int
    status: str
    urgency: str
    next_action: dict[str, Any]
    prompt_version: str
    created_at: datetime
    candidates: list[Any] = field(default_factory=list)
    unknowns: list[Any] = field(default_factory=list)
    evidence_ids: list[Any] = field(default_factory=list)
    # The releases it was made under. A conversation names them; it never copies what they contain.
    knowledge_release_id: str | None = None
    rule_bundle_id: str | None = None
    model_release_id: str | None = None


@dataclass
class Conversation:
    """One conversation as a store gives it: the head and everything recorded in it, except the transcript,
    which no operation reads back."""

    session: StoredSession
    observations: list[StoredObservation] = field(default_factory=list)
    answers: list[StoredAnswer] = field(default_factory=list)
    assessments: list[StoredAssessment] = field(default_factory=list)

    def current(self) -> list[StoredObservation]:
        """The observations that stand: every one that no later one corrects, in the order they were made."""
        rows = sorted(self.observations, key=lambda o: (o.observation_version, o.created_at))
        superseded = {o.supersedes for o in rows if o.supersedes is not None}
        return [o for o in rows if o.observation_id not in superseded]

    def assessment_for(self, version: int) -> StoredAssessment | None:
        """The latest assessment made for the details at this version, if there is one."""
        made = [a for a in self.assessments if a.observation_version == version]
        return max(made, key=lambda a: a.created_at) if made else None

    def latest_assessment(self) -> StoredAssessment | None:
        if not self.assessments:
            return None
        return max(self.assessments, key=lambda a: (a.observation_version, a.created_at))


def references(conversation: Conversation) -> Iterator[tuple[str, str]]:
    """What a conversation names of the data in PostgreSQL, as (kind, identifier): items, questions,
    conditions, and the rule sets and knowledge releases its records were written under. A conversation holds
    these by identifier only; it never copies what they mean (C12). Nothing of what was said is among them."""
    for o in conversation.observations:
        if o.feature_id:
            yield "feature", o.feature_id
        if o.rule_bundle_id:
            yield "rule_bundle", o.rule_bundle_id
    for a in conversation.answers:
        yield "question", a.question_id
        if a.rule_bundle_id:
            yield "rule_bundle", a.rule_bundle_id
    for s in conversation.assessments:
        for candidate in s.candidates:
            if isinstance(candidate, dict) and candidate.get("disease_id"):
                yield "disease", str(candidate["disease_id"])
        if s.rule_bundle_id:
            yield "rule_bundle", s.rule_bundle_id
        if s.knowledge_release_id:
            yield "knowledge_release", s.knowledge_release_id


@dataclass
class Change:
    """What one request adds to a conversation. Records are only ever added; a correction is a new observation
    that names the one it corrects."""

    messages: list[StoredMessage] = field(default_factory=list)
    observations: list[StoredObservation] = field(default_factory=list)
    answers: list[StoredAnswer] = field(default_factory=list)
    assessments: list[StoredAssessment] = field(default_factory=list)


@dataclass(frozen=True)
class Replay:
    """The answer of a request, encrypted, kept under the request's Idempotency-Key for a retry until
    `expires_at`."""

    key: str
    response: bytes
    expires_at: datetime


@dataclass(frozen=True)
class Earlier:
    """An earlier use of an Idempotency-Key by the same caller. `response` is None while that request has
    not finished."""

    request_hash: str
    response: bytes | None


@dataclass(frozen=True)
class Kept:
    """A conversation in a person's list, and whether a result exists for its details as they stand."""

    session: StoredSession
    assessed: bool


class ConversationStore(Protocol):
    def reserve(
        self,
        owner: str,
        key: str,
        request_hash: str,
        operation: str,
        session_id: uuid.UUID,
        now: datetime,
        expires_at: datetime,
    ) -> Earlier | None:
        """Take an Idempotency-Key for one request of this caller. None: the key is now held for this request.
        Otherwise the earlier use of it, which the service compares and answers from. Of several requests that
        arrive together with one key, exactly one is given None. A use that has expired counts as none.
        `expires_at` is how long the key is held for a request that has not finished: short, so that a request
        that died does not block its own retry. A request that finishes says in its `Replay` how long its
        answer is kept.
        `session_id` is the conversation the request is about; for a start, the one it will create."""
        ...

    def release(self, owner: str, key: str) -> None:
        """Give a held key back because the request failed, so that it can be sent again. A key whose request
        finished is left alone."""
        ...

    def create(self, session: StoredSession, replay: Replay) -> None:
        """Store a new conversation and the answer of the request that started it."""
        ...

    def load(self, owner: str, session_id: uuid.UUID) -> Conversation | None:
        """The conversation, or None when this caller has none with that number: never started, deleted, or
        someone else's. The three are not told apart."""
        ...

    def transcript(self, owner: str, session_id: uuid.UUID) -> list[StoredMessage]:
        """The conversation's messages, oldest first (BUG-089, E197: a message read by words only is read again)."""
        ...

    def commit(
        self, session: StoredSession, expected_version: int, change: Change, replay: Replay | None = None
    ) -> bool:
        """Store the head as given, add the records of `change`, and keep `replay`, all together, if the
        conversation still exists and still has `expected_version`. False, with nothing stored, if not."""
        ...

    def delete(self, owner: str, session_id: uuid.UUID, replay: Replay, now: datetime) -> bool:
        """Remove everything the conversation holds, the answers kept for retries of earlier requests
        included, and keep only `replay`: the receipt of this deletion. False when there was nothing to
        delete."""
        ...

    def kept(self, owner: str, limit: int, saved_only: bool = True) -> list[Kept]:
        """The conversations this caller chose to keep, newest first; with `saved_only` False, every conversation of
        this caller, so that the person can delete them (BUG-080)."""
        ...

    def conversations_of(self, owner: str) -> list[uuid.UUID]:
        """The number of every conversation of this caller, however many there are (the owner's audit of 2026-12-24:
        deleting them all must not stop at a list's or a scan's length). A number may name one already gone."""
        ...

    def ready(self) -> bool:
        """Whether the store can be reached now. Asked by the service's readiness check; it never raises."""
        ...

    def references(self) -> Iterator[tuple[str, str]]:
        """What all conversations name of the data in PostgreSQL, as (kind, identifier), once per record that
        names it: for the check that those things still exist (C12). The one operation that is not about one
        caller. It gives out identifiers of reference data only: not whose a conversation is, not which
        conversation, nothing that was said."""
        ...
