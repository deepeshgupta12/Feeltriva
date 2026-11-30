"""Conversations are kept for 30 days and then deleted (owner decision E33; M3.16, M3.16b).

The terms tell a person so, and this is what does it. Every session started more than 30 days ago is deleted
with everything that belongs to it (messages, observations, answers, assessments, replay records). The audit
record of a session stays without a link to it; it holds no health content.

Three ways in, one rule:

- The service does it by itself: once when it starts and then every 24 hours (`DailyPurge`, started with the
  API). It works under the application's role. In PostgreSQL that role can reach a conversation of another
  caller only in a retention run and only when it is older than 30 days: the database enforces both
  (migration 0023).
- The command, for the owner of the schema, which can also say what a given day would delete:

      uv run python -m feeltriva_api.retention            # counts what would be deleted; changes nothing
      uv run python -m feeltriva_api.retention --delete   # deletes

- Backups. A backup of a conversation table must not outlive the conversation. A file in the backup folder
  that is named after a conversation table and is older than 30 days is deleted with the conversations. A file
  that may hold a whole database is reported and left alone: it also holds what is not a conversation, and
  it is the owner's to delete. The backups this project has made hold reference and review tables only.
"""

from __future__ import annotations

import argparse
import logging
import threading
from datetime import UTC, datetime, timedelta
from pathlib import Path

from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session as Tx

from .db import Database
from .models import (
    Assessment,
    AuditEvent,
    IdempotencyKey,
    Session,
    SessionAnswer,
    SessionMessage,
    SessionObservation,
)
from .settings import Settings, get_settings

log = logging.getLogger(__name__)

DAYS = 30
# The tables that hold a conversation or point at one. A backup file named after one of them is a backup of
# conversations.
CONVERSATION_TABLES = frozenset(
    {
        "sessions",
        "session_messages",
        "session_observations",
        "session_answers",
        "assessments",
        "assessment_feedback",
        "idempotency_keys",
        "audit_events",
    }
)
# A file of one of these kinds may hold a whole database, conversations included.
WHOLE_DATABASE = frozenset({".dump", ".sql", ".backup", ".tar", ".gz", ".zip"})


def _delete(tx: Tx, cutoff: datetime, *, unlink_audit: bool) -> int:
    old = select(Session.session_id).where(Session.created_at < cutoff)
    # What belongs to a session is deleted here by name, not left to the database's own cascade: the
    # deletion must not depend on how a database is set up.
    for model in (SessionAnswer, Assessment, SessionObservation, SessionMessage, IdempotencyKey):
        tx.execute(delete(model).where(model.session_id.in_(old)))
    if unlink_audit:
        tx.execute(update(AuditEvent).where(AuditEvent.session_id.in_(old)).values(session_id=None))
    deleted = tx.execute(delete(Session).where(Session.created_at < cutoff))
    return int(deleted.rowcount)  # type: ignore[attr-defined]  # a DELETE gives a cursor result


def due(db: Database, *, now: datetime | None = None, days: int = DAYS) -> int:
    """How many sessions are older than the retention period. Reads only. For the owner of the schema."""
    cutoff = (now or datetime.now(UTC)) - timedelta(days=days)
    with db.transaction(None, role="migration") as tx:
        return tx.scalar(select(func.count()).select_from(Session).where(Session.created_at < cutoff)) or 0


def purge(db: Database, *, now: datetime | None = None, days: int = DAYS) -> int:
    """Delete every session older than the retention period, with all that belongs to it. For the owner of
    the schema (the command); `now` lets a test or the owner ask about another day."""
    cutoff = (now or datetime.now(UTC)) - timedelta(days=days)
    with db.transaction(None, role="migration") as tx:
        return _delete(tx, cutoff, unlink_audit=True)


