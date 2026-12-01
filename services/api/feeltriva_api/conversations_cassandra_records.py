"""What a record of a conversation looks like before it is encrypted for Cassandra, and back (C4 to C7).

Kept apart from `conversations_cassandra` so that neither file grows past what the code index reads. Nothing
here touches the node or the key: a body is a plain mapping, and the store encrypts it whole.
"""

from __future__ import annotations

import base64
import uuid
from datetime import datetime
from typing import Any

from .conversations import (
    Conversation,
    StoredAnswer,
    StoredAssessment,
    StoredMessage,
    StoredObservation,
)


def b64(value: bytes | None) -> str | None:
    return base64.b64encode(bytes(value)).decode() if value is not None else None


def raw(value: str | None) -> bytes | None:
    return base64.b64decode(value) if value is not None else None


def _id(value: str | None) -> uuid.UUID | None:
    return uuid.UUID(value) if value is not None else None


def message_body(m: StoredMessage) -> dict[str, Any]:
    return {
        "message_id": str(m.message_id),
        "role": m.role,
        "content": b64(m.encrypted_content),
        "created_at": m.created_at.isoformat(),
    }


def observation_body(o: StoredObservation) -> dict[str, Any]:
    return {
        "observation_id": str(o.observation_id),
        "feature_id": o.feature_id,
        "presence": o.presence,
        "observation_version": o.observation_version,
        "created_at": o.created_at.isoformat(),
        "confirmed": o.confirmed,
        "value": o.value,
        "modifiers": o.modifiers,
        "raw_phrase": b64(o.raw_phrase_encrypted),
        "supersedes": str(o.supersedes) if o.supersedes else None,
        "message_id": str(o.message_id) if o.message_id else None,
        "rule_bundle_id": o.rule_bundle_id,
    }


def answer_body(a: StoredAnswer) -> dict[str, Any]:
    return {
        "answer_id": str(a.answer_id),
        "question_id": a.question_id,
        "value": a.value,
        "observation_version": a.observation_version,
        "created_at": a.created_at.isoformat(),
        "rule_bundle_id": a.rule_bundle_id,
    }


def assessment_body(s: StoredAssessment) -> dict[str, Any]:
    return {
        "assessment_id": str(s.assessment_id),
        "observation_version": s.observation_version,
        "status": s.status,
        "urgency": s.urgency,
        "next_action": s.next_action,
        "prompt_version": s.prompt_version,
        "created_at": s.created_at.isoformat(),
        "candidates": s.candidates,
        "unknowns": s.unknowns,
        "evidence_ids": s.evidence_ids,
        "knowledge_release_id": s.knowledge_release_id,
        "rule_bundle_id": s.rule_bundle_id,
        "model_release_id": s.model_release_id,
    }


def message_of(body: dict[str, Any]) -> StoredMessage:
    return StoredMessage(
        message_id=uuid.UUID(body["message_id"]),
        role=body["role"],
        encrypted_content=raw(body["content"]) or b"",
        created_at=datetime.fromisoformat(body["created_at"]),
    )


def into(conversation: Conversation, record_type: str, body: dict[str, Any]) -> None:
    """Add one record, read back from its body, to the conversation it belongs to."""
    at = datetime.fromisoformat(body["created_at"])
    if record_type == "observation":
        conversation.observations.append(
            StoredObservation(
                observation_id=uuid.UUID(body["observation_id"]),
                feature_id=body["feature_id"],
                presence=body["presence"],
                observation_version=body["observation_version"],
                created_at=at,
                confirmed=bool(body["confirmed"]),
                value=body["value"],
                modifiers=body["modifiers"] or {},
                raw_phrase_encrypted=raw(body["raw_phrase"]),
                supersedes=_id(body["supersedes"]),
                message_id=_id(body["message_id"]),
                rule_bundle_id=body.get("rule_bundle_id"),  # records written before C12 name none
            )
        )
    elif record_type == "answer":
        conversation.answers.append(
            StoredAnswer(
                answer_id=uuid.UUID(body["answer_id"]),
                question_id=body["question_id"],
                value=body["value"],
                observation_version=body["observation_version"],
                created_at=at,
                rule_bundle_id=body.get("rule_bundle_id"),
            )
        )
    elif record_type == "assessment":
        conversation.assessments.append(
            StoredAssessment(
                assessment_id=uuid.UUID(body["assessment_id"]),
                observation_version=body["observation_version"],
                status=body["status"],
                urgency=body["urgency"],
                next_action=body["next_action"] or {},
                prompt_version=body["prompt_version"],
                created_at=at,
                candidates=body["candidates"] or [],
                unknowns=body["unknowns"] or [],
                evidence_ids=body["evidence_ids"] or [],
                knowledge_release_id=body["knowledge_release_id"],
                rule_bundle_id=body["rule_bundle_id"],
                model_release_id=body["model_release_id"],
            )
        )
