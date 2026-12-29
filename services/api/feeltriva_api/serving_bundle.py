"""The serving bundle, assembled from the current releases (M2.5f).

In clinical mode the service loads one file, the serving bundle. This module builds that file
from what has been approved and published, and from nothing else:

- the rules and questions of the current rule release;
- the features of the current mapping release, which must hold every feature a rule or a
  question names;
- the four response texts of the approved set;
- the current knowledge release, if there is one, by its ID. It must be pinned to the current
  mapping release. Its possible explanations and their citations are taken from it (M5.7, E153).

A part that is missing or not approved is named, and nothing is assembled. An assembled bundle
passes the clinical-mode checks. In clinical mode the service also refuses to start unless the
bundle it loaded is exactly what the current releases give, so a file that was edited, or
assembled before a release changed, is not served.

Assembling changes nothing in the database and switches nothing on.

Run `python -m feeltriva_api.serving_bundle` to write the file (by default to
`data/derived/serving_bundle.json`, outside Git).
"""

from __future__ import annotations

import argparse
import json
import math
import re
from collections import defaultdict
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from feeltriva_clinical import BundleError, ReleaseBundle, referenced_features, validate_bundle
from feeltriva_clinical.bundle import CandidateDef, EvidenceItem, Feature, Question, QuestioningDef, Rule, Templates
from sqlalchemy import select

from . import publishing
from .auth import Principal
from .condition_names import shown_name, source_title
from .db import Database
from .description_checks import withheld_pages, withheld_sources
from .models import ChoiceWords, PlainWords, PublishedKnowledge, PublishedMapping, ResponseTextSet, RuleRelease

DEFAULT_PATH = Path(__file__).resolve().parents[3] / "data" / "derived" / "serving_bundle.json"


