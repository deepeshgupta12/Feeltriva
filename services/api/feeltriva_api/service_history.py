"""Saved history (M3.10): the conversations a person chose to keep, listed for them, renamed, or taken out of
the list.

A conversation is in the list only when the person chose that, at its start or later. The list holds no health
content: a title the person gave, when the conversation started, its state, whether it has ended, and whether
it reached a result. A past result is not shown as a fact about the person (handoff, `docs/06` section 10), so
no condition is named here.
"""

from __future__ import annotations

import uuid
from typing import Any

from . import schemas as sc
from .auth import Principal
from .conversations import Change
from .errors import stale_version
from .service_core import ServiceCore, aware

# The most conversations one answer lists. Conversations are deleted after 30 days, which bounds the list.
LIMIT = 100
# How often a change of the title or of the list is tried again when the conversation moved meanwhile.
ATTEMPTS = 3


class HistoryOperations(ServiceCore):
    def list_sessions(self, principal: Principal) -> dict[str, Any]:
        """The caller's kept conversations, newest first. Another caller's are never among them."""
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
                    for kept in self._store.kept(principal.subject, LIMIT)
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
