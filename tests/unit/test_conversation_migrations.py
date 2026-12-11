"""The parts of the conversation store's set-up that need no Cassandra (C2): reading migration files, their
order and fingerprints, and which roles and passwords are accepted where."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from feeltriva_api import conversation_schema as cs
from feeltriva_api.settings import Settings

REPLICATED = "{'class': 'NetworkTopologyStrategy', 'dc1': 3}"


def _settings(**overrides) -> Settings:
    return Settings(_env_file=None, app_env="test", auth_mode="mock", **overrides)


def _production(**overrides) -> Settings:
    return Settings(
        _env_file=None,
        app_env="production",
        auth_mode="jwt",
        auth_issuer="https://issuer.test",
        auth_audience="feeltriva-api",
        auth_jwks_url="https://issuer.test/keys",
        session_encryption_key="k" * 44,
        learning_code_key="a-learning-key",
        **{"cassandra_replication": REPLICATED, **overrides},
    )


def test_a_file_is_read_as_its_statements_without_its_comments():
    text = """
    -- a line comment; with a semicolon
    CREATE TABLE IF NOT EXISTS a (
        id int PRIMARY KEY,   -- trailing comment
        note text             // another kind
    );
    /* a block;
       over lines */
    INSERT INTO a (id, note) VALUES (1, 'kept; as it is -- even this');
    """
    assert cs.statements(text) == (
        "CREATE TABLE IF NOT EXISTS a ( id int PRIMARY KEY, note text )",
        "INSERT INTO a (id, note) VALUES (1, 'kept; as it is -- even this')",
    )
    assert cs.statements("  -- nothing but a comment\n") == ()
    with pytest.raises(cs.SchemaError, match="semicolon"):
        cs.statements("CREATE TABLE a (id int PRIMARY KEY)")


def test_migrations_are_taken_in_the_order_of_their_numbers_with_a_fingerprint_each(tmp_path: Path):
    (tmp_path / "0002_second.cql").write_text("CREATE TABLE IF NOT EXISTS b (id int PRIMARY KEY);")
    first = "CREATE TABLE IF NOT EXISTS a (id int PRIMARY KEY);"
    (tmp_path / "0001_first.cql").write_text(first)
    found = cs.migrations(tmp_path)
    assert [(m.version, m.name) for m in found] == [(1, "first"), (2, "second")]
    assert found[0].checksum == hashlib.sha256(first.encode()).hexdigest()
    assert found[0].statements == ("CREATE TABLE IF NOT EXISTS a (id int PRIMARY KEY)",)

    (tmp_path / "0004_gap.cql").write_text("CREATE TABLE IF NOT EXISTS d (id int PRIMARY KEY);")
    with pytest.raises(cs.SchemaError, match="no gap"):
        cs.migrations(tmp_path)
    (tmp_path / "0004_gap.cql").unlink()
    (tmp_path / "notes.txt").write_text("not a migration")
    with pytest.raises(cs.SchemaError, match="NNNN_name.cql"):
        cs.migrations(tmp_path)


def test_the_repositorys_own_migrations_can_be_read_and_only_add():
    found = cs.migrations()
    assert [m.version for m in found] == list(range(1, len(found) + 1))
    first = found[0]
    assert first.name == "conversation_tables" and len(first.statements) == 3
    for migration in found:
        for statement in migration.statements:
            # Nothing drops or empties a table: that would drop conversations.
            assert not statement.upper().startswith(("DROP", "TRUNCATE")), statement[:60]
    # No migration names a keyspace: the runner chooses it.
    assert all("feeltriva_conversations" not in s for m in found for s in m.statements)


def test_development_names_are_used_in_development_only():
    assert cs.owner_credentials(_settings()) == cs.DEV_OWNER
    assert cs.app_credentials(_settings()) == cs.DEV_APP
    given = _settings(cassandra_username="app", cassandra_password="secret-app")
    assert cs.app_credentials(given) == ("app", "secret-app")

    with pytest.raises(cs.SchemaError, match="have to be given"):
        cs.owner_credentials(_production())
    with pytest.raises(cs.SchemaError, match="have to be given"):
        cs.app_credentials(_production(cassandra_username="app"))  # a name without a password
    for password in (cs.DEV_OWNER[1], cs.DEV_APP[1], cs.BUILT_IN[1]):
        with pytest.raises(cs.SchemaError, match="development password"):
            cs.app_credentials(_production(cassandra_username="app", cassandra_password=password))
    real = _production(cassandra_migration_username="owner", cassandra_migration_password="a-real-secret")
    assert cs.owner_credentials(real) == ("owner", "a-real-secret")


def test_a_name_that_goes_into_a_statement_is_checked():
    assert cs._name("feeltriva_conversations", "keyspace") == "feeltriva_conversations"
    for bad in ("", "Feeltriva", "1abc", "a b", "a;DROP KEYSPACE x", "a'b", "x" * 49):
        with pytest.raises(cs.SchemaError):
            cs._name(bad, "keyspace")
    assert cs._quoted("it's") == "'it''s'"


# ---- operations (C11) ----------------------------------------------------------------------------------
def test_outside_development_a_conversation_is_kept_in_more_than_one_place():
    # One copy on one node is a laptop's set-up. Anywhere else the keyspace names its datacentres and the copies
    # each keeps, so that the loss of a node is not the loss of conversations.
    with pytest.raises(ValueError, match="NetworkTopologyStrategy"):
        _production(cassandra_replication="{'class': 'SimpleStrategy', 'replication_factor': 3}")
    assert _production().cassandra_replication == REPLICATED
    assert "SimpleStrategy" in _settings().cassandra_replication  # development and test: one node


def test_reads_and_writes_ask_most_of_the_copies_in_the_local_datacentre():
    from cassandra import ConsistencyLevel
    from cassandra.cluster import EXEC_PROFILE_DEFAULT

    made = cs.cluster(_settings(), cs.DEV_APP)  # no connection is made by this
    try:
        profile = made.profile_manager.profiles[EXEC_PROFILE_DEFAULT]
        # A read sees what a write stored as long as most copies answer; a conditional write is decided among
        # the copies of the local datacentre.
        assert profile.consistency_level == ConsistencyLevel.LOCAL_QUORUM
        assert profile.serial_consistency_level == ConsistencyLevel.LOCAL_SERIAL
    finally:
        made.shutdown()


def test_a_copy_of_the_conversations_is_never_kept_for_longer_than_thirty_days():
    # The scripts check their arguments before they speak to the node, so this needs no node.
    import subprocess

    backup, restore = ("infra/cassandra/backup.sh", "infra/cassandra/restore.sh")
    root = Path(__file__).resolve().parents[2]

    def run(script: str, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(["bash", str(root / script), *arguments], capture_output=True, text=True, check=False)

    for days in ("31", "365", "0"):
        refused = run(backup, "feeltriva_conversations", days)
        assert refused.returncode == 2 and "1 to 30 days" in refused.stderr, days
    for arguments in (("feeltriva_conversations", "seven"), ("ks; rm -rf /", "7"), ("",)):
        assert run(backup, *arguments).returncode != 0, arguments
    for arguments in (
        ("feeltriva_conversations", "tag; rm -rf /"),
        ("Bad-Keyspace", "feeltriva-1"),
        ("feeltriva_conversations",),
    ):
        assert run(restore, *arguments).returncode != 0, arguments
    # A copy that is not on this machine is said to be missing, not restored.
    missing = run(restore, "feeltriva_conversations", "feeltriva-20000101T000000Z")
    assert missing.returncode == 1 and "no copy named" in missing.stderr
