"""A reviewer sees and changes the wording of the questions with several answers (E2E1f2b; decision E168).

Each question is listed with the source's own question and answers beside the words a person will be given. A change is
checked for its form and for codes only (as the everyday words of E2E1c2): the reviewer, not a rule, answers for what it
says. It is kept with who made it and why.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select

from .auth import Principal
from .db import Database
from .errors import ApiError
from .models import ChoiceWords, Feature, FeatureMapping
from .plain_words import _CODE

LONGEST_QUESTION = 200  # as `feeltriva_ingestion.choice_words`
MOST_WORDS = 6
PLACES_OVER = 100


def _dictionaries(tx: Any, feature_ids: list[str]) -> dict[str, dict[str, Any]]:
    """The source's own question and answers of each detail, as `load-release` stored them on its columns."""
    found: dict[str, dict[str, Any]] = {}
    rows = tx.execute(
        select(FeatureMapping.feature_id, FeatureMapping.transformation)
        .where(FeatureMapping.feature_id.in_(feature_ids))
        .order_by(FeatureMapping.mapping_id)
    ).all()
    for feature_id, transformation in rows:
        if isinstance(transformation, dict) and "source_dictionary" in transformation:
            found.setdefault(feature_id, transformation["source_dictionary"])
    return found


def _kind(dictionary: dict[str, Any]) -> str:
    values = dictionary.get("values") or {}
    if not any(values.values()):
        return "number"
    return "place" if len(values) > PLACES_OVER else "choices"


def _row(feature: Feature, words: ChoiceWords, dictionary: dict[str, Any]) -> dict[str, Any]:
    kind = _kind(dictionary)
    values = {} if kind == "number" else dictionary.get("values") or {}
    return {
        "feature_id": feature.feature_id,
        "stored_name": feature.preferred_name,
        "source_question": dictionary.get("question"),
        "question": words.question,
        "answer_kind": kind,
        "answers": [
            {"answer": code, "source": source, "words": (words.answers or {}).get(code)}
            for code, source in values.items()
        ],
        "written_by": words.written_by,
        "written_at": words.written_at.isoformat() if words.written_at else None,
        "note": words.note,
    }


def listing(db: Database, principal: Principal, *, q: str | None = None, limit: int = 25, offset: int = 0) -> dict:
    """Every question with several answers that has its wording, for a reviewer; searched in both questions."""
    principal.require_role("reviewer")
    with db.transaction(principal.subject, role="reviewer") as tx:
        pairs = tx.execute(
            select(Feature, ChoiceWords)
            .join(ChoiceWords, ChoiceWords.feature_id == Feature.feature_id)
            .order_by(Feature.preferred_name)
        ).all()
        dictionaries = _dictionaries(tx, [feature.feature_id for feature, _ in pairs])
        rows = [_row(feature, words, dictionaries.get(feature.feature_id, {})) for feature, words in pairs]
    if q and q.strip():
        wanted = q.strip().lower()
        rows = [r for r in rows if any(wanted in (r[k] or "").lower() for k in ("source_question", "question"))]
    limit = max(1, min(limit, 200))
    return {"items": rows[offset : offset + limit], "total": len(rows)}


def form_problems(question: str, answers: dict[str, str]) -> list[str]:
    """What is wrong with the form of a wording, whoever wrote it: one question ending with its only question mark,
    answers of at most six words without a question mark, and no code (E63)."""
    problems = []
    if not question.endswith("?") or question.count("?") != 1 or re.search(r"[.!?;]\s+\S", question):
        problems.append("the question is not one sentence ending with a question mark")
    if len(question) > LONGEST_QUESTION:
        problems.append(f"the question is longer than {LONGEST_QUESTION} characters")
    for words in answers.values():
        if not words or "?" in words or len(words.split()) > MOST_WORDS:
            problems.append(f"an answer is empty, a question or more than {MOST_WORDS} words: {words!r}")
    if _CODE.search(" ".join([question, *answers.values()])):
        problems.append("a code is written")
    return problems


def change(
    db: Database, principal: Principal, feature_id: str, *, question: str, answers: dict[str, str], note: str
) -> dict:
    """A reviewer's wording of a question and of any of its answers, checked for its form; kept with who made it and
    why. The answers not given keep their words."""
    principal.require_role("reviewer")
    if not note.strip():
        raise ApiError(422, "note_required", "Say why the words are changed.")
    question, answers = question.strip(), {code: words.strip() for code, words in answers.items()}
    with db.transaction(principal.subject, role="reviewer") as tx:
        feature, words = tx.get(Feature, feature_id), tx.get(ChoiceWords, feature_id)
        if feature is None or words is None:
            raise ApiError(404, "question_not_found", "There is no such question.")
        dictionary = _dictionaries(tx, [feature_id]).get(feature_id, {})
        known = set() if _kind(dictionary) == "number" else set(dictionary.get("values") or {})
        if not set(answers) <= known:
            raise ApiError(422, "answer_not_found", "This question has no such answer.")
        problems = form_problems(question, answers)
        if problems:
            raise ApiError(422, "wording_refused", "These words cannot be used: " + "; ".join(problems) + ".")
        words.question, words.answers, words.note = question, {**(words.answers or {}), **answers}, note.strip()
        words.written_by, words.instructions_sha256, words.written_at = principal.subject, None, datetime.now(UTC)
        tx.add(words)
        tx.flush()
        return _row(feature, words, dictionary)
