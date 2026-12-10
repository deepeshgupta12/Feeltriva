"""M4.3: the model views and the split manifest, exported from PostgreSQL, on invented rows in the test database.

The invented sources stand for archives 12, 14, 15 and 16 under names of their own, so that the export reads only
them. What is checked: no zero becomes a row and nothing says "no"; a question that is not yes/no gives its answer,
never a "present"; disagreeing copies are "conflicting"; a merged item is read through the kept one; archives 12
and 16 are grouped on the items both have; archive 15 keeps the publisher's split and a profile on both sides of
it is left out of test; no group is in two partitions; the same seed gives the same manifest; an ineligible
source is refused.
"""

from __future__ import annotations

import json
import uuid
from pathlib import Path

import pyarrow.parquet as pq
import pytest
from feeltriva_training import eligibility, model_views
from sqlalchemy import create_engine, text

from tests.conftest import PG_OWNER

pytestmark = pytest.mark.postgres


@pytest.fixture
def invented(tmp_path: Path):
    tag = uuid.uuid4().hex[:8]
    engine = create_engine(PG_OWNER)
    name = {key: f"invented-{tag}/{key}.csv" for key in ("a12", "a14", "a15train", "a15test", "a16")}
    sid = {key: f"src_{tag}_{key}" for key in name}
    f = {key: f"feat_{tag}_{key}" for key in ("cough", "fever", "rash", "coughing", "extra", "travel")}
    rows: list[tuple[str, dict]] = []

    def add(sql: str, **values) -> None:
        rows.append((sql, values))

    rel = f"rel_{tag}"
    add("INSERT INTO mapping_releases (release_id, version) VALUES (:r, :v)", r=rel, v=f"invented-{tag}")
    for key in name:
        add(
            "INSERT INTO sources (source_id, source_name, version, sha256) VALUES (:i, :n, 'x', 'x')",
            i=sid[key],
            n=name[key],
        )
    for key, item in f.items():
        add(
            "INSERT INTO features (feature_id, preferred_name, kind, value_type) VALUES (:i, :n, 'symptom', 'boolean')",
            i=item,
            n=f"{key} (invented)",
        )
    add(
        "UPDATE features SET redirected_to = :k, status = 'retired' WHERE feature_id = :m",
        k=f["cough"],
        m=f["coughing"],
    )
    dis = f"dis_{tag}"
    add("INSERT INTO diseases (disease_id, preferred_name) VALUES (:i, 'Invented condition')", i=dis)
    columns = {
        ("a12", 1, "cough", "not_recorded"),
        ("a12", 2, "fever", "not_recorded"),
        ("a16", 1, "cough", "unknown"),
        ("a16", 2, "fever", "unknown"),
        ("a16", 3, "coughing", "unknown"),
        ("a16", 4, "extra", "unknown"),
        ("a16", 5, "fever", "unknown"),  # a repeated heading
        ("a14", None, "cough", "not_recorded"),
        ("a15train", 1, "rash", "no_per_source"),
        ("a15train", 2, "travel", "no_answer"),
        ("a15test", 1, "rash", "no_per_source"),
        ("a15test", 2, "travel", "no_answer"),
    }
    mid = {}
    for key, index, item, zero in sorted(columns, key=str):
        mid[(key, index, item)] = f"fm_{tag}_{key}_{index}_{item}"
        term = "E_204_have_you_traveled" if item == "travel" else item
        add(
            """INSERT INTO feature_mappings (mapping_id, release_id, source_id, file_path, column_index, original_term,
                   feature_id, zero_semantics) VALUES (:m, :r, :s, 'f.csv', :c, :t, :f, :z)""",
            m=mid[(key, index, item)],
            r=rel,
            s=sid[key],
            c=index,
            t=term,
            f=f[item],
            z=zero,
        )
    cases = {
        # case: (source, profile, publisher split)
        "c12a": ("a12", "pc_a", None),
        "c16a": ("a16", "pc_b", None),
        "c16b": ("a16", "pc_c", None),
        "c14a": ("a14", "pc_d", None),
        "p1": ("a15train", "pc_same", "train"),
        "p2": ("a15test", "pc_same", "test"),  # the same profile as p1, on the other side of the publisher's split
        "p3": ("a15train", "pc_v", "validate"),
        "p4": ("a15test", "pc_t", "test"),
    }
    cid = {key: f"case_{tag}_{key}" for key in cases}
    for n, (key, (source, profile, _)) in enumerate(cases.items()):
        add(
            """INSERT INTO source_records (record_id, source_id, file_path, row_number, content_hash, raw_object_uri)
               VALUES (:r, :s, 'f.csv', :n, :h, 'zip://invented')""",
            r=f"rec_{tag}_{key}",
            s=sid[source],
            n=n,
            h=f"h{n}",
        )
        add(
            "INSERT INTO dataset_cases (case_id, record_id, profile_cluster_id) VALUES (:c, :r, :p)",
            c=cid[key],
            r=f"rec_{tag}_{key}",
            p=f"{profile}_{tag}",
        )
        add(
            "INSERT INTO case_labels (case_id, disease_id, original_label) VALUES (:c, :d, 'Invented condition')",
            c=cid[key],
            d=dis,
        )
    for case, key, index, item, presence, raw in (
        ("c12a", "a12", 1, "cough", "present", "1"),
        ("c16a", "a16", 1, "cough", "present", "1"),
        ("c16a", "a16", 4, "extra", "present", "1"),
        ("c16b", "a16", 3, "coughing", "present", "1"),
        ("c16b", "a16", 2, "fever", "uncertain", "1"),
        ("c16b", "a16", 5, "fever", "uncertain", "0"),
        ("c14a", "a14", None, "cough", "present", "cough"),
        ("p1", "a15train", 1, "rash", "present", "1"),
        ("p1", "a15train", 2, "travel", "present", "1"),
        ("p2", "a15test", 2, "travel", "present", "1"),
        ("p3", "a15train", 2, "travel", "present", "1"),
        ("p4", "a15test", 2, "travel", "present", "1"),
    ):
        add(
            "INSERT INTO case_features (case_id, mapping_id, raw_value, presence, conflict) VALUES (:c, :m, :v, :p, :x)",
            c=cid[case],
            m=mid[(key, index, item)],
            v=raw,
            p=presence,
            x=presence == "uncertain",
        )
    for case, (source, _, split) in cases.items():
        if split:
            add(
                """INSERT INTO case_answers (case_id, mapping_id, answer, source_id, release_split, release_row)
                   VALUES (:c, :m, :a, :s, :r, 1)""",
                c=cid[case],
                m=mid[(source, 2, "travel")],
                a="N" if case != "p3" else "Asia",
                s=sid[source],
                r=split,
            )
    with engine.begin() as connection:
        for sql, values in rows:
            connection.execute(text(sql), values)
    files = {
        "archive 12": (name["a12"],),
        "archive 14": (name["a14"],),
        "archive 15": (name["a15train"], name["a15test"]),
        "archive 16": (name["a16"],),
    }
    return engine, files, cid, f, tmp_path


