"""The questions with several answers in a doctor's words, and their answers in everyday words (E2E1f2a, E168).

Archive 15's release asks 15 questions that are not yes/no. Their English is the publisher's translation of a French
original, sometimes wrong ("heartbreaking" for "déchirante", a tearing pain); its scales from 0 to 10 carry no words;
four of them ask where on the body, among 165 places such as "iliac wing(R)". The model is given both languages and
writes each question as a doctor asks it, each answer in everyday words, and each place of the body as people name
it. They are kept only when the checks pass:

- by rule: a question is one sentence with a question mark, a scale question says it is answered from 0 to 10; an
  answer is at most six words without a question mark; a place keeps its side (right, left, or none); neither names
  an illness, advice, medicine, a doctor, a hospital, urgency or a code the source does not; two answers of one
  question do not read the same;
- read back: each place's words are read as a person's answer is read (E2E1f3 reads a person's answer the same way)
  and must give exactly that place.

What fails keeps the source's own words, and is listed in `data/derived/choice_words/set_aside.json`. A 0 to 10 scale
has no answer words: its question says what the numbers mean, from the question's own terms (higher is more of what
it asks); the publisher states nothing more.

    uv run python -m feeltriva_ingestion.choice_words              # counts what has words; sends nothing
    uv run python -m feeltriva_ingestion.choice_words --online     # writes what is missing: sends the source's
                                                                    # questions and answers to Anthropic (3 requests)

`--online` only on the owner's instruction (E98); every request sent is counted, retries are off, and a refused
request stops the run with nothing stored. A second run writes only the questions still missing.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from feeltriva_api.db import Database
from feeltriva_api.models import ChoiceWords
from feeltriva_api.plain_words import _CODE, NAMED, _has
from sqlalchemy import select, text

from .archives import RAW_DIR, ROOT
from .load import source_id
from .release import load_supplementary, open_release, read_dictionary

PLACES_OVER = 100  # the publisher's map of the body: 165 places, the same for the four questions that ask where
LONGEST_QUESTION = 200
MOST_WORDS = 6
SAID_PLACE = "It is here: {}."
SIDES = {"right": ("(R)", "(D)"), "left": ("(L)", "(G)")}
REPORT_DIR = ROOT / "data" / "derived" / "choice_words"


@dataclass(frozen=True)
class Question:
    feature_id: str
    code: str
    question_en: str
    question_fr: str
    scale: bool
    places: bool
    answers: dict[str, tuple[str, str]]  # answer code: (English, French); none for a scale


def questions(dictionary: dict[str, dict[str, Any]], features: dict[str, str]) -> list[Question]:
    """The questions that are not yes/no and are one detail of ours, in the dictionary's order."""
    found = []
    for code, entry in dictionary.items():
        if entry.get("data_type") == "B" or code not in features:
            continue
        meanings = entry.get("value_meaning") or {}
        values = [str(v) for v in entry.get("possible-values") or []]
        answers = {v: ((meanings.get(v) or {}).get("en", ""), (meanings.get(v) or {}).get("fr", "")) for v in values}
        found.append(
            Question(
                features[code],
                code,
                entry.get("question_en", ""),
                entry.get("question_fr", ""),
                scale=not meanings,
                places=len(values) > PLACES_OVER,
                answers={} if not meanings else answers,
            )
        )
    return found


def places_of(found: Sequence[Question]) -> dict[str, tuple[str, str]]:
    """The places of the body the questions that ask where share."""
    sets = [q.answers for q in found if q.places]
    if any(s != sets[0] for s in sets):
        raise SystemExit("the questions that ask where do not offer the same places")
    return sets[0] if sets else {}


def _added(said: str, words: str, conditions: Sequence[str]) -> list[str]:
    return sorted(w.lower() for w in {*NAMED, *conditions} if _has(words, w) and not _has(said, w))


def question_problems(question: Question, words: str, conditions: Sequence[str]) -> list[str]:
    """Why a question in a doctor's words is refused by rule; none when it passes."""
    problems = []
    if not words.endswith("?") or words.count("?") != 1:
        problems.append("a question ends with its only question mark")
    if re.search(r"[.!?;]\s+\S", words):
        problems.append("a question is one sentence")
    if len(words) > LONGEST_QUESTION:
        problems.append(f"a question is at most {LONGEST_QUESTION} characters")
    if _CODE.search(words):
        problems.append("names a code")
    if question.scale and not (re.search(r"\b0\b", words) and re.search(r"\b10\b", words)):
        problems.append("a scale question says it is answered from 0 to 10")
    added = _added(f"{question.question_en} {question.question_fr}", words, conditions)
    if added:
        problems.append("names what the source does not: " + ", ".join(added))
    return problems


