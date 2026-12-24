"""Saved history (M3.10): the conversations a person chose to keep, listed for them, renamed, or taken out of
the list.

A conversation is in the list only when the person chose that, at its start or later. The list holds no health
content: a title the person gave, when the conversation started, its state, whether it has ended, and whether
it reached a result. A past result is not shown as a fact about the person (handoff, `docs/06` section 10), so
no condition is named here.
"""

from __future__ import annotations

import json
import uuid
from datetime import timedelta
from typing import Any

from feeltriva_clinical import answer_in_words

from . import schemas as sc
from .auth import Principal
from .conversations import Change, Replay
from .errors import ApiError, stale_version
from .service_core import ServiceCore, aware

# The most conversations one answer lists. Conversations are deleted after 30 days, which bounds the list.
LIMIT = 100
# How often a change of the title or of the list is tried again when the conversation moved meanwhile.
ATTEMPTS = 3


class HistoryOperations(ServiceCore):
    def list_sessions(self, principal: Principal, include_unsaved: bool = False) -> dict[str, Any]:
        """The caller's kept conversations, newest first. Another caller's are never among them. With
        `include_unsaved`, every conversation of the caller, so that each can be deleted (BUG-080)."""
        principal.require_scope("assessment:read")
        now = self._now()
        return sc.dump(
            sc.SessionList(
                sessions=[
                    sc.SessionListItem(
                        session_id=kept.session.session_id,
                        title=self._title(kept.session),
                        started_at=aware(kept.session.created_at),
                        state=kept.session.state,
                        ended=aware(kept.session.expires_at) <= now,
                        # A conversation has a result when an assessment was made for its details as they
                        # stand now.
                        summary_available=kept.assessed,
                    )
                    for kept in self._store.kept(principal.subject, LIMIT, saved_only=not include_unsaved)
                ]
            )
        )

    def update_session(self, principal: Principal, session_id: uuid.UUID, payload: sc.SessionUpdate) -> dict[str, Any]:
        """Keep a conversation in the list or take it out, and give it a title or take the title away. Nothing
        else about a conversation is changed here, so this is allowed after it has ended, as deleting is."""
        principal.require_scope("assessment:write")
        for _ in range(ATTEMPTS):
            conversation = self._load(principal, session_id, allow_expired=True)
            session = conversation.session
            if "saved" in payload.model_fields_set and payload.saved is not None:
                session.saved = payload.saved
            if "title" in payload.model_fields_set:
                title = (payload.title or "").strip()
                session.title_encrypted = self._cipher.encrypt(title) if title else None
            # The details are not touched, so the version stays. If another request changed the conversation
            # between the reading and the writing, it is read again and the same change made to what it is now.
            if self._store.commit(session, session.observation_version, Change()):
                break
        else:
            raise stale_version(session.observation_version)
        # The record of the change says what kind of change it was, never the title.
        self._audit(
            principal,
            session_id,
            "session_updated",
            saved=bool(session.saved),
            titled=session.title_encrypted is not None,
        )
        return self._session_out(session, conversation.current())

    def get_transcript(self, principal: Principal, session_id: uuid.UUID) -> dict[str, Any]:
        """BUG-084 and BUG-081 (milestone 3): the person's own messages and their follow-up answers, oldest first, so
        that a conversation opened again shows them. To the owner only, as the conversation is read; the marks of what
        was read by words only are not among them."""
        principal.require_scope("assessment:read")
        conversation = self._load(principal, session_id, reading=True)
        entries = [
            sc.TranscriptEntry(
                kind="message", text=self._cipher.decrypt(m.encrypted_content), created_at=aware(m.created_at)
            )
            for m in self._store.transcript(principal.subject, session_id)
            if m.role in ("user", "answer")
        ]
        for a in conversation.answers:
            q = self._bundle.question(a.question_id)
            # In the words of the question and of its option, as the summary says them (M3.14a); nothing invented.
            said = answer_in_words(q.answer_schema, a.value) if q else None
            entries.append(sc.TranscriptEntry(kind="answer", question=q.wording if q else "A question that is no longer asked.",
                                              text=said or "Recorded, and cannot be shown in words.",
                                              created_at=aware(a.created_at)))  # fmt: skip
        entries.sort(key=lambda e: e.created_at)
        return sc.dump(sc.Transcript(session_id=session_id, entries=entries))

    def delete_all_sessions(self, principal: Principal) -> dict[str, Any]:
        """BUG-080 and the owner's audit of 2026-12-24: every conversation of the caller deleted, kept in the list or not,
        however many there are, each as a single deletion is (its receipt kept, its record in the audit). A repeat deletes
        what is left, so it is safe to send again. When the store fails part way, what was deleted stays deleted and the
        error says that not every conversation could be deleted; nothing is said to be deleted that is not."""
        principal.require_scope("assessment:delete")
        deleted = 0
        for session_id in self._store.conversations_of(principal.subject):
            receipt_id = f"del_{uuid.uuid4().hex}"
            body = sc.dump(
                sc.DeletionReceipt(session_id=session_id, status="deletion_scheduled", receipt_id=receipt_id)
            )
            kept = self._now() + timedelta(minutes=self._settings.idempotency_ttl_minutes)
            receipt = Replay(f"all-{receipt_id}", self._cipher.encrypt(json.dumps(body)), kept)
            try:
                gone = self._store.delete(principal.subject, session_id, receipt, self._now())
            except Exception as exc:
                raise ApiError(503, "deletion_incomplete", "Not every conversation could be deleted. Please try again.",
                               retryable=True) from exc  # fmt: skip
            if gone:  # False: it was already gone, deleted by another request or never finished
                deleted += 1
                self._audit(principal, session_id, "session_deleted", receipt_id=receipt_id, all=True)
        return sc.dump(sc.DeletionOfAll(status="deletion_scheduled", deleted=deleted))
