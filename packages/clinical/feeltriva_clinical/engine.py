"""Deterministic screening and question selection over a validated bundle."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .bundle import CandidateDef, Question, QuestioningDef, ReleaseBundle, Rule
from .rules import Facts, evaluate, referenced_features


@dataclass(frozen=True)
class Screening:
    escalation: Rule | None
    scope_exclusion: Rule | None


def screen(bundle: ReleaseBundle, facts: Facts) -> Screening:
    """Urgency and scope rules. Runs on every observation change, before any ranking."""
    escalation = scope = None
    for rule in sorted(bundle.rules, key=lambda r: r.priority):
        if evaluate(rule.condition_ast, facts) is not True:
            continue
        if rule.action.type == "escalate" and escalation is None:
            escalation = rule
        elif rule.action.type == "exclude_from_scope" and scope is None:
            scope = rule
    return Screening(escalation, scope)


# How much an answer asks of the person, by the kind of answer: a tap, a choice, something to work out, writing.
BURDEN = {
    "yes_no_unsure": 1,
    "single_choice": 2,
    "multiple_choice": 3,
    "number": 3,
    "duration": 3,
    "date": 3,
    "free_text": 4,
}
SAFETY, ESSENTIAL, INFORMATIVE, OTHER = "safety", "essential", "informative", "other"


@dataclass(frozen=True)
class RankedQuestion:
    """A question that can be asked now, with why it stands where it does in the order."""

    question: Question
    reason: str
    # The earliest urgency or scope rule, by its priority, that this answer could decide; None when there is none.
    open_rule_priority: int | None
    # How many possible explanations that are not decided yet depend on this answer.
    open_candidates: int
    burden: int


def question_order(bundle: ReleaseBundle, facts: Facts) -> list[RankedQuestion]:
    """The questions that can be asked now, in the order they are asked (M3.8).

    1. Safety: the answer could decide an urgency or scope rule that is not decided yet. The earlier rule first.
    2. Missing essentials: the reviewer marked the question as needed whatever else is known.
    3. Information value: the answer bears on possible explanations that are not decided yet; more of them first.
       This is counted from the reviewed conditions of the bundle only, never from data counts.
    4. Burden: the easier kind of answer first.
    Then the reviewer's own order, then the question's ID, so that the order is always the same.

    A question is never repeated: one whose detail has been observed is not in the list. None is left out either:
    the policy orders, it does not end the questioning.
    """
    open_rules = [
        (rule.priority, set(referenced_features(rule.condition_ast)))
        for rule in bundle.rules
        if evaluate(rule.condition_ast, facts) is None
    ]
    open_candidates = [
        set(referenced_features(candidate.condition_ast))
        for candidate in questioning(bundle)
        if evaluate(candidate.condition_ast, facts) is None
    ]
    ranked = []
    for q in bundle.questions:
        if q.narrows or facts.presence.get(q.feature_id) not in (None, "not_asked"):
            continue
        if q.applicability is not None and evaluate(q.applicability, facts) is not True:
            continue
        deciding = [priority for priority, named in open_rules if q.feature_id in named]
        bearing = sum(1 for named in open_candidates if q.feature_id in named)
        reason = SAFETY if deciding else ESSENTIAL if q.essential else INFORMATIVE if bearing else OTHER
        ranked.append(
            RankedQuestion(
                question=q,
                reason=reason,
                open_rule_priority=min(deciding) if deciding else None,
                open_candidates=bearing,
                burden=BURDEN.get(str(q.answer_schema.get("type")), max(BURDEN.values())),
            )
        )
    tier = {SAFETY: 0, ESSENTIAL: 1, INFORMATIVE: 2, OTHER: 3}
    return sorted(
        ranked,
        key=lambda r: (
            tier[r.reason],
            r.open_rule_priority if r.reason == SAFETY else 0,
            -r.open_candidates if r.reason == INFORMATIVE else 0,
            r.burden,
            r.question.priority,
            r.question.question_id,
        ),
    )


def next_question(bundle: ReleaseBundle, facts: Facts, asked: int = 0) -> Question | None:
    """The question to ask now, by the policy of `question_order`; when none is left, a follow-up that narrows the
    possible explanations (`follow_up`; `asked`: how many follow-ups were answered). One at a time; no repeats."""
    order = question_order(bundle, facts)
    return order[0].question if order else follow_up(bundle, facts, asked)


MAX_FOLLOW_UPS = 10  # E154: at most this many follow-ups a conversation (a limit on the person's burden)
# A review after this many questions (the owner's decision of 2026-12-24), switched off on 2026-12-28 after the owner's audit:
# it lost five urgent handoffs that ordinary follow-up questions found at questions 6 to 10. None: no review (the product).
# Kept for offline evaluation only (`evaluations.consultation --strategy adaptive`).
REVIEW_AFTER: int | None = None
# The owner's proposal of 2026-12-28 (offline evaluation only): with the review, the questions may not end only because no
# condition meets its minimum yet; they go on as before the review. Off in the product (the review itself is off).
REVIEW_GUARDED = False
SHOWN = 3  # possible explanations shown at most


def follow_up(bundle: ReleaseBundle, facts: Facts, asked: int) -> Question | None:
    """The next follow-up, or None. The steps and their order are those of `_choose`."""
    return _choose(bundle, facts, asked)[0]


def follow_up_reason(bundle: ReleaseBundle, facts: Facts, asked: int) -> str:
    """The step that chose the next follow-up ("safety", "a detail given", "details the leaders share", "split the leaders",
    "change what is shown"), or why there is none ("question limit", "review after five: nothing useful left", "enough to
    rank: no answer would change what is shown", "no remaining useful question", "nothing said is linked to a condition")."""
    return _choose(bundle, facts, asked)[1]


def _choose(bundle: ReleaseBundle, facts: Facts, asked: int, hold: bool = True) -> tuple[Question | None, str]:
    """The next follow-up and the step that chose it, or None and why the questions end (E153, E154, E169; milestone 4B).

    Four decisions, kept apart, each a reason to ask; there is no number of questions to reach, and at most
    MAX_FOLLOW_UPS are asked (a limit on the person's burden):

    1. Safety: an urgency rule that what the person said has opened (a detail of it is there) and that is not decided yet;
       its first unknown detail is asked, the rule checked first first.
    2. The complaint: a question its source asks after a detail that is there ("how strong is the pain"), in the source's
       order (E169).
    3. Enough to rank: while the leading conditions lack the details they need, the detail linked to most of them.
    4. Whether another answer would change what is shown: once they have them, a detail whose "yes" or "no" would change
       which conditions are among the SHOWN shown; the one that would change it both ways, then the one linked to most of
       the conditions in play. Nothing is asked when no answer could change the result. (E154 stopped as soon as at most
       SHOWN conditions led with the details they need.)

    Concepts shown in the same words (`standing_groups`) are counted once. A detail already known is never asked again.
    An intimate question waits in steps 3 and 4 while nothing intimate was said (`_held`, E210); it is asked when nothing
    else is left.
    """
    if asked >= MAX_FOLLOW_UPS:
        return None, "question limit"
    groups = standing_groups(bundle)
    # A concept shown like one already recorded is not asked about: that would ask again what was said (it stays unknown).
    recorded = {groups[f] for f, p in facts.presence.items() if f in groups and p not in (None, "not_asked")}
    askable: dict[str, Question] = {}
    for q in sorted(bundle.questions, key=lambda q: (q.priority, q.question_id)):
        if (
            q.narrows
            and facts.presence.get(q.feature_id) in (None, "not_asked")
            and groups.get(q.feature_id) not in recorded
        ):
            askable.setdefault(q.feature_id, q)
    safety = _safety(bundle, facts, askable)
    if safety is not None:
        return safety, "safety"
    held = _held(bundle, facts, askable) if hold else set()
    full, askable = askable, {f: q for f, q in askable.items() if f not in held}
    for q in sorted(bundle.questions, key=lambda q: (q.priority, q.question_id)):
        if q.narrows and q.applicability and facts.presence.get(q.feature_id) in (None, "not_asked"):
            if evaluate(q.applicability, facts) is True:
                return q, "a detail given"
    linked = [(c, set(c.condition_ast["features"])) for c in questioning(bundle) if c.condition_ast["op"] == "at_least"]
    if not linked:
        return None, "nothing said is linked to a condition"
    if REVIEW_AFTER is not None and asked >= REVIEW_AFTER:
        late = _material(linked, facts, groups, askable, top_only=True)
        if late is not None:
            return late, "change what is shown"
        met = any(_standing(c, f, facts, groups)[0] >= c.condition_ast["n"] for c, f in linked)
        if not REVIEW_GUARDED or met:
            return None, "review after five: nothing useful left"
        # Guarded: nothing meets its minimum yet, so the questions go on as before the review.
    best = max(_standing(c, features, facts, groups) for c, features in linked)
    if best[0] == 0:
        return None, "nothing said is linked to a condition"
    leaders = [(c, features) for c, features in linked if _standing(c, features, facts, groups) == best]
    enough = all(best[0] >= c.condition_ast["n"] for c, _ in leaders)
    if enough and len(leaders) <= SHOWN:
        found = _material(linked, facts, groups, askable) or _material(linked, facts, groups, full)
        return (
            (found, "change what is shown") if found else (None, "enough to rank: no answer would change what is shown")
        )
    ranked = []
    for q in bundle.questions:
        if full.get(q.feature_id) is not q:
            continue
        # E162: only the links a "no" counts on; a detail only archives 11 and 14 link cannot tell the leaders apart.
        among = sum(
            q.feature_id in features and (c.counts_against is None or q.feature_id in c.counts_against)
            for c, features in leaders
        )
        if among == 0 or (enough and among == len(leaders)):
            continue  # tells the leaders nothing apart, or helps none of them
        if q.feature_id in held and (enough or len(leaders) < 2 or among < len(leaders)):
            continue  # an intimate detail waits unless every leading condition lists it (E210)
        ranked.append((abs(2 * among - len(leaders)) if enough else -among, q.question_id, q))
    if ranked:
        return min(ranked)[2], "split the leaders" if enough else "details the leaders share"
    if held:
        return _choose(bundle, facts, asked, hold=False)  # nothing else is left: the intimate question is asked
    return None, "no remaining useful question"


def _standing(
    candidate: CandidateDef | QuestioningDef, features: set[str], facts: Facts, groups: dict[str, str]
) -> tuple[int, int, int]:
    """How far a condition stands by what is known (E153, E160, E162). Concepts shown alike, or read from one expression of
    the person (`Facts.same_expression`), are one piece of evidence."""
    against = candidate.counts_against

    def key(f: str) -> str:
        f = facts.same_expression.get(f, f)
        return groups.get(f, f)

    present = {key(f) for f in features if facts.presence.get(f) == "present"}
    reliable = {key(f) for f in features if facts.presence.get(f) == "present" and (against is None or f in against)}
    absent = {key(f) for f in features if facts.presence.get(f) == "absent" and (against is None or f in against)}
    return len(present), len(reliable), -len(absent)


def _safety(bundle: ReleaseBundle, facts: Facts, askable: dict[str, Question]) -> Question | None:
    """The first unknown detail of an urgency rule that what was said has opened and that is not decided (4B)."""
    for rule in sorted(bundle.rules, key=lambda r: r.priority):
        if rule.action.type != "escalate" or evaluate(rule.condition_ast, facts) is not None:
            continue
        named = referenced_features(rule.condition_ast)
        if any(facts.presence.get(f) == "present" for f in named):
            for feature in named:
                if feature in askable:
                    return askable[feature]
    return None


def _material(linked: list[tuple[CandidateDef | QuestioningDef, set[str]]], facts: Facts, groups: dict[str, str],
              askable: dict[str, Question], top_only: bool = False) -> Question | None:  # fmt: skip
    """A question whose answer would change which conditions are shown on their details, or None (4B, decision 4).

    Only conditions near the top are weighed: those within one detail of the leaders. A question counts
    when a "yes" would give one of them more matching details than a condition now shown, or a free place among the
    shown. Details said not to be there are left out of this comparison, so a run of "no" answers does not bring forward
    conditions that share little with the complaint. The detail of the conditions that share most with what was said
    comes first, then the one linked to more of them."""
    standing = {c.disease_id: _standing(c, f, facts, groups) for c, f in linked}
    met = sorted((tuple(-x for x in standing[c.disease_id]), c.disease_id) for c, _ in linked
                 if standing[c.disease_id][0] >= c.condition_ast["n"])  # fmt: skip
    if not met:
        return None
    lead = -met[0][0][0]
    shown = met[:SHOWN]
    near = [(c, f) for c, f in linked if standing[c.disease_id][0] >= max(1, lead - 1)]
    floor = (-shown[-1][0][0], -shown[-1][0][1])  # matching details of the last one shown, and of them the reliable
    if top_only:  # after the review: only a change of the first condition shown counts (or a free place)
        floor = (-shown[0][0][0], -shown[0][0][1])
    by_feature: dict[str, list[tuple[CandidateDef | QuestioningDef, set[str]]]] = {}
    for c, features in near:
        for f in features:
            if f in askable:
                by_feature.setdefault(f, []).append((c, features))
    on_show = {d for _, d in shown}
    choice = None
    for feature, touched in by_feature.items():
        known = Facts({**facts.presence, feature: "present"}, facts.fields)
        moved = False
        for c, features in touched:
            st = _standing(c, features, known, groups)
            if c.disease_id not in on_show and st[0] >= c.condition_ast["n"] and (len(shown) < SHOWN or st[:2] > floor):
                moved = True  # would be shown: a place is free, or more matching details than one shown now
        if moved:
            # The detail of the conditions that share most with what the person said comes first, then the one linked to more.
            key = (
                -max(standing[c.disease_id][0] for c, _ in touched),
                -len(touched),
                askable[feature].question_id,
            )
            choice = min(choice, (key, feature)) if choice else (key, feature)
    return askable[choice[1]] if choice else None


_GROUPS: dict[int, tuple[object, dict[str, str]]] = {}


def standing_groups(bundle: ReleaseBundle) -> dict[str, str]:
    """Milestone 4B (the owner's audit of 2026-12-24): for each concept, the key of the concepts shown to the person in the
    same words: the same name, the same question, or a shared name or alias. A concept shown like no other is its own key.
    Counting a condition's details by key counts such concepts once; it never makes one stand for another, and it decides
    nothing about whether they are one concept (a reviewer's decision)."""
    held = _GROUPS.get(id(bundle))
    if held is not None and held[0] is bundle:
        return held[1]
    parent: dict[str, str] = {}

    def root(x: str) -> str:
        while parent.get(x, x) != x:
            x = parent[x]
        return x

    def join(ids: list[str]) -> None:
        for other in ids[1:]:
            a, b = root(ids[0]), root(other)
            if a != b:
                parent[max(a, b)] = min(a, b)

    by_words: dict[str, list[str]] = {}
    for f in getattr(bundle, "features", []):
        for text in {f.preferred_name, *f.aliases}:
            by_words.setdefault("w:" + " ".join(text.replace("_", " ").lower().split()), []).append(f.feature_id)
    for q in bundle.questions:
        by_words.setdefault("q:" + " ".join(q.wording.lower().split()), []).append(q.feature_id)
    alike: set[str] = set()
    for ids in by_words.values():
        if len(set(ids)) > 1:
            join(sorted(set(ids)))
            alike.update(ids)
    groups = {x: root(x) for x in alike}
    _GROUPS[id(bundle)] = (bundle, groups)
    return groups


def stop_reason(bundle: ReleaseBundle, facts: Facts, asked: int) -> str:
    """Why the follow-up questions ended, in words; "not stopped" while a question remains (the reviewed questions of
    `question_order` come first and are not counted here)."""
    question, reason = _choose(bundle, facts, asked)
    return "not stopped" if question is not None else reason


def questioning(bundle: ReleaseBundle) -> list[CandidateDef] | list[QuestioningDef]:
    """The conditions the questions are chosen over (E209): the bundle's own list, kept apart from what is shown and
    described; the candidates for a bundle without one."""
    chosen = getattr(bundle, "questioning", None)
    return bundle.candidates if chosen is None else chosen


# E210 (the owner's audit of cc8b383): the words that make a question intimate, and those of what a person says that make
# such questions fitting. Words only, pending a reviewer; nothing is inferred about sex, pregnancy or whether a question
# applies, and a warning sign is never held back.
_INTIMATE = re.compile(
    r"\b(vagin\w*|penis|genital\w*|testic\w*|scrotum|vulva\w*|erections?|sex\w*|intercourse|semen|ejaculat\w*|"
    r"pregnan\w*|menstrua\w*|periods?|miscarri\w*|urine|urinat\w*|pee|peeing|bladder|breasts?|nipples?|anus|anal|"
    r"rectum|rectal)\b",
    re.I,
)
_OPENS_INTIMATE = re.compile(
    r"\b(lower (belly|abdomen|abdominal)|pelvi\w*|groin|suprapubic|stool|bowel|menopaus\w*)", re.I
)


def intimate(text: str) -> bool:
    """Whether a question's words are intimate (E210)."""
    return bool(_INTIMATE.search(text))


def _held(bundle: ReleaseBundle, facts: Facts, askable: dict[str, Question]) -> set[str]:
    """The intimate questions that wait (E210): all of them, warning signs apart, while nothing the person has is intimate
    or about the lower belly, pelvis, groin or stool, by its name or its question."""
    names = {f.feature_id: f.preferred_name for f in getattr(bundle, "features", [])}
    has = {f for f, p in facts.presence.items() if p == "present"}
    said = [names.get(f, "") for f in has] + [q.wording for q in bundle.questions if q.feature_id in has]
    if any(intimate(t) or _OPENS_INTIMATE.search(t) for t in said):
        return set()
    signs = {f for r in bundle.rules if r.action.type == "escalate" for f in referenced_features(r.condition_ast)}
    return {f for f, q in askable.items() if f not in signs and intimate(q.wording)}
