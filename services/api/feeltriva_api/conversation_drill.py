"""The restore drill of the conversation store (step C, sub-step C11): invented conversations are written
through the store, the node's tables are copied, the conversations are lost, the copy is brought back, and
every conversation is read again and compared with what was written.

This module is the part of the drill that speaks to the store. The part that speaks to the node (copy, loss,
bringing back) is `infra/cassandra/restore-drill.sh`, which calls the four commands here in turn:

    uv run python -m feeltriva_api.conversation_drill write --count 200 --state <file>
    uv run python -m feeltriva_api.conversation_drill check --state <file>     # exit 0: all there and the same
    uv run python -m feeltriva_api.conversation_drill lose  --state <file>     # empties the drill's tables
    uv run python -m feeltriva_api.conversation_drill clean                    # removes the drill's keyspace and role

Everything happens in a keyspace of its own, `feeltriva_drill`, with a role of its own. The conversation
keyspace of the service is never named here, and `lose` refuses any keyspace but the drill's. All content is
invented (`fx.*` items of the test rule set), and the state file holds numbers and fingerprints, no content.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import uuid
from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from . import conversation_schema as cs
from .conversations import (
    Change,
    Conversation,
    Replay,
    StoredAnswer,
    StoredAssessment,
    StoredMessage,
    StoredObservation,
    StoredSession,
)
from .conversations_cassandra import CassandraConversationStore
from .crypto import FieldCipher
from .settings import Settings, get_settings

KEYSPACE = "feeltriva_drill"
ROLE = ("feeltriva_drill_app", "feeltriva_drill_app_dev")
TABLES = ("session", "session_by_owner", "idempotency")


def drill_settings(settings: Settings) -> Settings:
    """The settings of the service, pointed at the drill's keyspace and role."""
    if not settings.is_local:
        raise SystemExit("the drill writes invented conversations and is for development and test only")
    return settings.model_copy(
        update={"cassandra_keyspace": KEYSPACE, "cassandra_username": ROLE[0], "cassandra_password": ROLE[1]}
    )


def fingerprint(conversation: Conversation | None) -> str:
    """A conversation as one number: the same number means the same head and the same records."""
    if conversation is None:
        return "missing"

    def plain(value: Any) -> Any:
        if isinstance(value, bytes):
            return value.hex()
        if isinstance(value, (datetime, uuid.UUID)):
            return str(value)
        raise TypeError(type(value))

    whole = {
        "session": asdict(conversation.session),
        "observations": sorted((asdict(o) for o in conversation.observations), key=lambda o: str(o["observation_id"])),
        "answers": sorted((asdict(a) for a in conversation.answers), key=lambda a: str(a["answer_id"])),
        "assessments": sorted((asdict(a) for a in conversation.assessments), key=lambda a: str(a["assessment_id"])),
    }
    return hashlib.sha256(json.dumps(whole, sort_keys=True, default=plain).encode()).hexdigest()


