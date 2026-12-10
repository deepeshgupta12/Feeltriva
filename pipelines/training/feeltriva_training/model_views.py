"""M4.3: the model views of the eligible sources, and the split manifest, written as Parquet and JSON.

    uv run python -m feeltriva_training.model_views                 # reads PostgreSQL; writes data/derived/m4_3/

What is written, into a folder named by the manifest's content hash (outside Git):

- `model_cases.parquet`: one row per case of an eligible source: its labels as the source gave them, age and the
  demographic field as supplied, the group it must stay with, its partition (or why it is in none), and for
  archive 15 the publisher's split.
- `model_observations.parquet`: what was recorded for a case, one row per column that holds something: `present`
  for a 1 or a listed term, `conflicting` where repeated copies of one heading disagree (archive 16), and for
  archive 15's 15 questions that are not yes/no, the publisher's answer as the release writes it.
  **A zero is not a row.** Nothing here says "no": whether a missing row means "no" or "not known" is stated per
  column in the next file, with its basis, and a model has to choose (D-Z1: results are reported both ways).
- `model_columns.parquet`: every column of the eligible files, the item it is mapped to (after merges), what kind
  of value it holds, and what a missing row means there and on what basis.
- `manifest.json`: the seed, the sources, the files left out and why, cases per source and partition, the check
  that no group is in two partitions, archive 15's original split and its leak, and the content hash.

Only sources whose data card makes them eligible are read (`eligibility.check_training_sources`). The external
case set of the owner (E35) is not supplied yet; the manifest says so. Nothing here is a clinical result.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq
from sqlalchemy import Engine, create_engine, text

from . import eligibility, splits

REPOSITORY = Path(__file__).resolve().parents[3]
OUTPUT = REPOSITORY / "data" / "derived" / "m4_3"
SEED = 42
# The files of each eligible source that hold its cases, as `sources.source_name`.
FILES: dict[str, tuple[str, ...]] = {
    "archive 11": ("archive(11).zip/Community Healthcare MultiSymptomsDisease Diagnostic Dataset.csv",),
    "archive 12": ("archive(12).zip/data.csv",),
    "archive 14": ("archive(14).zip/Healthcare.csv",),
    "archive 15": ("archive(15).zip/train.csv", "archive(15).zip/test.csv"),
    "archive 16": ("archive(16).zip/unified_820_diseases_symptoms_dataset_ROWLEVEL_CLEANED.csv",),
}
# The sources split together by default. Archive 11 is split alone (E154): `--sources "archive 11"`.
TOGETHER = ("archive 12", "archive 14", "archive 15", "archive 16")
ALONE = "archive 11"
LEFT_OUT_FILES = {
    "archive(12).zip/final_symptoms_to_disease.csv": "the same cases as archive 12's data.csv, written as lists of "
    "terms: all its 192,715 rows are rows of data.csv with the same label and terms (M2.7)",
}
# Archives 12 and 16 are not independent (E134): their cases are grouped on the items both have.
CROSS = ("archive 12", "archive 16")
# Archive 15: the question every case answered (travel, M2.13a), through which each case's publisher split is read.
PUBLISHER_QUESTION = "E_204_"
# What a missing row means, per the column's recorded zero meaning, and on what basis.
ZERO = {
    "no_per_source": ("no", "the publisher's documentation (M2.12)"),
    "not_recorded": ("no", "not listed for the case; 'no' by the owner's statement (E53)"),
    "unknown": ("no", "the files do not say; 'no' by the owner's statement (E53), its scope unconfirmed (D-Z1)"),
    "no_answer": ("no answer recorded", "a question that is not yes/no: a missing answer is not a 'no' (M2.13a)"),
}
BATCH = 200_000


def _stream(engine: Engine, sql: str, **params: Any) -> Iterator[Any]:
    with engine.connect() as connection:
        result = connection.execution_options(stream_results=True, yield_per=BATCH).execute(text(sql), params)
        yield from result


def _source_of(files: Mapping[str, Sequence[str]]) -> dict[str, str]:
    return {file: source for source, names in files.items() for file in names}


def read_columns(engine: Engine, files: Mapping[str, Sequence[str]]) -> list[dict[str, Any]]:
    source_of = _source_of(files)
    rows = _stream(
        engine,
        """SELECT fm.mapping_id, s.source_name, fm.column_index, fm.original_term,
                  coalesce(f.redirected_to, fm.feature_id) AS item, fm.zero_semantics
             FROM feature_mappings fm JOIN sources s USING (source_id)
             LEFT JOIN features f ON f.feature_id = fm.feature_id
            WHERE s.source_name = ANY(:names)
            ORDER BY s.source_name, fm.column_index NULLS LAST, fm.original_term""",
        names=list(source_of),
    )
    columns = []
    for mapping_id, file, index, term, item, zero in rows:
        meaning, basis = ZERO.get(zero, ("not known", f"zero meaning {zero!r} is not one this export knows"))
        kind = "answer" if zero == "no_answer" else ("yes_no" if index is not None else "listed_term")
        columns.append(
            {
                "mapping_id": mapping_id,
                "source": source_of[file],
                "file": file,
                "column_index": index,
                "original_term": term,
                "item": item,
                "kind": kind,
                "missing_row_means": meaning,
                "basis": basis,
            }
        )
    return columns


def read_cases(engine: Engine, files: Mapping[str, Sequence[str]]) -> dict[str, dict[str, Any]]:
    source_of = _source_of(files)
    cases: dict[str, dict[str, Any]] = {}
    rows = _stream(
        engine,
        """SELECT c.case_id, s.source_name, c.profile_cluster_id, c.age_value, c.original_demographic_field,
                  c.original_demographic_value, l.original_label, l.disease_id
             FROM dataset_cases c JOIN source_records r USING (record_id) JOIN sources s ON s.source_id = r.source_id
             LEFT JOIN case_labels l USING (case_id)
            WHERE s.source_name = ANY(:names)""",
        names=list(source_of),
    )
    for case_id, file, cluster, age, field, value, label, disease in rows:
        case = cases.setdefault(
            case_id,
            {
                "case_id": case_id,
                "source": source_of[file],
                "file": file,
                "profile": cluster,
                "age_value": float(age) if age is not None else None,
                "demographic_field": field,
                "demographic_value": value,
                "labels": [],
                "disease_ids": [],
            },
        )
        if label is not None and label not in case["labels"]:
            case["labels"].append(label)
            case["disease_ids"].append(disease)
    return cases


def read_publisher_split(engine: Engine, columns: Sequence[Mapping[str, Any]]) -> dict[str, str]:
    asked = [
        c["mapping_id"] for c in columns if c["kind"] == "answer" and c["original_term"].startswith(PUBLISHER_QUESTION)
    ]
    if not asked:
        return {}
    return dict(
        _stream(
            engine,
            "SELECT DISTINCT case_id, release_split FROM case_answers WHERE mapping_id = ANY(:ids)",
            ids=asked,
        )
    )


OBSERVATIONS = pa.schema(
    [
        ("case_id", pa.string()),
        ("mapping_id", pa.string()),
        ("item", pa.string()),
        ("kind", pa.string()),
        ("value", pa.string()),
    ]
)


def write_observations(
    engine: Engine, columns: Sequence[Mapping[str, Any]], path: Path, cross_cases: set[str]
) -> tuple[int, dict[str, set[str]]]:
    """Writes every recorded value of the eligible columns. Returns the number of rows and, for the cases of
    archives 12 and 16, the items present (for their cross-source group)."""
    by_mapping = {c["mapping_id"]: c for c in columns}
    present: dict[str, set[str]] = {}
    written = 0
    batch: list[tuple[str, str, str | None, str, str]] = []
    with pq.ParquetWriter(path, OBSERVATIONS, compression="zstd") as writer:

        def flush() -> None:
            nonlocal batch, written
            if batch:
                writer.write_table(
                    pa.Table.from_pylist(
                        [dict(zip(OBSERVATIONS.names, row, strict=True)) for row in batch], schema=OBSERVATIONS
                    )
                )
                written += len(batch)
                batch = []

        values = [m for m, c in by_mapping.items() if c["kind"] != "answer"]
        for case_id, mapping_id, presence in _stream(
            engine,
            "SELECT case_id, mapping_id, presence FROM case_features WHERE mapping_id = ANY(:ids)",
            ids=values,
        ):
            column = by_mapping[mapping_id]
            # Each copy of a repeated heading is a column of its own; where the copies of a case disagree, every
            # copy is stored as uncertain (M1.8), and is given here as conflicting: neither yes nor no.
            value = "present" if presence == "present" else "conflicting"
            batch.append((case_id, mapping_id, column["item"], column["kind"], value))
            if value == "present" and case_id in cross_cases and column["item"]:
                present.setdefault(case_id, set()).add(column["item"])
            if len(batch) >= BATCH:
                flush()
        answers = [m for m, c in by_mapping.items() if c["kind"] == "answer"]
        for case_id, mapping_id, answer in _stream(
            engine, "SELECT case_id, mapping_id, answer FROM case_answers WHERE mapping_id = ANY(:ids)", ids=answers
        ):
            batch.append((case_id, mapping_id, by_mapping[mapping_id]["item"], "answer", answer))
            if len(batch) >= BATCH:
                flush()
        flush()
    return written, present


def export(
    engine: Engine,
    output: Path,
    seed: int = SEED,
    sources: Sequence[str] = TOGETHER,
    files: Mapping[str, Sequence[str]] = FILES,
) -> dict[str, Any]:
    eligibility.check_training_sources(sources)
    if ALONE in sources and len(sources) > 1:
        raise ValueError(f"{ALONE} is split alone (E154): pooled, it would make a new split of the other sources")
    chosen = {source: files[source] for source in sources}
    columns = read_columns(engine, chosen)
    cases = read_cases(engine, chosen)
    publisher = read_publisher_split(engine, columns)
    work = output / "in-progress"
    work.mkdir(parents=True, exist_ok=True)
    cross_cases = {case_id for case_id, case in cases.items() if case["source"] in CROSS}
    observed, present = write_observations(engine, columns, work / "model_observations.parquet", cross_cases)
    # The items both of archives 12 and 16 have, when both are exported.
    items = {source: {c["item"] for c in columns if c["source"] == source and c["item"]} for source in CROSS}
    shared = frozenset(items[CROSS[0]] & items[CROSS[1]]) if all(s in chosen for s in CROSS) else frozenset()
    listed = []
    for case_id, case in sorted(cases.items()):
        if shared and case["source"] in CROSS:
            group = splits.cross_group(present.get(case_id, ()), shared)
        else:
            group = case["profile"] or f"case:{case_id}"
        case["group"] = group
        case["publisher_split"] = publisher.get(case_id) if case["source"] == "archive 15" else None
        listed.append(splits.Case(case_id, case["source"], group, case["publisher_split"]))
    if "archive 15" in chosen and any(c.publisher_split is None for c in listed if c.source == "archive 15"):
        raise ValueError("an archive-15 case has no publisher split: the answers of M2.13a are not complete")
    assignment = splits.assign(listed, seed)
    leaks = splits.straddling(listed, assignment)
    if leaks:
        raise ValueError(f"{leaks} groups are in more than one partition; nothing is written")
    identity = splits.manifest_id(seed, list(chosen), assignment)
    for case_id, case in cases.items():
        case["partition"] = assignment.partition.get(case_id)
        case["left_out"] = assignment.left_out.get(case_id)
        del case["profile"]
    pq.write_table(pa.Table.from_pylist([cases[k] for k in sorted(cases)]), work / "model_cases.parquet")
    pq.write_table(pa.Table.from_pylist(columns), work / "model_columns.parquet")
    manifest = {
        "what": "M4.3: model views of the eligible sources and their split",
        "manifest_id": identity,
        "seed": seed,
        "sources": {source: list(names) for source, names in chosen.items()},
        "files_left_out": LEFT_OUT_FILES,
        "sources_not_eligible": {name: card.reasons() for name, card in eligibility.CARDS.items() if not card.eligible},
        "partitions": {
            "rule": "a group by a hash of the seed and its key: 70 % train, 10 % validation, 5 % "
            "calibration, 15 % test; archive 15 as the publisher split it, its validation set shared "
            "between validation and calibration by group",
            "groups_in_two_partitions": leaks,
        },
        "cases": splits.counts(listed, assignment),
        "groups": len({c.group for c in listed}),
        "archives_12_and_16_grouped_on_shared_items": len(shared),
        "observations": observed,
        "columns": len(columns),
        "archive_15_original_split": splits.publisher_leak(listed) if "archive 15" in chosen else None,
        "archive_11_test_split": "its own partitions, in this manifest of its own (E154)"
        if ALONE in chosen
        else "not in this manifest: archive 11 is split alone (E154)",
        "external_case_set": "not supplied (E35): when the owner supplies it, it is split once into a training part "
        "and a held-out part that is never trained on",
        "results_on_archive_15": "results on simulated cases (E55)",
        "clinical_validation": False,
    }
    (work / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    final = output / identity[:16]
    if final.exists():
        raise FileExistsError(f"{final} exists already: the same manifest was written before")
    work.rename(final)
    manifest["folder"] = str(final)
    return manifest


def main() -> int:
    from feeltriva_api.settings import get_settings

    parser = argparse.ArgumentParser(prog="feeltriva_training.model_views")
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--sources", nargs="+", default=list(TOGETHER), help='"archive 11" is exported alone (E154)')
    args = parser.parse_args()
    settings = get_settings()
    url = settings.migration_database_url or settings.database_url
    if not url.startswith("postgresql"):
        print("not run: the case tables are in PostgreSQL (MIGRATION_DATABASE_URL)", file=sys.stderr)
        return 2
    manifest = export(create_engine(url), args.output, args.seed, args.sources)
    print(f"written: {manifest['folder']}")
    print(
        f"manifest {manifest['manifest_id'][:16]}, seed {manifest['seed']}, {manifest['groups']} groups, "
        f"{manifest['observations']} observations, {manifest['columns']} columns"
    )
    for source, found in manifest["cases"].items():
        print(f"  {source}: " + ", ".join(f"{name} {n}" for name, n in found.items()))
    print(f"groups in two partitions: {manifest['partitions']['groups_in_two_partitions']}")
    print(f"archive 15 as published: {manifest['archive_15_original_split']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