def test_the_views_say_only_what_was_recorded_and_the_split_keeps_profiles_apart(invented):
    engine, files, cid, f, tmp_path = invented
    manifest = model_views.export(engine, tmp_path / "out", files=files)
    folder = Path(manifest["folder"])
    cases = {row["case_id"]: row for row in pq.read_table(folder / "model_cases.parquet").to_pylist()}
    observations = pq.read_table(folder / "model_observations.parquet").to_pylist()
    columns = pq.read_table(folder / "model_columns.parquet").to_pylist()

    # Nothing says "no", and a zero is not a row.
    assert {row["value"] for row in observations} == {"present", "conflicting", "N", "Asia"}
    assert not any(row["case_id"] == cid["c12a"] and row["item"] == f["fever"] for row in observations)
    # The disagreeing copies of archive 16's repeated heading are both "conflicting", neither yes nor no.
    assert sorted(r["value"] for r in observations if r["case_id"] == cid["c16b"] and r["item"] == f["fever"]) == [
        "conflicting",
        "conflicting",
    ]
    # A merged item is read through the kept one.
    assert any(r["case_id"] == cid["c16b"] and r["item"] == f["cough"] for r in observations)
    # Archive 15's travel question gives its answers, never "present".
    travel = [r for r in observations if r["item"] == f["travel"]]
    assert {r["kind"] for r in travel} == {"answer"} and {r["value"] for r in travel} == {"N", "Asia"}
    # Each column says what a missing row means there, and on what basis.
    by_kind = {(c["kind"], c["missing_row_means"]) for c in columns}
    assert ("answer", "no answer recorded") in by_kind and ("yes_no", "no") in by_kind
    assert all(c["basis"] for c in columns)

    # Archives 12 and 16: the same items among those both have, one group, one partition.
    assert cases[cid["c12a"]]["group"] == cases[cid["c16a"]]["group"]
    assert cases[cid["c12a"]]["partition"] == cases[cid["c16a"]]["partition"]
    # Archive 15: the publisher's split, and the test case with a profile that was trained on is left out.
    assert cases[cid["p1"]]["partition"] == "train" and cases[cid["p4"]]["partition"] == "test"
    assert cases[cid["p3"]]["partition"] in ("validation", "calibration")
    assert cases[cid["p2"]]["partition"] is None and "the same profile is in train" in cases[cid["p2"]]["left_out"]
    assert manifest["partitions"]["groups_in_two_partitions"] == 0
    assert manifest["archive_15_original_split"]["with_a_profile_also_in_train_or_validation"] == 1
    assert "not supplied" in manifest["external_case_set"] and "archive 13" in manifest["sources_not_eligible"]
    assert json.loads((folder / "manifest.json").read_text())["manifest_id"] == manifest["manifest_id"]

    # The same seed gives the same manifest; another seed another; the same folder is not written twice.
    again = model_views.export(engine, tmp_path / "again", files=files)
    assert again["manifest_id"] == manifest["manifest_id"]
    with pytest.raises(FileExistsError):
        model_views.export(engine, tmp_path / "again", files=files)
    assert model_views.export(engine, tmp_path / "other", seed=7, files=files)["manifest_id"] != manifest["manifest_id"]


def test_an_ineligible_source_is_refused_before_anything_is_read(invented):
    engine, files, _, _, tmp_path = invented
    with pytest.raises(eligibility.IneligibleSource):
        model_views.export(engine, tmp_path / "out", sources=("archive 15", "archive 13"), files=files)
    # E154: archive 11 only alone, so that no new split of the other sources is made and their tests read again.
    with pytest.raises(ValueError, match="alone"):
        model_views.export(engine, tmp_path / "out", sources=("archive 15", "archive 11"), files=files)
    assert not (tmp_path / "out").exists()
