"""The archive-15 classifier orders possible explanations a person's details tie (E2E1f3c2; decision E171).

The owner chose a trained classifier to bring a person's answers into the order (E171): run `2f49a2a9e1d75fad` of
M4.4, trained with every unlisted detail left unknown. Within each group of possible explanations that match the same
number of the person's details, the conditions the model knows are put in its order among the places they already
hold; every other condition keeps its place, and a condition matching more details never moves behind. No score is
shown to anyone, and none is a probability of a disease.

The person's row holds only what they confirmed: a detail they have is 1, an answered question is 0 in its other
answers' columns and 1 in the answers given; a "no" and everything unsaid stay unknown (the model never saw an explicit
"no"), sex stays unknown (the self-described gender is never read, M3.9), age is as given. With nothing the model reads,
the order is left as it is.

The model file is outside Git. It is loaded only when its SHA-256 is the one the settings name (a model file is code
when it is read), and every label must resolve to exactly one condition through the current mapping release.
"""

from __future__ import annotations

import hashlib
import math
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from feeltriva_inference import CandidateMatch

from .conversations import StoredObservation


class OrderingModelError(RuntimeError):
    pass


def _codes(value: Any) -> list[str]:
    """The answer codes an observation's value holds: the choices given, or a scale's number."""
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [v for v in value if isinstance(v, str)]
    if (
        isinstance(value, dict)
        and isinstance(number := value.get("value"), int | float)
        and not isinstance(number, bool)
    ):
        return [str(int(number)) if float(number).is_integer() else str(number)]
    return []


@dataclass(frozen=True)
class OrderingModel:
    run_id: str
    model: Any
    items: list[str]
    answer_columns: list[tuple[str, str]]
    has_age: bool
    width: int
    disease_of_label: dict[int, str]  # the model's label index: the condition it resolves to

    def row(self, current: Sequence[StoredObservation], demographics: dict[str, Any] | None) -> list[float] | None:
        """The person's row in the model's columns, or None when nothing the model reads is known."""
        x = [math.nan] * self.width
        item_at = {item: j for j, item in enumerate(self.items)}
        columns: dict[str, dict[str, int]] = {}
        for j, (question, answer) in enumerate(self.answer_columns):
            columns.setdefault(question, {})[answer] = len(self.items) + j
        known = False
        for o in current:
            if not o.confirmed or o.feature_id is None:
                continue
            given = _codes(o.value) if o.feature_id in columns and o.presence in ("present", "absent") else []
            if given:  # an answered question: its item says it was answered
                for j in columns[o.feature_id].values():
                    x[j] = 0.0
                for code in given:
                    if code in columns[o.feature_id]:
                        x[columns[o.feature_id][code]] = 1.0
            if o.feature_id in item_at and (o.presence == "present" or given):
                x[item_at[o.feature_id]] = 1.0
            known = known or bool(given) or (o.feature_id in item_at and o.presence == "present")
        age = (demographics or {}).get("age_years")
        if self.has_age and isinstance(age, int | float) and not isinstance(age, bool):
            x[len(self.items) + len(self.answer_columns)] = float(age)
        return x if known else None

    def order(
        self, matches: list[CandidateMatch], current: Sequence[StoredObservation], demographics: dict[str, Any] | None
    ) -> list[CandidateMatch]:
        """The matches, in their order, with the conditions the model knows reordered within each group that matches
        the same number of details, among the places they hold."""
        x = self.row(current, demographics)
        if x is None:
            return matches
        scores = self.model.predict_proba([x])[0]
        by_disease: dict[str, float] = {}
        for label, score in zip(self.model.classes_, scores, strict=True):
            if (disease := self.disease_of_label.get(int(label))) is not None:
                by_disease[disease] = by_disease.get(disease, 0.0) + float(score)  # merged labels add up
        out, start = list(matches), 0
        while start < len(out):
            end = start
            while end < len(out) and len(out[end].supporting_features) == len(out[start].supporting_features):
                end += 1
            places = [i for i in range(start, end) if out[i].disease_id in by_disease]
            known = sorted((out[i] for i in places), key=lambda m: -by_disease[m.disease_id])  # stable on a tie
            for i, match in zip(places, known, strict=True):
                out[i] = match
            start = end
        return out


def load(path: str, sha256: str, mapping: dict[str, Any]) -> OrderingModel:
    """The model of a file whose checksum is `sha256`, its labels resolved through the mapping release `mapping`."""
    if hashlib.sha256(Path(path).read_bytes()).hexdigest() != sha256:
        raise OrderingModelError(f"{path}: the checksum is not the one ORDERING_MODEL_SHA256 names")
    import joblib  # only once the file is the one named: reading it runs code

    kept = joblib.load(path)
    design, model = kept["design"], kept["model"]
    resolves: dict[str, set[str]] = {}
    for row in mapping["disease_mappings"]:
        resolves.setdefault(row["original_label"], set()).add(row["resolves_to"])
    disease_of_label = {}
    for index, label in enumerate(design.labels):
        found = resolves.get(label, set())
        if len(found) != 1:
            raise OrderingModelError(f"Label {label!r} resolves to {len(found)} conditions of the mapping release")
        disease_of_label[index] = next(iter(found))
    return OrderingModel(
        run_id=kept["run_id"],
        model=model,
        items=list(design.items),
        answer_columns=list(design.answer_columns),
        has_age=design.has_age,
        width=len(design.names),
        disease_of_label=disease_of_label,
    )
