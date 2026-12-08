"""M4.4: the feature matrix of one source, built from the model views of M4.3.

Everything that is learned from data is learned from the training partition only (`Design.fit`): which answers of
archive 15's questions become columns, which values of the demographic field exist, and which labels a model can
name. Validation, calibration and test rows are only transformed with what was learned; a value that appears only
there becomes no column, and a label seen only there is one no model can name.

Unknown stays unknown: a cell is `NaN` unless the data say what it is.

- A column that holds `present` is 1 where present. Where nothing was recorded, the column's recorded meaning
  decides (`model_columns.missing_row_means`): `no` gives 0, and the reading `missing="unknown"` gives `NaN`
  instead, for D-Z1's results both ways.
- Disagreeing copies of a repeated heading (`conflicting`) are `NaN`, unless another copy of the item is present.
- An archive-15 question that is not yes/no: one column per answer seen in training; 1 for the answers given, 0
  for the others, all `NaN` when the case has no answer to that question.
- Age as a number, `NaN` when not given; the demographic field one column per value seen in training.

The data are held as arrays, not as one Python object per value: archive 15 alone has 14 million values, and the
machine this runs on has 8 GB of memory.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq


@dataclass
class SourceData:
    """The cases of one source with what was recorded for them. Observations are parallel arrays: the case's row,
    the item, and for values whether present (else conflicting); for answers the answer."""

    source: str
    case_ids: list[str]
    labels: list[str]
    partitions: list[str | None]
    age: np.ndarray  # float32, NaN where not given
    demographic: list[str | None]
    value_row: np.ndarray  # int64
    value_item: np.ndarray  # object (str)
    value_present: np.ndarray  # bool
    answer_row: np.ndarray  # int64
    answer_item: np.ndarray  # object (str)
    answer_value: np.ndarray  # object (str)
    missing_means: dict[str, str]  # item -> "no" or "no answer recorded"

    def rows(self, partition: str) -> list[int]:
        return [i for i, part in enumerate(self.partitions) if part == partition]

    @classmethod
    def from_records(
        cls,
        source: str,
        labels: list[str],
        partitions: list[str | None],
        values: list[dict[str, str]],
        missing_means: dict[str, str],
        answers: list[dict[str, set[str]]] | None = None,
        demographic: list[str | None] | None = None,
        age: list[float | None] | None = None,
    ) -> SourceData:
        """The same from plain records, one dict per case (for tests and small sources)."""
        n = len(labels)
        answers = answers or [{} for _ in range(n)]
        v = [(i, item, value == "present") for i, d in enumerate(values) for item, value in d.items()]
        a = [(i, q, ans) for i, d in enumerate(answers) for q, given in d.items() for ans in sorted(given)]
        return cls(
            source=source,
            case_ids=[f"c{i}" for i in range(n)],
            labels=labels,
            partitions=partitions,
            age=np.array([np.nan if x is None else x for x in (age or [None] * n)], dtype=np.float32),
            demographic=demographic or [None] * n,
            value_row=np.array([r for r, _, _ in v], dtype=np.int64),
            value_item=np.array([i for _, i, _ in v], dtype=object),
            value_present=np.array([p for _, _, p in v], dtype=bool),
            answer_row=np.array([r for r, _, _ in a], dtype=np.int64),
            answer_item=np.array([q for _, q, _ in a], dtype=object),
            answer_value=np.array([x for _, _, x in a], dtype=object),
            missing_means=missing_means,
        )


def load_source(
    folder: Path,
    source: str,
    partitions: Iterable[str] = ("train", "validation"),
    extra_cases: set[str] | None = None,
) -> SourceData:
    """Reads one source's cases of the given partitions and their observations. The test partition is not read
    unless it is asked for. `extra_cases` adds cases that are in no partition (M4.3 left them out), by identifier;
    their partition reads `left out`, so that no partition's rows include them."""
    wanted = sorted(set(partitions))
    fields = ["case_id", "source", "labels", "partition", "age_value", "demographic_value"]
    cases = pq.read_table(
        folder / "model_cases.parquet", columns=fields, filters=[("source", "=", source), ("partition", "in", wanted)]
    )
    if extra_cases:
        left = pq.read_table(folder / "model_cases.parquet", columns=fields, filters=[("source", "=", source)])
        left = left.filter(
            pc.and_(pc.is_null(left["partition"]), pc.is_in(left["case_id"], value_set=pa.array(sorted(extra_cases))))
        )
        left = left.set_column(
            left.schema.get_field_index("partition"), "partition", pa.array(["left out"] * len(left))
        )
        cases = pa.concat_tables([cases, left.cast(cases.schema)])
    cases = cases.sort_by("case_id")
    case_ids = cases["case_id"]
    columns = [c for c in pq.read_table(folder / "model_columns.parquet").to_pylist() if c["source"] == source]
    missing_means = {c["item"]: c["missing_row_means"] for c in columns if c["kind"] != "answer" and c["item"]}
    observations = pq.read_table(folder / "model_observations.parquet", columns=["case_id", "item", "kind", "value"])
    observations = observations.filter(pc.is_in(observations["case_id"], value_set=case_ids))
    observations = observations.filter(pc.is_valid(observations["item"]))
    row = pc.index_in(observations["case_id"], value_set=case_ids).to_numpy().astype(np.int64)
    is_answer = pc.equal(observations["kind"], "answer").to_numpy(zero_copy_only=False)
    items = observations["item"].to_numpy(zero_copy_only=False)
    values = observations["value"].to_numpy(zero_copy_only=False)
    del observations
    ages = cases["age_value"].to_pylist()
    return SourceData(
        source=source,
        case_ids=case_ids.to_pylist(),
        labels=[label[0] if label else "" for label in cases["labels"].to_pylist()],
        partitions=cases["partition"].to_pylist(),
        age=np.array([np.nan if a is None else a for a in ages], dtype=np.float32),
        demographic=cases["demographic_value"].to_pylist(),
        value_row=row[~is_answer],
        value_item=items[~is_answer],
        value_present=values[~is_answer] == "present",
        answer_row=row[is_answer],
        answer_item=items[is_answer],
        answer_value=values[is_answer],
        missing_means=missing_means,
    )


