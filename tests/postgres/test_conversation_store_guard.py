"""Until the conversation tables leave PostgreSQL (C9), the service refuses to keep conversations on Cassandra
beside a PostgreSQL whose audit records must point at a row of its own `sessions` table.

Without the refusal a request would change the conversation in Cassandra and then fail on its audit record.
"""

from __future__ import annotations

import pytest
from feeltriva_api.container import build_container
from feeltriva_api.settings import Settings

pytestmark = pytest.mark.postgres


def test_cassandra_is_refused_while_audit_records_are_tied_to_the_postgresql_sessions(settings: Settings, db):
    on_cassandra = settings.model_copy(update={"conversation_store": "cassandra"})
    with pytest.raises(RuntimeError, match="C9"):
        build_container(on_cassandra, db)  # refused before any connection to Cassandra is made
