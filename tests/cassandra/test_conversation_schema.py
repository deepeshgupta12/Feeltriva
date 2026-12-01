"""The conversation store's set-up against a real Cassandra node with logins on (C2).

Run with the node of the compose file:

    docker compose -f infra/docker-compose.yml up -d cassandra
    TEST_CASSANDRA_CONTACT_POINT=127.0.0.1 TEST_CASSANDRA_PORT=9043 uv run pytest tests/cassandra

Each run works in a keyspace and with an application role of its own, made for the run and removed after it.
The conversation keyspace of development is not touched.
"""

from __future__ import annotations

import os
import shutil
import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest
from cassandra import InvalidRequest, Unauthorized
from cassandra.cluster import NoHostAvailable
from feeltriva_api import conversation_schema as cs
from feeltriva_api.settings import Settings

pytestmark = pytest.mark.cassandra

TABLES = {"session", "session_by_owner", "idempotency", "schema_migrations"}
# What the first run of this module said it did (the fixture makes that run).
FIRST_RUN: list[str] = []


def _settings(**overrides) -> Settings:
    return Settings(
        _env_file=None,
        app_env="test",
        auth_mode="mock",
        cassandra_contact_points=os.environ.get("TEST_CASSANDRA_CONTACT_POINT", "127.0.0.1"),
        cassandra_port=int(os.environ.get("TEST_CASSANDRA_PORT", "9043")),
        **overrides,
    )


@pytest.fixture(scope="module")
def store() -> Iterator[Settings]:
    """A keyspace and an application role for this run, set up by the command's own function."""
    tag = uuid.uuid4().hex[:10]
    settings = _settings(
        cassandra_keyspace=f"feeltriva_test_{tag}",
        cassandra_username=f"feeltriva_test_app_{tag}",
        cassandra_password=f"test-app-{tag}",
    )
    cs.wait_until_ready(settings, 180)
    FIRST_RUN[:] = cs.apply(settings)
    yield settings
    with cs.connect(settings, cs.owner_credentials(settings)) as session:
        session.execute(f"DROP KEYSPACE IF EXISTS {settings.cassandra_keyspace}")
        session.execute(f"DROP ROLE IF EXISTS {settings.cassandra_username}")


def test_the_first_run_sets_everything_up_and_a_second_run_changes_nothing(store: Settings):
    first = FIRST_RUN
    assert f"made the keyspace {store.cassandra_keyspace}" in first
    assert "applied 0001_conversation_tables" in first
    assert "made the application's role" in first

    def snapshot() -> tuple:
        with cs.connect(store, cs.owner_credentials(store), store.cassandra_keyspace) as session:
            tables = sorted(
                row.table_name
                for row in session.execute(
                    "SELECT table_name FROM system_schema.tables WHERE keyspace_name = %s", (store.cassandra_keyspace,)
                )
            )
            columns = sorted(
                (row.table_name, row.column_name, row.kind, row.type)
                for row in session.execute(
                    "SELECT table_name, column_name, kind, type FROM system_schema.columns WHERE keyspace_name = %s",
                    (store.cassandra_keyspace,),
                )
            )
            recorded = sorted(
                (row.version, row.name, row.checksum, row.applied_at)
                for row in session.execute("SELECT version, name, checksum, applied_at FROM schema_migrations")
            )
        return tables, columns, recorded

    before = snapshot()
    assert set(before[0]) == TABLES
    assert [(version, name, checksum) for version, name, checksum, _ in before[2]] == [
        (m.version, m.name, m.checksum) for m in cs.migrations()
    ]
    assert cs.apply(store) == [
        "the schema owner's role is there",
        "nothing to do: the keyspace, the tables and the roles are up to date",
    ]
    assert snapshot() == before  # the same tables, the same columns, the same record with the same time
    assert cs.apply(store, check=True)[-1].startswith("nothing to do")

    # The shape the design rests on: the caller and the session are the partition; the session's own fields
    # are stored once for it.
    by_kind: dict[str, set[str]] = {}
    for table, column, kind, _ in before[1]:
        if table == "session":
            by_kind.setdefault(kind, set()).add(column)
    assert by_kind["partition_key"] == {"owner_subject", "session_id"}
    assert by_kind["clustering"] == {"record_type", "record_id"}
    assert {"state", "observation_version", "consent_version", "training_consent", "saved", "title_enc"} <= by_kind[
        "static"
    ]
    owner_key = {
        column for table, column, kind, _ in before[1] if table == "session_by_owner" and kind == "partition_key"
    }
    assert owner_key == {"owner_subject"}