def _assemble(tx: Any) -> tuple[ReleaseBundle | None, dict[str, Any], list[str]]:
    """The bundle the current releases give, what it was built from, and everything that keeps it from existing."""
    problems: list[str] = []
    rule = tx.scalars(select(RuleRelease).where(RuleRelease.is_current)).first()
    mapping = publishing.current(tx, PublishedMapping)
    knowledge = publishing.current(tx, PublishedKnowledge)
    approved = tx.scalars(
        select(ResponseTextSet).where(ResponseTextSet.status == "approved").order_by(ResponseTextSet.set_id)
    ).all()
    texts = approved[0] if len(approved) == 1 else None
    if rule is None:
        problems.append("no rule release is current")
    if mapping is None:
        problems.append("no mapping release is current")
    if not approved:
        problems.append("the response texts are not approved")
    elif len(approved) > 1:
        problems.append("more than one set of response texts is approved: " + ", ".join(row.set_id for row in approved))
    if knowledge is not None and mapping is not None and knowledge.mapping_release != mapping.release_id:
        problems.append(
            f"the current knowledge release {knowledge.release_id} is pinned to the mapping release "
            f"{knowledge.mapping_release}, which is not the current one ({mapping.release_id})"
        )
    parts = {
        "rule_release": {"release_id": rule.release_id, "sha256": rule.sha256} if rule is not None else None,
        "mapping_release": {"release_id": mapping.release_id, "sha256": mapping.sha256}
        if mapping is not None
        else None,
        "response_texts": (
            {
                "set_id": texts.set_id,
                "version": texts.version,
                "fingerprint": texts.fingerprint,
                "by": texts.approved_by,
            }
            if texts is not None
            else None
        ),
        "knowledge_release": (
            {
                "release_id": knowledge.release_id,
                "sha256": knowledge.sha256,
                "mapping_release": knowledge.mapping_release,
            }
            if knowledge is not None
            else None
        ),
    }
    plain = {row.feature_id: row for row in tx.scalars(select(PlainWords).order_by(PlainWords.feature_id))}
    parts["plain_words"] = {
        "count": len(plain),
        "sha256": publishing.digest({r.feature_id: [r.name, r.question] for r in plain.values()}),
    }
    choices = list(tx.scalars(select(ChoiceWords).order_by(ChoiceWords.feature_id)))
    parts["choice_words"] = {  # E2E1f3a: the wording of the questions with several answers, a reviewer's included
        "count": len(choices),
        "sha256": publishing.digest({r.feature_id: [r.question, r.answers, r.follows] for r in choices}),
    }
    if rule is None or mapping is None or texts is None:
        return None, parts, problems
    asked_as = source_questions(mapping.content)

    def shown_and_read(entry: dict[str, Any]) -> tuple[str, list[str]]:
        """E2E1c1 (E165, BUG-056): shown in everyday words when it has them; read by its stored name and aliases."""
        stored = asked_as.get(entry["feature_id"], entry["preferred_name"])
        aliases = [stored] if entry["feature_id"] in asked_as else [stored, *(entry.get("aliases") or [])]
        words = plain.get(entry["feature_id"])
        return (words.name if words is not None else stored), list(dict.fromkeys(aliases))

    features = [
        Feature(
            feature_id=entry["feature_id"],
            preferred_name=shown_and_read(entry)[0],
            kind=entry["kind"],
            value_type=entry["value_type"],
            aliases=shown_and_read(entry)[1],
            status="approved",
        )
        for entry in mapping.content["features"]
    ]
    rules = [Rule(**entry, status="approved") for entry in rule.content["rules"]]
    questions = [question_of(entry) for entry in rule.content["questions"]]
    named = {feature for entry in rules for feature in referenced_features(entry.condition_ast)}
    named |= {question.feature_id for question in questions}
    missing = sorted(named - {feature.feature_id for feature in features})
    if missing:
        shown = ", ".join(missing[:5]) + (" ..." if len(missing) > 5 else "")
        problems.append(
            f"{len(missing)} features the rules or questions name are not in the current mapping release "
            f"{mapping.release_id}: {shown}"
        )
    if problems:
        return None, parts, problems
    candidates, evidence = (
        _possible_explanations(knowledge.content, mapping.content, datetime.now(UTC))
        if knowledge is not None
        else ([], [])
    )
    # A source's question is asked in the source's words or not at all: not as "Have you noticed ...?" (E161).
    unasked = [feature for feature in features if feature.feature_id not in asked_as]
    questions += _follow_ups(candidates, unasked, {question.feature_id for question in questions})
    questions = [  # E2E1c1: a follow-up in the everyday question; a reviewed question keeps the reviewer's wording
        q.model_copy(update={"wording": plain[q.feature_id].question}) if q.narrows and q.feature_id in plain else q
        for q in questions
    ]
    questions += _choice_questions(choices, mapping.content, {feature.feature_id for feature in features})
    bundle = ReleaseBundle(
        bundle_id=rule.bundle_id,
        rules_version=rule.release_id,
        knowledge_release_id=knowledge.working_id if knowledge is not None else None,
        knowledge_version=knowledge.release_id if knowledge is not None else None,
        synthetic=False,
        status="approved",
        features=features,
        rules=rules,
        questions=questions,
        candidates=candidates,
        evidence=evidence,
        templates=Templates(**texts.texts),
        # E209: every condition chooses the questions, whatever is shown or described of it.
        questioning=[
            QuestioningDef(
                disease_id=c.disease_id, condition_ast=c.condition_ast, counts_against=c.counts_against, status=c.status
            )
            for c in candidates
        ],
    )
    try:
        validate_bundle(bundle, clinical_mode=True)
    except BundleError as error:
        return None, parts, [f"the assembled bundle fails the clinical-mode check: {error}"]
    return bundle, parts, []


def _described(bundle: ReleaseBundle | None, parts: dict[str, Any], problems: list[str]) -> dict[str, Any]:
    described: dict[str, Any] = {"assembled": bundle is not None, "problems": problems, "built_from": parts}
    if bundle is not None:
        described.update(
            {
                "bundle_id": bundle.bundle_id,
                "rules_version": bundle.rules_version,
                "knowledge_version": bundle.knowledge_version,
                "sha256": publishing.digest(bundle.model_dump()),
                "rules": len(bundle.rules),
                "features": len(bundle.features),
                "questions": len(bundle.questions),
                "candidates": len(bundle.candidates),
                "evidence": len(bundle.evidence),
                "response_texts": len(Templates.model_fields),
            }
        )
    return described


