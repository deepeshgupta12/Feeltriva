"""M5.1: the Anthropic adapter inside the running service, with a stand-in client. Nothing is sent anywhere.

Checked: a good answer is stored as the person's observations with their own words; a timeout and a refusal each
give the explicit "could not process, nothing saved" answer and save nothing; the service does not start with the
provider chosen but not allowed, and with every setting given it uses the provider without asking it anything.
"""

from __future__ import annotations

import anthropic
import pytest
from feeltriva_api.container import build_container
from feeltriva_api.main import create_app
from feeltriva_llm import anthropic_provider as ap
from starlette.testclient import TestClient

from tests.conftest import Api
from tests.unit.test_llm_anthropic import ALLOWED, REQUEST, Client, answer, observation


def _service_with(settings, db, api: Api, client: Client) -> Api:
    container = build_container(settings, db)
    container.assessments._extractor = ap.AnthropicProvider(ALLOWED, client=client)
    return Api(TestClient(create_app(settings, container), raise_server_exceptions=False), subject=api.subject)


def test_a_good_answer_of_the_provider_is_stored_as_the_persons_own_words(settings, db, api: Api):
    container = build_container(settings, db)
    feature = next(term.feature_id for term in container.assessments._vocabulary if "alpha" in term.aliases)
    text = "I have alpha since Monday"
    client = Client(answer({"observations": [observation("alpha", feature=feature, time="since Monday")]}))
    served = _service_with(settings, db, api, client)
    sid = api.start({"age_years": 30}).json()["session_id"]
    session = served.text(sid, 0, text).json()
    (only,) = session["observations"]
    assert (only["feature_id"], only["raw_phrase"], only["presence"]) == (feature, "alpha", "present")
    assert session["observation_version"] == 1


@pytest.mark.parametrize(
    "outcome",
    [
        pytest.param(anthropic.APITimeoutError(request=REQUEST), id="timeout"),
        pytest.param(answer({"observations": []}, stop="refusal"), id="refusal"),
        pytest.param(answer("{not json"), id="malformed"),
    ],
)
def test_a_failing_provider_gives_the_incomplete_answer_and_saves_nothing(settings, db, api: Api, outcome):
    served = _service_with(settings, db, api, Client(outcome))
    sid = api.start({"age_years": 30}).json()["session_id"]
    r = served.text(sid, 0, "I have alpha")
    assert r.status_code == 503 and r.json()["code"] == "extraction_unavailable" and r.json()["retryable"]
    session = api.get(sid).json()
    assert (session["observation_version"], session["observations"], session["state"]) == (0, [], "intake")


def test_the_service_does_not_start_with_the_provider_chosen_but_not_allowed(settings, db):
    chosen = settings.model_copy(update={"llm_provider": "anthropic", "llm_api_key": "test-key"})
    with pytest.raises(ap.ProviderNotAllowed, match="ALLOW_EXTERNAL_HEALTH_DATA_PROCESSING"):
        build_container(chosen, db)
    allowed = chosen.model_copy(
        update={
            "llm_model_id": "claude-opus-5-5",
            "allow_external_health_data_processing": True,
            "llm_data_terms_record": "test record",
        }
    )
    container = build_container(allowed, db)  # makes a client; asks it nothing
    assert isinstance(container.assessments._extractor, ap.AnthropicProvider)
