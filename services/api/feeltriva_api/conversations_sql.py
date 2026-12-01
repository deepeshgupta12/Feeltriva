"""Conversations in the PostgreSQL tables of M3.3, behind the store interface of C3.

This store exists so that the service can be moved onto the interface while the conversations stay where
they are: the same tables, the same row-level security, the same rows as before. It is removed, with the
tables, in C9, when the conversations are in Cassandra.

Each method is one transaction bound to the caller, so the database's own rules still stand behind every
query. A change is applied by one conditional `UPDATE` of the session's version: of several that arrive
together the database lets one through, and the others store nothing.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, cast

from sqlalchemy import CursorResult, delete, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session as Tx

from .conversations import (
    Change,
    Conversation,
    Earlier,
    Kept,
    Replay,
    StoredAnswer,
    StoredAssessment,
    StoredObservation,
    StoredSession,
)
from .db import Database
from .models import Assessment, IdempotencyKey, Session, SessionAnswer, SessionMessage, SessionObservation
from .service_core import aware


def _blob(value: Any) -> bytes | None:
    return bytes(value) if value is not None else None


def _session(row: Session) -> StoredSession:
    return StoredSession(
        session_id=row.session_id,
        owner_subject=row.owner_subject,
        state=row.state,
        observation_version=row.observation_version,
        consent_version=row.consent_version,
        created_at=aware(row.created_at),
        expires_at=aware(row.expires_at),
        training_consent=bool(row.training_consent),
        saved=bool(row.saved),
        title_encrypted=_blob(row.title_encrypted),
        demographics=dict(row.demographics or {}),
    )


class SqlConversationStore:
    def __init__(self, db: Database) -> None:
        self._db = db

    # ------------------------------------------------------------------ Idempotency-Key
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
        # The row is linked to its session when the request finishes, not here: at the start of a
        # conversation there is no session row yet for it to point at.
        try:
            with self._db.transaction(owner) as tx:
                record = tx.get(IdempotencyKey, (owner, key))
                if record is not None and aware(record.expires_at) <= now:
                    tx.delete(record)
                    tx.flush()
                    record = None
                if record is not None:
                    return self._earlier(record)
                tx.add(
                    IdempotencyKey(
                        owner_subject=owner,
                        key=key,
                        request_hash=request_hash,
                        operation=operation,
                        state="in_progress",
                        expires_at=expires_at,
                    )
                )
                tx.flush()
                return None
        except IntegrityError:  # a request that arrived at the same moment took the key first
            with self._db.transaction(owner) as tx:
                record = tx.get(IdempotencyKey, (owner, key))
                return self._earlier(record) if record is not None else Earlier(request_hash, None)

    @staticmethod
    def _earlier(record: IdempotencyKey) -> Earlier:
        finished = record.state == "completed" and record.encrypted_response is not None
        return Earlier(record.request_hash, _blob(record.encrypted_response) if finished else None)

    def release(self, owner: str, key: str) -> None:
        with self._db.transaction(owner) as tx:
            tx.execute(
                delete(IdempotencyKey).where(
                    IdempotencyKey.owner_subject == owner,
                    IdempotencyKey.key == key,
                    IdempotencyKey.state == "in_progress",
                )
            )

    @staticmethod
    def _keep(tx: Tx, owner: str, session_id: uuid.UUID, replay: Replay | None) -> None:
        if replay is None:
            return
        tx.execute(
            update(IdempotencyKey)
            .where(IdempotencyKey.owner_subject == owner, IdempotencyKey.key == replay.key)
            .values(
                session_id=session_id,
                response_status=200,
                encrypted_response=replay.response,
                state="completed",
                expires_at=replay.expires_at,
            )
        )

    # ------------------------------------------------------------------ conversations
    def create(self, session: StoredSession, replay: Replay) -> None:
        with self._db.transaction(session.owner_subject) as tx:
            tx.add(
                Session(
                    session_id=session.session_id,
                    owner_subject=session.owner_subject,
                    state=session.state,
                    observation_version=session.observation_version,
                    consent_version=session.consent_version,
                    training_consent=session.training_consent,
                    saved=session.saved,
                    title_encrypted=session.title_encrypted,
                    demographics=session.demographics,
                    created_at=session.created_at,
                    expires_at=session.expires_at,
                )
            )
            tx.flush()
            self._keep(tx, session.owner_subject, session.session_id, replay)

    def load(self, owner: str, session_id: uuid.UUID) -> Conversation | None:
        with self._db.transaction(owner) as tx:
            row = tx.execute(
                select(Session).where(
                    Session.session_id == session_id,
                    Session.owner_subject == owner,
                    Session.deleted_at.is_(None),
                )
            ).scalar_one_or_none()
            if row is None:
                return None
            observations = tx.execute(
                select(SessionObservation)
                .where(SessionObservation.session_id == session_id)
                .order_by(SessionObservation.observation_version, SessionObservation.created_at)
            ).scalars()
            answers = tx.execute(
                select(SessionAnswer)
                .where(SessionAnswer.session_id == session_id)
                .order_by(SessionAnswer.observation_version)
            ).scalars()
            assessments = tx.execute(
                select(Assessment).where(Assessment.session_id == session_id).order_by(Assessment.created_at)
            ).scalars()
            return Conversation(
                session=_session(row),
                observations=[
                    StoredObservation(
                        observation_id=o.observation_id,
                        feature_id=o.feature_id,
                        presence=o.presence,
                        observation_version=o.observation_version,
                        created_at=aware(o.created_at),
                        confirmed=bool(o.confirmed),
                        value=o.value,
                        modifiers=dict(o.modifiers or {}),
                        raw_phrase_encrypted=_blob(o.raw_phrase_encrypted),
                        supersedes=o.supersedes,
                        message_id=o.message_id,
                    )
                    for o in observations
                ],
                answers=[
                    StoredAnswer(
                        answer_id=a.answer_id,
                        question_id=a.question_id,
                        value=a.value,
                        observation_version=a.observation_version,
                        created_at=aware(a.created_at),
                    )
                    for a in answers
                ],
                assessments=[
                    StoredAssessment(
                        assessment_id=a.assessment_id,
                        observation_version=a.observation_version,
                        status=a.status,
                        urgency=a.urgency,
                        next_action=dict(a.next_action or {}),
                        prompt_version=a.prompt_version,
                        created_at=aware(a.created_at),
                        candidates=list(a.candidates or []),
                        unknowns=list(a.unknowns or []),
                        evidence_ids=list(a.evidence_ids or []),
                        knowledge_release_id=a.knowledge_release_id,
                        rule_bundle_id=a.rule_bundle_id,
                        model_release_id=a.model_release_id,
                    )
                    for a in assessments
                ],
            )

    def commit(
        self, session: StoredSession, expected_version: int, change: Change, replay: Replay | None = None
    ) -> bool:
        sid = session.session_id
        with self._db.transaction(session.owner_subject) as tx:
            moved = cast(
                CursorResult[Any],
                tx.execute(
                    update(Session)
                    .where(
                        Session.session_id == sid,
                        Session.owner_subject == session.owner_subject,
                        Session.deleted_at.is_(None),
                        Session.observation_version == expected_version,
                    )
                    .values(
                        state=session.state,
                        observation_version=session.observation_version,
                        demographics=session.demographics,
                        saved=session.saved,
                        title_encrypted=session.title_encrypted,
                    )
                    .execution_options(synchronize_session=False)
                ),
            )
            if moved.rowcount != 1:  # gone, or another request changed it first
                return False
            tx.add_all(
                SessionMessage(
                    message_id=m.message_id,
                    session_id=sid,
                    role=m.role,
                    encrypted_content=m.encrypted_content,
                    created_at=m.created_at,
                )
                for m in change.messages
            )
            tx.flush()
            tx.add_all(
                SessionObservation(
                    observation_id=o.observation_id,
                    session_id=sid,
                    message_id=o.message_id,
                    feature_id=o.feature_id,
                    raw_phrase_encrypted=o.raw_phrase_encrypted,
                    presence=o.presence,
                    value=o.value,
                    modifiers=o.modifiers,
                    confirmed=o.confirmed,
                    observation_version=o.observation_version,
                    supersedes=o.supersedes,
                    created_at=o.created_at,
                )
                for o in change.observations
            )
            tx.add_all(
                SessionAnswer(
                    answer_id=a.answer_id,
                    session_id=sid,
                    question_id=a.question_id,
                    value=a.value,
                    observation_version=a.observation_version,
                    created_at=a.created_at,
                )
                for a in change.answers
            )
            tx.add_all(
                Assessment(
                    assessment_id=a.assessment_id,
                    session_id=sid,
                    observation_version=a.observation_version,
                    status=a.status,
                    urgency=a.urgency,
                    candidates=a.candidates,
                    unknowns=a.unknowns,
                    evidence_ids=a.evidence_ids,
                    model_release_id=a.model_release_id,
                    knowledge_release_id=a.knowledge_release_id,
                    rule_bundle_id=a.rule_bundle_id,
                    prompt_version=a.prompt_version,
                    next_action=a.next_action,
                    created_at=a.created_at,
                )
                for a in change.assessments
            )
            tx.flush()
            self._keep(tx, session.owner_subject, sid, replay)
            return True

    def delete(self, owner: str, session_id: uuid.UUID, replay: Replay, now: datetime) -> bool:
        with self._db.transaction(owner) as tx:
            row = tx.execute(
                select(Session)
                .where(
                    Session.session_id == session_id,
                    Session.owner_subject == owner,
                    Session.deleted_at.is_(None),
                )
                .with_for_update()
            ).scalar_one_or_none()
            if row is None:
                return False
            for model in (SessionAnswer, Assessment, SessionObservation, SessionMessage):
                tx.execute(delete(model).where(model.session_id == session_id))
            # Earlier replay records hold encrypted health content. This request's own record is kept: it
            # will hold the receipt and nothing else.
            tx.execute(
                delete(IdempotencyKey).where(IdempotencyKey.session_id == session_id, IdempotencyKey.key != replay.key)
            )
            row.demographics = {}
            row.title_encrypted = None
            row.saved = False
            row.state = "closed"
            row.deleted_at = now
            tx.flush()
            self._keep(tx, owner, session_id, replay)
            return True

    def kept(self, owner: str, limit: int) -> list[Kept]:
        with self._db.transaction(owner) as tx:
            rows = list(
                tx.execute(
                    select(Session)
                    .where(Session.owner_subject == owner, Session.saved.is_(True), Session.deleted_at.is_(None))
                    .order_by(Session.created_at.desc(), Session.session_id)
                    .limit(limit)
                ).scalars()
            )
            versions = {row.session_id: row.observation_version for row in rows}
            assessed = {
                session_id
                for session_id, version in tx.execute(
                    select(Assessment.session_id, Assessment.observation_version).where(
                        Assessment.session_id.in_(list(versions))
                    )
                )
                if versions[session_id] == version
            }
            return [Kept(_session(row), row.session_id in assessed) for row in rows]