def assemble(db: Database) -> tuple[ReleaseBundle | None, dict[str, Any]]:
    """The serving bundle the current releases give (None when a part is missing), and its description."""
    with db.transaction(None) as tx:
        bundle, parts, problems = _assemble(tx)
        return bundle, _described(bundle, parts, problems)


def preview(db: Database, principal: Principal) -> dict[str, Any]:
    """What the serving bundle would hold now, or what keeps it from being assembled. For reviewers only."""
    principal.require_role("reviewer")
    return assemble(db)[1]


def verify_serving(db: Database, loaded: ReleaseBundle) -> None:
    """Refuse a loaded bundle that is not exactly what the current releases give."""
    bundle, described = assemble(db)
    if bundle is None:
        raise RuntimeError(
            "clinical mode requires a serving bundle the current releases give; missing: "
            + "; ".join(described["problems"])
        )
    if bundle != loaded:
        ours, theirs = bundle.model_dump(), loaded.model_dump()
        differing = sorted(key for key in ours if ours[key] != theirs[key])
        raise RuntimeError(
            "the loaded bundle is not what the current releases give; it differs in: " + ", ".join(differing)
        )


def write(db: Database, path: Path = DEFAULT_PATH) -> dict[str, Any]:
    """Write the serving bundle to a file, with a second file that says what it was built from."""
    bundle, described = assemble(db)
    if bundle is None:
        return described
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(bundle.model_dump(), indent=1, sort_keys=True, ensure_ascii=False) + "\n", "utf-8")
    manifest = path.with_suffix(".manifest.json")
    manifest.write_text(json.dumps(described, indent=1, sort_keys=True, ensure_ascii=False) + "\n", "utf-8")
    return {**described, "path": str(path), "manifest": str(manifest)}


def main() -> int:
    from .settings import get_settings

    parser = argparse.ArgumentParser(description="Assemble the serving bundle from the current releases.")
    parser.add_argument("--out", type=Path, default=DEFAULT_PATH, help="where to write the bundle file")
    args = parser.parse_args()
    settings = get_settings()
    url = settings.migration_database_url or settings.database_url
    if not url:
        raise SystemExit("MIGRATION_DATABASE_URL or DATABASE_URL is required")
    result = write(Database(url), args.out)
    for name, part in result["built_from"].items():
        print(f"{name}: {part if part is not None else 'none'}")
    if not result["assembled"]:
        for problem in result["problems"]:
            print("MISSING", problem)
        print("nothing was written")
        return 1
    print(
        f"serving bundle {result['rules_version']}: {result['rules']} rules, {result['features']} features, "
        f"{result['questions']} questions, {result['response_texts']} response texts, "
        f"{result['candidates']} candidates; SHA-256 {result['sha256']}"
    )
    print(f"written to {result['path']}")
    print("it passes the clinical-mode checks; writing it serves nothing and switches nothing on")
    return 0


def question_of(entry: dict[str, Any]) -> Question:
    """A question of a published rule set as the service asks it. Which option means "not present", the
    reviewer's order and the mark "essential" are absent from a rule set published before BUG-036 was fixed;
    the defaults are what such a rule set had then."""
    return Question(
        question_id=entry["question_id"],
        feature_id=entry["feature_id"],
        wording=entry["wording"],
        answer_schema=entry["answer_schema"],
        applicability=entry.get("applicability") or None,
        evidence_ids=list(entry.get("evidence_ids") or []),
        option_presence=dict(entry.get("option_presence") or {}),
        priority=int(entry.get("priority", 100)),
        essential=bool(entry.get("essential", False)),
        stores=entry.get("stores", "observation"),
        status="approved",
    )