def test_asking_what_would_be_done_changes_nothing(store: Settings):
    untouched = store.model_copy(
        update={
            "cassandra_keyspace": f"feeltriva_test_unmade_{uuid.uuid4().hex[:8]}",
            "cassandra_username": "feeltriva_test_unmade",
        }
    )
    said = cs.apply(untouched, check=True)
    assert said[0] == "the schema owner's role is there" and said[-1].startswith("would make the keyspace")
    with cs.connect(store, cs.owner_credentials(store)) as session:
        keyspaces = {row.keyspace_name for row in session.execute("SELECT keyspace_name FROM system_schema.keyspaces")}
        roles = {row.role for row in session.execute("SELECT role FROM system_auth.roles")}
    assert untouched.cassandra_keyspace not in keyspaces and "feeltriva_test_unmade" not in roles


def test_a_login_is_required_and_the_built_in_role_is_barred(store: Settings):
    owner = cs.owner_credentials(store)
    for credentials in (
        (owner[0], "not-the-password"),
        ("nobody_at_all", "x"),
        cs.BUILT_IN,  # the role every Cassandra starts with: barred by the first run
        (cs.app_credentials(store)[0], ""),
    ):
        with pytest.raises(NoHostAvailable) as refused:
            with cs.connect(store, credentials):
                pass
        assert cs.refused_login(refused.value), credentials[0]
    with cs.connect(store, owner) as session:
        row = next(
            r
            for r in session.execute("SELECT role, can_login, is_superuser FROM system_auth.roles")
            if r.role == "cassandra"
        )
        assert (row.can_login, row.is_superuser) == (False, False)


def test_the_applications_role_reads_and_writes_conversations_and_nothing_else(store: Settings):
    keyspace = store.cassandra_keyspace
    other = f"feeltriva_test_other_{uuid.uuid4().hex[:8]}"
    with cs.connect(store, cs.owner_credentials(store)) as owner:
        owner.execute(f"CREATE KEYSPACE {other} WITH replication = {store.cassandra_replication}")
        owner.execute(f"CREATE TABLE {other}.secret (id int PRIMARY KEY, body text)")
    try:
        with cs.connect(store, cs.app_credentials(store), keyspace) as app:
            session_id, record = uuid.uuid4(), uuid.uuid1()
            key = ("dev:someone", session_id)
            # The first write is conditional too, as the design has it. A plain write is stamped with this
            # machine's clock and a conditional one with the node's; mixed, a write that Cassandra reports as
            # applied can lose to an earlier plain one, and then the stale write below is let through
            # (BUG-042: 23 of 300 tries on this machine; none with a conditional first write).
            started = app.execute(
                "INSERT INTO session (owner_subject, session_id, record_type, record_id, state, observation_version, body_enc) "
                "VALUES (%s, %s, 'message', %s, 'intake', 0, %s) IF NOT EXISTS",
                (*key, record, b"ciphertext"),
            ).one()
            assert started.applied
            row = app.execute(
                "SELECT state, observation_version, body_enc FROM session WHERE owner_subject = %s AND session_id = %s",
                key,
            ).one()
            assert (row.state, row.observation_version, bytes(row.body_enc)) == ("intake", 0, b"ciphertext")
            # The version check the design rests on: a write that names the version it saw.
            moved = app.execute(
                "UPDATE session SET observation_version = 1 WHERE owner_subject = %s AND session_id = %s IF observation_version = 0",
                key,
            ).one()
            stale = app.execute(
                "UPDATE session SET observation_version = 2 WHERE owner_subject = %s AND session_id = %s IF observation_version = 0",
                key,
            ).one()
            assert (moved.applied, stale.applied, stale.observation_version) == (True, False, 1)
            # Another caller addresses another partition and finds nothing.
            assert (
                app.execute(
                    "SELECT state FROM session WHERE owner_subject = %s AND session_id = %s",
                    ("dev:another", session_id),
                ).one()
                is None
            )
            app.execute("DELETE FROM session WHERE owner_subject = %s AND session_id = %s", key)
            assert (
                app.execute("SELECT state FROM session WHERE owner_subject = %s AND session_id = %s", key).one() is None
            )

            # Nothing else: no change of schema, no other keyspace, no roles.
            for statement in (
                "CREATE TABLE extra (id int PRIMARY KEY)",
                "ALTER TABLE session ADD extra text",
                "DROP TABLE session",
                f"DROP KEYSPACE {keyspace}",
                f"SELECT * FROM {other}.secret",
                f"INSERT INTO {other}.secret (id, body) VALUES (1, 'x')",
                "SELECT role FROM system_auth.roles",
                "CREATE ROLE intruder WITH LOGIN = true AND PASSWORD = 'x'",
                f"GRANT ALL PERMISSIONS ON KEYSPACE {keyspace} TO {cs.app_credentials(store)[0]}",
            ):
                with pytest.raises(Unauthorized):
                    app.execute(statement)
    finally:
        with cs.connect(store, cs.owner_credentials(store)) as owner:
            owner.execute(f"DROP KEYSPACE IF EXISTS {other}")


