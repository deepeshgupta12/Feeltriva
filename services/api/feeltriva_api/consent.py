"""The consent a person gives before a session starts (M3.16, owner decision E32).

The terms are files, one per version, in `texts/consent/`. A version is never edited: it is the record of what
the people who agreed to it were shown, and a change of the wording is a new file with a new version. A session
can be started only with the version that is current, so that what a person agreed to is known exactly: the
session keeps the version, and the time it was started is the time of the agreement.

Under version 1 agreeing to the conversation being used to improve the product was a separate choice, off unless the
person made it (E115). Under version 2 it is part of the terms, agreed by continuing (`training_included`; the owner's
decisions of 2026-12-10 and 2026-12-11, E156).

Taking the agreement back is deleting the conversation, which the service already does on request.

The current terms were accepted by the owner on 2026-11-30 and have had a lawyer's reading (the owner's
statement of 2026-12-01).
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .errors import ApiError

DIRECTORY = Path(__file__).parent / "texts" / "consent"
# The version a session is started with. Changing it is the last step of adding a new file.
CURRENT = "consent-in-en-2"


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Section(_Strict):
    heading: str = Field(min_length=1)
    paragraphs: list[str] = Field(min_length=1)


class Training(_Strict):
    label: str = Field(min_length=1)
    explanation: str = Field(min_length=1)


class ConsentText(_Strict):
    consent_id: str = Field(min_length=1)
    version: str = Field(min_length=1)
    status: Literal["draft", "approved"]
    note: str = ""
    language: str
    region: str
    title: str = Field(min_length=1)
    sections: list[Section] = Field(min_length=1)
    acknowledgement: str = Field(min_length=1)
    training: Training
    # Version 2 on (E156): improving the product is part of these terms, not a separate choice. Shown only when true,
    # so that what an earlier version showed is unchanged.
    training_included: bool = False

    def shown(self) -> dict[str, object]:
        """What a person is shown: the text, without the notes of those who wrote it."""
        return self.model_dump(exclude={"note"} | ({"training_included"} if not self.training_included else set()))


def load(path: Path) -> ConsentText:
    """One version, read from its file. The file's name is its version."""
    text = ConsentText.model_validate(json.loads(path.read_text(encoding="utf-8")))
    if text.version != path.stem:
        raise ValueError(f"{path.name} holds version {text.version!r}: a file is named after the version it holds")
    return text


@lru_cache
def versions() -> dict[str, ConsentText]:
    """Every version there has been, by its name: what a person who agreed to it was shown."""
    return {path.stem: load(path) for path in sorted(DIRECTORY.glob("*.json"))}


def current() -> ConsentText:
    return versions()[CURRENT]


def require_current(version: str) -> None:
    """Refuse an agreement to any text but the current one."""
    if version != CURRENT:
        raise ApiError(
            409,
            "consent_version_not_current",
            "The terms shown were not the current ones. Read the current terms and agree to them to start.",
        )
