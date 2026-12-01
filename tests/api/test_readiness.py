"""The service says it is ready only when both of its stores can be reached: PostgreSQL for the data, and the
conversation store (step C). A request for a conversation must not be the first to find that one is away."""

from __future__ import annotations

import dataclasses

from feeltriva_api.conversations_cassandra import CassandraConversationStore
from feeltriva_api.crypto import FieldCipher
from feeltriva_api.main import create_app
from feeltriva_api.settings import Settings
from starlette.testclient import TestClient


def test_ready_names_both_stores(client):
    answer = client.get("/readyz")
    assert answer.status_code == 200
    assert (answer.json()["status"], answer.json()["database"], answer.json()["conversations"]) == ("ready", "up", "up")
    assert client.get("/healthz").status_code == 200


def test_not_ready_when_the_conversation_store_cannot_be_reached(settings: Settings, container):
    class Away:
        def ready(self) -> bool:
            return False

    without = dataclasses.replace(container, conversations=Away())
    answer = TestClient(create_app(settings, without), raise_server_exceptions=False).get("/readyz")
    assert answer.status_code == 503
    assert answer.json() == {"status": "unavailable", "database": "up", "conversations": "down"}


def test_a_cassandra_store_whose_node_is_away_says_so_and_does_not_raise(settings: Settings):
    # Nothing listens on this port. The store is made without a connection, so making it is not an error; asking
    # whether it can be reached is answered, not raised.
    nowhere = settings.model_copy(update={"cassandra_contact_points": "127.0.0.1", "cassandra_port": 9})
    store = CassandraConversationStore.later(nowhere, FieldCipher(settings))
    assert store.ready() is False
    assert store.ready() is False  # asked again, it tries again and answers again
