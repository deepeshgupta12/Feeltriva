"""Everyday words for each symptom and other detail (E2E1c1; the owner's decisions E165).

The model writes, for each detail of the serving bundle, a short name and a yes / no question in words a person
without medical training understands ("polyphagia": "feeling hungry much more than usual", "Do you feel hungry much
more than usual?"). They are kept only when two checks pass:

- here, by rule: a name is short and no question, a question is one sentence that ends with a question mark, and
  neither names an illness, advice, medicine, a doctor, a hospital, urgency or a code that the detail's own names do
  not name;
- read back: the name and the question are given, as one message, to the same reading of messages the service does;
  each must be read as that detail and as nothing else. What fails keeps its stored name, and is listed.

A person then sees them in place of the stored name, which is not changed (the serving bundle). A reviewer can see and
change them (E2E1c2).

    uv run python -m feeltriva_api.plain_words              # counts what has everyday words; sends nothing
    uv run python -m feeltriva_api.plain_words --online     # writes what is missing: sends the names to Anthropic

`--online` only on the owner's instruction (E98); every request sent is counted, retries are off, and it stops after
three refused requests in a row. A second run writes only what is still missing.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import defaultdict
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from feeltriva_llm import ExtractionError, ExtractionResult, VocabularyTerm
from feeltriva_llm.grounding import ADVICE, REASSURANCE
from sqlalchemy import func, or_, select

from . import serving_bundle
from .auth import Principal
from .db import Database
from .errors import ApiError
from .models import Feature, PlainWords

BATCH = 25
STOP_AFTER = 3
LONGEST_NAME = 80
LONGEST_QUESTION = 160
REPORT_DIR = Path(__file__).resolve().parents[3] / "data" / "derived" / "plain_words"
_CODE = re.compile(r"\b[A-Za-z]{2,10}[:_]\d{3,}\b")
# Besides illnesses, words of a medical setting that a detail's own names may hold ("treated in hospital").
NAMED = (*ADVICE, *REASSURANCE, "doctor", "clinic")
# Read back as a person says it: a list of names or questions alone is, rightly, read as no detail (measured).
SAID = "Yes, I have this: {}."
ANSWERED = 'Asked "{}", my answer is yes.'


@dataclass(frozen=True)
class Wording:
    feature_id: str
    name: str
    question: str


def _has(text: str, words: str) -> bool:
    return re.search(rf"(?<![a-z]){re.escape(words.lower())}(?![a-z])", text.lower()) is not None


def refused(original: Sequence[str], name: str, question: str, conditions: Sequence[str]) -> list[str]:
    """Why the everyday words of a detail are refused by rule; none when they pass."""
    reasons = form_problems(name, question)
    said = " ".join(original)
    added = sorted(w for w in {*NAMED, *conditions} if _has(f"{name} {question}", w) and not _has(said, w))
    if added:
        reasons.append("names what the detail's own names do not: " + ", ".join(added))
    return reasons


def read_back(wordings: Sequence[Wording], extract: Callable[[str], ExtractionResult]) -> dict[str, str | None]:
    """The names, one per line of one message, and the questions in a second, each said as a person says it, read as
    a person's message is read: each line must give its own detail and no other. The reason a detail fails, or None.
    Two messages, because a detail already found in a message is not given twice (measured)."""
    verdict: dict[str, str | None] = {w.feature_id: None for w in wordings}
    for form in (lambda w: SAID.format(w.name), lambda w: ANSWERED.format(w.question)):
        lines = [(w.feature_id, form(w)) for w in wordings]
        spans, start = [], 0
        for _, text in lines:
            spans.append((start, start + len(text)))
            start += len(text) + 1
        found: dict[int, set[str | None]] = defaultdict(set)
        for observation in extract("\n".join(text for _, text in lines)).observations:
            for index, (begin, end) in enumerate(spans):
                if begin <= observation.start < end:
                    found[index].add(observation.feature_id)
                    break
        for index, (feature_id, text) in enumerate(lines):
            read = found[index] - {None}
            if not read:
                verdict[feature_id] = verdict[feature_id] or f"{text} is not recognised as the detail when read back"
            elif read != {feature_id}:
                verdict[feature_id] = verdict[feature_id] or f"{text} is read back as another detail"
    return verdict


def stored(db: Database) -> set[str]:
    with db.transaction(None) as tx:
        return set(tx.scalars(select(PlainWords.feature_id)).all())


def run(db: Database, provider: Any, *, online: bool, batch: int = BATCH) -> dict[str, Any]:
    """Count the details with everyday words and, online, write the missing ones that pass the checks."""
    bundle, described = serving_bundle.assemble(db)
    if bundle is None:
        raise SystemExit("no serving bundle can be assembled: " + "; ".join(described["problems"]))
    have = stored(db)
    todo = [f for f in bundle.features if f.feature_id not in have]
    report: dict[str, Any] = {"features": len(bundle.features), "with_plain_words": len(have), "to_write": len(todo)}
    report["requests"] = 0
    if not online or not todo:
        return report
    from feeltriva_llm.anthropic_provider import REWORD_SYSTEM, RewordError

    instructions = hashlib.sha256(REWORD_SYSTEM.encode()).hexdigest()
    vocabulary = [VocabularyTerm(f.feature_id, tuple(f.aliases)) for f in bundle.features]
    conditions = [c.name for c in bundle.candidates]
    written, set_aside, failures = 0, [], 0

    def reading(message: str) -> ExtractionResult:
        report["requests"] += 1  # counted as it is sent
        return provider.extract(message, vocabulary)

    for first in range(0, len(todo), batch):
        chunk = todo[first : first + batch]
        names = {f.feature_id: [f.preferred_name, *f.aliases] for f in chunk}
        try:
            report["requests"] += 1
            answers = provider.reword(
                [{"feature_id": f.feature_id, "names": names[f.feature_id], "kind": f.kind} for f in chunk]
            )
            wordings = [Wording(a["feature_id"], a["name"], a["question"]) for a in answers]
            kept = []
            for w in wordings:
                reasons = refused(names[w.feature_id], w.name, w.question, conditions)
                if reasons:
                    set_aside.append({**w.__dict__, "reasons": reasons})
                else:
                    kept.append(w)
            verdict = read_back(kept, reading) if kept else {}
        except (RewordError, ExtractionError) as error:
            failures += 1
            print(f"a request was refused ({error}); its details keep their stored names", file=sys.stderr)
            if failures >= STOP_AFTER:
                print(f"stopped after {STOP_AFTER} refused requests in a row", file=sys.stderr)
                break
            continue
        failures = 0
        passing = [w for w in kept if verdict[w.feature_id] is None]
        set_aside += [{**w.__dict__, "reasons": [verdict[w.feature_id]]} for w in kept if verdict[w.feature_id]]
        with db.transaction(None, role="migration") as tx:
            for w in passing:
                tx.add(PlainWords(feature_id=w.feature_id, name=w.name, question=w.question,
                                  written_by=provider.version, instructions_sha256=instructions))  # fmt: skip
        written += len(passing)
    report.update(
        {"written": written, "set_aside": len(set_aside), "not_answered": len(todo) - written - len(set_aside)}
    )
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    (REPORT_DIR / "set_aside.json").write_text(json.dumps(set_aside, indent=1, ensure_ascii=False) + "\n", "utf-8")
    return report


def main(argv: Sequence[str] | None = None) -> int:
    from .settings import get_settings

    parser = argparse.ArgumentParser(prog="feeltriva_api.plain_words", description=__doc__.split("\n")[0])
    parser.add_argument("--online", action="store_true", help="write what is missing: sends the names to Anthropic")
    args = parser.parse_args(argv)
    settings = get_settings()
    url = settings.migration_database_url or settings.database_url
    if not url:
        raise SystemExit("MIGRATION_DATABASE_URL or DATABASE_URL is required")
    provider = None
    if args.online:
        from feeltriva_llm.anthropic_provider import AnthropicProvider, ProviderConfig

        provider = AnthropicProvider(
            ProviderConfig(
                settings.llm_api_key,
                settings.llm_model_id,
                settings.allow_external_health_data_processing,
                settings.llm_data_terms_record,
                timeout_seconds=120,
                max_retries=0,  # every request sent is one counted
            )
        )
    report = run(Database(url), provider, online=args.online)
    print(json.dumps(report, indent=1))
    print(f"requests sent to Anthropic: {report['requests']}")
    if not args.online and report["to_write"]:
        print("run again with --online to write them (only on the owner's instruction)")
    return 0


def form_problems(name: str, question: str) -> list[str]:
    """What is wrong with the form of the everyday words, whoever wrote them: a short name that is no question, one
    question ending with a question mark, and no code (E63)."""
    reasons = []
    if not name.strip() or "?" in name or len(name) > LONGEST_NAME:
        reasons.append("the name is empty, too long or a question")
    if not question.rstrip().endswith("?") or question.count("?") != 1 or len(question) > LONGEST_QUESTION:
        reasons.append("the question is not one question ending with a question mark, or too long")
    if _CODE.search(name) or _CODE.search(question):
        reasons.append("a code is written")
    return reasons


def _row(feature: Feature, words: PlainWords | None) -> dict[str, Any]:
    return {
        "feature_id": feature.feature_id,
        "stored_name": feature.preferred_name,
        "kind": feature.kind,
        "review_status": feature.status,
        "everyday_name": words.name if words else None,
        "question": words.question if words else None,
        "written_by": words.written_by if words else None,
        "written_at": words.written_at.isoformat() if words and words.written_at else None,
        "note": words.note if words else None,
    }


def listing(db: Database, principal: Principal, *, q: str | None = None, limit: int = 25, offset: int = 0) -> dict:
    """E2E1c2: every detail with its everyday words, if it has them, for a reviewer; searched in both names."""
    principal.require_role("reviewer")
    query = (
        select(Feature, PlainWords)
        .outerjoin(PlainWords, PlainWords.feature_id == Feature.feature_id)
        .where(Feature.redirected_to.is_(None))
    )
    if q and q.strip():
        like = f"%{q.strip().lower()}%"
        query = query.where(or_(func.lower(Feature.preferred_name).like(like), func.lower(PlainWords.name).like(like)))
    with db.transaction(principal.subject, role="reviewer") as tx:
        total = tx.scalar(select(func.count()).select_from(query.subquery())) or 0
        rows = tx.execute(query.order_by(Feature.preferred_name).limit(max(1, min(limit, 200))).offset(offset)).all()
        return {"items": [_row(feature, words) for feature, words in rows], "total": total}


def change(db: Database, principal: Principal, feature_id: str, *, name: str, question: str, note: str) -> dict:
    """E2E1c2: a reviewer's everyday words for a detail, checked for their form; kept with who made them and why.
    Shown to people once the serving bundle is written again."""
    principal.require_role("reviewer")
    if not note.strip():
        raise ApiError(422, "note_required", "Say why the words are changed.")
    problems = form_problems(name, question)
    if problems:
        raise ApiError(422, "wording_refused", "These words cannot be used: " + "; ".join(problems) + ".")
    with db.transaction(principal.subject, role="reviewer") as tx:
        feature = tx.get(Feature, feature_id)
        if feature is None:
            raise ApiError(404, "feature_not_found", "There is no such symptom or other detail.")
        words = tx.get(PlainWords, feature_id) or PlainWords(feature_id=feature_id)
        words.name, words.question, words.note = name.strip(), question.strip(), note.strip()
        words.written_by, words.instructions_sha256, words.written_at = principal.subject, None, datetime.now(UTC)
        tx.add(words)
        tx.flush()
        return _row(feature, words)


if __name__ == "__main__":
    raise SystemExit(main())
