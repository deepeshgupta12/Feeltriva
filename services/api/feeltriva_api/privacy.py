"""The privacy details the owner approved (E2E1d; decision E166).

The text is stored as the owner approved it. Who is responsible for the data and the address for questions and
complaints are taken from the settings `PRIVACY_RESPONSIBLE_NAME` and `PRIVACY_CONTACT_EMAIL` (decision E163): the
repository never holds them. Without both, no privacy details are given, rather than a text that names no one.
"""

from __future__ import annotations

import json
from functools import cache
from pathlib import Path
from typing import Any

from .errors import ApiError
from .settings import Settings

CURRENT = "privacy-in-en-1"
TEXTS = Path(__file__).parent / "texts" / "privacy"


@cache
def _stored(version: str) -> dict[str, Any]:
    return json.loads((TEXTS / f"{version}.json").read_text("utf-8"))


def details(settings: Settings) -> dict[str, Any]:
    """The current privacy details, with who is responsible and the contact filled in."""
    responsible, contact = settings.privacy_responsible_name.strip(), settings.privacy_contact_email.strip()
    if not responsible or not contact:
        raise ApiError(503, "privacy_details_unavailable", "The privacy details are not available at the moment.")
    stored = _stored(CURRENT)

    def filled(text: str) -> str:
        return text.replace("{responsible}", responsible).replace("{contact}", contact)

    sections = [
        {
            "heading": section["heading"],
            "blocks": [
                {"kind": "paragraph", "text": filled(block["text"])}
                if block["kind"] == "paragraph"
                else {"kind": "list", "items": [filled(item) for item in block["items"]]}
                for block in section["blocks"]
            ],
        }
        for section in stored["sections"]
    ]
    return {"version": stored["version"], "title": stored["title"], "sections": sections}
