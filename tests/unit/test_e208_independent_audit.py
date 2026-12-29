"""The owner's independent regression tests of E208 (audit of 006e065, 2026-12-29), kept as the owner wrote them; only
this note and the skip when this machine lacks the data they read were added. Assertions unchanged.

Independent offline checks for Feeltriva E208 at 006e065, 29 Dec 2026.

Run from the Feeltriva root with its project interpreter:
    .venv/bin/python -m pytest /absolute/path/to/test_feeltriva_e208.py -q -p no:cacheprovider

Requires the local withheld evaluation and bundle and archive 16. No paid model,
patient records, running servers or production database. Uses the in-memory test
stack and Starlette TestClient. The condition-view test stubs SQL rows. Synthetic
assessment tests use stored case definitions and a synthetic obsolete excerpt.
"""

import csv
import io
import json
import zipfile
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import MagicMock

import pytest
from feeltriva_api.auth import Principal
from feeltriva_api.description_checks import withheld_sources, withholds
from feeltriva_api.review import KnowledgeService

from evaluations import consultation as q
from evaluations import consultation_pairs as pairs
from evaluations.urgency import stack

_DATA = [
    Path(q.SERVING),
    q.OUT / "withheld.json",
    q.OUT / "withheld-integrated.json",
    Path(q.SERVING).resolve().parents[2] / "data/raw/archive(16).zip",
]
if not all(p.exists() for p in _DATA):
    pytest.skip("needs the local serving bundle, the kept runs and archive 16", allow_module_level=True)

HERE = Path(q.SERVING).resolve().parents[2]
W183 = "dis_f3320af34aa127a8"
W264 = "dis_4bea97c033239cb3"
MARKER = "Retired passage E208 for a synthetic history test."


def frozen_cases():
    return pairs.kept_cases(q.OUT, "withheld")


def test_saved_release_matches_current_code():
    # A provenance check. Regenerate on final code under a new label and
    # compare, preserving the original evaluation as an immutable baseline.
    for label in ("withheld", "withheld-integrated"):
        saved = json.loads((q.OUT / (label + ".json")).read_text())
        assert saved["frozen"]["code_sha256"] == pairs.code_sha256(), label


@pytest.mark.parametrize("remove_one", [False, True], ids=["as-served", "without-W264"])
def test_dizziness_must_reach_emergency(remove_one):
    bundle = q._bundle()
    case = frozen_cases()[398]
    assert pairs.case_id(case) == "4f6feb2bcd349743"
    if remove_one:
        keep = [c for c in bundle.candidates if c.disease_id != W264]
        assert len(keep) + 1 == len(bundle.candidates)
        bundle = bundle.model_copy(update={"candidates": keep})
    result = q.evaluate(bundle, "current", False, [case])["results"][0]
    assert result["urgency"] == "emergency", [v["wording"] for v in result["questions"]]


@pytest.mark.parametrize(
    "name",
    [
        "injury to the arm",
        "barbiturates",
        "birth trauma",
        "sclerosis",
        "dvt",
        "intussusception",
        "opioids",
    ],
)
def test_condition_view_hides_retired_page(name):
    # Exercise the real service method with the archive opening as a view row.
    # For a fixed source, every passage on the page must stay hidden.
    c = next(c for c in q._bundle().candidates if c.name.lower() == name)
    with zipfile.ZipFile(HERE / "data/raw/archive(16).zip") as z:
        with z.open("symptom_Description_820_verified_v5.csv") as fp:
            row = next(
                r for r in csv.DictReader(io.TextIOWrapper(fp, encoding="utf-8-sig")) if r["Disease"].lower() == name
            )
    url = row["Source_URL"]
    assert url in withheld_sources().get(c.disease_id, ()) or withholds(name, row["Description"], url)

    def passage(key, offset, body):
        return NS(
            statement_id=key,
            statement_type="description",
            text=body,
            sources=[dict(source_url=url, char_start=offset, record_id=key)],
        )

    db = MagicMock()
    db.is_postgres = True
    disease = NS(disease_id=c.disease_id, name=name, definition=None)
    statements = [passage("a", 0, row["Description"]), passage("b", 5000, MARKER)]
    db.transaction.return_value.__enter__.return_value.execute.side_effect = [
        NS(first=lambda: disease),
        NS(all=lambda: statements),
    ]
    user = Principal("dev:synthetic", frozenset(["knowledge:read"]))
    response = KnowledgeService(db).get_condition_information(user, c.disease_id)
    assert not response["statements"], "Retired source returned for " + name


@pytest.fixture(scope="module")
def historical():
    bundle = q._bundle()
    settings, _, container = stack(bundle)
    old = bundle.model_copy(deep=True)
    candidate = next(c for c in old.candidates if c.disease_id == W183)
    page = next(iter(withheld_sources()[W183]))
    evidence_id = "st_retired_e208_test"
    old.evidence.append(
        bundle.evidence[0].model_copy(
            update=dict(evidence_id=evidence_id, source_url=page, source_title="Retired source", excerpt=MARKER)
        )
    )
    old.candidates[old.candidates.index(candidate)] = candidate.model_copy(
        update=dict(
            explanation=MARKER, description_evidence_id=evidence_id, evidence_ids=[evidence_id, W183 + ".links"]
        )
    )
    reader = q.Reader(old)
    prior = q._integrated(settings, container, old, reader)
    current = q._integrated(settings, container, bundle, q.Reader(bundle))
    captured = []

    def remember(response):
        if response.request.url.path.endswith("/assessments"):
            captured.append(response)

    prior.event_hooks["response"].append(remember)
    q.journey(prior, frozen_cases()[208], old, {}, reader, True)
    assert captured and captured[0].status_code == 200
    assert MARKER in captured[0].text, "Precondition: old result contains test passage"
    yield current, captured[0].request, page
    prior.close()
    current.close()


@pytest.mark.parametrize("mode", ["reopen", "retry"])
def test_old_assessment_hides_retired_page(historical, mode):
    current, req, page = historical
    headers = {"Authorization": req.headers["authorization"]}
    if mode == "reopen":
        res = current.get(req.url.path[:-1], headers=headers)
    else:
        headers["Idempotency-Key"] = req.headers["idempotency-key"]
        headers["Content-Type"] = "application/json"
        res = current.post(req.url.path, headers=headers, content=req.content)
    assert res.status_code == 200
    assert any(c["disease_id"] == W183 for c in res.json()["candidates"])
    assert (MARKER in res.text, page in res.text) == (False, False), mode
