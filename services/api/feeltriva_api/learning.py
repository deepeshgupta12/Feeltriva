"""The learning copy of a conversation (L1b; the owner's decisions E156 and of 2026-12-11).

For a conversation with training consent, what happens in it is copied as it happens into PostgreSQL
(`learning_events`), where it stays after the conversation itself is deleted. The copy names neither the person
nor the conversation: the conversation is a one-way code (a keyed hash of its number), the age a range of ten
years. The person's typed words are copied only with names, places, phone numbers and email addresses replaced,
as the model gave them back and code checked them (`checked_redaction`); otherwise they are left out.
"""

from __future__ import annotations

import hashlib
import hmac
import re
import uuid
from typing import Any

from .settings import Settings

_DEV_KEY = "feeltriva-local-development-only-not-a-secret"

# What the model puts in place of an identifier (the extraction request asks for exactly these).
PLACEHOLDER = re.compile(r"\[(?:name|place|address|phone|email)\]")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE = re.compile(r"\+?\d[\d\s().-]{6,}\d")  # seven digits or more: careful rather than exact (a date is refused too)
LONGEST_GAP = 80  # an identifier longer than this is taken to be more than an identifier


def code_of(session_id: uuid.UUID, key: str) -> str:
    """The conversation's one-way code: the same for all its events, and not its number."""
    return hmac.new(key.encode(), session_id.bytes, hashlib.sha256).hexdigest()


def age_range(age: int | None) -> str | None:
    if age is None:
        return None
    if age >= 90:
        return "90+"
    low = age // 10 * 10
    return f"{low}-{low + 9}"


def checked_redaction(original: str, redacted: str | None) -> str | None:
    """The model's text with identifiers replaced, if it is the person's text with nothing but identifiers replaced
    and no email address or phone number left in it; otherwise None (the typed words are then not copied)."""
    if redacted is None or EMAIL.search(redacted) or PHONE.search(redacted):
        return None
    parts = PLACEHOLDER.split(redacted)
    if len(parts) == 1:
        return redacted if redacted == original else None
    if not original.startswith(parts[0]):
        return None
    position = len(parts[0])
    for index, part in enumerate(parts[1:], start=1):
        if index == len(parts) - 1:
            start = len(original) - len(part)
            if not original.endswith(part):
                return None
        else:
            start = original.find(part, position + 1) if part else position + 1
        gap = original[position:start] if start >= 0 else ""
        if not gap.strip() or len(gap) > LONGEST_GAP:
            return None  # the replaced span is empty, missing or too long to be an identifier
        position = start + len(part)
    return redacted


def learning_key(settings: Settings) -> str:
    """The key of the one-way code; on a developer's machine a built-in one when none is set (not secret)."""
    if settings.learning_code_key:
        return settings.learning_code_key
    if not settings.is_local:  # also refused by Settings
        raise RuntimeError("LEARNING_CODE_KEY is required")
    return _DEV_KEY


def answer_copied(answer_type: str, value: Any) -> Any:
    """An answer as copied: a free-text answer is the person's own words and has no redaction, so it is left out."""
    return None if answer_type == "free_text" else value
