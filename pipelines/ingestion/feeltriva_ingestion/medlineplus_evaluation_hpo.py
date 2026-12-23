"""HPO as a third population of the independent evaluation (E2E1g3d2d2, decision E190). Offline: nothing is sent and
nothing in the database is changed.

    uv run python -m feeltriva_ingestion.medlineplus_evaluation_hpo build
    uv run python -m feeltriva_ingestion.medlineplus_evaluation_hpo draw --report docs/review/independent_evaluation_hpo.md

The candidates are hypotheses made by Feeltriva from the HPO release held offline (`hp.json`, 2026-09-01), which is
read and never changed. A pair of conditions whose approved HPO terms lie one under the other is proposed as a subtype
("HPO hierarchy"). A pair linked to one HPO term is proposed as the same condition ("HPO shared term"), an unverified
hypothesis: two conditions that share a phenotype are not thereby one condition, which the review is to show. A pair
already among the 376, in the MONDO batch, or proposed more than once is left out and counted. The two groups are
separate populations throughout.

`build` reads the candidates with the four frozen versions in memory and writes the batch read-only, with HPO's
release, checksum, licence, notice and citation; it shows counts only. The batch's SHA-256 is then pinned here
(`BATCH_SHA256`) before `draw` may run. `draw` (seed `SEED`) takes, in each group, every positive reading of any version
and up to 100 of the rest by stratum, with inclusion probabilities. It writes one further package per reviewer in
`packages_hpo/` (the sheet, the same instructions and the same MedlinePlus text as the first packages) and a key the
reviewers do not open, and refuses to write over them.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import random
from collections import Counter
from pathlib import Path
from typing import Any

from .medlineplus_evaluation import CONFIGS, INSTRUCTIONS, OUT, ROLES, SOURCE_TEXT, SOURCE_TEXT_SHA256

SEED = 20261223
BATCH = OUT / "hpo_batch_2026-12-19.json"
BATCH_SHA256 = (
    "b36942f051d954a3f5eefaff59bb36084f34357f838d17d4bd8245c9a6776981"  # pinned after `build`, before `draw` (E190)
)
KEY = OUT / "evaluation_key_hpo_2026-12-19.json"
PACKAGES = OUT / "packages_hpo"
KEY_SHA256 = "c31fd85031a9b0c000b4c80e2ebc33c8658025f7863ae3eb279eee7240cdb3f0"  # pinned after `draw` (E190)
PACKAGES_SHA256 = "44e51b8aaae7f5a763bf2a1ee7fd463956281094450aef224134f044d6e245f5"  # packages_hpo/checksums.json, pinned after `draw`
GROUPS = ("HPO hierarchy", "HPO shared term")
HYPOTHESES = (
    "Feeltriva-generated hypotheses read from HPO, not statements of HPO: a subtype where one condition's HPO term lies "
    "under the other's; the same condition where both are linked to one HPO term (unverified: a shared phenotype does "
    "not make two conditions one). HPO itself is read and not changed."
)


def sheet_name(role: str) -> str:
    return f"blinded_{role}_review_hpo_2026-12-19.csv"


def candidates(names: dict[str, str], links: dict[str, set[tuple[str, str]]],
               terms: dict[str, tuple[str, tuple[str, ...]]], taken: set[frozenset[str]],
               mondo_pairs: set[frozenset[str]]) -> tuple[list[dict[str, str]], Counter[str]]:  # fmt: skip
    """The HPO candidates, one per pair, and what was left out by reason: among the 376, in the MONDO batch, twice."""
    from .medlineplus_evaluation import pairs

    found, left_out = pairs(names, links, terms, taken, groups=GROUPS)
    kept = [c for c in found if frozenset((c["left_id"], c["right_id"])) not in mondo_pairs]
    if len(kept) < len(found):
        left_out["already in the MONDO batch"] = len(found) - len(kept)
    return kept, left_out


def summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Counts only, by group: size and each version's statuses."""
    return {g: {"size": sum(r["group"] == g for r in rows),
                "statuses": {c: dict(sorted(Counter(r["readings"][c]["status"] for r in rows if r["group"] == g).items()))
                             for c in CONFIGS}} for g in GROUPS}  # fmt: skip