def _positions(data: SourceData, rows: Sequence[int]) -> np.ndarray:
    """For every case of the source: its row in the matrix being built, or -1 when it is not in it."""
    at = np.full(len(data.case_ids), -1, dtype=np.int64)
    at[np.asarray(rows, dtype=np.int64)] = np.arange(len(rows))
    return at


@dataclass
class Design:
    """The columns of a feature matrix and what was learned to make them, from the training rows only."""

    missing: Literal["as recorded", "unknown"] = "as recorded"
    items: list[str] = field(default_factory=list)
    answer_columns: list[tuple[str, str]] = field(default_factory=list)
    demographic_values: list[str] = field(default_factory=list)
    has_age: bool = False
    labels: list[str] = field(default_factory=list)
    fitted_on: int = 0  # how many rows the design was learned from

    def fit(self, data: SourceData, rows: Sequence[int]) -> Design:
        inside = _positions(data, rows)[data.answer_row] >= 0
        self.items = sorted(data.missing_means)
        self.answer_columns = sorted(set(zip(data.answer_item[inside], data.answer_value[inside], strict=True)))
        self.demographic_values = sorted({v for i in rows if (v := data.demographic[i]) is not None})
        chosen = np.asarray(rows, dtype=np.int64)
        self.has_age = bool(np.isfinite(data.age[chosen]).any()) if len(chosen) else False
        self.labels = sorted({data.labels[i] for i in rows})
        self.fitted_on = len(rows)
        return self

    @property
    def names(self) -> list[str]:
        return (
            [f"item:{i}" for i in self.items]
            + [f"answer:{q}={a}" for q, a in self.answer_columns]
            + (["age"] if self.has_age else [])
            + [f"demographic={v}" for v in self.demographic_values]
        )

    def transform(self, data: SourceData, rows: Sequence[int]) -> np.ndarray:
        n_items, n_answers = len(self.items), len(self.answer_columns)
        X = np.full((len(rows), len(self.names)), np.nan, dtype=np.float32)
        at = _positions(data, rows)
        # Where nothing was recorded: 0 if the column's recorded meaning is "no" and that reading is asked for.
        nothing = np.array(
            [0.0 if self.missing == "as recorded" and data.missing_means[i] == "no" else np.nan for i in self.items],
            dtype=np.float32,
        )
        X[:, :n_items] = nothing
        # What was recorded: conflicting copies make the cell unknown, then present makes it 1 (present wins).
        item_at = {item: j for j, item in enumerate(self.items)}
        r = at[data.value_row]
        c = np.array([item_at.get(item, -1) for item in data.value_item], dtype=np.int64)
        keep = (r >= 0) & (c >= 0)
        conflict, present = keep & ~data.value_present, keep & data.value_present
        X[r[conflict], c[conflict]] = np.nan
        X[r[present], c[present]] = 1.0
        # Answers: a question answered by a case is 0 in all its columns, then 1 for the answers given.
        if n_answers:
            pair_at = {pair: n_items + j for j, pair in enumerate(self.answer_columns)}
            columns_of: dict[str, list[int]] = {}
            for (question, _), j in pair_at.items():
                columns_of.setdefault(question, []).append(j)
            r = at[data.answer_row]
            inside = r >= 0
            for question, cols in columns_of.items():
                answered = np.unique(r[inside & (data.answer_item == question)])
                X[np.ix_(answered, np.asarray(cols))] = 0.0
            c = np.array(
                [pair_at.get((q, v), -1) for q, v in zip(data.answer_item, data.answer_value, strict=True)],
                dtype=np.int64,
            )
            given = inside & (c >= 0)
            X[r[given], c[given]] = 1.0
        after = n_items + n_answers
        if self.has_age:
            X[:, after] = data.age[np.asarray(rows, dtype=np.int64)]
            after += 1
        if self.demographic_values:
            value_at = {v: after + j for j, v in enumerate(self.demographic_values)}
            for k, i in enumerate(rows):
                value = data.demographic[i]
                if value is not None:
                    X[k, after : after + len(value_at)] = 0.0
                    if value in value_at:
                        X[k, value_at[value]] = 1.0
        return X

    def targets(self, data: SourceData, rows: Sequence[int]) -> np.ndarray:
        """Label indices; -1 for a label not seen in training, which no model can name."""
        at = {label: k for k, label in enumerate(self.labels)}
        return np.array([at.get(data.labels[i], -1) for i in rows], dtype=np.int64)


