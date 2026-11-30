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

from sqlalchemy import select

from . import schemas as sc
from .auth import Principal
from .models import Assessment, Session
from .service_core import ServiceCore, aware

# The most conversations one answer lists. Conversations are deleted after 30 days, which bounds the list.
LIMIT = 100


class HistoryOperations(ServiceCore):
    def list_sessions(self, principal: Principal) -> dict[str, Any]:
        """The caller's kept conversations, newest first. Another caller's are never among them."""
        principal.require_scope("assessment:read")
        with self._db.transaction(principal.subject) as tx:
            kept = list(
                tx.execute(
                    select(Session)
                    .where(
                        Session.owner_subject == principal.subject,
                        Session.saved.is_(True),
                        Session.deleted_at.is_(None),
                    )
                    .order_by(Session.created_at.desc(), Session.session_id)
                    .limit(LIMIT)
                ).scalars()
            )
            versions = {session.session_id: session.observation_version for session in kept}
            # A conversation has a result when an assessment was made for its details as they stand now.
            assessed = {
                session_id
                for session_id, version in tx.execute(
                    select(Assessment.session_id, Assessment.observation_version).where(
                        Assessment.session_id.in_(list(versions))
                    )
                )
                if versions[session_id] == version
            }
            now = self._now()
            return sc.dump(
                sc.SessionList(
                    sessions=[
                        sc.SessionListItem(
                            session_id=session.session_id,
                            title=self._title(session),
                            started_at=aware(session.created_at),
                            state=session.state,
                            ended=aware(session.expires_at) <= now,
                            summary_available=session.session_id in assessed,
                        )
                        for session in kept
                    ]
                )
            )

    def update_session(self, principal: Principal, session_id: uuid.UUID, payload: sc.SessionUpdate) -> dict[str, Any]:
        """Keep a conversation in the list or take it out, and give it a title or take the title away. Nothing
        else about a conversation is changed here, so this is allowed after it has ended, as deleting is."""
        principal.require_scope("assessment:write")
        with self._db.transaction(principal.subject) as tx:
            session = self._load(tx, principal, session_id, lock=True, allow_expired=True)
            if "saved" in payload.model_fields_set and payload.saved is not None:
                session.saved = payload.saved
            if "title" in payload.model_fields_set:
                title = (payload.title or "").strip()
                session.title_encrypted = self._cipher.encrypt(title) if title else None
            tx.flush()
            # The record of the change says what kind of change it was, never the title.
            self._audit(
                tx,
                principal,
                session_id,
                "session_updated",
                saved=bool(session.saved),
                titled=session.title_encrypted is not None,
            )
            return self._session_out(session, self._current(tx, session_id))
