"""Urgency screening by the words a person wrote, apart from the model (BUG-077, E194; BUG-089, E197).

The word matcher (no model, nothing sent) reads every message and free-text answer; an emergency it finds is shown
without waiting for the model; what it alone read is read by the model at the next change, so that nothing the model
would have found is lost to a correction. Kept apart from `service_intake.py` so that both stay small enough for the
code index (CLAUDE.md).
"""

from __future__ import annotations

import uuid
from typing import Any

from feeltriva_clinical import Facts, screen
from feeltriva_llm import ExtractionError, MockExtractor, stated_absent

from .auth import Principal
from .conversations import StoredMessage, StoredObservation
from .service_core import ServiceCore


class ScreeningOperations(ServiceCore):
    # ---- BUG-077 (E194): the word matcher's reading, screened whatever the model does ------------------------------
    def _said(self, text: str) -> dict[str, Any]:
        """What the word matcher (no model, nothing sent) finds stated as present in the person's words (M5.4)."""
        return {
            o.feature_id: o
            for o in MockExtractor().extract(text, self._matcher_vocabulary).observations
            if o.feature_id and o.presence == "present"
        }

    def _emergency_in(
        self, current: list[StoredObservation], said: dict[str, Any], demographics: dict[str, Any]
    ) -> bool:
        """Whether the details known with what the words say meet an emergency rule, so that its message is shown
        without waiting for the model. The rules are the approved ones; nothing else is decided here."""
        if not said:
            return False
        known = self._facts(current, demographics, confirmed_only=False)
        facts = Facts({**known.presence, **dict.fromkeys(said, "present")}, known.fields)
        rule = screen(self._bundle, facts).escalation
        return rule is not None and rule.action.urgency == "emergency"

    def _word_rows(self, said: dict[str, Any], current: list[StoredObservation], version: int, stamp: Any,
                   skip: str | None = None, message_id: uuid.UUID | None = None) -> list[StoredObservation]:  # fmt: skip
        """The matcher's findings in a free-text answer as unconfirmed details, each correcting the one it repeats;
        a detail already recorded as present, or the question's own, is left as it is."""
        known = {o.feature_id: o for o in current if o.feature_id}
        rows = []
        for feature, item in said.items():
            prior = known.get(feature)
            if feature == skip or feature not in self._bundle.feature_ids() or (prior and prior.presence == "present"):
                continue
            rows.append(
                StoredObservation(
                    observation_id=uuid.uuid4(),
                    message_id=message_id,
                    feature_id=feature,
                    raw_phrase_encrypted=self._cipher.encrypt(item.text),
                    presence="present",
                    confirmed=False,
                    observation_version=version,
                    created_at=stamp,
                    rule_bundle_id=self._bundle.bundle_id,
                    modifiers={
                        "span": [item.start, item.end],
                        "experiencer": item.experiencer,
                        "extractor": "word-matcher",
                    },
                    supersedes=prior.observation_id if prior else None,
                )
            )
        return rows

    # ---- BUG-089 (E197): what was read by words only is read by the model later ---------------------------------
    def _mark(self, kind: str, message_id: uuid.UUID, stamp: Any) -> StoredMessage:
        """A record that a message was read by words only ("unread") or later by the model ("read")."""
        return StoredMessage(uuid.uuid4(), kind, self._cipher.encrypt(str(message_id)), stamp)

    def _catch_up(self, principal: Principal, session_id: uuid.UUID, conversation: Any, version: int, stamp: Any,
                  given: set[str] | None = None) -> tuple[list[StoredObservation], list[StoredMessage], Exception | None]:  # fmt: skip
        """Every message or free-text answer read by words only, read now by the model: a row for each detail it finds
        that has no record yet and that the person does not give in this request (their word stands), and a "read"
        mark for each. When the model cannot read them, nothing is added and its error is returned."""
        pending = self._pending(principal, session_id)
        if not pending:
            return [], [], None
        known = {o.feature_id for o in conversation.current() if o.feature_id} | (given or set())
        rows: list[StoredObservation] = []
        marks: list[StoredMessage] = []
        for m in pending:
            text = self._cipher.decrypt(m.encrypted_content)
            try:
                found = self._extractor.extract(text, self._vocabulary)
            except ExtractionError as exc:
                return [], [], exc
            for item in found.observations:
                if not item.feature_id or item.feature_id in known or item.feature_id not in self._bundle.feature_ids():
                    continue
                presence = (
                    "uncertain" if item.presence == "absent" and not stated_absent(text, item.end) else item.presence
                )
                rows.append(
                    StoredObservation(
                        observation_id=uuid.uuid4(),
                        message_id=m.message_id,
                        feature_id=item.feature_id,
                        raw_phrase_encrypted=self._cipher.encrypt(item.text),
                        presence=presence,
                        confirmed=False,
                        observation_version=version,
                        created_at=stamp,
                        rule_bundle_id=self._bundle.bundle_id,
                        modifiers={
                            "span": [item.start, item.end],
                            "experiencer": item.experiencer,
                            "extractor": found.extractor_version,
                            "read_later": True,
                        },  # fmt: skip
                    )
                )
                known.add(item.feature_id)
            marks.append(self._mark("read", m.message_id, stamp))
        return rows, marks, None

    def _pending(self, principal: Principal, session_id: uuid.UUID) -> list[StoredMessage]:
        """The messages and free-text answers read by words only and not yet by the model, oldest first."""
        transcript = self._store.transcript(principal.subject, session_id)
        marked = {kind: {self._cipher.decrypt(m.encrypted_content) for m in transcript if m.role == kind}
                  for kind in ("unread", "read")}  # fmt: skip
        return [m for m in transcript if m.role in ("user", "answer")
                and str(m.message_id) in marked["unread"] - marked["read"]]  # fmt: skip

    def _incomplete(self, principal: Principal, session_id: uuid.UUID, session: Any) -> bool:
        """The owner's audit of 2026-12-24 (E199): whether what the person is shown may miss details, because something
        they wrote is still unread by the model and the conversation is not urgent. Worked out from what is stored, so it
        is said on every reading until the message is read; an urgent conversation already shows its message."""
        return session.state != "urgent_handoff" and not self._excluded(session) and bool(self._pending(principal, session_id))