def test_a_migration_that_was_applied_and_changed_is_refused_and_a_new_one_is_applied(store: Settings, tmp_path: Path):
    files = tmp_path / "migrations"
    shutil.copytree(cs.MIGRATIONS, files)
    count = len(cs.migrations(files))
    new = files / f"{count + 1:04d}_added_for_the_test.cql"
    new.write_text("CREATE TABLE IF NOT EXISTS added_for_the_test (id int PRIMARY KEY);\n")
    assert cs.apply(store, directory=files)[-1] == f"applied {count + 1:04d}_added_for_the_test"
    assert cs.apply(store, directory=files)[-1].startswith("nothing to do")

    # Edited after it was applied: refused, and nothing is changed.
    new.write_text("CREATE TABLE IF NOT EXISTS added_for_the_test (id int PRIMARY KEY, more text);\n")
    with pytest.raises(cs.SchemaError, match="changed since"):
        cs.apply(store, directory=files)
    with cs.connect(store, cs.owner_credentials(store), store.cassandra_keyspace) as session:
        columns = {
            row.column_name
            for row in session.execute(
                "SELECT column_name FROM system_schema.columns WHERE keyspace_name = %s AND table_name = 'added_for_the_test'",
                (store.cassandra_keyspace,),
            )
        }
        assert columns == {"id"}
    # A keyspace that has more applied than the files hold is ahead of the code: refused.
    with pytest.raises(cs.SchemaError, match="ahead of this code"):
        cs.apply(store)
    # A statement Cassandra refuses stops the run; the migration is not recorded as applied.
    new.write_text("CREATE TABLE IF NOT EXISTS added_for_the_test (id int PRIMARY KEY);\n")
    broken = files / f"{count + 2:04d}_broken.cql"
    broken.write_text("CREATE TABLE IF NOT EXISTS broken (id nosuchtype PRIMARY KEY);\n")
    with pytest.raises(InvalidRequest):
        cs.apply(store, directory=files)
    with cs.connect(store, cs.owner_credentials(store), store.cassandra_keyspace) as session:
        assert {row.version for row in session.execute("SELECT version FROM schema_migrations")} == set(
            range(1, count + 2)
        )
    # Put back as the module's other tests expect it: only the repository's own migrations recorded.
    with cs.connect(store, cs.owner_credentials(store), store.cassandra_keyspace) as session:
        session.execute("DELETE FROM schema_migrations WHERE version = %s", (count + 1,))
        session.execute("DROP TABLE IF EXISTS added_for_the_test")