def answer_problems(source: tuple[str, str], words: str, conditions: Sequence[str], *, place: bool) -> list[str]:
    """Why an answer (or a place of the body) in everyday words is refused by rule; none when it passes."""
    problems = []
    if not words:
        problems.append("empty")
    if "?" in words:
        problems.append("an answer has no question mark")
    if len(words.split()) > MOST_WORDS:
        problems.append(f"too long (more than {MOST_WORDS} words)")
    if _CODE.search(words):
        problems.append("names a code")
    added = _added(" ".join(source), words, conditions)
    if added:
        problems.append("names what the source does not: " + ", ".join(added))
    if place:
        sides = [side for side, marks in SIDES.items() if any(m in source[0] + source[1] for m in marks)]
        said = [side for side in SIDES if _has(words, side)]
        if said != sides:
            problems.append(f"does not keep the side of the place ({', '.join(sides) or 'none'})")
    return problems


def _same_words(kept: dict[str, str], aside: list[dict[str, Any]], prefix: str) -> None:
    """Two answers of one question that read the same cannot be told apart: both are set aside."""
    counts = Counter(w.lower() for w in kept.values())
    for code in [c for c, w in kept.items() if counts[w.lower()] > 1]:
        aside.append({"id": f"{prefix}:{code}", "words": kept.pop(code), "reasons": ["the same words as another"]})


def stored(db: Database) -> set[str]:
    with db.transaction(None) as tx:
        return set(tx.scalars(select(ChoiceWords.feature_id)).all())


def run(
    db: Database,
    provider: Any,
    dictionary: dict[str, dict[str, Any]],
    features: dict[str, str],
    conditions: Sequence[str],
    *,
    online: bool,
) -> dict[str, Any]:
    """Count the questions with words and, online, write the missing ones that pass the checks."""
    from feeltriva_llm.anthropic_provider import CHOICE_SYSTEM, PLACE_SYSTEM, RewordError

    found = questions(dictionary, features)
    have = stored(db) & {q.feature_id for q in found}
    todo = [q for q in found if q.feature_id not in have]
    report: dict[str, Any] = {"questions": len(found), "with_words": len(have), "to_write": len(todo), "requests": 0}
    if not online or not todo:
        return report
    places = places_of(todo)
    listed = [{"answer": c, "en": en, "fr": fr} for c, (en, fr) in places.items()]
    asked = [
        {
            "id": q.feature_id,
            "question_en": q.question_en,
            "question_fr": q.question_fr,
            "scale": q.scale,
            "asks_for_a_place": q.places,
            "answers": [] if q.places else [{"answer": c, "en": en, "fr": fr} for c, (en, fr) in q.answers.items()],
        }
        for q in todo
    ]
    aside: list[dict[str, Any]] = []
    try:
        report["requests"] += 1  # counted as it is sent
        worded, _ = provider.word_choices(asked, [])
        place_words: dict[str, str] = {}
        if places:
            report["requests"] += 1
            _, place_words = provider.word_choices([], listed)
        candidates: dict[str, str] = {}
        for code, source in places.items():
            words = place_words.get(code, "")
            problems = answer_problems(source, words, conditions, place=True)
            if problems:
                aside.append({"id": f"places:{code}", "words": words, "reasons": problems})
            else:
                candidates[code] = words
        _same_words(candidates, aside, "places")
        kept_places: dict[str, str] = {}
        if candidates:
            report["requests"] += 1
            read = provider.match_places([SAID_PLACE.format(w) for w in candidates.values()], listed)
            for (code, words), got in zip(candidates.items(), read, strict=True):
                if got == {code}:
                    kept_places[code] = words
                else:
                    reason = f"read back as {sorted(got)}" if got else "not recognised as a place when read back"
                    aside.append({"id": f"places:{code}", "words": words, "reasons": [reason]})
    except RewordError as error:
        print(f"a request was refused ({error}); nothing was stored", file=sys.stderr)
        report["stopped"] = str(error)
        return report
    rows = []
    for q in todo:
        question, answers = worded.get(q.feature_id, ("", {}))
        problems = question_problems(q, question, conditions)
        if problems:
            aside.append({"id": q.feature_id, "words": question, "reasons": problems})
            continue
        kept: dict[str, str] = {}
        for code, source in q.answers.items() if not q.places else ():
            words = answers.get(code, "")
            problems = answer_problems(source, words, conditions, place=False)
            if problems:
                aside.append({"id": f"{q.feature_id}:{code}", "words": words, "reasons": problems})
            else:
                kept[code] = words
        _same_words(kept, aside, q.feature_id)
        rows.append((q, question, dict(kept_places) if q.places else kept))
    instructions = hashlib.sha256((CHOICE_SYSTEM + PLACE_SYSTEM).encode()).hexdigest()
    with db.transaction(None, role="migration") as tx:
        for q, question, answers in rows:
            tx.add(ChoiceWords(feature_id=q.feature_id, question=question, answers=answers,
                               written_by=provider.version, instructions_sha256=instructions))  # fmt: skip
    report.update(
        {
            "written": len(rows),
            "questions_set_aside": sum(":" not in item["id"] for item in aside),
            "answers_set_aside": sum(":" in item["id"] for item in aside),
        }
    )
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    (REPORT_DIR / "set_aside.json").write_text(json.dumps(aside, indent=1, ensure_ascii=False) + "\n", "utf-8")
    return report


