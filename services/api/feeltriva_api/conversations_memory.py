"""Conversations kept in this process's memory (C3). For tests: nothing outlasts the process.

It keeps the promises of `conversations.ConversationStore` exactly, so that the service's tests mean the same
on it as on a database: a change is applied whole or not at all, one of several requests that arrive together
wins, and a conversation is found only under its owner's name. What the service is handed is a copy; changing
it changes nothing here until it is committed.
"""

from __future__ import annotations

import copy
import threading
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime

from .conversations import (
    Change,
    Conversation,
    Earlier,
    Kept,
    Replay,
    StoredMessage,
    StoredSession,
    references,
)


@dataclass
class _Held:
    request_hash: str
    operation: str
    session_id: uuid.UUID
    expires_at: datetime
    response: bytes | None = None


class MemoryConversationStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._conversations: dict[tuple[str, uuid.UUID], Conversation] = {}
        self._messages: dict[tuple[str, uuid.UUID], list[StoredMessage]] = {}
        self._keys: dict[tuple[str, str], _Held] = {}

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
        with self._lock:
            held = self._keys.get((owner, key))
            if held is not None and held.expires_at > now:
                return Earlier(held.request_hash, held.response)
            self._keys[(owner, key)] = _Held(request_hash, operation, session_id, expires_at)
            return None

    def release(self, owner: str, key: str) -> None:
        with self._lock:
            held = self._keys.get((owner, key))
            if held is not None and held.response is None:
                del self._keys[(owner, key)]

    def _keep(self, owner: str, replay: Replay | None) -> None:
        held = self._keys.get((owner, replay.key)) if replay is not None else None
        if held is not None and replay is not None:
            held.response, held.expires_at = replay.response, replay.expires_at

    def create(self, session: StoredSession, replay: Replay) -> None:
        with self._lock:
            address = (session.owner_subject, session.session_id)
            if address in self._conversations:
                raise ValueError("a conversation with this number exists already")
            self._conversations[address] = Conversation(copy.deepcopy(session))
            self._messages[address] = []
            self._keep(session.owner_subject, replay)

    def load(self, owner: str, session_id: uuid.UUID) -> Conversation | None:
        with self._lock:
            return copy.deepcopy(self._conversations.get((owner, session_id)))

    def commit(
        self, session: StoredSession, expected_version: int, change: Change, replay: Replay | None = None
    ) -> bool:
        with self._lock:
            address = (session.owner_subject, session.session_id)
            stored = self._conversations.get(address)
            if stored is None or stored.session.observation_version != expected_version:
                return False
            added = copy.deepcopy(change)
            stored.session = copy.deepcopy(session)
            stored.observations.extend(added.observations)
            stored.answers.extend(added.answers)
            stored.assessments.extend(added.assessments)
            self._messages[address].extend(added.messages)
            self._keep(session.owner_subject, replay)
            return True

    def delete(self, owner: str, session_id: uuid.UUID, replay: Replay, now: datetime) -> bool:
        with self._lock:
            address = (owner, session_id)
            if address not in self._conversations:
                return False
            del self._conversations[address]
            del self._messages[address]
            # The answers kept for retries of earlier requests hold what the person was told: they go too.
            for held_key in [k for k, held in self._keys.items() if k[0] == owner and held.session_id == session_id]:
                if held_key[1] != replay.key:
                    del self._keys[held_key]
            self._keep(owner, replay)
            return True

    def kept(self, owner: str, limit: int, saved_only: bool = True) -> list[Kept]:
        with self._lock:
            mine = [
                c for (who, _), c in self._conversations.items() if who == owner and (c.session.saved or not saved_only)
            ]
            mine.sort(key=lambda c: str(c.session.session_id))
            mine.sort(key=lambda c: c.session.created_at, reverse=True)
            return [
                Kept(copy.deepcopy(c.session), c.assessment_for(c.session.observation_version) is not None)
                for c in mine[:limit]
            ]

    def conversations_of(self, owner: str) -> list[uuid.UUID]:
        with self._lock:
            return [sid for (who, sid) in self._conversations if who == owner]

    def ready(self) -> bool:
        return True

    def references(self) -> Iterator[tuple[str, str]]:
        """What every conversation names of the data in PostgreSQL, for the check of C12. Identifiers only."""
        with self._lock:
            found = [pair for conversation in self._conversations.values() for pair in references(conversation)]
        return iter(found)

    # -- for tests: what is held, without going through the service ------------------------------------
    def transcript(self, owner: str, session_id: uuid.UUID) -> list[StoredMessage]:
        with self._lock:
            return copy.deepcopy(self._messages.get((owner, session_id), []))
