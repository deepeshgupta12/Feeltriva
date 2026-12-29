"""Assessment, consultation summary and deletion."""

from __future__ import annotations

import uuid
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from feeltriva_clinical import (
    answer_in_words,
    next_question,
    screen,
)
from feeltriva_llm import EvidenceItem, ExplanationError
from feeltriva_llm.grounding import GroundingCheck, check_explanation
from feeltriva_retrieval import EvidenceRecord

from . import schemas as sc
from .auth import Principal
from .conversations import (
    Change,
    Replay,
    StoredAnswer,
    StoredAssessment,
    StoredObservation,
    StoredSession,
)
from .errors import ApiError, not_found, stale_version
from .service_core import ATTRIBUTES, CONTEXT, ProviderFailure, overshadowed
from .service_screening import ScreeningOperations

Seal = Callable[[dict[str, Any]], Replay]


class ResultOperations(ScreeningOperations):
    def assess_session(
        self, principal: Principal, session_id: uuid.UUID, payload: sc.AssessmentRequest, idempotency_key: str
    ) -> dict[str, Any]:
        principal.require_scope("assessment:write")

        def fn(_: uuid.UUID, seal: Seal) -> dict[str, Any]:
            conversation = self._load(principal, session_id)
            session = conversation.session
            if session.observation_version != payload.observation_version:
                raise stale_version(session.observation_version)
            current = conversation.current()
            all_facts = self._facts(current, session.demographics, confirmed_only=False)
            templates = self._bundle.templates
            unknowns: list[str] = []
            if any(o.feature_id is None for o in current):
                unknowns.append("Some of what you wrote could not be matched to a reviewed concept.")
            for o in current:
                feature = self._bundle.feature(o.feature_id) if o.feature_id else None
                if feature and o.presence == "uncertain":
                    unknowns.append(f"Not sure: {feature.preferred_name}")
            candidates: list[sc.Candidate] = []
            evidence: list[sc.Evidence] = []
            written: dict[str, int] = {}
            urgency = "not_assessed"
            screening = screen(self._bundle, all_facts)  # always first, on unconfirmed details too
            if screening.escalation:
                action = screening.escalation.action
                status, state, urgency = "urgent_handoff", "urgent_handoff", action.urgency or "urgent"
                next_action = sc.NextAction(type="seek_care", text=action.text)
            elif screening.scope_exclusion:
                status = state = "out_of_scope"
                next_action = sc.NextAction(type="show_summary", text=screening.scope_exclusion.action.text)
            elif any(o.feature_id and not o.confirmed for o in current):
                status, state = "needs_clarification", "clarifying"
                next_action = sc.NextAction(type="ask_question", text=templates.confirm_details)
            elif (question := next_question(self._bundle, all_facts, self._follow_ups_asked(conversation))) is not None:
                status, state = "needs_clarification", "clarifying"
                next_action = sc.NextAction(
                    type="ask_question", text=question.wording, question_id=question.question_id
                )
            else:
                # E199: a routine result only once everything the person wrote has been read by the model. What was read
                # by words only is read now; when it cannot be, no result is made and nothing is saved. When the reading
                # finds new details, they are stored and the caller asks again for the details as they now are.
                version, stamp = session.observation_version + 1, self._now()
                caught, marks, unread = self._catch_up(principal, session_id, conversation, version, stamp)
                if unread is not None:
                    raise ApiError(503, "reading_incomplete",
                                   "Some of what you wrote could not be read yet. Please try again.", retryable=True)  # fmt: skip
                if caught:
                    conversation.observations.extend(caught)
                    session.observation_version = version
                    session.state = self._state_after_change(
                        session.state, self._facts(conversation.current(), session.demographics, confirmed_only=False)
                    )
                    self._commit(session, payload.observation_version, Change(messages=marks, observations=caught))
                    raise stale_version(version)
                if marks:
                    self._commit(session, session.observation_version, Change(messages=marks))
                confirmed = self._facts(current, session.demographics, confirmed_only=True)
                try:
                    matches = self._candidates.candidates(confirmed)
                    if self._ordering is not None:  # E171: within ties on matching details only, in place
                        matches = self._ordering.order(matches, current, session.demographics)
                    found = self._evidence.get_many(sorted({e for m in matches for e in m.evidence_ids}))
                except Exception as exc:  # provider outage: abstain, never guess
                    raise ProviderFailure() from exc
                withheld = 0
                described = {c.disease_id: c.description_evidence_id for c in self._bundle.candidates}
                for match in matches:
                    if not all(e in found for e in match.evidence_ids):
                        withheld += 1  # no evidence, no claim
                        continue
                    if len(candidates) == 3:
                        break
                    candidates.append(
                        sc.Candidate(
                            disease_id=match.disease_id,
                            name=match.name,
                            explanation=match.explanation,
                            description=match.explanation or None,  # E208: none when its description is withheld
                            description_evidence_id=described.get(match.disease_id),
                            evidence_ids=list(match.evidence_ids),
                            supporting_observation_ids=[
                                o.observation_id
                                for o in current
                                if o.confirmed and o.feature_id in match.supporting_features
                            ],
                            conflicting_observation_ids=[
                                o.observation_id
                                for o in current
                                if o.confirmed and o.feature_id in match.conflicting_features
                            ],
                        )
                    )
                    for e in match.evidence_ids:
                        if all(x.evidence_id != e for x in evidence):
                            r = found[e]
                            evidence.append(
                                sc.Evidence(
                                    evidence_id=r.evidence_id,
                                    source_title=r.source_title,
                                    source_url=r.source_url,
                                    excerpt=r.excerpt,
                                    knowledge_release=r.knowledge_release,
                                )
                            )
                if candidates and self._explainer is not None:
                    candidates, written = self._explained(candidates, found, current)
                if withheld:
                    unknowns.append(
                        "A possible explanation was withheld because its supporting evidence is unavailable."
                    )
                if candidates:
                    status, state = "provisional", "result_ready"
                    next_action = sc.NextAction(type="show_summary", text=templates.provisional_next_step)
                else:
                    status = state = "insufficient_information"
                    next_action = sc.NextAction(type="show_summary", text=templates.insufficient_information)
            out = sc.AssessmentOut(
                assessment_id=uuid.uuid4(),
                session_id=session_id,
                observation_version=session.observation_version,
                status=status,  # type: ignore[arg-type]  # Literal membership is validated by the model
                urgency=urgency,  # type: ignore[arg-type]
                candidates=candidates,
                unknowns=unknowns,
                next_action=next_action,
                evidence_ids=[e.evidence_id for e in evidence],
                versions=sc.Versions(
                    knowledge=self._bundle.knowledge_version,
                    rules=self._bundle.rules_version,
                    model=self._ordering.run_id if self._ordering is not None else None,
                    prompt=self._extractor.version,
                ),
                evidence=evidence,
            )
            body = sc.dump(out)
            made = StoredAssessment(
                assessment_id=out.assessment_id,
                observation_version=out.observation_version,
                status=status,
                urgency=urgency,
                candidates=body["candidates"],
                unknowns=unknowns,
                evidence_ids=body["evidence_ids"],
                knowledge_release_id=self._bundle.knowledge_release_id,
                rule_bundle_id=self._bundle.bundle_id,
                prompt_version=self._extractor.version,
                next_action=body["next_action"],
                created_at=self._now(),
            )
            session.state = state
            # An assessment does not change the details, so the version stays; it is stored only if the
            # details are still the ones it was made for.
            self._commit(session, out.observation_version, Change(assessments=[made]), seal(body))
            self._audit(
                principal,
                session_id,
                "assessment_created",
                observation_version=out.observation_version,
                status=status,
                urgency=urgency,
                candidate_count=len(candidates),
                **written,
            )
            self._learn(
                session,
                "result",
                {
                    "status": status,
                    "urgency": urgency,
                    "candidates": [c.disease_id for c in candidates],
                    "next_action": next_action.type,
                    "versions": body["versions"],
                },
            )
            return body

        try:
            return self._idempotent(
                principal, idempotency_key, "assess_session", session_id, payload.model_dump(mode="json"), fn
            )
        except ProviderFailure:
            # The conversation says that no assessment could be made. If another request changed it in the
            # meantime, that request's state stands.
            conversation = self._store.load(principal.subject, session_id)
            if conversation is not None:
                conversation.session.state = "system_unavailable"
                self._store.commit(conversation.session, conversation.session.observation_version, Change())
            raise ApiError(
                503, "assessment_unavailable", self._bundle.templates.system_unavailable, retryable=True
            ) from None

    def get_current_assessment(self, principal: Principal, session_id: uuid.UUID) -> dict[str, Any]:
        """The assessment made for the details as they stand now (M3.12), so that a result can be shown again
        without making a new one. An assessment made for earlier details is not returned: it is not current."""
        principal.require_scope("assessment:read")
        conversation = self._load(principal, session_id, reading=True)
        stored = conversation.assessment_for(conversation.session.observation_version)
        if stored is None:
            raise ApiError(404, "no_current_assessment", "There is no assessment for the details as they stand now.")
        found = self._evidence.get_many(sorted(stored.evidence_ids or []))
        same_rules = stored.rule_bundle_id == self._bundle.bundle_id
        same_knowledge = stored.knowledge_release_id == self._bundle.knowledge_release_id
        # The owner's audit of 006e065: a result shown again shows only what is served now (`_as_served_now`).
        return self._as_served_now(
            sc.dump(
                sc.AssessmentOut(
                    assessment_id=stored.assessment_id,
                    session_id=session_id,
                    observation_version=stored.observation_version,
                    status=stored.status,  # type: ignore[arg-type]  # Literal membership is validated by the model
                    urgency=stored.urgency,  # type: ignore[arg-type]
                    candidates=[sc.Candidate(**candidate) for candidate in stored.candidates or []],
                    unknowns=list(stored.unknowns or []),
                    next_action=sc.NextAction(**stored.next_action),
                    evidence_ids=list(stored.evidence_ids or []),
                    # The versions it was made with. A rule set or knowledge that is no longer the one loaded is
                    # named by what was stored with the assessment, not by today's version.
                    versions=sc.Versions(
                        knowledge=self._bundle.knowledge_version if same_knowledge else stored.knowledge_release_id,
                        rules=self._bundle.rules_version if same_rules else stored.rule_bundle_id,
                        model=stored.model_release_id,
                        prompt=stored.prompt_version,
                    ),
                    evidence=[
                        sc.Evidence(
                            evidence_id=r.evidence_id,
                            source_title=r.source_title,
                            source_url=r.source_url,
                            excerpt=r.excerpt,
                            knowledge_release=r.knowledge_release,
                        )
                        for r in (found[e] for e in stored.evidence_ids or [] if e in found)
                    ],
                )
            )
        )

    def create_summary(
        self, principal: Principal, session_id: uuid.UUID, payload: sc.AssessmentRequest, idempotency_key: str
    ) -> dict[str, Any]:
        principal.require_scope("assessment:export")

        def fn(_: uuid.UUID, seal: Seal) -> dict[str, Any]:
            conversation = self._load(principal, session_id, reading=True)
            session = conversation.session
            if session.observation_version != payload.observation_version:
                raise stale_version(session.observation_version)
            answers = sorted(conversation.answers, key=lambda a: a.observation_version)
            text = self._summary_text(session, conversation.current(), answers, conversation.latest_assessment(),
                                      incomplete=self._incomplete(principal, session_id, session))  # fmt: skip
            body = sc.dump(
                sc.SummaryOut(session_id=session_id, observation_version=session.observation_version, summary_text=text)
            )
            # A summary changes nothing in the conversation; what is stored is its answer, for a retry.
            self._commit(session, session.observation_version, None, seal(body))
            self._audit(principal, session_id, "summary_created", observation_version=session.observation_version)
            return body

        return self._idempotent(
            principal, idempotency_key, "create_summary", session_id, payload.model_dump(mode="json"), fn
        )

    def _summary_text(
        self,
        session: StoredSession,
        current: list[StoredObservation],
        answers: list[StoredAnswer],
        latest: StoredAssessment | None,
        incomplete: bool = False,
    ) -> str:
        unshown = overshadowed(current)

        def describe(o: StoredObservation) -> str:
            feature = self._bundle.feature(o.feature_id) if o.feature_id else None
            name = feature.preferred_name if feature else "Unmatched detail"
            phrase = self._cipher.decrypt(o.raw_phrase_encrypted) if o.raw_phrase_encrypted else None
            parts = [name]
            if phrase:
                parts.append(f'(in your words: "{phrase}")')
            mods = {k: v for k, v in (o.modifiers or {}).items() if k not in unshown.get(o.observation_id, ())}
            parts += [f"{k}: {mods[k]}" for k in ("onset", "duration", "severity") if mods.get(k)]
            parts += [f"{k.replace('_', ' ')}: {mods[k]}" for k in ATTRIBUTES if mods.get(k)]
            if mods.get("said_when"):  # milestone 4C: in the person's own words
                parts.append(f'when: "{mods["said_when"]}"')
            if mods.get("said_how"):
                parts.append("how: " + ", ".join(f'"{how}"' for how in mods["said_how"]))
            # What was answered, in the words of the question it was answered to: never a stored internal value,
            # and not a second time what the duration above already says (M3.14a).
            words = self._in_words(o)
            if words and words not in {str(mods.get(k)) for k in ("onset", "duration", "severity")}:
                parts.append(f"answer: {words}")
            if not o.confirmed:
                parts.append("[not yet confirmed by you]")
            return "- " + " ".join(parts)

        def section(title: str, rows: list[str]) -> list[str]:
            return [title, *(rows or ["- None recorded"]), ""]

        lines = ["Feeltriva consultation summary"]
        if self._bundle.synthetic:
            lines.append("SAMPLE INFORMATION - synthetic fixture mode - not a medical assessment")
        lines += [f"Prepared: {self._now().date().isoformat()}", ""]
        if incomplete:  # E199: said, never left to look complete
            lines += ["Some of what you wrote could not be read yet, so this summary may be missing details.", ""]
        demo = session.demographics or {}
        context = (
            [f"- Age: {demo['age_years']} years"] if demo.get("age_years") is not None else ["- Age: not provided"]
        )
        if demo.get("gender_identity"):
            context.append(f"- Gender identity (self-described): {demo['gender_identity']}")
        # Answers about clinically relevant context (M3.9), in words, apart from the self-described gender.
        answered = demo.get(CONTEXT) or {}
        for asked_about in self._bundle.questions:
            entry = answered.get(asked_about.feature_id) if asked_about.stores == "context" else None
            if not isinstance(entry, dict):
                continue
            item = self._bundle.feature(asked_about.feature_id)
            in_words = (
                "Prefer not to answer"
                if entry.get("prefer_not_to_answer")
                else answer_in_words(asked_about.answer_schema, entry.get("value"))
                or {"present": "Yes", "absent": "No", "uncertain": "Not sure"}.get(str(entry.get("presence")), "")
            )
            context.append(f"- {item.preferred_name if item else 'Context'}: {in_words}")
        lines += section("Context", context)
        lines += section("Reported by you", [describe(o) for o in current if o.presence == "present"])
        lines += section("Explicitly not present", [describe(o) for o in current if o.presence == "absent"])
        lines += section(
            "Unclear or needing clarification", [describe(o) for o in current if o.presence == "uncertain"]
        )
        answer_rows = []
        for a in answers:
            q = self._bundle.question(a.question_id)
            said = answer_in_words(q.answer_schema, a.value) if q else None
            # A question that is no longer in the rule set, or an answer its options no longer hold, is listed
            # without inventing words for it.
            wording = q.wording if q else "A question that is no longer asked."
            answer_rows.append(f"- {wording} Answer: {said or 'recorded, and cannot be shown in words'}")
        lines += section("Follow-up answers", answer_rows)
        if latest is not None and latest.observation_version == session.observation_version:
            lines += section("Next step from the latest assessment", [f"- {latest.next_action.get('text', '')}"])
            if latest.candidates:
                lines += section(
                    "Provisional possible explanations (not a diagnosis)",
                    [f"- {c['name']}" for c in latest.candidates],
                )
            if latest.unknowns:
                lines += section("Still uncertain", [f"- {u}" for u in latest.unknowns])
        else:
            lines += section("Assessment", ["- No assessment is available for the current details."])
        lines.append(
            "This summary contains information reported by the user. It is not a diagnosis. "
            "Details not mentioned were not assessed and are not assumed to be absent."
        )
        return "\n".join(lines)

    def delete_session(self, principal: Principal, session_id: uuid.UUID, idempotency_key: str) -> dict[str, Any]:
        principal.require_scope("assessment:delete")

        def fn(_: uuid.UUID, seal: Seal) -> dict[str, Any]:
            self._load(principal, session_id, allow_expired=True)
            receipt_id = f"del_{uuid.uuid4().hex}"
            # The store removes the content, and with it the answers kept for retries of earlier requests,
            # which hold what the person was told. Only this receipt is kept. Backups, traces and object
            # storage have no purge job that reports back, so completion is not claimed.
            body = sc.dump(
                sc.DeletionReceipt(session_id=session_id, status="deletion_scheduled", receipt_id=receipt_id)
            )
            if not self._store.delete(principal.subject, session_id, seal(body), self._now()):
                raise not_found()  # deleted by another request in the meantime
            self._audit(principal, session_id, "session_deleted", receipt_id=receipt_id)
            return body

        return self._idempotent(principal, idempotency_key, "delete_session", session_id, None, fn)

    def _explained(
        self, candidates: list[sc.Candidate], found: dict[str, EvidenceRecord], current: list[StoredObservation]
    ) -> tuple[list[sc.Candidate], dict[str, int]]:
        """M5.3: each shown explanation written by the model from its reviewed evidence, and checked
        (`feeltriva_llm.grounding`). One that fails the check, or cannot be written, keeps the reviewed text.
        The model is sent the names of the confirmed details and the evidence, never the person's own words."""
        explainer = self._explainer
        assert explainer is not None
        names = {f.feature_id: f.preferred_name for f in self._bundle.features}
        symptoms = [name for f in self._bundle.features for name in (f.preferred_name, *f.aliases)]
        shown = [c.name for c in candidates]
        others = [c.name for c in self._bundle.candidates if c.name not in shown]

        def write(candidate: sc.Candidate) -> GroundingCheck | None:
            items = [EvidenceItem(e, found[e].excerpt) for e in candidate.evidence_ids]
            details = sorted(
                {
                    names[o.feature_id]
                    for o in current
                    if o.observation_id in candidate.supporting_observation_ids and o.feature_id in names
                }
            )
            try:
                result = explainer.explain({"possible_explanation": candidate.name, "details": details}, items)
            except ExplanationError:
                return None  # an outage, a refusal or a malformed answer: the reviewed text stays
            return check_explanation(
                result,
                {item.evidence_id: item.text for item in items},
                symptoms=symptoms,
                shown_conditions=shown,
                other_conditions=others,
            )

        with ThreadPoolExecutor(max_workers=len(candidates)) as pool:
            checks = list(pool.map(write, candidates))
        kept = [
            c.model_copy(update={"explanation": check.text, "generated_explanation": sc.GeneratedExplanation(
                text=check.text, evidence_ids=list(check.evidence_ids))})
            if check is not None and check.text else c
            for c, check in zip(candidates, checks, strict=True)
        ]  # fmt: skip
        return kept, {
            "explanations_written": sum(1 for check in checks if check is not None and check.text),
            "explanations_reviewed_text": sum(1 for check in checks if check is None or not check.text),
            "sentences_withheld": sum(check.withheld for check in checks if check is not None),
        }
