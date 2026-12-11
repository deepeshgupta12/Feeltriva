"""M5.8d: the service says whether what it serves is sample content, so that the web app labels sample content as
sample and nothing else."""

from __future__ import annotations

from feeltriva_api.container import build_container
from feeltriva_api.main import create_app
from starlette.testclient import TestClient

from tests.conftest import Api


def test_the_synthetic_fixture_is_sample_content(client, api: Api, validate_contract):
    assert client.get("/v1/release").status_code == 401  # for a signed-in caller, like the consent
    served = client.get("/v1/release", headers=api.headers(None))
    assert served.status_code == 200 and served.json() == {"sample": True}
    validate_contract("Release", served.json())


def test_a_release_that_is_not_synthetic_is_not_sample_content(settings, db, api: Api):
    container = build_container(settings, db)
    container.bundle = container.bundle.model_copy(update={"synthetic": False})
    served = TestClient(create_app(settings, container)).get("/v1/release", headers=api.headers(None))
    assert served.json() == {"sample": False}