@dataclass
class Imputer:
    """For models that cannot take `NaN`: the training mean in its place, and a column saying it was unknown for
    every column that is unknown somewhere in training. Learned from the training rows only."""

    means: np.ndarray | None = None
    flagged: np.ndarray | None = None
    scale: np.ndarray | None = None

    def fit(self, X_train: np.ndarray) -> Imputer:
        unknown = np.isnan(X_train)
        counts = (~unknown).sum(0)
        sums = np.nansum(X_train, axis=0, dtype=np.float64)
        self.means = np.where(counts > 0, sums / np.maximum(counts, 1), 0.0).astype(np.float32)
        self.flagged = np.flatnonzero(unknown.any(0))
        del unknown
        # The spread of each column with unknown cells counted at the mean (they add nothing to the squares).
        squares = np.nansum((X_train - self.means) ** 2, axis=0, dtype=np.float64)
        spread = np.sqrt(squares / max(len(X_train), 1))
        self.scale = np.where(spread > 0, spread, 1.0).astype(np.float32)
        return self

    def transform(self, X: np.ndarray) -> np.ndarray:
        assert self.means is not None and self.flagged is not None and self.scale is not None
        out = np.empty((len(X), X.shape[1] + len(self.flagged)), dtype=np.float32)
        out[:, X.shape[1] :] = np.isnan(X[:, self.flagged])
        out[:, : X.shape[1]] = (np.where(np.isnan(X), self.means, X) - self.means) / self.scale
        return out


def describe(design: Design) -> dict[str, Any]:
    return {
        "columns": len(design.names),
        "items": len(design.items),
        "answer_columns": len(design.answer_columns),
        "age": design.has_age,
        "demographic_values": design.demographic_values,
        "labels": len(design.labels),
        "fitted_on_training_rows": design.fitted_on,
        "missing": design.missing,
    }
