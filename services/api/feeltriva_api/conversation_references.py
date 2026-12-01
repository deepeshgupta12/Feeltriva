"""Do the conversations still name things that exist? (step C, sub-step C12)

A conversation is kept in Cassandra and names what it is about by identifier: an item (a symptom or another
detail), a question, a condition, the rule set and the knowledge release it was written under. What those
identifiers mean is in PostgreSQL. Cassandra cannot check one against the other: there are no foreign keys
between two databases.

Two things stand in their place:

1. **Before writing**, the service takes an identifier only from the release it has loaded: an item or a
   question that is not in the rule set is refused (422) or left out, and a condition comes from the release's
   own candidates. That is the service's code and its tests (`service_intake`, `service_results`).
2. **Afterwards**, this check. It reads every identifier the conversations name and looks each one up in
   PostgreSQL. One that is not there at all is reported as *missing*. One that is there but was taken out of
   use (retired or rejected) is reported as *out of use*: the conversation is not changed and nothing is
   dropped; it is said, so that someone decides. The service runs the check once a day and logs the result;
   the command prints it:

       uv run python -m feeltriva_api.conversation_references

One exception, found when the check first ran (C12): while clinical mode is off the service runs on the
synthetic test rule set, whose invented conditions are deliberately not in PostgreSQL (the invented items are,
as samples that can never be approved, BUG-037). A conversation of that mode names such a condition. The check
counts these apart, as *samples*, and does not call them missing. Only the release the service has loaded,
and only when it is the synthetic one, is taken on trust in this way.

What the check reads and gives out are identifiers of reference data and how often each is named. It does not
read whose conversation a record is in, nor which conversation, and it gives out nothing a person said.
"""

from __future__ import annotations

import logging
import sys
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Any, Protocol

from feeltriva_clinical import ReleaseBundle
from sqlalchemy import select

from .db import Database
from .models import Disease, Feature, FollowupQuestion, KnowledgeRelease, RuleBundle

log = logging.getLogger(__name__)

# Where each kind of identifier is defined: the table's class, its key and its review state.
DEFINED_IN: dict[str, tuple[Any, Any, Any]] = {
    "feature": (Feature, Feature.feature_id, Feature.status),
    "question": (FollowupQuestion, FollowupQuestion.question_id, FollowupQuestion.status),
    "disease": (Disease, Disease.disease_id, Disease.status),
    "rule_bundle": (RuleBundle, RuleBundle.bundle_id, RuleBundle.status),
    "knowledge_release": (KnowledgeRelease, KnowledgeRelease.release_id, KnowledgeRelease.status),
}
# The review states that say an entry was taken out of use.
OUT_OF_USE = frozenset({"retired", "rejected"})
# How many identifiers are looked up in one question to PostgreSQL.
BATCH = 500


class NamesReferences(Protocol):
    def references(self) -> Iterator[tuple[str, str]]:
        """Every (kind, identifier) the store's conversations name, once per record that names it."""
        ...


@dataclass
class Report:
    """What the check found. Keys are (kind, identifier); values say how many records name it."""

    records: int = 0  # how many times an identifier was named, over all conversations
    distinct: int = 0  # how many different identifiers
    missing: dict[tuple[str, str], int] = field(default_factory=dict)
    out_of_use: dict[tuple[str, str], int] = field(default_factory=dict)
    # Invented entries of the synthetic test rule set that are not in PostgreSQL by design.
    samples: dict[tuple[str, str], int] = field(default_factory=dict)

    def numbers(self) -> dict[str, int]:
        return {
            "references": self.records,
            "different": self.distinct,
            "missing": len(self.missing),
            "out_of_use": len(self.out_of_use),
            "samples": len(self.samples),
        }

    def lines(self) -> list[str]:
        said = [
            f"{self.records} references from conversations to the data, {self.distinct} different identifiers",
            f"{len(self.missing)} name something that is not in PostgreSQL",
            f"{len(self.out_of_use)} name something that was taken out of use",
            f"{len(self.samples)} name an invented sample of the synthetic test rule set, not in PostgreSQL by design",
        ]
        for label, found in (("missing", self.missing), ("out of use", self.out_of_use)):
            said += [
                f"  {label}: {kind} {identifier} (named {count} times)"
                for (kind, identifier), count in sorted(found.items())
            ]
        return said


def samples_of(bundle: ReleaseBundle) -> frozenset[tuple[str, str]]:
    """The invented conditions of the synthetic test rule set. Of any other release: nothing."""
    if not bundle.synthetic:
        return frozenset()
    return frozenset(("disease", candidate.disease_id) for candidate in bundle.candidates)


def check(db: Database, store: NamesReferences, samples: frozenset[tuple[str, str]] = frozenset()) -> Report:
    """Read every identifier the conversations name and look each one up. Changes nothing in either store.
    `samples` are the invented entries of the synthetic rule set in force, if it is in force (`samples_of`)."""
    named: Counter[tuple[str, str]] = Counter(store.references())
    report = Report(records=sum(named.values()), distinct=len(named))
    by_kind: dict[str, list[str]] = {}
    for kind, identifier in named:
        by_kind.setdefault(kind, []).append(identifier)
    with db.transaction(None) as tx:
        for kind, identifiers in sorted(by_kind.items()):
            if kind not in DEFINED_IN:  # a kind this check does not know is a fault of the check: say so
                report.missing.update({(kind, identifier): named[(kind, identifier)] for identifier in identifiers})
                continue
            _, key, status = DEFINED_IN[kind]
            states: dict[str, str] = {}
            for start in range(0, len(identifiers), BATCH):
                wanted = identifiers[start : start + BATCH]
                states.update({row[0]: row[1] for row in tx.execute(select(key, status).where(key.in_(wanted)))})
            for identifier in identifiers:
                if identifier not in states and (kind, identifier) in samples:
                    report.samples[(kind, identifier)] = named[(kind, identifier)]
                elif identifier not in states:
                    report.missing[(kind, identifier)] = named[(kind, identifier)]
                elif states[identifier] in OUT_OF_USE:
                    report.out_of_use[(kind, identifier)] = named[(kind, identifier)]
    return report


def daily_numbers(
    db: Database, store: NamesReferences, samples: frozenset[tuple[str, str]] = frozenset()
) -> dict[str, int]:
    """The check as the service's daily run makes it: the numbers are returned for the run's own log line,
    and anything missing or out of use is logged by name, as a warning. Identifiers only."""
    report = check(db, store, samples)
    if report.missing or report.out_of_use:
        found = {**report.missing, **report.out_of_use}
        named = ", ".join(f"{kind} {identifier} ({count})" for (kind, identifier), count in sorted(found.items()))
        log.warning(
            "conversation references: %s missing, %s out of use: %s", len(report.missing), len(report.out_of_use), named
        )
    return report.numbers()


def main() -> int:
    from .container import build_container
    from .settings import get_settings

    container = build_container(get_settings())
    report = check(container.db, container.conversations, samples_of(container.bundle))
    print("\n".join(report.lines()))
    return 1 if report.missing else 0


if __name__ == "__main__":
    sys.exit(main())
