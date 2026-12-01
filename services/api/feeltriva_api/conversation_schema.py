"""The conversation store's roles, keyspace and tables on Cassandra (step C, sub-step C2; owner decision E47).

Nothing in the service reads or writes Cassandra yet: that is C3 to C5. This module builds what they need.

    docker compose -f infra/docker-compose.yml up -d cassandra
    uv run python -m feeltriva_api.conversation_schema            # set up, or bring up to date
    uv run python -m feeltriva_api.conversation_schema --check    # say what would be done; change nothing

What a run does, each step only if it is not done yet, so that a second run changes nothing:

1. The schema owner's role. A new Cassandra has one role, `cassandra`, with a password everybody knows. On
   the first run that role is used once, to make the schema owner, and is then barred from logging in.
2. The keyspace, with the replication the settings give (it differs between a laptop and a cluster).
3. The migrations: the files of `infra/cassandra/migrations`, in the order of their numbers, each applied
   once and recorded with a fingerprint of its text. A file that was applied and has been changed since is
   refused: a change is a new file.
4. The application's role, which may read and write in the conversation keyspace and nothing else.

There is no way down. Cassandra cannot undo a change of schema inside a transaction, and dropping a table
drops the conversations in it; a step back is a new migration, written and reviewed like any other.
"""

from __future__ import annotations

import argparse
import hashlib
import re
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from cassandra import AuthenticationFailed, ConsistencyLevel, ProtocolVersion
from cassandra.auth import PlainTextAuthProvider
from cassandra.cluster import EXEC_PROFILE_DEFAULT, Cluster, ExecutionProfile, NoHostAvailable, Session
from cassandra.policies import DCAwareRoundRobinPolicy, TokenAwarePolicy

from .settings import Settings, get_settings

MIGRATIONS = Path(__file__).resolve().parents[3] / "infra" / "cassandra" / "migrations"
# Development names, used only in development and test when the settings give none. They are in the open on
# purpose, like the development passwords of the compose file; the settings refuse them anywhere else.
DEV_OWNER = ("feeltriva_conversations_owner", "feeltriva_conversations_owner_dev")
DEV_APP = ("feeltriva_conversations_app", "feeltriva_conversations_app_dev")
# The role and password every new Cassandra starts with.
BUILT_IN = ("cassandra", "cassandra")
_NAME = re.compile(r"^[a-z][a-z0-9_]{0,47}$")
_FILE = re.compile(r"^(\d{4})_([a-z0-9_]+)\.cql$")


class SchemaError(RuntimeError):
    """Something that has to be put right by a person before the schema can be set up."""


@dataclass(frozen=True)
class Migration:
    version: int
    name: str
    checksum: str
    statements: tuple[str, ...]


def owner_credentials(settings: Settings) -> tuple[str, str]:
    return _credentials(
        settings, settings.cassandra_migration_username, settings.cassandra_migration_password, DEV_OWNER
    )


def app_credentials(settings: Settings) -> tuple[str, str]:
    return _credentials(settings, settings.cassandra_username, settings.cassandra_password, DEV_APP)


def _credentials(settings: Settings, name: str, password: str, development: tuple[str, str]) -> tuple[str, str]:
    if name and password:
        if not settings.is_local and password in (DEV_OWNER[1], DEV_APP[1], BUILT_IN[1]):
            raise SchemaError("a development password is not permitted outside development and test")
        return name, password
    if settings.is_local:
        return development
    raise SchemaError("the Cassandra roles and their passwords have to be given outside development and test")


def statements(text: str) -> tuple[str, ...]:
    """The statements of a CQL file, without its comments. A semicolon inside quotes does not end one."""
    out: list[str] = []
    current: list[str] = []
    quoted = False
    index = 0
    while index < len(text):
        char = text[index]
        pair = text[index : index + 2]
        if quoted:
            current.append(char)
            if char == "'":
                quoted = False
        elif char == "'":
            quoted = True
            current.append(char)
        elif pair in ("--", "//"):
            end = text.find("\n", index)
            index = len(text) if end == -1 else end
            continue
        elif pair == "/*":
            end = text.find("*/", index + 2)
            index = len(text) if end == -1 else end + 2
            continue
        elif char == ";":
            statement = " ".join("".join(current).split())
            if statement:
                out.append(statement)
            current = []
        else:
            current.append(char)
        index += 1
    if " ".join("".join(current).split()):
        raise SchemaError("a statement does not end with a semicolon")
    return tuple(out)