def main(argv: Sequence[str] | None = None) -> int:
    from feeltriva_api.settings import get_settings

    parser = argparse.ArgumentParser(prog="feeltriva_ingestion.choice_words", description=__doc__.split("\n")[0])
    parser.add_argument("--online", action="store_true", help="write what is missing: sends the source's questions")
    parser.add_argument("--raw-dir", type=Path, default=RAW_DIR)
    args = parser.parse_args(argv)
    settings = get_settings()
    url = settings.migration_database_url or settings.database_url
    if not url:
        raise SystemExit("MIGRATION_DATABASE_URL or DATABASE_URL is required")
    (entry,) = [e for e in load_supplementary() if e.get("kind") == "ddxplus_release"]
    with open_release(args.raw_dir, entry) as release:
        dictionary = read_dictionary(release)
        conditions = [
            c.get("cond-name-eng") or n for n, c in json.loads(release.read("release_conditions.json")).items()
        ]
    db = Database(url)
    described = [source_id(d["archive"], d["file"]) for d in entry["describes"]]
    with db.transaction(None, role="migration") as tx:
        pairs = tx.execute(
            text(
                """SELECT transformation -> 'source_dictionary' ->> 'code', array_agg(DISTINCT feature_id)
                   FROM feature_mappings WHERE source_id = ANY(:s) AND feature_id IS NOT NULL
                     AND transformation ? 'source_dictionary' GROUP BY 1"""
            ),
            {"s": described},
        ).all()
    features = {code: ids[0] for code, ids in pairs if len(ids) == 1}
    provider = None
    if args.online:
        from feeltriva_llm.anthropic_provider import AnthropicProvider, ProviderConfig

        provider = AnthropicProvider(
            ProviderConfig(
                settings.llm_api_key,
                settings.llm_model_id,
                settings.allow_external_health_data_processing,
                settings.llm_data_terms_record,
                timeout_seconds=300,
                max_retries=0,  # every request sent is one counted
            )
        )
    report = run(db, provider, dictionary, features, conditions, online=args.online)
    report["follows_stored"] = store_follows(db, follows(dictionary, features))  # sends nothing (E2E1f3a)
    print(json.dumps(report, indent=1))
    if provider is not None:
        print("tokens:", json.dumps(list(provider.calls)))
    print(f"requests sent to Anthropic: {report['requests']}")
    if not args.online and report["to_write"]:
        print("run again with --online to write them (only on the owner's instruction)")
    return 0


def follows(dictionary: dict[str, dict[str, Any]], features: dict[str, str]) -> dict[str, str | None]:
    """E2E1f3a (E169): for each question with several answers, the detail of ours the publisher asks it after
    (`code_question`), or None when it names itself or a question that is not one detail of ours."""
    found = {}
    for code, entry in dictionary.items():
        if entry.get("data_type") == "B" or code not in features:
            continue
        parent = entry.get("code_question")
        found[features[code]] = features.get(parent) if parent and parent != code else None
    return found


def store_follows(db: Database, found: dict[str, str | None]) -> int:
    """Store beside each stored wording the detail it is asked after; how many rows changed."""
    changed = 0
    with db.transaction(None, role="migration") as tx:
        for row in tx.scalars(select(ChoiceWords).where(ChoiceWords.feature_id.in_(list(found)))):
            if row.follows != found[row.feature_id]:
                row.follows, changed = found[row.feature_id], changed + 1
    return changed


if __name__ == "__main__":
    raise SystemExit(main())
