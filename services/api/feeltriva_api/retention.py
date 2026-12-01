"""Conversations are kept for 30 days and then gone (owner decision E33; M3.16, M3.16b, C8, C9).

The terms tell a person so. Since C9 three things keep it:

- **The conversation itself** is in Cassandra, and Cassandra removes it by itself 30 days after its start
  (C8). Nothing in this module deletes a conversation, and no run of the service is needed for it.
- **The record of what was done** (audit) is in PostgreSQL. It never held what was said, but it holds the
  number of the conversation it is about. That link is taken away when the record is 30 days old. The
  service does this by itself, once when it starts and then every 24 hours (`DailyPurge`), under the
  application's role; the database lets that run do this and nothing else (migration 0024). The command does
  the same for the owner of the schema:

      uv run python -m feeltriva_api.retention            # counts what would be done; changes nothing
      uv run python -m feeltriva_api.retention --delete   # does it

- **Backups.** A backup of a conversation table must not outlive the conversation. A file in the backup
  folder that is named after a conversation table and is older than 30 days is deleted by the same run. A
  file that may hold a whole database is reported and left alone: it also holds what is not a conversation,
  and it is the owner's to delete. (The copies the Cassandra node takes by itself end after 30 days by the
  node's own setting, `infra/cassandra/start.sh`.)
"""

from __future__ import annotations

import argparse
import logging
import threading
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path

from sqlalchemy import func, select, update

from .db import Database
from .models import AuditEvent
from .settings import Settings, get_settings

log = logging.getLogger(__name__)

DAYS = 30
# The tables that held a conversation or pointed at one, in PostgreSQL until C9 and in Cassandra since. A
# backup file named after one of them is a backup of conversations.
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
        "session",
        "session_by_owner",
        "idempotency",
    }
)
# A file of one of these kinds may hold a whole database, conversations included.
WHOLE_DATABASE = frozenset({".dump", ".sql", ".backup", ".tar", ".gz", ".zip"})


def _linked_and_old(cutoff: datetime):  # type: ignore[no-untyped-def]  # a pair of SQL conditions
    return AuditEvent.session_id.is_not(None), AuditEvent.created_at < cutoff


def links_due(db: Database, *, now: datetime | None = None, days: int = DAYS) -> int:
    """How many audit records older than the retention period still name a conversation. Reads only. For
    the owner of the schema."""
    cutoff = (now or datetime.now(UTC)) - timedelta(days=days)
    with db.transaction(None, role="migration") as tx:
        return tx.scalar(select(func.count()).select_from(AuditEvent).where(*_linked_and_old(cutoff))) or 0


def unlink(db: Database, *, now: datetime | None = None, days: int = DAYS) -> int:
    """Take the conversation's number away from every audit record older than the retention period. For the
    owner of the schema (the command); `now` lets a test or the owner ask about another day."""
    cutoff = (now or datetime.now(UTC)) - timedelta(days=days)
    with db.transaction(None, role="migration") as tx:
        done = tx.execute(update(AuditEvent).where(*_linked_and_old(cutoff)).values(session_id=None))
        return int(done.rowcount)  # type: ignore[attr-defined]  # an UPDATE gives a cursor result


def unlink_as_service(db: Database) -> int:
    """The same under the application's role, for the service's own daily run. It is always about today and
    always 30 days: in PostgreSQL the database lets a retention run see only audit records older than that,
    and change nothing about them but this link."""
    cutoff = datetime.now(UTC) - timedelta(days=DAYS)
    with db.transaction(None, role="retention") as tx:
        done = tx.execute(update(AuditEvent).where(*_linked_and_old(cutoff)).values(session_id=None))
        return int(done.rowcount)  # type: ignore[attr-defined]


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
    person wrote is logged: only how many links and files were removed."""

    def __init__(
        self,
        db: Database,
        *,
        backups: Path | None,
        interval_seconds: float,
        report: Callable[[], dict[str, int]] | None = None,
    ) -> None:
        self._db = db
        self._backups = backups
        # What the conversation store has to say about itself, logged with each run (numbers only).
        self._report = report
        self._interval = interval_seconds
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        # Set once the first run is over, whether it deleted anything or failed.
        self.ran = threading.Event()

    def run_once(self) -> dict[str, int]:
        result = {
            "audit_links": unlink_as_service(self._db),
            "backup_files": purge_backups(self._backups) if self._backups else 0,
        }
        log.info(
            "retention: %s audit records lost their link to a conversation and %s backup files were deleted, "
            "all older than %s days",
            result["audit_links"],
            result["backup_files"],
            DAYS,
        )
        if self._report is not None:
            # What the store says of itself. If it cannot be asked, the run above still stands.
            try:
                log.info("conversation store: %s", self._report())
            except Exception:
                log.exception("retention: the conversation store could not be asked about itself")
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


def daily(settings: Settings, db: Database, report: Callable[[], dict[str, int]] | None = None) -> DailyPurge | None:
    """The run the service starts with, or none when the settings switch it off (a deployment that runs the
    command on a schedule of its own)."""
    if not settings.retention_purge_enabled:
        return None
    backups = Path(settings.backup_directory) if settings.backup_directory else None
    return DailyPurge(
        db, backups=backups, interval_seconds=settings.retention_purge_interval_hours * 3600, report=report
    )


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
    print(f"conversations: Cassandra removes each one by itself {DAYS} days after its start; nothing to do here")
    if not args.delete:
        print(
            f"{links_due(owner)} audit records older than {DAYS} days still name a conversation; "
            "nothing was changed (run with --delete)"
        )
        print(f"{len(conversations)} backup files of conversation tables are older than {DAYS} days")
        return 0
    print(f"{unlink(owner)} audit records older than {DAYS} days lost their link to a conversation")
    print(f"{purge_backups(folder) if folder else 0} backup files of conversation tables were deleted")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