def migrations(directory: Path = MIGRATIONS) -> list[Migration]:
    """The migration files in order. Numbers start at 1 and have no gap, so that none can be slipped in before
    one that was applied."""
    found: list[Migration] = []
    for path in sorted(directory.iterdir()):
        match = _FILE.match(path.name)
        if match is None:
            raise SchemaError(f"{path.name}: a migration is named NNNN_name.cql")
        raw = path.read_bytes()
        found.append(
            Migration(int(match.group(1)), match.group(2), hashlib.sha256(raw).hexdigest(), statements(raw.decode()))
        )
    if [m.version for m in found] != list(range(1, len(found) + 1)):
        raise SchemaError("the migrations are numbered 0001, 0002, … with no gap")
    return found


@contextmanager
def connect(settings: Settings, credentials: tuple[str, str], keyspace: str | None = None) -> Iterator[Session]:
    """A connection as one role. It is closed when the block ends."""
    made = cluster(settings, credentials)
    try:
        session = made.connect(keyspace)
        # The node stamps every write. A write stamped by this machine beside a conditional one can undo it
        # (BUG-042).
        session.use_client_timestamp = False
        yield session
    finally:
        made.shutdown()


def cluster(settings: Settings, credentials: tuple[str, str]) -> Cluster:
    """The node of the settings, as one role. Whoever asks for it shuts it down."""
    profile = ExecutionProfile(
        load_balancing_policy=TokenAwarePolicy(DCAwareRoundRobinPolicy(local_dc=settings.cassandra_local_dc)),
        consistency_level=ConsistencyLevel.LOCAL_QUORUM,
        serial_consistency_level=ConsistencyLevel.LOCAL_SERIAL,
        request_timeout=30.0,
    )
    return Cluster(
        contact_points=[point.strip() for point in settings.cassandra_contact_points.split(",") if point.strip()],
        port=settings.cassandra_port,
        auth_provider=PlainTextAuthProvider(*credentials),
        protocol_version=ProtocolVersion.V5,
        execution_profiles={EXEC_PROFILE_DEFAULT: profile},
        connect_timeout=10.0,
    )


def refused_login(error: NoHostAvailable) -> bool:
    """Whether a connection failed because the role or its password was not accepted (and not because the
    node is away)."""
    return any(isinstance(cause, AuthenticationFailed) for cause in error.errors.values())


def _name(value: str, what: str) -> str:
    # Names go into statements as they are (CQL takes no parameter in their place), so they are checked.
    if not _NAME.match(value):
        raise SchemaError(f"{what} {value!r}: lower-case letters, digits and underscores, starting with a letter")
    return value


def _quoted(password: str) -> str:
    return "'" + password.replace("'", "''") + "'"


def ensure_owner(settings: Settings, *, check: bool = False, settle_seconds: float = 60.0) -> str:
    """Make sure the schema owner can log in. Says what it found or did.

    A brand-new node opens its port about ten seconds before the role it starts with exists (measured on
    5.0.9: port open at :24, "Created default superuser role" at :35). In that gap every login is refused, so
    a refusal of both roles is tried again for a while before it is taken to mean a wrong password."""
    owner, password = owner_credentials(settings)
    _name(owner, "role")
    deadline = time.monotonic() + settle_seconds
    while True:
        try:
            with connect(settings, (owner, password)):
                return "the schema owner's role is there"
        except NoHostAvailable as error:
            if not refused_login(error):
                raise
        try:
            with connect(settings, BUILT_IN) as session:
                if check:
                    return "would make the schema owner's role and bar the built-in role from logging in"
                session.execute(
                    f"CREATE ROLE IF NOT EXISTS {owner} "
                    f"WITH SUPERUSER = true AND LOGIN = true AND PASSWORD = {_quoted(password)}"
                )
            break
        except NoHostAvailable as error:
            if not refused_login(error):
                raise
            if time.monotonic() >= deadline:
                raise SchemaError(
                    "neither the schema owner's role nor the built-in role can log in: the owner's password in "
                    "the settings is not the one this Cassandra was set up with"
                ) from None
            time.sleep(3)
    with connect(settings, (owner, password)) as session:
        # The role everybody knows the password of is of no further use.
        session.execute(f"ALTER ROLE {BUILT_IN[0]} WITH SUPERUSER = false AND LOGIN = false")
    return "made the schema owner's role and barred the built-in role from logging in"


