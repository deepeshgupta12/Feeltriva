"""Deterministic screening and question selection over a validated bundle."""

from __future__ import annotations

from dataclasses import dataclass

from .bundle import CandidateDef, Question, ReleaseBundle, Rule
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
        for candidate in bundle.candidates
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
SHOWN = 3  # possible explanations shown at most


def follow_up(bundle: ReleaseBundle, facts: Facts, asked: int) -> Question | None:
    """The next follow-up, or None (E153, E154, E169; milestone 4B after the owner's audit of 2026-12-24).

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
    """
    if asked >= MAX_FOLLOW_UPS:
        return None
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
        return safety
    for q in sorted(bundle.questions, key=lambda q: (q.priority, q.question_id)):
        if q.narrows and q.applicability and facts.presence.get(q.feature_id) in (None, "not_asked"):
            if evaluate(q.applicability, facts) is True:
                return q
    linked = [(c, set(c.condition_ast["features"])) for c in bundle.candidates if c.condition_ast["op"] == "at_least"]
    if not linked:
        return None
    best = max(_standing(c, features, facts, groups) for c, features in linked)
    if best[0] == 0:
        return None
    leaders = [(c, features) for c, features in linked if _standing(c, features, facts, groups) == best]
    enough = all(best[0] >= c.condition_ast["n"] for c, _ in leaders)
    if enough and len(leaders) <= SHOWN:
        return _material(linked, facts, groups, askable)
    ranked = []
    for q in bundle.questions:
        if askable.get(q.feature_id) is not q:
            continue
        # E162: only the links a "no" counts on; a detail only archives 11 and 14 link cannot tell the leaders apart.
        among = sum(
            q.feature_id in features and (c.counts_against is None or q.feature_id in c.counts_against)
            for c, features in leaders
        )
        if among == 0 or (enough and among == len(leaders)):
            continue  # tells the leaders nothing apart, or helps none of them
        ranked.append((abs(2 * among - len(leaders)) if enough else -among, q.question_id, q))
    return min(ranked)[2] if ranked else None


def _standing(
    candidate: CandidateDef, features: set[str], facts: Facts, groups: dict[str, str]
) -> tuple[int, int, int]:
    """How far a condition stands by what is known (E153, E160, E162), concepts shown alike counted once."""
    against = candidate.counts_against
    present = {groups.get(f, f) for f in features if facts.presence.get(f) == "present"}
    reliable = {
        groups.get(f, f) for f in features if facts.presence.get(f) == "present" and (against is None or f in against)
    }
    absent = {
        groups.get(f, f) for f in features if facts.presence.get(f) == "absent" and (against is None or f in against)
    }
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


def _material(linked: list[tuple[CandidateDef, set[str]]], facts: Facts, groups: dict[str, str],
              askable: dict[str, Question]) -> Question | None:  # fmt: skip
    """A question whose answer would change which conditions are shown on their details, or None (4B, decision 4).

    Only conditions near the top are weighed: those that meet their minimum and stand within one detail of the leaders.
    An answer counts when it would lift one of them strictly above a condition now shown, or drop a shown one strictly
    below one not shown; conditions that only trade places on their names do not count. The detail that would change it
    both ways comes first, then the one linked to more of those conditions."""
    standing = {c.disease_id: _standing(c, f, facts, groups) for c, f in linked}
    met = sorted((tuple(-x for x in standing[c.disease_id]), c.disease_id) for c, _ in linked
                 if standing[c.disease_id][0] >= c.condition_ast["n"])  # fmt: skip
    if not met:
        return None
    lead = -met[0][0][0]
    shown = met[:SHOWN]
    near = [(c, f) for c, f in linked if standing[c.disease_id][0] >= max(1, lead - 1)]
    floor = shown[-1][0]  # the standing of the last one shown (sorted keys: smaller is better)
    rest = [key for key, _ in met[SHOWN:]]
    by_feature: dict[str, list[tuple[CandidateDef, set[str]]]] = {}
    for c, features in near:
        for f in features:
            if f in askable:
                by_feature.setdefault(f, []).append((c, features))
    on_show = {d for _, d in shown}
    choice = None
    for feature, touched in by_feature.items():
        changes = 0
        for answer in ("present", "absent"):
            known = Facts({**facts.presence, feature: answer}, facts.fields)
            moved = False
            for c, features in touched:
                st = _standing(c, features, known, groups)
                key = tuple(-x for x in st)
                if (
                    c.disease_id not in on_show
                    and st[0] >= c.condition_ast["n"]
                    and (len(shown) < SHOWN or key < floor)
                ):
                    moved = True  # would be shown: a place is free, or above one shown now
                if c.disease_id in on_show and rest and key > rest[0]:
                    moved = True  # would fall below one not shown now
            changes += moved
        if changes:
            key2 = (-changes, -len(touched), askable[feature].question_id)
            choice = min(choice, (key2, feature)) if choice else (key2, feature)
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