def purge_as_service(db: Database) -> int:
    """The same deletion under the application's role, for the service's own daily run. It is always about
    today and always 30 days: in PostgreSQL the database allows nothing else in a retention run."""
    cutoff = datetime.now(UTC) - timedelta(days=DAYS)
    with db.transaction(None, role="retention") as tx:
        # In PostgreSQL the application's role may not change an audit record; the link of an audit record
        # to a deleted session is cleared by the table's own foreign key. Elsewhere it is cleared here.
        return _delete(tx, cutoff, unlink_audit=not db.is_postgres)


def backups_due(directory: Path, *, now: datetime | None = None, days: int = DAYS) -> tuple[list[Path], list[Path]]:
    """Files in the backup folder that are older than the retention period: those that are backups of a
    conversation table (to be deleted), and those that may hold a whole database (to be reported)."""
    if not directory.is_dir():
        return [], []
    cutoff = ((now or datetime.now(UTC)) - timedelta(days=days)).timestamp()
    conversations: list[Path] = []
    whole: list[Path] = []
    for path in sorted(directory.rglob("*")):
        if not path.is_file() or path.stat().st_mtime >= cutoff:
            continue
        if path.name.split(".")[0] in CONVERSATION_TABLES:
            conversations.append(path)
        elif path.suffix.lower() in WHOLE_DATABASE:
            whole.append(path)
    return conversations, whole


def purge_backups(directory: Path, *, now: datetime | None = None, days: int = DAYS) -> int:
    """Delete the backups of conversation tables that are older than the retention period."""
    conversations, _ = backups_due(directory, now=now, days=days)
    for path in conversations:
        path.unlink()
    return len(conversations)


class DailyPurge:
    """The service's own retention run: once when it starts, then at every interval, until it is stopped.

    A run that fails is logged and tried again at the next turn; it never takes the service down. Nothing a
    person wrote is logged: only how many conversations and files were deleted."""

    def __init__(self, db: Database, *, backups: Path | None, interval_seconds: float) -> None:
        self._db = db
        self._backups = backups
        self._interval = interval_seconds
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        # Set once the first run is over, whether it deleted anything or failed.
        self.ran = threading.Event()

    def run_once(self) -> dict[str, int]:
        result = {
            "conversations": purge_as_service(self._db),
            "backup_files": purge_backups(self._backups) if self._backups else 0,
        }
        log.info(
            "retention: %s conversations and %s backup files older than %s days deleted",
            result["conversations"],
            result["backup_files"],
            DAYS,
        )
        return result

    def _loop(self) -> None:
        while not self._stop.is_set():
            try:
                self.run_once()
            except Exception:
                log.exception("retention: the run failed; it is tried again at the next turn")
            self.ran.set()
            self._stop.wait(self._interval)

    def start(self) -> None:
        if self._thread is None:
            self._thread = threading.Thread(target=self._loop, name="retention", daemon=True)
            self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=5)
            self._thread = None


def daily(settings: Settings, db: Database) -> DailyPurge | None:
    """The run the service starts with, or none when the settings switch it off (a deployment that runs the
    command on a schedule of its own)."""
    if not settings.retention_purge_enabled:
        return None
    backups = Path(settings.backup_directory) if settings.backup_directory else None
    return DailyPurge(db, backups=backups, interval_seconds=settings.retention_purge_interval_hours * 3600)


def main() -> int:
    parser = argparse.ArgumentParser(prog="feeltriva_api.retention")
    parser.add_argument("--delete", action="store_true", help="delete (without it everything is only counted)")
    args = parser.parse_args()
    settings = get_settings()
    owner = Database(settings.migration_database_url or settings.database_url)
    folder = Path(settings.backup_directory) if settings.backup_directory else None
    conversations, whole = backups_due(folder) if folder else ([], [])
    for path in whole:
        print(f"may hold a whole database, older than {DAYS} days, left alone: {path}")
    if not args.delete:
        print(f"{due(owner)} conversations are older than {DAYS} days; nothing was changed (run with --delete)")
        print(f"{len(conversations)} backup files of conversation tables are older than {DAYS} days")
        return 0
    print(f"{purge(owner)} conversations older than {DAYS} days were deleted")
    print(f"{purge_backups(folder) if folder else 0} backup files of conversation tables were deleted")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