def packages(chosen: list[dict[str, Any]], names: dict[str, list[str]], topics: list[Any], text: bytes,
             rng: random.Random, folder: Path) -> dict[str, str]:  # fmt: skip
    """The rows in one random order as H001 ..., and one read-only folder per reviewer: the blinded sheet (nothing a
    rule read, no group), the instructions and the MedlinePlus text; their SHA-256s beside the folders."""
    from .medlineplus_review import review_rows

    if folder.exists():
        raise SystemExit(f"{folder} exists: the packages are frozen; nothing is written")
    rng.shuffle(chosen)
    for n, r in enumerate(chosen, 1):
        r["review_id"] = f"H{n:03d}"
    entries = [{"review_id": r["review_id"], "set": "", "key": (r["left_label"], r["relation"], r["right_label"]),
                "left_id": r["left_id"], "right_id": r["right_id"]} for r in chosen]  # fmt: skip
    rows = [{k: v for k, v in row.items() if k != "Set"} for row in review_rows(entries, names, topics)]
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    sheet = buffer.getvalue().encode()
    sums = {}
    for role, (who, note) in ROLES.items():
        (folder / role).mkdir(parents=True)
        files = {sheet_name(role): sheet, SOURCE_TEXT: text,
                 "INSTRUCTIONS.md": INSTRUCTIONS.format(who=who, sheet=sheet_name(role), role=note).encode()}  # fmt: skip
        for name, data in files.items():
            (folder / role / name).write_bytes(data)
            (folder / role / name).chmod(0o444)
            sums[f"{role}/{name}"] = hashlib.sha256(data).hexdigest()
    (folder / "checksums.json").write_text(json.dumps(sums, indent=1, sort_keys=True), encoding="utf-8")
    (folder / "checksums.json").chmod(0o444)
    return sums


def build(db: Any) -> int:
    from .archives import ROOT
    from .medlineplus_evaluation import BATCH as MONDO_BATCH
    from .medlineplus_evaluation import BATCH_SHA256 as MONDO_BATCH_SHA256
    from .medlineplus_evaluation import existing, mondo, read
    from .medlineplus_evidence import CACHE
    from .medlineplus_measure import PINNED, frozen
    from .medlineplus_rules_three import parse

    if BATCH.exists():
        print(f"{BATCH} exists; it is frozen and not built again")
        return 1
    _, context = existing(db)  # the pinned setting and the frozen catalogue checked (E180, E184)
    names, links, terms, release = mondo(db, system="HPO", file="hp.json")  # its checksum checked as it is read
    taken = {frozenset((r.left_id, r.right_id)) for r, _ in context["catalogue"].values()}
    mondo_pairs = {frozenset((c["left_id"], c["right_id"]))
                   for c in json.loads(frozen(MONDO_BATCH, MONDO_BATCH_SHA256))["candidates"]}  # fmt: skip
    found, left_out = candidates(names, links, terms, taken, mondo_pairs)
    plain = {d: [n for n in ns if n not in context["aliases"].get(d, [])] for d, ns in context["names"].items()}
    read(found, context["names"], plain, context["topics"], parse(CACHE / PINNED["source_file"]))
    entries = json.loads((ROOT / "specs" / "supplementary_sources.json").read_text(encoding="utf-8"))
    entry = next(
        e for e in (entries["sources"] if isinstance(entries, dict) else entries) if e.get("name") == "hp.json"
    )
    hpo = {k: entry.get(k) for k in ("name", "sha256", "version", "version_address", "licence", "notice", "citation")}
    data = json.dumps({"built": "E2E1g3d2d2 (E190)", "hpo": {**hpo, "read as": release}, "hypotheses": HYPOTHESES,
                       "left out": dict(left_out), "candidates": found}, indent=1, sort_keys=True).encode()  # fmt: skip
    BATCH.write_bytes(data)
    BATCH.chmod(0o444)
    print(json.dumps({"candidates": len(found), "left out": dict(left_out), "by group": summary(found)}, indent=1))
    print(f"written: {BATCH}, SHA-256 {hashlib.sha256(data).hexdigest()}; nothing was sent or changed")
    return 0


