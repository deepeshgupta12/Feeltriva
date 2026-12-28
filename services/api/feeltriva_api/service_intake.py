"""Session start, observation intake and corrections, follow-up answers and question selection."""

from __future__ import annotations

import uuid
from collections.abc import Callable
from datetime import timedelta
from typing import Any

from feeltriva_clinical import (
    PREFER_NOT_TO_ANSWER,
    AnswerOutcome,
    AnswerValidationError,
    interpret_answer,
    next_question,
    screen,
)
from feeltriva_llm import ExtractionError, stated_absent
from feeltriva_llm.grounding import check_reply, said_back

from . import consent, place_answers
from . import schemas as sc
from .auth import Principal
from .conversations import Change, Replay, StoredAnswer, StoredMessage, StoredObservation, StoredSession
from .errors import ApiError, stale_version
from .learning import age_range, answer_copied, checked_redaction
from .service_core import ATTRIBUTES, CONTEXT, PAUSED_STATES, aware
from .service_screening import ScreeningOperations

Seal = Callable[[dict[str, Any]], Replay]


class IntakeOperations(ScreeningOperations):
    def start_session(self, principal: Principal, payload: sc.SessionCreate, idempotency_key: str) -> dict[str, Any]:
        principal.require_scope("assessment:write")
        # No session without an agreement to the current terms (M3.16).
        consent.require_current(payload.consent_version)

        # E156: under terms that include it, agreeing to them is agreeing to the conversation improving the product.
        training = payload.training_consent or consent.versions()[payload.consent_version].training_included

        def fn(new_id: uuid.UUID, seal: Seal) -> dict[str, Any]:
            demographics = payload.demographics.model_dump(exclude_none=True) if payload.demographics else {}
            facts = self._facts([], demographics, confirmed_only=False)
            state = "out_of_scope" if screen(self._bundle, facts).scope_exclusion else "intake"
            session = StoredSession(
                session_id=new_id,
                owner_subject=principal.subject,
                state=state,
                observation_version=0,
                consent_version=payload.consent_version,
                training_consent=training,
                saved=payload.saved,
                demographics=demographics,
                created_at=self._now(),  # the time of the agreement
                expires_at=self._now() + timedelta(minutes=self._settings.session_ttl_minutes),
            )
            body = self._session_out(session, [])
            self._store.create(session, seal(body))
            self._audit(
                principal,
                session.session_id,
                "session_started",
                consent_version=payload.consent_version,
                training_consent=training,
                saved=payload.saved,
                state=state,
            )
            self._learn(
                session,
                "started",
                {
                    "age_range": age_range(demographics.get("age_years")),
                    "gender_identity": demographics.get("gender_identity"),
                    "clinically_relevant_context": demographics.get(CONTEXT),
                },
            )
            return body

        return self._idempotent(principal, idempotency_key, "start_session", None, payload.model_dump(mode="json"), fn)

    def get_session(self, principal: Principal, session_id: uuid.UUID) -> dict[str, Any]:
        principal.require_scope("assessment:read")
        conversation = self._load(principal, session_id, reading=True)
        body = self._session_out(conversation.session, conversation.current())
        if self._incomplete(principal, session_id, conversation.session):
            body["reading"] = "incomplete"  # said again when the conversation is opened again (E199)
        return body

    def submit_observations(
        self, principal: Principal, session_id: uuid.UUID, payload: sc.ObservationSubmit, idempotency_key: str
    ) -> dict[str, Any]:
        principal.require_scope("assessment:write")

        def fn(_: uuid.UUID, seal: Seal) -> dict[str, Any]:
            conversation = self._load(principal, session_id)
            session = conversation.session
            if session.observation_version != payload.observation_version:
                raise stale_version(session.observation_version)
            current = conversation.current()
            by_id = {o.observation_id: o for o in current}
            by_feature = {o.feature_id: o for o in current if o.feature_id}
            change = Change()
            new_rows: list[StoredObservation] = []
            version = payload.observation_version + 1
            stamp = self._now()
            extraction, failure, incomplete = None, None, False
            excluded = self._excluded(session)  # E197: never sent to the model, nothing kept but what screening needs
            caught: list[StoredObservation] = []
            if payload.text is not None:
                # BUG-077 (E194): the word matcher (no model, nothing sent) reads the message first. What it finds
                # that meets an emergency rule is shown without waiting for the model; otherwise the model reads the
                # message and may add details. A failed model is never "no symptoms": the matcher's findings are
                # screened below, and the message is refused, with nothing saved, only when nothing urgent is found.
                matched = self._said(payload.text)
                if not excluded and not self._emergency_in(current, matched, session.demographics):
                    # BUG-089 (E197): what was read by words only is read by the model first.
                    caught, marks, failure = self._catch_up(principal, session_id, conversation, version, stamp)
                    change.messages += marks
                    if failure is None:
                        try:
                            extraction = self._extractor.extract(payload.text, self._vocabulary)
                        except ExtractionError as exc:
                            failure = exc
                by_feature.update({o.feature_id: o for o in caught if o.feature_id})
                message = StoredMessage(
                    message_id=uuid.uuid4(),
                    role="user",
                    encrypted_content=self._cipher.encrypt(payload.text),
                    created_at=stamp,
                )
                if not excluded:
                    change.messages.append(message)
                    if extraction is None:  # read by words only: the model reads it at the next change (BUG-089)
                        change.messages.append(self._mark("unread", message.message_id, stamp))
                # M5.4 (E149): the urgency check never rests on the model alone. An item the word matcher finds stated
                # as present is marked so that the check counts it as present until the person confirms or corrects
                # it, and one the model left out is added.
                items = list(extraction.observations) if extraction else []
                from_model = {item.feature_id for item in items}
                items += [o for feature, o in matched.items() if feature not in from_model]
                for item in items:
                    if item.feature_id is not None and item.feature_id not in self._bundle.feature_ids():
                        continue  # a provider may only return concepts from the supplied vocabulary
                    presence = item.presence
                    if presence == "absent" and not stated_absent(payload.text, item.end):
                        presence = "uncertain"  # absent only on the person's own "no"
                    prior = by_feature.get(item.feature_id) if item.feature_id else None
                    new_rows.append(
                        StoredObservation(
                            observation_id=uuid.uuid4(),
                            message_id=message.message_id,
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
                                "extractor": extraction.extractor_version
                                if extraction and item.feature_id in from_model
                                else "word-matcher",
                                **(
                                    {"matcher": "present"}
                                    if item.feature_id in matched and presence != "present"
                                    else {}
                                ),
                                # Milestone 4C: when and how, in the person's words, as the model gives them (M5.1).
                                **({"said_when": item.time} if item.time else {}),
                                **({"said_how": list(item.qualifiers)} if item.qualifiers else {}),
                            },
                            supersedes=prior.observation_id if prior else None,
                        )
                    )
            else:
                assert payload.observations is not None
                if not excluded:
                    # BUG-089 (E197): before a correction is screened, what was read by words only is read by the model;
                    # a detail the person gives here is theirs, whatever the model reads.
                    given_now = {g.feature_id for g in payload.observations}
                    caught, marks, unread = self._catch_up(
                        principal, session_id, conversation, version, stamp, given_now
                    )
                    change.messages += marks
                    incomplete = unread is not None
                seen_features: set[str] = set()
                superseding: set[uuid.UUID] = set()
                for given in payload.observations:
                    if given.feature_id not in self._bundle.feature_ids():
                        raise ApiError(422, "unknown_feature", "An observation refers to an unknown concept.")
                    if given.feature_id in seen_features:
                        raise ApiError(422, "duplicate_feature", "A concept appears more than once in this request.")
                    seen_features.add(given.feature_id)
                    target = None
                    if given.supersedes is not None:
                        target = by_id.get(given.supersedes)
                        # Unknown, already-superseded or other-session targets are all rejected alike.
                        if target is None or given.supersedes in superseding:
                            raise ApiError(
                                422,
                                "invalid_supersedes",
                                "The observation being corrected is not a current observation of this session.",
                            )
                        superseding.add(given.supersedes)
                    existing = by_feature.get(given.feature_id)
                    if existing is not None and (target is None or existing.observation_id != target.observation_id):
                        raise ApiError(
                            422,
                            "supersedes_required",
                            "This concept already has a current observation; correct it by superseding it.",
                        )
                    modifiers = {
                        k: v
                        for k, v in (
                            ("onset", given.onset),
                            ("duration", given.duration),
                            ("severity", given.severity),
                            *((name, getattr(given, name)) for name in ATTRIBUTES),
                        )
                        if v is not None
                    }
                    if target is not None and target.feature_id == given.feature_id:
                        # The owner's audit of 2026-12-24: a confirmation or correction keeps where the detail was said
                        # (its message and span, for the evidence it gives once); and what described it (when, how) while
                        # the person still has it. Corrected to "not there", the description no longer applies.
                        kept: tuple[str, ...] = ("span", "experiencer", "extractor")
                        if given.presence != "absent":
                            # The owner's audit of 2026-12-28: what the person now states explicitly takes the place of the
                            # words read from the complaint (they stay in the history of the record replaced).
                            if not (given.onset or given.duration):
                                kept += ("said_when",)
                            if not any(getattr(given, name) for name in ("severity", *ATTRIBUTES)):
                                kept += ("said_how",)
                        modifiers = {**{k: target.modifiers[k] for k in kept if k in (target.modifiers or {})}, **modifiers}
                    new_rows.append(
                        StoredObservation(
                            observation_id=uuid.uuid4(),
                            feature_id=given.feature_id,
                            message_id=target.message_id if target and target.feature_id == given.feature_id else None,
                            raw_phrase_encrypted=target.raw_phrase_encrypted if target else None,
                            presence=given.presence,
                            value=given.value,
                            modifiers=modifiers,
                            confirmed=given.confirmed,
                            observation_version=version,
                            supersedes=given.supersedes,
                            created_at=stamp,
                            rule_bundle_id=self._bundle.bundle_id,
                        )
                    )
            # The rows of one request keep the order they were given in. With one time for all of them,
            # nothing would order them when the session is read (BUG-035).
            new_rows = caught + new_rows
            for position, row in enumerate(new_rows):
                row.created_at = stamp + timedelta(microseconds=position)
            change.observations = new_rows
            conversation.observations.extend(new_rows)
            current = conversation.current()
            session.observation_version = version
            session.state = self._state_after_change(
                session.state, self._facts(current, session.demographics, confirmed_only=False)
            )
            if failure is not None and session.state != "urgent_handoff":
                # Nothing is stored; the client keeps the text and may retry.
                raise ApiError(
                    503,
                    "extraction_unavailable",
                    "We couldn't process your message. Nothing was saved; please try again.",
                    retryable=True,
                ) from failure
            body = self._session_out(session, current)
            if payload.text is not None and extraction is None:
                body["reading"] = "words"  # read by the word matcher alone: the person is told (E194)
            elif incomplete:
                body["reading"] = "incomplete"  # an earlier message could not be read again: said, not hidden (E197)
            replied = None
            if payload.text is not None and extraction is not None and session.state != "urgent_handoff":
                # M5.8 (E152): the model's reply when it passes the check, else a sentence made from what was found.
                # None in an urgent state: the reviewed urgent message stands alone. The reply is not stored apart
                # from the encrypted answer kept for a retry.
                found = [(f, row) for row in new_rows if row.feature_id and (f := self._bundle.feature(row.feature_id))]
                checked = check_reply(
                    extraction.reply,
                    message=payload.text,
                    found=[name for f, _ in found for name in (f.preferred_name, *f.aliases)],
                    symptoms=[name for f in self._bundle.features for name in (f.preferred_name, *f.aliases)],
                    conditions=[c.name for c in self._bundle.candidates],
                )
                body["reply"] = checked or said_back(
                    [
                        (
                            f.preferred_name
                            + (" (about someone else)" if (row.modifiers or {}).get("experiencer") == "other" else ""),
                            row.presence,
                        )
                        for f, row in found
                    ]
                )
                replied = "model" if checked else "made"
            self._commit(session, payload.observation_version, change, seal(body))
            self._audit(
                principal,
                session_id,
                "observations_submitted",
                observation_version=version,
                count=len(new_rows),
                mode="text" if payload.text is not None else "structured",
                state=session.state,
                reply=replied,
            )
            details = [
                {
                    "feature_id": row.feature_id,
                    "presence": row.presence,
                    "experiencer": (row.modifiers or {}).get("experiencer"),
                    "confirmed": row.confirmed,
                    "corrected": row.supersedes is not None,
                }
                for row in new_rows
                if row.feature_id
            ]
            if payload.text is not None:
                text = checked_redaction(payload.text, extraction.redacted if extraction else None)
                self._learn(session, "message", {"text": text, "details": details})
            else:
                self._learn(session, "details", {"details": details})
            return body

        return self._idempotent(
            principal, idempotency_key, "submit_observations", session_id, payload.model_dump(mode="json"), fn
        )

    def submit_answer(
        self, principal: Principal, session_id: uuid.UUID, payload: sc.AnswerSubmit, idempotency_key: str
    ) -> dict[str, Any]:
        principal.require_scope("assessment:write")

        def fn(_: uuid.UUID, seal: Seal) -> dict[str, Any]:
            conversation = self._load(principal, session_id)
            session = conversation.session
            if session.observation_version != payload.observation_version:
                raise stale_version(session.observation_version)
            current = conversation.current()
            facts = self._facts(current, session.demographics, confirmed_only=False)
            screening = screen(self._bundle, facts)
            if session.state in PAUSED_STATES or screening.escalation or screening.scope_exclusion:
                raise ApiError(409, "questioning_paused", "Follow-up questions are paused for this session.")
            question = self._bundle.question(payload.question_id)
            if question is None:
                raise ApiError(422, "unknown_question", "This question is not part of the current question set.")
            expected = next_question(self._bundle, facts, self._follow_ups_asked(conversation))
            if expected is None or expected.question_id != question.question_id:
                # An answer is only accepted for the question the server would ask right now.
                raise ApiError(
                    409,
                    "question_not_current",
                    "This question is no longer current. Refresh and answer the current question.",
                )
            declined = question.stores == "context" and payload.answer == PREFER_NOT_TO_ANSWER
            # BUG-077 (E194), milestone 1A (E195): the words of a free-text answer are screened before the answer is
            # read for its question. An emergency they meet is shown without reading the answer (nor its place), and an
            # urgent finding is never lost to an answer that cannot be read or is not valid for its question.
            free = question.answer_schema.get("type") == "free_text" and isinstance(payload.answer, str)
            said = self._said(str(payload.answer)) if free else {}
            outcome, unread = AnswerOutcome("uncertain"), None
            read_by_words = self._emergency_in(current, said, session.demographics)
            version, stamp = payload.observation_version + 1, self._now()
            caught: list[StoredObservation] = []
            marks: list[StoredMessage] = []
            unread_error: Exception | None = None
            if not read_by_words and not self._excluded(session):
                caught, marks, unread_error = self._catch_up(principal, session_id, conversation, version, stamp,
                                                             {question.feature_id})  # fmt: skip
            if not read_by_words:
                try:
                    # "Prefer not to answer" is always an answer to a context question. It leaves the fact unknown.
                    if not declined:
                        outcome = interpret_answer(question.answer_schema, payload.answer, question.option_presence)
                    if outcome.raw_phrase and place_answers.asks_where(question.answer_schema):  # E2E1f3b: where
                        outcome = place_answers.read(
                            self._extractor, question.answer_schema, question.option_presence, outcome.raw_phrase
                        )
                except AnswerValidationError as exc:
                    unread = ApiError(422, "invalid_answer", f"The answer is not valid for this question: {exc}.")
                except ApiError as exc:
                    unread = exc
                if unread is not None and not said:
                    raise unread
                read_by_words = unread is not None
            change = Change(messages=list(marks), observations=list(caught))
            kept_as = None
            if read_by_words and free:
                # BUG-089 (E197): the answer was not read for its question; the person's own words are kept, as their
                # messages are, and read by the model at the next change.
                kept_as = StoredMessage(uuid.uuid4(), "answer", self._cipher.encrypt(str(payload.answer)), stamp)
                change.messages += [kept_as, self._mark("unread", kept_as.message_id, stamp)]
            if not read_by_words:
                change.answers.append(
                    StoredAnswer(
                        answer_id=uuid.uuid4(),
                        question_id=question.question_id,
                        value=payload.answer,
                        observation_version=version,
                        created_at=stamp,
                        rule_bundle_id=self._bundle.bundle_id,
                    )
                )
            if not read_by_words and question.stores == "context":
                # Kept with the session's context, apart from the observations and from the self-described gender.
                kept = dict((session.demographics or {}).get(CONTEXT) or {})
                kept[question.feature_id] = {
                    "presence": outcome.presence,
                    "value": outcome.value,
                    "prefer_not_to_answer": declined,
                    "question_id": question.question_id,
                    "observation_version": version,
                }
                session.demographics = {**(session.demographics or {}), CONTEXT: kept}
            elif not read_by_words:
                prior = next((o for o in current if o.feature_id == question.feature_id), None)
                change.observations.append(
                    StoredObservation(
                        observation_id=uuid.uuid4(),
                        feature_id=question.feature_id,
                        presence=outcome.presence,
                        value=outcome.value,
                        modifiers={"duration": outcome.duration} if outcome.duration else {},
                        raw_phrase_encrypted=self._cipher.encrypt(outcome.raw_phrase) if outcome.raw_phrase else None,
                        confirmed=True,
                        observation_version=version,
                        supersedes=prior.observation_id if prior else None,
                        created_at=stamp,
                        rule_bundle_id=self._bundle.bundle_id,
                    )
                )
            if not read_by_words and question.stores != "context":
                # Milestone 4B (E201): a question asked in exactly the same words of other concepts is not asked again;
                # the person's answer is recorded for each that has no record yet, as the answer to its own question.
                recorded = {o.feature_id for o in current} | {o.feature_id for o in change.observations}
                words = " ".join(question.wording.lower().split())
                for same in self._bundle.questions:
                    if (same.feature_id not in recorded and same.stores != "context"
                            and " ".join(same.wording.lower().split()) == words
                            and same.answer_schema.get("type") == question.answer_schema.get("type")):  # fmt: skip
                        recorded.add(same.feature_id)
                        change.observations.append(StoredObservation(
                            observation_id=uuid.uuid4(), feature_id=same.feature_id, presence=outcome.presence,
                            value=outcome.value, modifiers={"answered_with": question.question_id}, confirmed=True,
                            observation_version=version, created_at=stamp, rule_bundle_id=self._bundle.bundle_id))  # fmt: skip
            change.observations += self._word_rows(said, current, version, stamp, skip=question.feature_id,
                                                   message_id=kept_as.message_id if kept_as else None)  # fmt: skip
            conversation.observations.extend(change.observations)
            current = conversation.current()
            session.observation_version = version
            session.state = self._state_after_change(
                session.state, self._facts(current, session.demographics, confirmed_only=False)
            )
            if unread is not None and session.state != "urgent_handoff":
                raise unread  # nothing urgent in the words: nothing is stored, as before
            body = self._session_out(session, current)
            if read_by_words:
                body["reading"] = "words"  # the answer was not read for its question: the person is told (E195)
            elif unread_error is not None:
                body["reading"] = "incomplete"  # an earlier message could not be read again (E197)
            self._commit(session, payload.observation_version, change, seal(body))
            self._audit(
                principal,
                session_id,
                "answer_submitted",
                observation_version=version,
                question_id=question.question_id,
                state=session.state,
            )
            answered = answer_copied(str(question.answer_schema.get("type")), payload.answer)
            self._learn(session, "answer", {"question_id": question.question_id, "answer": answered})
            return body

        return self._idempotent(
            principal, idempotency_key, "submit_answer", session_id, payload.model_dump(mode="json"), fn
        )

    def get_next_question(
        self, principal: Principal, session_id: uuid.UUID, observation_version: int
    ) -> dict[str, Any] | None:
        principal.require_scope("assessment:read")
        conversation = self._load(principal, session_id, reading=True)
        session = conversation.session
        if session.observation_version != observation_version:
            raise stale_version(session.observation_version)
        if aware(session.expires_at) <= self._now():
            return None  # a kept conversation that has ended is read, not continued (M3.10)
        facts = self._facts(conversation.current(), session.demographics, confirmed_only=False)
        screening = screen(self._bundle, facts)
        if session.state in PAUSED_STATES or screening.escalation or screening.scope_exclusion:
            return None  # routine questioning stops; never gate escalation on a questionnaire
        question = next_question(self._bundle, facts, self._follow_ups_asked(conversation))
        if question is None:
            return None
        return sc.dump(
            sc.QuestionOut(
                question_id=question.question_id,
                wording=question.wording,
                # A context question always offers "prefer not to answer"; the question says so itself.
                answer_schema=(
                    {**question.answer_schema, "allow_prefer_not_to_answer": True}
                    if question.stores == "context"
                    else question.answer_schema
                ),
                observation_version=session.observation_version,
            )
        )