def apply(settings: Settings, *, check: bool = False, directory: Path = MIGRATIONS) -> list[str]:
    """Bring roles, keyspace and tables up to date. Returns what was done, line by line; with `check`, what
    would be done, and nothing is changed."""
    done = [ensure_owner(settings, check=check)]
    keyspace = _name(settings.cassandra_keyspace, "keyspace")
    app, app_password = app_credentials(settings)
    _name(app, "role")
    wanted = migrations(directory)
    if check and done[0].startswith("would"):
        return [*done, f"would apply {len(wanted)} migrations and make the application's role"]
    with connect(settings, owner_credentials(settings)) as session:
        known = {row.keyspace_name for row in session.execute("SELECT keyspace_name FROM system_schema.keyspaces")}
        if keyspace not in known:
            if check:
                return [
                    *done,
                    f"would make the keyspace {keyspace}, apply {len(wanted)} migrations and make the application's role",
                ]
            session.execute(
                f"CREATE KEYSPACE IF NOT EXISTS {keyspace} WITH replication = {settings.cassandra_replication}"
            )
            done.append(f"made the keyspace {keyspace}")
        session.set_keyspace(keyspace)
        if not check:
            session.execute(
                "CREATE TABLE IF NOT EXISTS schema_migrations "
                "(version int PRIMARY KEY, name text, checksum text, applied_at timestamp)"
            )
        tables = {
            row.table_name
            for row in session.execute(
                "SELECT table_name FROM system_schema.tables WHERE keyspace_name = %s", (keyspace,)
            )
        }
        applied = (
            {row.version: row for row in session.execute("SELECT version, name, checksum FROM schema_migrations")}
            if "schema_migrations" in tables or not check
            else {}
        )
        if set(applied) - {m.version for m in wanted}:
            raise SchemaError(
                "this keyspace has migrations applied that are not among the files: it is ahead of this code"
            )
        for migration in wanted:
            label = f"{migration.version:04d}_{migration.name}"
            recorded = applied.get(migration.version)
            if recorded is not None:
                if recorded.checksum != migration.checksum:
                    raise SchemaError(f"{label} was applied and has been changed since: a change is a new migration")
                continue
            if check:
                done.append(f"would apply {label}")
                continue
            for statement in migration.statements:
                session.execute(statement)
            session.execute(
                "INSERT INTO schema_migrations (version, name, checksum, applied_at) VALUES (%s, %s, %s, %s) IF NOT EXISTS",
                (migration.version, migration.name, migration.checksum, datetime.now(UTC)),
            )
            done.append(f"applied {label}")
        roles = {row.role for row in session.execute("SELECT role FROM system_auth.roles")}
        if app not in roles:
            if check:
                done.append("would make the application's role")
                return done
            session.execute(
                f"CREATE ROLE IF NOT EXISTS {app} WITH SUPERUSER = false AND LOGIN = true AND PASSWORD = {_quoted(app_password)}"
            )
            done.append("made the application's role")
        if not check:
            # Granting again what is granted changes nothing.
            session.execute(f"GRANT SELECT ON KEYSPACE {keyspace} TO {app}")
            session.execute(f"GRANT MODIFY ON KEYSPACE {keyspace} TO {app}")
    if len(done) == 1:
        done.append("nothing to do: the keyspace, the tables and the roles are up to date")
    return done


def wait_until_ready(settings: Settings, seconds: float) -> None:
    """Wait for a node that is still starting. A refused login means it is up."""
    deadline = time.monotonic() + seconds
    while True:
        try:
            with connect(settings, owner_credentials(settings)):
                return
        except NoHostAvailable as error:
            if refused_login(error):
                return
            if time.monotonic() >= deadline:
                raise SchemaError(f"Cassandra did not answer within {seconds:.0f} seconds") from None
            time.sleep(3)


def main() -> int:
    parser = argparse.ArgumentParser(prog="feeltriva_api.conversation_schema")
    parser.add_argument("--check", action="store_true", help="say what would be done and change nothing")
    parser.add_argument(
        "--wait", type=float, default=0.0, metavar="SECONDS", help="wait this long for a node that is starting"
    )
    args = parser.parse_args()
    settings = get_settings()
    try:
        if args.wait:
            wait_until_ready(settings, args.wait)
        for line in apply(settings, check=args.check):
            print(line)
    except SchemaError as error:
        print(f"not done: {error}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