def draw(db: Any, report_path: Path | None) -> int:
    from .medlineplus_evaluation import existing, sample, searchable
    from .medlineplus_measure import FrozenFileChanged, frozen

    if not BATCH_SHA256:
        print("the batch is not pinned (BATCH_SHA256): nothing is drawn")
        return 1
    if KEY.exists() or PACKAGES.exists():
        print(f"{KEY.name} or {PACKAGES.name} exists: the sample is drawn and frozen; nothing is written")
        return 1
    batch = json.loads(frozen(BATCH, BATCH_SHA256))
    for c in batch["candidates"]:
        c["id"] = c["candidate_id"]
    _, context = existing(db)
    text = searchable(context["topics"])
    if hashlib.sha256(text).hexdigest() != SOURCE_TEXT_SHA256:
        raise FrozenFileChanged("the MedlinePlus text is not the one pinned: nothing is drawn")
    rng = random.Random(SEED)
    drawn = {g: sample([c for c in batch["candidates"] if c["group"] == g], rng) for g in GROUPS}
    chosen = [dict(r, population=g) for g, rows in drawn.items() for r in rows]
    sums = packages(chosen, context["names"], context["topics"], text, rng, PACKAGES)
    key = {"seed": SEED, "drawn": "E2E1g3d2d2 (E190)", "batch_sha256": BATCH_SHA256, "packages": sums,
           "rows": [{k: r[k] for k in ("review_id", "population", "id", "left_id", "relation", "right_id", "stratum",
                                         "probability")} | {"readings": {c: r["readings"][c]["status"] for c in CONFIGS}}
                    for r in sorted(chosen, key=lambda r: r["review_id"])]}  # fmt: skip
    KEY.write_text(json.dumps(key, indent=1, sort_keys=True), encoding="utf-8")
    KEY.chmod(0o444)
    lines = report(batch, drawn, sums)
    print("\n".join(lines))
    if report_path:
        report_path.write_text("\n".join(lines), encoding="utf-8")
        print(f"written: {report_path}")
    print("nothing was sent and nothing was changed")
    return 0


def report(batch: dict[str, Any], drawn: dict[str, list[dict[str, Any]]], sums: dict[str, str]) -> list[str]:
    """Counts and checksums only: nothing that tells a reviewer how a row was read."""
    hpo = batch["hpo"]
    lines = ["# The independent evaluation: HPO as a third population, prepared (E2E1g3d2d2)", "",
             "> Written by `python -m feeltriva_ingestion.medlineplus_evaluation_hpo draw` (decision E190). Counts only: "
             "no row's reading is shown, so the reviewers stay blind. Nothing was sent; nothing was changed; no label "
             "exists yet.", "", "## The source, read and not changed", "",
             f"- `{hpo['name']}`, release {hpo['version']} ({hpo['version_address']}), SHA-256 `{hpo['sha256']}`.",
             f"- Licence as recorded: {hpo['licence']}.", f"- Notice: {hpo['notice']}", f"- Citation: {hpo['citation']}",
             f"- {batch['hypotheses']}", "", "## The batch, built offline", "",
             f"- SHA-256 `{BATCH_SHA256}`, frozen before the draw; the four configurations as frozen (E185).",
             "- Left out: " + "; ".join(f"{k}: {v}" for k, v in batch["left out"].items()) + ".", ""]  # fmt: skip
    every = summary(batch["candidates"])
    for g in GROUPS:
        part = drawn[g]
        positive = sum(r["stratum"] == "a positive reading" for r in part)
        lines += [f"## Population: {g}", "", f"- Candidates: {every[g]['size']}; drawn: {len(part)}, of which every "
                  f"positive reading of any version ({positive}).", "",
                  "| Version | Direct (population) | Evidence (population) |", "|---|---|---|"]  # fmt: skip
        for c in CONFIGS:
            s = every[g]["statuses"][c]
            evidence = sum(
                v for k, v in s.items() if k in ("directly_supported", "partially_supported", "contradicted")
            )
            lines.append(f"| {c} | {s.get('directly_supported', 0)} | {evidence} |")
        strata = Counter((r["stratum"], round(r["probability"], 4)) for r in part)
        lines += ["", "| Stratum | Drawn | Inclusion probability |", "|---|---|---|"]
        lines += [f"| {k} | {n} | {p} |" for (k, p), n in sorted(strata.items())]
        lines += ["", f"- Precision needs at least 10 positive readings in this population, recall 10 positive labels; "
                  f"{'met' if positive >= 10 else 'not met'} for positive readings ({positive}). Populations are not "
                  "pooled.", ""]  # fmt: skip
    lines += ["## The packages (in `data/derived/medlineplus/evaluation/packages_hpo/`, outside Git)", ""]
    lines += [f"- `{name}`: SHA-256 `{sha}`" for name, sha in sorted(sums.items())]
    lines += [f"- `{KEY.name}`: SHA-256 `{hashlib.sha256(KEY.read_bytes()).hexdigest()}` (the key; not for the "
              "reviewers)", ""]  # fmt: skip
    return lines


def main() -> int:
    from feeltriva_api.db import Database
    from feeltriva_api.settings import get_settings

    parser = argparse.ArgumentParser(prog="feeltriva_ingestion.medlineplus_evaluation_hpo")
    parser.add_argument("step", choices=("build", "draw"))
    parser.add_argument("--report", type=Path, help="with draw: write the counts and checksums in Markdown here")
    args = parser.parse_args()
    settings = get_settings()
    db = Database(settings.migration_database_url or settings.database_url)
    return build(db) if args.step == "build" else draw(db, args.report)


if __name__ == "__main__":
    raise SystemExit(main())