def write_one(store: CassandraConversationStore, cipher: FieldCipher, number: int) -> tuple[str, uuid.UUID]:
    """One invented conversation of ordinary size: a text, two details found in it and then confirmed, an
    answer, an assessment, and the answer kept for each of the four requests."""
    owner, now = f"dev:drill-{number:05d}", datetime.now(UTC)
    kept_until = now + timedelta(hours=24)
    session = StoredSession(
        session_id=uuid.uuid4(),
        owner_subject=owner,
        state="intake",
        observation_version=0,
        consent_version="consent-drill",
        created_at=now,
        expires_at=kept_until,
        saved=number % 4 == 0,
        demographics={"age_years": 30 + number % 40},
    )

    def answer_of(step: str) -> Replay:
        key = f"drill-{step}-{uuid.uuid4().hex}"
        assert (
            store.reserve(owner, key, f"hash-{step}", step, session.session_id, now, now + timedelta(minutes=2)) is None
        )
        # About the size of a real answer: the whole conversation as the service returns it.
        return Replay(key, cipher.encrypt(json.dumps({"step": step, "filler": "x" * 1200})), kept_until)

    store.create(session, answer_of("start_session"))
    message = StoredMessage(uuid.uuid4(), "user", cipher.encrypt(f"invented text {number}: alpha but no beta"), now)
    found = [
        StoredObservation(
            uuid.uuid4(),
            feature,
            presence,
            1,
            now + timedelta(microseconds=i),
            message_id=message.message_id,
            raw_phrase_encrypted=cipher.encrypt(feature.split("_")[-1]),
            modifiers={"span": [0, 5]},
        )
        for i, (feature, presence) in enumerate((("fx.signal_alpha", "present"), ("fx.signal_beta", "absent")))
    ]
    session.observation_version, session.state = 1, "clarifying"
    assert store.commit(session, 0, Change(messages=[message], observations=found), answer_of("submit_observations"))
    confirmed = [
        StoredObservation(
            uuid.uuid4(),
            o.feature_id,
            o.presence,
            2,
            now + timedelta(seconds=1, microseconds=i),
            confirmed=True,
            supersedes=o.observation_id,
            raw_phrase_encrypted=o.raw_phrase_encrypted,
        )
        for i, o in enumerate(found)
    ]
    answered = StoredAnswer(uuid.uuid4(), "fx.q.duration", {"value": 3, "unit": "days"}, 2, now + timedelta(seconds=1))
    session.observation_version = 2
    assert store.commit(session, 1, Change(observations=confirmed, answers=[answered]), answer_of("submit_answer"))
    assessed = StoredAssessment(
        assessment_id=uuid.uuid4(),
        observation_version=2,
        status="insufficient_information",
        urgency="not_assessed",
        next_action={"type": "show_summary", "text": "invented"},
        prompt_version="drill",
        created_at=now + timedelta(seconds=2),
        unknowns=["invented"],
    )
    session.state = "insufficient_information"
    assert store.commit(session, 2, Change(assessments=[assessed]), answer_of("assess_session"))
    return owner, session.session_id


def main() -> int:
    parser = argparse.ArgumentParser(prog="feeltriva_api.conversation_drill")
    parser.add_argument("command", choices=("write", "check", "lose", "clean"))
    parser.add_argument("--count", type=int, default=200)
    parser.add_argument("--state", type=Path)
    args = parser.parse_args()
    settings = drill_settings(get_settings())
    if settings.cassandra_keyspace != KEYSPACE:  # cannot happen; the drill never names another keyspace
        raise SystemExit("not the drill's keyspace")

    if args.command == "clean":
        with cs.connect(settings, cs.owner_credentials(settings)) as node:
            node.execute(f"DROP KEYSPACE IF EXISTS {KEYSPACE}")
            node.execute(f"DROP ROLE IF EXISTS {ROLE[0]}")
        print(f"the keyspace {KEYSPACE} and its role are removed")
        return 0
    if args.state is None:
        parser.error("--state is needed")

    if args.command == "lose":
        with cs.connect(settings, cs.owner_credentials(settings), KEYSPACE) as node:
            for table in TABLES:
                node.execute(f"TRUNCATE {table}")
        print(f"the tables of {KEYSPACE} are empty")
        return 0

    cipher = FieldCipher(settings)
    if args.command == "write":
        cs.apply(settings)
        store = CassandraConversationStore.open(settings, cipher)
        try:
            written = [write_one(store, cipher, number) for number in range(args.count)]
            state = [
                {"owner": owner, "session_id": str(number), "fingerprint": fingerprint(store.load(owner, number))}
                for owner, number in written
            ]
        finally:
            store.close()
        args.state.write_text(json.dumps(state))
        print(f"{len(state)} invented conversations written to {KEYSPACE}")
        return 0

    state = json.loads(args.state.read_text())
    store = CassandraConversationStore.open(settings, cipher)
    try:
        now = [fingerprint(store.load(entry["owner"], uuid.UUID(entry["session_id"]))) for entry in state]
        listed = sum(len(store.kept(owner, 10)) for owner in sorted({entry["owner"] for entry in state}))
    finally:
        store.close()
    missing = sum(1 for found in now if found == "missing")
    different = sum(
        1 for found, entry in zip(now, state, strict=True) if found not in ("missing", entry["fingerprint"])
    )
    same = len(state) - missing - different
    print(
        f"{len(state)} written: {same} there and the same, {different} there and different, {missing} missing; "
        f"{listed} in their owners' lists"
    )
    return 0 if same == len(state) else 1


if __name__ == "__main__":
    sys.exit(main())
