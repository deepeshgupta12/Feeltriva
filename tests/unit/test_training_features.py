"""M4.4: the feature matrix and the first models, on invented cases. Nothing here reads a file outside Git."""

from __future__ import annotations

import numpy as np
import pytest
from feeltriva_training import train as m44
from feeltriva_training.features import Design, Imputer, SourceData


def _data(partitions, labels, values, answers=None, demographic=None, age=None, means=None) -> SourceData:
    return SourceData.from_records(
        "archive 15",
        labels,
        partitions,
        values,
        means or {"cough": "no", "fever": "no", "pain": "no answer recorded"},
        answers=answers,
        demographic=demographic,
        age=age,
    )


def test_what_is_learned_is_learned_from_the_training_rows_only():
    data = _data(
        partitions=["train", "train", "validation", "test"],
        labels=["Flu", "Cold", "Measles", "Mumps"],
        values=[{"cough": "present"}, {}, {}, {}],
        answers=[{"where": {"head"}}, {"where": {"back"}}, {"where": {"knee"}}, {"where": {"toe"}}],
        demographic=["F", "M", "X", "Y"],
        age=[30.0, 50.0, 70.0, 90.0],
    )
    design = Design().fit(data, data.rows("train"))
    # Answers, demographic values and labels that occur only in validation or test are no column and no label.
    assert design.answer_columns == [("where", "back"), ("where", "head")]
    assert design.demographic_values == ["F", "M"] and design.labels == ["Cold", "Flu"] and design.fitted_on == 2
    assert not any(name.endswith(("knee", "toe", "=X", "=Y")) for name in design.names)
    assert design.targets(data, data.rows("validation")).tolist() == [-1]  # a label no model can name
    # The imputer's means and spreads come from the training matrix alone.
    X_train = design.transform(data, data.rows("train"))
    X_val = design.transform(data, data.rows("validation"))
    imputer = Imputer().fit(X_train)
    assert imputer.means is not None and float(imputer.means[design.names.index("age")]) == 40.0
    before = imputer.means.copy()
    imputer.transform(X_val)
    assert np.array_equal(imputer.means, before)


def test_unknown_stays_unknown_and_is_never_read_as_no():
    data = _data(
        partitions=["train", "train", "train"],
        labels=["A", "B", "A"],
        values=[{"cough": "present"}, {"fever": "conflicting"}, {}],
        answers=[{"where": {"head"}}, {}, {"where": {"head", "back"}}],
    )
    design = Design().fit(data, data.rows("train"))
    X = design.transform(data, [0, 1, 2])
    col = {name: j for j, name in enumerate(design.names)}
    # A recorded "no" (missing row where the column means "no") is 0; present is 1; a conflict is unknown.
    assert X[0, col["item:cough"]] == 1 and X[1, col["item:cough"]] == 0 and np.isnan(X[1, col["item:fever"]])
    # A column whose missing row means "no answer recorded" stays unknown.
    assert np.isnan(X[0, col["item:pain"]])
    # A question with answers: the answers given are 1, the others 0; without an answer, all unknown.
    assert (X[2, col["answer:where=head"]], X[2, col["answer:where=back"]]) == (1, 1)
    assert (X[0, col["answer:where=head"]], X[0, col["answer:where=back"]]) == (1, 0)
    assert np.isnan(X[1, col["answer:where=head"]]) and np.isnan(X[1, col["answer:where=back"]])
    # The reading "missing = unknown" (D-Z1) makes every unrecorded cell unknown; nothing becomes 0.
    unknown = Design(missing="unknown").fit(data, data.rows("train")).transform(data, [1])
    assert np.isnan(unknown[0, col["item:cough"]])


def test_the_nearest_profile_counts_only_cells_known_in_both():
    nan = np.nan
    X_train = np.array([[1, 0, 0], [0, 1, 1], [1, 1, nan]], dtype=np.float32)
    y_train = np.array([0, 1, 2])
    X_val = np.array([[1, 0, nan], [0, 1, 1], [nan, nan, nan]], dtype=np.float32)
    named = m44.nearest_profile(X_train, y_train, X_val)
    assert named[0] == 0 and named[1] == 1
    assert named[2] in (0, 1, 2)  # nothing known: every profile is as near, and the first in order is taken


def test_the_metrics_count_a_label_unseen_in_training_as_wrong():
    y = np.array([0, 1, -1, 1])
    scores = np.array([[0.8, 0.2], [0.3, 0.7], [0.5, 0.5], [0.6, 0.4]])
    found = m44.metrics(y, scores, np.argmax(scores, axis=1), 2)
    assert found["labels_not_seen_in_training"] == 1 and found["top1_accuracy"] == 0.5
    assert found["top3_accuracy"] == 0.75  # with two labels, top-3 holds every label seen; the unseen one is wrong


@pytest.mark.parametrize("model", m44.MODELS)
def test_each_model_trains_on_training_rows_and_the_same_seed_gives_the_same_metrics(model, monkeypatch):
    rng = np.random.default_rng(3)
    n = 400
    labels = [("A", "B", "C")[i % 3] for i in range(n)]
    # Each label makes its own item more likely, so that there is something to learn.
    values = [
        {item: "present" for j, item in enumerate(("cough", "fever")) if rng.random() < (0.8 if i % 3 == j else 0.2)}
        for i in range(n)
    ]
    partitions = ["train" if i < 300 else "validation" if i < 360 else "test" for i in range(n)]
    data = _data(partitions, labels, values, means={"cough": "no", "fever": "no"})
    seen: list[int] = []
    fit = Design.fit
    monkeypatch.setattr(Design, "fit", lambda self, d, rows: (seen.extend(rows), fit(self, d, rows))[1])
    first = m44.train_one(data, model, 42)
    assert seen == data.rows("train")  # the design was learned from the training rows, no others
    again = m44.train_one(data, model, 42)
    assert first["validation"] == again["validation"]
    assert first["validation_cases"] == 60 and first["training_cases"] == 300  # the test rows were not used
