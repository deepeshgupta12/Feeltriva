"""M4.7: a label is read as its condition after the reviewed merges, on invented rows in the test database.

What is checked: a label whose condition was merged is read as the condition kept, through a chain of merges; a
label of a condition not merged stands for its own condition; labels of the test partition are not read.
"""

from __future__ import annotations

import uuid
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from feeltriva_training.ceiling import reviewed_conditions
from sqlalchemy import create_engine, text

from tests.conftest import PG_OWNER

pytestmark = pytest.mark.postgres


def test_a_label_is_read_as_the_condition_kept_after_the_reviewed_merges(tmp_path: Path):
    tag = uuid.uuid4().hex[:8]
    d = {key: f"d_{tag}_{key}" for key in ("kept", "middle", "merged", "alone", "tested")}
    engine = create_engine(PG_OWNER)
    with engine.begin() as cx:
        for key in ("kept", "alone", "tested", "middle", "merged"):
            cx.execute(
                text("INSERT INTO diseases (disease_id, preferred_name) VALUES (:i, :n)"),
                {"i": d[key], "n": f"invented {key} {tag}"},
            )
        cx.execute(
            text("UPDATE diseases SET redirected_to = :k WHERE disease_id = :m"), {"k": d["kept"], "m": d["middle"]}
        )
        cx.execute(
            text("UPDATE diseases SET redirected_to = :k WHERE disease_id = :m"), {"k": d["middle"], "m": d["merged"]}
        )
    source = f"invented {tag}"
    pq.write_table(
        pa.table(
            {
                "source": [source] * 4,
                "partition": ["train", "validation", "calibration", "test"],
                "labels": [["Kept name"], ["Merged name"], ["Alone"], ["Only in test"]],
                "disease_ids": [[d["kept"]], [d["merged"]], [d["alone"]], [d["tested"]]],
            }
        ),
        tmp_path / "model_cases.parquet",
    )
    try:
        found = reviewed_conditions(tmp_path, source, engine)
        assert found == {"Kept name": d["kept"], "Merged name": d["kept"], "Alone": d["alone"]}
    finally:
        with engine.begin() as cx:
            cx.execute(
                text("UPDATE diseases SET redirected_to = NULL WHERE disease_id = ANY(:ids)"), {"ids": list(d.values())}
            )
            cx.execute(text("DELETE FROM diseases WHERE disease_id = ANY(:ids)"), {"ids": list(d.values())})
        engine.dispose()
