"""E2E1f3c2 (E171): the archive-15 classifier orders, within possible explanations that match the same number of a
person's details, the conditions it knows, among the places they already hold. Invented details, labels and a stand-in
model; nothing is read from the data."""

from __future__ import annotations

import hashlib
import math
import uuid
from datetime import UTC, datetime

import joblib
import numpy as np
import pytest
from feeltriva_api.conversations import StoredObservation
from feeltriva_api.ordering_model import OrderingModel, OrderingModelError, load
from feeltriva_api.settings import Settings
from feeltriva_inference import CandidateMatch
from feeltriva_training.features import Design


class StandIn:
    """Scores fixed per label index: what the model would say."""

    def __init__(self, scores):
        self.classes_ = np.arange(len(scores))
        self.scores = np.asarray(scores, dtype=float)

    def predict_proba(self, X):
        assert np.asarray(X).shape[0] == 1
        return self.scores[None, :]


def _seen(feature, presence="present", value=None, confirmed=True):
    return StoredObservation(
        observation_id=uuid.uuid4(), feature_id=feature, presence=presence, value=value, modifiers={},
        raw_phrase_encrypted=None, confirmed=confirmed, observation_version=1, supersedes=None,
        created_at=datetime.now(UTC),
    )  # fmt: skip


MODEL = OrderingModel(
    run_id="run-x",
    model=StandIn([0.1, 0.5, 0.3, 0.1]),
    items=["f.a", "f.b", "f.kind"],
    answer_columns=[("f.kind", "V_1"), ("f.kind", "V_2"), ("f.strength", "6")],
    has_age=True,
    width=3 + 3 + 1 + 2,  # items, answers, age, F/M
    disease_of_label={0: "dis.p", 1: "dis.q", 2: "dis.r", 3: "dis.q"},  # two labels merged into one condition
)


def test_the_persons_row_holds_what_they_said_and_nothing_unsaid_is_read_as_no():
    current = [
        _seen("f.a"),
        _seen("f.b", "absent"),  # a "no" stays unknown: the model never saw an explicit no
        _seen("f.kind", "present", ["V_2"]),
        _seen("f.strength", "present", {"value": 6, "unit": None}),
        _seen("f.a", confirmed=False),
    ]
    row = MODEL.row(current, {"age_years": 40, "gender_identity": "woman"})
    expected = [1.0, math.nan, 1.0, 0.0, 1.0, 1.0, 40.0, math.nan, math.nan]  # sex is never read
    assert np.array_equal(np.asarray(row, dtype=float), np.asarray(expected), equal_nan=True)
    assert MODEL.row([_seen("f.b", "absent"), _seen("f.other")], {"age_years": 40}) is None  # nothing it reads


def _match(disease, supporting):
    return CandidateMatch(disease, disease, "", ("e",), tuple(f"s{i}" for i in range(supporting)), ())


def test_only_the_conditions_it_knows_are_reordered_within_a_tie_among_the_places_they_hold():
    matches = [_match("dis.p", 4), _match("dis.r", 3), _match("dis.other", 3), _match("dis.q", 3), _match("dis.z", 2)]
    ordered = MODEL.order(matches, [_seen("f.a")], {})
    # p matches more details: never moved. Among the three with 3, q (0.5 + 0.1, two labels) leads r (0.3) in the
    # places r and q held; "other", which the model does not know, keeps its place; z (2 details) stays last.
    assert [m.disease_id for m in ordered] == ["dis.p", "dis.q", "dis.other", "dis.r", "dis.z"]
    assert MODEL.order(matches, [_seen("f.other")], {}) == matches  # nothing it reads: the order is left as it is


def test_a_model_file_is_loaded_only_when_its_checksum_and_every_label_check(tmp_path):
    design = Design(missing="unknown", items=["f.a"], answer_columns=[], demographic_values=["F", "M"], has_age=True,
                    labels=["Label one", "Label two"])  # fmt: skip
    path = tmp_path / "model.joblib"
    joblib.dump({"design": design, "model": StandIn([0.4, 0.6]), "imputer": None, "run_id": "run-y"}, path)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    mapping = {"disease_mappings": [
        {"original_label": "Label one", "resolves_to": "dis.one"}, {"original_label": "Label two", "resolves_to": "dis.two"},
        {"original_label": "Label two", "resolves_to": "dis.two"}]}  # fmt: skip
    loaded = load(str(path), digest, mapping)
    assert (loaded.run_id, loaded.disease_of_label, loaded.width) == ("run-y", {0: "dis.one", 1: "dis.two"}, 4)
    with pytest.raises(OrderingModelError, match="checksum"):
        load(str(path), "0" * 64, mapping)
    for broken in (
        [mapping["disease_mappings"][0]],
        [*mapping["disease_mappings"], {"original_label": "Label one", "resolves_to": "dis.else"}],
    ):
        with pytest.raises(OrderingModelError, match="Label"):
            load(str(path), digest, {"disease_mappings": broken})  # fmt: skip


def test_a_model_file_needs_its_checksum_in_the_settings():
    with pytest.raises(ValueError, match="ORDERING_MODEL_SHA256"):
        Settings(app_env="test", ordering_model_path="/tmp/model.joblib")
