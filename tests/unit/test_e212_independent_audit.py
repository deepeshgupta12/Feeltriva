"""The owner's independent tests of 9fed09d (2026-12-30), kept as written; only this note and the skip when this machine lacks
the data they read were added. Assertions unchanged.

Feeltriva audit of 9fed09d. Run from the repo root with python -m pytest PATH -q.
Synthetic data, in-memory REST, no live model or external services. Requires local bundle and kept histories.
"""

import json
import uuid
from collections import Counter

import pytest

from evaluations import consultation as q
from evaluations import extraction_online as e
from evaluations import histories as h
from evaluations.urgency import stack

_DATA = [q.SERVING, q.OUT / "withheld.json", h.KEPT / "presentations.json"]
if not all(p.exists() for p in _DATA):
    pytest.skip(
        "needs the local serving bundle, the kept frozen run and the presentations run", allow_module_level=True
    )


@pytest.fixture(scope="module")
def bundle():
    return q._bundle()


def test_same_82_cases_with_and_without_added_detail(bundle):
    run = json.loads((h.KEPT / "presentations.json").read_text())
    assert run["cases"] == h.cases(bundle, True)
    one, _, _, added = [{r["condition"]: r for r in run["results"] if r["kind"] == k} for k in h.KINDS]
    assert len(one) == len(added) == 100
    pairs = [(one[k], added[k]) for k in one if one[k]["path"] == added[k]["path"] == "routine"]
    assert len(pairs) == 82
    assert Counter((a["condition"] in a["top3"], b["condition"] in b["top3"]) for a, b in pairs) == {
        (True, True): 9,
        (False, True): 32,
        (False, False): 41,
    }
    assert sum(not a["top3"] for a, _ in pairs) == 59
    assert sum(not b["top3"] for _, b in pairs) == 26


def send(bundle, messages):
    settings, _, container = stack(bundle)
    http = q._integrated(settings, container, bundle, q.Reader(bundle))
    subject = "dev:eval-" + uuid.uuid4().hex[:10]

    def post(path, body):
        res = http.post(
            path, json=body, headers={"Authorization": "Bearer " + subject, "Idempotency-Key": uuid.uuid4().hex}
        )
        assert res.status_code in (200, 201), res.status_code
        return res.json()

    try:
        sid = post("/v1/sessions", {"consent_version": "consent-in-en-2", "demographics": {"age_years": 45}})[
            "session_id"
        ]
        version = 0
        states = []
        for text in messages:
            response = post(f"/v1/sessions/{sid}/observations", {"observation_version": version, "text": text})
            states.append(response["state"])
            version = response["observation_version"]
        final = post(f"/v1/sessions/{sid}/assessments", {"observation_version": version})
        return states, final["urgency"], {o["feature_id"]: o["presence"] for o in response["observations"]}
    finally:
        http.close()


@pytest.mark.parametrize(
    "first,second", [("trouble breathing", "fainting"), ("sharp chest pain", "shortness of breath")]
)
def test_urgent_api_accepts_an_additional_warning_sign(bundle, first, second):
    first_only = [f"I have {first}."]
    assert send(bundle, first_only)[:2] == (["urgent_handoff"], "urgent")
    assert send(bundle, first_only + [f"I have also noticed {second}."])[:2] == (
        ["urgent_handoff", "urgent_handoff"],
        "emergency",
    )
    assert send(bundle, [f"I have {first} and {second}."])[1] == "emergency"


@pytest.mark.parametrize(
    "first,second",
    [
        ("no monthly periods", "itching in the vagina"),
        ("leaking urine without meaning to", "periods that come unpredictably"),
    ],
)
def test_two_positive_details_keep_their_polarity(bundle, first, second):
    case = next(c for c in h.cases(bundle, True) if c["messages"] == [f"I have {first} and {second}."])
    joined = send(bundle, case["messages"])[2]
    split = send(bundle, [f"I have {first}.", f"I have also noticed {second}."])[2]
    expected = case["truth"][1]
    assert joined[expected] == split[expected] == "present"


def test_first_message_read_metric_does_not_credit_negation(bundle):
    f = next(
        c["truth"][1]
        for c in h.cases(bundle, True)
        if c["messages"] == ["I have no monthly periods and itching in the vagina."]
    )
    case = next(
        c for c in h.cases(bundle, True) if c["messages"] == ["I have no monthly periods and itching in the vagina."]
    )
    state = send(bundle, case["messages"])[2]
    measured = q.evaluate(bundle, "current", True, [case])["results"][0]
    assert measured["read"] == sum(state.get(i) == "present" for i in (case["truth"][0], f))


def test_usage_with_unallocated_cache_writes_fails_closed():
    rates = dict.fromkeys(e.PRICE_KEYS, 1.0)
    # The provider includes a total even if a split by lifetime is unavailable.
    charge = e.spent(
        [
            dict(
                input_tokens=10,
                output_tokens=20,
                cache_creation_input_tokens=45000,
                cache_write_5m_input_tokens=None,
                cache_write_1h_input_tokens=None,
            )
        ],
        rates,
    )
    assert charge is None or charge >= 0.04503


def test_online_plan_has_an_added_detail_example(bundle):
    # If this plan remains first-message-only, use a separate invitation evaluation instead.
    second = {c["messages"][1] for c in h.cases(bundle, True) if len(c["messages"]) == 2}
    assert any(c["text"] in second for c in e.cases(bundle))


def test_not_sent_is_not_scored_as_a_miss(tmp_path, monkeypatch, bundle):
    from feeltriva_api import container

    class Blocked:
        calls = []

        def extract(self, *args):
            pytest.fail("No request is allowed")

    monkeypatch.setattr(e, "KEPT", tmp_path / "output")
    monkeypatch.setattr(container, "build_extractor", lambda settings: Blocked())
    prices = tmp_path / "mock.json"
    prices.write_text(json.dumps(dict.fromkeys(e.PRICE_KEYS, 1.0)))
    assert e.main(["--online", "--prices", str(prices), "--max-usd", "0.001"]) == 0
    result = json.loads(next(e.KEPT.glob("*.json")).read_text())["online"]
    assert result["requests sent"] == 0
    assert result["missed"] == 0
