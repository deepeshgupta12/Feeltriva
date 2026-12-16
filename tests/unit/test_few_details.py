"""E2E1f3c1 (E171): a model measured on cases of which only a few things are known, as a person says them. Invented
columns; nothing is read from the data."""

from __future__ import annotations

import numpy as np
from feeltriva_training.features import Design
from feeltriva_training.few_details import keep_only

NAN = np.nan
DESIGN = Design(
    missing="unknown",
    items=["a", "b", "c"],
    answer_columns=[("Q1", "x"), ("Q1", "y"), ("Q2", "z")],
    demographic_values=["F", "M"],
    has_age=True,
)
#            a    b    c    Q1=x Q1=y Q2=z age  F    M
X = np.array([[1.0, 1.0, NAN, 1.0, 0.0, NAN, 40.0, 1.0, 0.0],
              [1.0, NAN, NAN, NAN, NAN, NAN, 30.0, 0.0, 1.0]], dtype=np.float32)  # fmt: skip


def _said(row):
    """What a row still says: present items and answered questions."""
    items = [name for name, v in zip("abc", row[:3], strict=True) if v == 1.0]
    questions = [q for q, cols in (("Q1", row[3:5]), ("Q2", row[5:6])) if not np.isnan(cols).all()]
    return items + questions


def test_only_k_things_said_are_kept_a_question_whole_age_kept_and_sex_never_read():
    kept = keep_only(X, DESIGN, 2, seed=1)
    first = kept[0]
    assert len(_said(first)) == 2 and set(_said(first)) <= {"a", "b", "Q1"}
    # An answered question is kept with all its columns or none: never half of it.
    assert np.isnan(first[3:5]).all() or not np.isnan(first[3:5]).any()
    assert first[6] == 40.0 and np.isnan(first[7:9]).all()  # age as said; the self-described gender is not read
    assert _said(kept[1]) == ["a"]  # fewer than k said: all of it is kept
    assert np.isnan(kept[:, 2]).all()  # nothing unknown is filled in
    assert np.array_equal(keep_only(X, DESIGN, 2, seed=1), kept, equal_nan=True)  # the same seed, the same cases