# M5.7, owner's decisions of 2026-12-10 (E153): a condition is a possible explanation when at least this many of the
# person's confirmed details are linked to it by reviewed symptom links of the knowledge release.
MIN_DETAILS = 3
# E160: links of these sources make a condition fit (a "yes") but never count against it (a "no"): they link almost
# every symptom to every condition (measured: archive 14 each of its 30 conditions to all 28 symptoms).
NOT_AGAINST = ("archive(11)", "archive(14)")
SEEN_TOGETHER = (
    "Some of these details were seen together with this condition in the cases of reviewed data sources. "
    "This shows they were seen together, not how common they are."
)
STATED = "Some of these details are listed as symptoms of this condition by a reviewed source."


def _possible_explanations(
    knowledge: dict[str, Any], mapping: dict[str, Any], now: datetime, withheld: Mapping[str, Any] | None = None
) -> tuple[list[CandidateDef], list[EvidenceItem]]:
    """The possible explanations of a knowledge release and what they cite (E153). A link counts when its detail is a
    symptom of the mapping release and the source does not list it as something that came before (an antecedent).
    A condition needs links to at least MIN_DETAILS details and a reviewed description that has not expired; it cites
    its opening description (the earliest passage of its source) and a note on how its details are linked. A page
    withheld for a condition (E208, `withheld_sources`), or a page whose opening passage the checks withhold
    (`withholds`), gives it no description, by any of its passages; a condition whose descriptions are all withheld
    keeps its place, links and questions, with no description and only the note."""
    withheld = withheld_sources() if withheld is None else withheld
    kinds = {f["feature_id"]: f["kind"] for f in mapping["features"]}
    redirect = mapping.get("feature_redirects") or {}
    names = {d["disease_id"]: d["preferred_name"] for d in mapping["diseases"]}
    source_names = {s["source_id"]: s["source_name"] for s in knowledge.get("sources") or []}
    not_against = {source for source, name in source_names.items() if name.startswith(NOT_AGAINST)}
    answered = answered_only(mapping)
    # A link named in a reviewed statement has no source of its own: its sources are the statement's.
    of_statement = {st["statement_id"]: {s["source_id"] for s in st["sources"]} for st in knowledge["statements"]}
    links: dict[str, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    seen: set[str] = set()
    stated: set[str] = set()
    for row in knowledge["evidence"]:
        feature = redirect.get(row["feature_id"], row["feature_id"])
        disease = row["resolves_to"]
        if row["relationship"] == "listed_as_antecedent_by_source" or kinds.get(feature) != "symptom":
            continue
        if disease not in names or row["feature_id"] in answered:
            continue  # E2E1f3a (E169): a question with several answers links no condition as a detail that is there
        sources = {row["source_id"]} if row["source_id"] else of_statement.get(row["statement_id"] or "", set())
        links[disease][feature].update(sources)
        (seen if row["relationship"] == "co_occurs_in_source_sample" else stated).add(disease)
    # E208: one policy for every channel (`withheld_pages`): the checks read the opening passage of each page
    passages: dict[str, list[tuple[float, str, str | None]]] = defaultdict(list)
    for statement in knowledge["statements"]:
        if statement["statement_type"] == "description" and statement["sources"]:
            start = min((s.get("text_span") or {}).get("char_start", math.inf) for s in statement["sources"])
            passages[statement["resolves_to"]].append(
                (start, statement["text"], statement["sources"][0].get("source_url"))
            )
    pages = {d: withheld_pages(d, names.get(d, ""), p, withheld) for d, p in passages.items()}
    opening: dict[str, tuple[tuple[float, str], dict[str, Any]]] = {}
    withheld_only: dict[str, str | None] = {}  # E208: the page of a withheld description, for the casing of the name
    for statement in knowledge["statements"]:
        disease = statement["resolves_to"]
        expires = statement.get("expires_at")
        if statement["statement_type"] != "description" or disease not in links or not statement["sources"]:
            continue
        if expires and datetime.fromisoformat(expires) <= now:
            continue
        if any(s.get("source_url") in pages.get(disease, ()) for s in statement["sources"]):
            withheld_only.setdefault(disease, statement["sources"][0].get("source_url"))
            continue
        start = min((s.get("text_span") or {}).get("char_start", math.inf) for s in statement["sources"])
        key = (start, statement["statement_id"])
        if disease not in opening or key < opening[disease][0]:
            opening[disease] = (key, statement)
    candidates, evidence = [], []
    for disease in sorted(links):
        features = links[disease]
        if len(features) < MIN_DETAILS or (disease not in opening and disease not in withheld_only):
            continue
        basis = f"{disease}.links"
        if disease not in opening:  # E208: its only descriptions are withheld; nothing of the withheld page is used
            name = shown_name(names[disease], withheld_only[disease])  # the casing of its page's title only
            candidates.append(
                CandidateDef(
                    disease_id=disease,
                    name=name,
                    explanation="",
                    condition_ast={"op": "at_least", "n": MIN_DETAILS, "features": sorted(features)},
                    evidence_ids=[basis],
                    link_sources={feature: sorted(sources) for feature, sources in sorted(features.items())},
                    counts_against=sorted(feature for feature, sources in features.items() if sources - not_against),
                    status="approved",
                )
            )
            evidence.append(_linked_note(basis, name, disease, seen, stated))
            continue
        statement = opening[disease][1]
        first = statement["sources"][0]
        name = shown_name(names[disease], first.get("source_url"))  # milestone 5: as a person reads it
        candidates.append(
            CandidateDef(
                disease_id=disease,
                name=name,
                explanation=statement["text"],
                condition_ast={"op": "at_least", "n": MIN_DETAILS, "features": sorted(features)},
                evidence_ids=[statement["statement_id"], basis],
                link_sources={feature: sorted(sources) for feature, sources in sorted(features.items())},
                counts_against=sorted(feature for feature, sources in features.items() if sources - not_against),
                description_evidence_id=statement["statement_id"],
                status="approved",
            )
        )
        evidence.append(
            EvidenceItem(
                evidence_id=statement["statement_id"],
                source_title=source_title(source_names.get(first["source_id"]), first.get("source_url")),
                source_url=first.get("source_url"),
                excerpt=statement["text"],
                status="approved",
            )
        )
        evidence.append(_linked_note(basis, name, disease, seen, stated))
    return candidates, evidence


QUESTION_STUB = re.compile(r"^e \d+ ")  # a questionnaire code kept as a name ("e 148 are you feeling nauseous or")
WHY_ASKED = "This question helps tell apart the conditions your details could fit."


def _follow_ups(candidates: list[CandidateDef], features: list[Feature], asked: set[str]) -> list[Question]:
    """E154: a yes / no / not-sure follow-up for each symptom linked to a possible explanation that no reviewed
    question asks about already, worded from its name; asked only to narrow the possible explanations. A name that
    is a questionnaire code cannot be asked in words and is left out."""
    linked = {feature for candidate in candidates for feature in candidate.condition_ast["features"]}
    return [
        Question(
            question_id=f"follow-up.{feature.feature_id}",
            feature_id=feature.feature_id,
            wording=f"Have you noticed {feature.preferred_name}?",
            answer_schema={"type": "yes_no_unsure", "help_text": WHY_ASKED},
            narrows=True,
            status="approved",
        )
        for feature in sorted(features, key=lambda f: f.feature_id)
        if feature.feature_id in linked
        and feature.feature_id not in asked
        and not QUESTION_STUB.match(feature.preferred_name)
    ]


def source_questions(mapping: dict[str, Any]) -> dict[str, str]:
    """E2E1b (BUG-054, E161): for each detail whose name is a questionnaire code, the question its source asked, as the
    source's own dictionary gives it. The code is never offered to the model nor shown; the stored name is kept."""
    codes = {entry["feature_id"] for entry in mapping["features"] if QUESTION_STUB.match(entry["preferred_name"])}
    found: dict[str, set[str]] = defaultdict(set)
    for column in mapping["feature_mappings"]:
        question = ((column.get("details") or {}).get("source_dictionary") or {}).get("question")
        if column["feature_id"] in codes and question:
            found[column["feature_id"]].add(question)
    return {feature_id: min(questions) for feature_id, questions in found.items()}


# E2E1f3a (E169): what the published mapping says a 1 means in a column of a question with several answers.
ANSWER_RECORDED = "an answer was recorded"
CHOICE_TYPES = {"one_of_several": "single_choice", "several_of_several": "multiple_choice"}
PLACES_OVER = 100  # a question that asks where on the body (165 places) is answered in a person's words (E2E1f3b)


def answered_only(mapping: dict[str, Any]) -> set[str]:
    """The details that are questions with several answers: a column of theirs says by its 1 only that an answer was
    recorded, not that the detail is there (measured in M2.13a: "Have you traveled out of the country?" has a 1 in every
    case, mostly answered "N"). A source that lists such a detail for a condition names the question, not an answer."""
    return {
        column["feature_id"]
        for column in mapping["feature_mappings"]
        if ((column.get("details") or {}).get("meaning") or {}).get("one_means") == ANSWER_RECORDED
    }


def _choice_questions(rows: list[ChoiceWords], mapping: dict[str, Any], known: set[str]) -> list[Question]:
    """E2E1f3a (E169): each question with several answers that its source asks after a detail, in its stored wording,
    asked once that detail is there. Its choices are the source's answers in their everyday words, the source's default
    answer ("none of these", "no", "nowhere") meaning the detail is not there; a scale is a number between the source's
    own ends; a question asking where on the body is answered in the person's words, read as the places it lists
    (E2E1f3b, `place_answers`). Not served: one that follows no other, one with an answer that has no words."""
    dictionaries: dict[str, dict[str, Any]] = {}
    for column in sorted(mapping["feature_mappings"], key=lambda c: c["mapping_id"]):
        dictionary = (column.get("details") or {}).get("source_dictionary") or {}
        if dictionary.get("answer_type") in CHOICE_TYPES:
            dictionaries.setdefault(column["feature_id"], dictionary)
    served = []
    for row in rows:
        dictionary = dictionaries.get(row.feature_id)
        if dictionary is None or row.follows is None or not {row.feature_id, row.follows} <= known:
            continue
        values, words = dictionary.get("values") or {}, row.answers or {}
        presence: dict[str, str] = {}
        if not any(values.values()):  # a scale: the publisher gives numbers and no words
            ends = sorted(int(value) for value in values)
            schema = {"type": "number", "min": ends[0], "max": ends[-1]}
        elif set(values) <= set(words):
            options = [{"value": code, "label": words[code]} for code in values]
            kind = "free_text" if len(values) > PLACES_OVER else CHOICE_TYPES[dictionary["answer_type"]]
            schema = {"type": kind, "options": options}
            default = str(dictionary.get("default_value"))
            presence = {default: "absent"} if default in values else {}
        else:
            continue
        served.append(
            Question(
                question_id=f"choice.{row.feature_id}",
                feature_id=row.feature_id,
                wording=row.question,
                answer_schema={**schema, "allow_not_sure": True, "help_text": WHY_ASKED},
                option_presence=presence,
                applicability={"op": "present", "feature": row.follows},
                priority=int(dictionary["code"].removeprefix("E_")),
                narrows=True,
                status="approved",
            )
        )
    return sorted(served, key=lambda q: (q.priority, q.question_id))


def _linked_note(basis: str, name: str, disease: str, seen: set[str], stated: set[str]) -> EvidenceItem:
    return EvidenceItem(
        evidence_id=basis,
        source_title=f"How these details are linked to {name}",
        excerpt=" ".join(text for text, kind in ((SEEN_TOGETHER, seen), (STATED, stated)) if disease in kind),
        status="approved",
    )


if __name__ == "__main__":
    raise SystemExit(main())
