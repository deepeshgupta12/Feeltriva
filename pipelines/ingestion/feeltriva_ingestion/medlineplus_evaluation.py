"""The independent evaluation of the MedlinePlus evidence, prepared (E2E1g3d2b, decision E185). Offline; nothing is sent,
and nothing in the database is changed.

Two populations, reported apart:
- **existing**: the frozen catalogue's relationships outside the 133 of the first reference sample (E184), read by
  the four rules versions as stored;
- **MONDO batch**: pairs of conditions nobody has read, kept in a file of its own and never added to the relationship
  catalogue: MONDO's hierarchy through every approved link (E174 read only exact names), and pairs linked to one MONDO
  term. A pair already among the 376 (either way), or proposed more than once (both directions, or in both groups), is
  left out and counted. The four versions read the batch in memory; nobody opens a passage.

    uv run python -m feeltriva_ingestion.medlineplus_evaluation build
    uv run python -m feeltriva_ingestion.medlineplus_evaluation draw --report docs/review/independent_evaluation_sample.md

`build` writes the batch with its readings and prints its SHA-256, which is then pinned here (`BATCH_SHA256`) before
`draw` may run: the four configurations are frozen before anything is drawn. `draw` (seed `SEED`) takes every positive
reading of any version and a random sample of the rest by stratum, writes two blinded review files (a qualified medical
reviewer, primary; an AI reviewer, secondary, apart) and a key the reviewers do not open, and refuses to write over them.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
from collections import Counter
from pathlib import Path
from typing import Any

from .medlineplus_evidence import CACHE

OUT = CACHE / "evaluation"
SEED = 20261222
NEGATIVES = 100  # drawn from the readings without evidence of each population, by stratum
CONFIGS = ("rules-1", "rules-2", "rules-3", "rules-3.1")
BATCH = OUT / "mondo_batch_2026-12-19.json"
BATCH_SHA256 = (
    "83f614ac88b11d21b5900c200d752878c2f56ddb5b9fc70b81df6c49e549b57c"  # pinned after `build`, before `draw` (E185)
)
EMPTY = "no_evidence_found"


def pairs(names: dict[str, str], links: dict[str, set[tuple[str, str]]], terms: dict[str, tuple[str, tuple[str, ...]]],
          existing: set[frozenset[str]], groups: tuple[str, str] = ("MONDO hierarchy", "one MONDO term"),
          ) -> tuple[list[dict[str, str]], Counter[str]]:  # fmt: skip
    """The batch's candidates, one per pair of conditions, and what was left out, by reason; `groups` names the
    hierarchy's candidates and the shared terms'."""
    from .condition_relationships import _above

    found: dict[frozenset[str], list[tuple[str, str, str, str]]] = {}
    linked = sorted(d for d in links if d in names)
    for a in linked:
        above = {code for code_a, _ in links[a] for code in _above(code_a, terms)}
        codes_a = {code for code, _ in links[a]}
        for b in linked:
            if b == a:
                continue
            codes_b = {code for code, _ in links[b]}
            if codes_b & above:
                found.setdefault(frozenset((a, b)), []).append(("subtype_of", a, b, groups[0]))
            if a < b and codes_a & codes_b:
                found.setdefault(frozenset((a, b)), []).append(("exact_synonym", a, b, groups[1]))
    out: list[dict[str, str]] = []
    left_out: Counter[str] = Counter()
    for pair, proposed in sorted(found.items(), key=lambda p: sorted(p[0])):
        if pair in existing:
            left_out["already among the 376 relationships"] += 1
        elif len(proposed) > 1:
            left_out["proposed more than once (both directions, or by hierarchy and one term)"] += 1
        else:
            relation, a, b, group = proposed[0]
            out.append({"candidate_id": "cand_" + hashlib.sha256(f"{a}|{relation}|{b}".encode()).hexdigest()[:20],
                        "left_id": a, "relation": relation, "right_id": b, "left_label": names[a],
                        "right_label": names[b], "group": group})  # fmt: skip
    return out, left_out


def read(candidates: list[dict[str, Any]], names: dict[str, list[str]], plain: dict[str, list[str]],
         topics: list[Any], parsed: dict[str, Any]) -> None:  # fmt: skip
    """Each candidate read by the four versions as they are frozen (E2E1g3d1.1): status, coverage and citations."""
    from .medlineplus_evidence import RULES_TWO, _norm, classify, tables_without
    from .medlineplus_rules_three import FIXES, classify3

    longer = frozenset(_norm(n) for t in topics for n in (t.title, *t.also_called))
    first = tables_without(*RULES_TWO)
    for c in candidates:
        rel, a, b = c["relation"], c["left_id"], c["right_id"]
        found = {"rules-1": classify(rel, plain[a], plain[b], topics, longer, first),
                 "rules-2": classify(rel, names[a], names[b], topics, longer),
                 "rules-3": classify3(rel, names[a], names[b], topics, longer, parsed=parsed),
                 "rules-3.1": classify3(rel, names[a], names[b], topics, longer, parsed=parsed, fixes=FIXES)}  # fmt: skip
        c["readings"] = {k: {"status": v["status"], "coverage": v["coverage"], "citations": v["citations"]}
                         for k, v in found.items()}  # fmt: skip


def sample(population: list[dict[str, Any]], rng: random.Random, size: int = NEGATIVES) -> list[dict[str, Any]]:
    """Every row read as positive by any version, with probability 1, and `size` of the rest drawn by their
    stratum (what MedlinePlus has, as rules-3.1 reads it), proportionally, each with its inclusion probability."""
    positive = [dict(r, stratum="a positive reading", probability=1.0) for r in population
                if any(r["readings"][c]["status"] != EMPTY for c in CONFIGS)]  # fmt: skip
    rest = [r for r in population if all(r["readings"][c]["status"] == EMPTY for c in CONFIGS)]
    strata: dict[str, list[dict[str, Any]]] = {}
    for r in sorted(rest, key=lambda r: r["id"]):
        strata.setdefault(r["readings"]["rules-3.1"]["coverage"], []).append(r)
    size = min(size, len(rest))
    exact = {k: size * len(v) / len(rest) for k, v in strata.items()} if rest else {}
    sizes = {k: int(x) for k, x in exact.items()}
    for k in sorted(exact, key=lambda k: exact[k] - sizes[k], reverse=True)[: size - sum(sizes.values())]:
        sizes[k] += 1  # the largest remainders
    drawn = [dict(r, stratum=k, probability=sizes[k] / len(strata[k]))
             for k in sorted(strata) for r in rng.sample(strata[k], sizes[k])]  # fmt: skip
    return positive + drawn


def existing(db: Any) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """The frozen catalogue outside the 133, with the four versions' stored readings, and the measurement context."""
    from .medlineplus_audit import CONFIGURATIONS, FIRST, readings
    from .medlineplus_measure import PINNED, load

    rows, key, context = load(db)  # the pinned setting and the frozen catalogue checked (E180, E184)
    inside = {r["relationship_id"] for r in rows}
    out = {rid: {"id": rid, "left_id": r.left_id, "relation": r.relation, "right_id": r.right_id,
                 "left_label": r.left_label, "right_label": r.right_label, "readings": {}}
           for rid, (r, _) in context["catalogue"].items() if rid not in inside}  # fmt: skip
    chosen = {"rules-1": (PINNED["methods"], 0), "rules-2": (PINNED["methods"], 2),
              "rules-3": ((FIRST, "medlineplus-rules-3"), 2), "rules-3.1": ((FIRST, "medlineplus-rules-3.1"), 2)}  # fmt: skip
    for config, (methods, which) in chosen.items():
        for r, found in readings(db, key["source_version"], context["aliases"], methods):
            if r.relationship_id in out:
                e = found[CONFIGURATIONS[which]]
                if e is None:
                    raise SystemExit(f"{r.relationship_id} {config}: no stored reading; nothing is drawn")
                out[r.relationship_id]["readings"][config] = {"status": e.status, "coverage": e.coverage,
                                                              "citations": e.citations}  # fmt: skip
    return sorted(out.values(), key=lambda r: r["id"]), {**context, "key": key}


def counts(population: list[dict[str, Any]]) -> dict[str, Any]:
    """What the report may show: counts only, never a row's reading."""
    by = {c: Counter(r["readings"][c]["status"] for r in population) for c in CONFIGS}
    return {"size": len(population), "statuses": {c: dict(sorted(v.items())) for c, v in by.items()},
            "union of positive readings": sum(any(r["readings"][c]["status"] != EMPTY for c in CONFIGS) for r in population),
            "direct by version": {c: by[c]["directly_supported"] for c in CONFIGS},
            "evidence by version": {c: sum(v for k, v in by[c].items() if k in ("directly_supported", "partially_supported", "contradicted"))
                                    for c in CONFIGS}}  # fmt: skip


INSTRUCTIONS = """# Reviewing a sample of proposed relationships between conditions (E2E1g3d2)

You are the {who}. This package has three files, and you need nothing else:

- `{sheet}`: the rows to label;
- `mplus_topics_2026-12-19.txt`: the whole MedlinePlus health topic file of 2026-12-19 as text, one page after another,
  to search;
- these instructions.

Label every row on your own. Do not compare notes with the other reviewer, and do not use anything else from the
project: no earlier labels, reports or readings of any program.

## What to decide

For each row, read the proposal ("The proposal reads") and decide what MedlinePlus says of it, from the pages listed,
the other pages that name both, or anywhere in the MedlinePlus file. Write one label in "Your label", exactly as
written here:

- **Directly supported**: MedlinePlus explicitly states this relationship, in this direction.
- **Partially supported**: MedlinePlus states a connection between the two, but not this type or not this direction.
- **Contradicted**: MedlinePlus explicitly states something that conflicts with the proposal.
- **Ambiguous**: MedlinePlus can be read more than one way, or its pages disagree.
- **No evidence found**: nothing in MedlinePlus states a relation between the two.
- **Unable to determine**: you cannot tell.

Two conditions on the same page, sharing symptoms or under related topics establish nothing.

## How to fill in a row

- **The passage your label rests on**: the sentence or sentences, copied word for word from the sheet or the MedlinePlus
  file. A list item is copied with the line that leads it (for example "Types include: Acne rosacea").
- **Its page**: the address of the page the passage is on, as the sheet or the file gives it (for example
  https://medlineplus.gov/rosacea.html).
- **More than one passage**: give every passage your label rests on, separated by ` || ` in "The passage your label
  rests on", and their pages in "Its page" in the same order, also separated by ` || `.
- **No evidence found**: leave the passage and the page empty. In Notes, say where you looked, for example "read both
  pages; searched the file for 'rosacea' and 'acne rosacea'".
- **Pages that disagree**: when one passage supports the proposal and another conflicts with it, label the row
  Ambiguous, give both passages with their pages, and say in Notes which page says what.
- **Unable to determine**: say why in Notes.
- Fill in Reviewer (your name or initials) and Reviewed on (the date, written as 2026-12-30) on every row.

Change nothing else: not the other columns, their headings, or the number or order of the rows. Save the file as CSV
(UTF-8). A file with any other change is not accepted and comes back to you with the reasons; every file you send is
kept as it arrived.

{role}

This is an engineering review of what a source states. It is not a clinical validation: a relationship used for
patients still needs a qualified clinician's approval. The labels are frozen when returned and never changed.
"""
ROLES = {
    "primary": ("primary reviewer, a qualified medical reviewer independent of the people who wrote the rules",
                "Your labels are the reference the rules are measured against."),
    "secondary": ("secondary reviewer, an AI reviewer making a separate engineering assessment",
                  "Work in a new session that has seen nothing of this project but this package. Your labels are "
                  "kept apart from the primary reviewer's and are never merged into them; their agreement is reported."),
}  # fmt: skip


def write_files(chosen: list[dict[str, Any]], names: dict[str, list[str]], topics: list[Any], rng: random.Random,
                out: Path) -> dict[str, str]:  # fmt: skip
    """The two blinded sheets (the same rows, in one random order, nothing a rule read) and their instructions."""
    from .medlineplus_review import review_rows

    rng.shuffle(chosen)
    for n, r in enumerate(chosen, 1):
        r["review_id"] = f"V{n:03d}"
    entries = [{"review_id": r["review_id"], "set": "", "key": (r["left_label"], r["relation"], r["right_label"]),
                "left_id": r["left_id"], "right_id": r["right_id"]} for r in chosen]  # fmt: skip
    rows = [{k: v for k, v in row.items() if k != "Set"} for row in review_rows(entries, names, topics)]
    sums = {}
    for role, (who, note) in ROLES.items():
        sheet = out / f"blinded_{role}_review_2026-12-19.csv"
        with sheet.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        (out / f"INSTRUCTIONS_{role}.md").write_text(
            INSTRUCTIONS.format(who=who, sheet=sheet.name, role=note), encoding="utf-8"
        )
        sums[sheet.name] = hashlib.sha256(sheet.read_bytes()).hexdigest()
    return sums


def main() -> int:  # noqa: C901
    from feeltriva_api.db import Database
    from feeltriva_api.settings import get_settings

    from .medlineplus_measure import PINNED, frozen
    from .medlineplus_rules_three import parse

    parser = argparse.ArgumentParser(prog="feeltriva_ingestion.medlineplus_evaluation")
    parser.add_argument("step", choices=("build", "draw", "package"))
    parser.add_argument("--report", type=Path, help="with draw: write the counts and checksums in Markdown here")
    args = parser.parse_args()
    if args.step == "package":
        return make_packages()
    settings = get_settings()
    db = Database(settings.migration_database_url or settings.database_url)
    population, context = existing(db)
    plain = {d: [n for n in ns if n not in context["aliases"].get(d, [])] for d, ns in context["names"].items()}
    OUT.mkdir(parents=True, exist_ok=True)
    if args.step == "build":
        if BATCH.exists():
            print(f"{BATCH} exists; it is frozen and not built again")
            return 1
        names, links, terms, release = mondo(db)
        taken = {frozenset((r.left_id, r.right_id)) for r, _ in context["catalogue"].values()}
        found, left_out = pairs(names, links, terms, taken)
        read(found, context["names"], plain, context["topics"], parse(CACHE / PINNED["source_file"]))
        data = json.dumps({"built": "E2E1g3d2b (E185)", "mondo": release, "left out": dict(left_out),
                           "candidates": found}, indent=1, sort_keys=True).encode()  # fmt: skip
        BATCH.write_bytes(data)
        BATCH.chmod(0o444)
        print(f"MONDO batch: {len(found)} candidates; left out: {dict(left_out)}")
        print(f"written: {BATCH}, SHA-256 {hashlib.sha256(data).hexdigest()}; nothing was sent or changed")
        return 0
    if not BATCH_SHA256:
        print("the batch is not pinned (BATCH_SHA256): nothing is drawn")
        return 1
    batch = json.loads(frozen(BATCH, BATCH_SHA256))
    for c in batch["candidates"]:
        c["id"] = c["candidate_id"]
    key_path = OUT / "evaluation_key_2026-12-19.json"
    if key_path.exists():
        print(f"{key_path} exists: the sample is drawn and frozen; nothing is written")
        return 1
    rng = random.Random(SEED)
    drawn = {"existing": sample(population, rng), "MONDO batch": sample(batch["candidates"], rng)}
    chosen = [dict(r, population=p) for p, rows in drawn.items() for r in rows]
    sums = write_files(chosen, context["names"], context["topics"], rng, OUT)
    key = {"seed": SEED, "drawn": "E2E1g3d2b (E185)", "batch_sha256": BATCH_SHA256, "sheets": sums,
           "rows": [{k: r[k] for k in ("review_id", "population", "id", "left_id", "relation", "right_id", "stratum",
                                         "probability")} | {"readings": {c: r["readings"][c]["status"] for c in CONFIGS}}
                    for r in sorted(chosen, key=lambda r: r["review_id"])]}  # fmt: skip
    key_path.write_text(json.dumps(key, indent=1, sort_keys=True), encoding="utf-8")
    key_path.chmod(0o444)
    totals = {"existing": counts(population), "MONDO batch": counts(batch["candidates"])}
    in_sample = {p: counts([r for r in chosen if r["population"] == p]) for p in drawn}
    strata = {p: Counter((r["stratum"], round(r["probability"], 4)) for r in rows) for p, rows in drawn.items()}
    print(json.dumps({"populations": totals, "drawn": in_sample}, indent=1))
    if args.report:
        args.report.write_text(report(totals, in_sample, strata, batch, sums, key_path), encoding="utf-8")
        print(f"written: {args.report}")
    print("nothing was sent and nothing was changed")
    return 0


def mondo(
    db: Any, system: str = "MONDO", file: str = "mondo.owl"
) -> tuple[dict[str, str], dict[str, set[tuple[str, str]]], dict[str, tuple[str, tuple[str, ...]]], str]:
    """The conditions' names, their approved links of `system` and its terms from `file`, read as E174 reads MONDO's
    (offline)."""
    from feeltriva_api import publishing
    from feeltriva_api.models import PublishedMapping, TerminologyLink
    from sqlalchemy import select

    from .archives import RAW_DIR, ROOT
    from .medlineplus_measure import PINNED
    from .ontologies import read_vocabulary

    with db.transaction(None, role="migration") as tx:
        mapping = tx.get(PublishedMapping, PINNED["mapping_release"])
        assert mapping is not None and publishing.digest(mapping.content) == PINNED["mapping_sha256"]
        redirect = mapping.content.get("redirects") or {}
        names = {d["disease_id"]: d["preferred_name"] for d in mapping.content["diseases"]}
        links: dict[str, set[tuple[str, str]]] = {}
        for link in tx.scalars(select(TerminologyLink).where(TerminologyLink.system == system,
                                                            TerminologyLink.status == "approved",
                                                            TerminologyLink.disease_id.is_not(None))):  # fmt: skip
            disease = redirect.get(link.disease_id, link.disease_id) or ""
            if disease in names:
                links.setdefault(disease, set()).add((link.code, link.match_method))
    entries = json.loads((ROOT / "specs" / "supplementary_sources.json").read_text(encoding="utf-8"))
    entries = entries["sources"] if isinstance(entries, dict) else entries
    vocabulary = read_vocabulary(Path(RAW_DIR), next(e for e in entries if e.get("name") == file))
    return names, links, {code: (t.label, t.parents) for code, t in vocabulary.terms.items()}, vocabulary.version


def report(totals: dict[str, Any], in_sample: dict[str, Any], strata: dict[str, Counter[tuple[str, float]]],
           batch: dict[str, Any], sums: dict[str, str], key_path: Path) -> str:  # fmt: skip
    """Counts and checksums only: nothing that tells a reviewer how a row was read."""
    from .medlineplus_measure import CATALOGUE_SHA256, PINNED

    lines = ["# The independent evaluation, prepared: sample, counts and checksums (E2E1g3d2b)", "",
             "> Written by `python -m feeltriva_ingestion.medlineplus_evaluation draw` (decision E185). Counts only: no "
             "row's reading is shown, so the reviewers stay blind. Nothing was sent; nothing was changed; no label exists "
             "yet.", "", "## Frozen before the draw", "",
             f"- The MedlinePlus file `{PINNED['source_file']}`, SHA-256 `{PINNED['source_sha256']}`.",
             f"- The mapping release `{PINNED['mapping_release']}`, SHA-256 `{PINNED['mapping_sha256']}`.",
             f"- The frozen catalogue of 376 relationships, SHA-256 `{CATALOGUE_SHA256}` (E184).",
             f"- The MONDO batch with the four versions' readings, SHA-256 `{BATCH_SHA256}` (MONDO {batch['mondo']}).",
             "- The four configurations: rules-1 and rules-2 as stored (E180), rules-3 and rules-3.1 as stored (E182, "
             "E183), each with the one approved other name; the four pending other names unused.",
             f"- The seed {SEED}, recorded before the draw.", "", "## The MONDO batch, built offline", "",
             f"- Candidates: {len(batch['candidates'])} ("
             + ", ".join(f"{k} {v}" for k, v in sorted(Counter(c["group"] for c in batch["candidates"]).items())) + ").",
             "- Left out: " + "; ".join(f"{k}: {v}" for k, v in batch["left out"].items()) + ".", ""]  # fmt: skip
    for p in totals:
        t, s = totals[p], in_sample[p]
        lines += [f"## Population: {p}", "", f"- Relationships: {t['size']}; drawn: {s['size']}.",
                  f"- Read as positive by at least one version: {t['union of positive readings']} (all drawn).", "",
                  "| Version | Direct (population) | Evidence (population) | Direct (drawn) | Evidence (drawn) |",
                  "|---|---|---|---|---|"]  # fmt: skip
        lines += [f"| {c} | {t['direct by version'][c]} | {t['evidence by version'][c]} | {s['direct by version'][c]} | "
                  f"{s['evidence by version'][c]} |" for c in CONFIGS]  # fmt: skip
        lines += ["", "| Stratum | Drawn | Inclusion probability |", "|---|---|---|"]
        lines += [f"| {k} | {n} | {pr} |" for (k, pr), n in sorted(strata[p].items())]
        short = [c for c in CONFIGS if s["direct by version"][c] < 30 or s["evidence by version"][c] < 30]
        lines += ["", "- Target of 30 predicted positives (direct and evidence) per version: "
                  + ("met by every version." if not short else f"not met by {', '.join(short)}; a precision with fewer "
                     "than 10 cases behind it will be reported as unavailable."), ""]  # fmt: skip
    lines += ["## The review files (in `data/derived/medlineplus/evaluation/`, outside Git)", ""]
    lines += [f"- `{name}`: SHA-256 `{sha}`" for name, sha in sums.items()]
    lines += [f"- `{key_path.name}`: SHA-256 `{hashlib.sha256(key_path.read_bytes()).hexdigest()}` (the key; not for "
              "the reviewers)", "- `INSTRUCTIONS_primary.md` and `INSTRUCTIONS_secondary.md`: one for each reviewer.", ""]  # fmt: skip
    return "\n".join(lines)


# E2E1g3d2c (E186): one package for each reviewer, frozen.
KEY_SHA256 = "63ecf8a34eb5c702abba3ce95ec5ce7537b887f8571bdbe792a0a755dfb7d2d6"  # the key written by `draw` (E185)
SOURCE_TEXT = "mplus_topics_2026-12-19.txt"
SOURCE_TEXT_SHA256 = "86d98fd3e2e1253bead76dfd276b9ced8e2ae16b84a560067e41eb3ca080c2f4"  # as E2E1g3c1 wrote it


def searchable(topics: list[Any]) -> bytes:
    """The whole MedlinePlus file as text, one page after another, as E2E1g3c1 wrote it for the first review."""
    from .medlineplus_review import page_text

    return "\n\n\n".join(page_text(t) for t in sorted(topics, key=lambda t: t.title)).encode()


def package(out: Path, text: bytes, key_sha256: str = KEY_SHA256) -> dict[str, str]:
    """Each reviewer's folder: their sheet as drawn (checked against the key), their instructions and the source text,
    nothing else; every file read-only. Their SHA-256s, written beside the folders. Refuses to write over them."""
    from .medlineplus_measure import frozen

    key = json.loads(frozen(out / "evaluation_key_2026-12-19.json", key_sha256))
    sheets = {role: frozen(out / f"blinded_{role}_review_2026-12-19.csv", key["sheets"][f"blinded_{role}_review_2026-12-19.csv"])
              for role in ROLES}  # fmt: skip
    folder = out / "packages"
    if folder.exists():
        raise SystemExit(f"{folder} exists: the packages are frozen; nothing is written")
    sums = {}
    for role, (who, note) in ROLES.items():
        sheet = f"blinded_{role}_review_2026-12-19.csv"
        files = {sheet: sheets[role], SOURCE_TEXT: text,
                 "INSTRUCTIONS.md": INSTRUCTIONS.format(who=who, sheet=sheet, role=note).encode()}  # fmt: skip
        (folder / role).mkdir(parents=True)
        for name, data in files.items():
            (folder / role / name).write_bytes(data)
            (folder / role / name).chmod(0o444)
            sums[f"{role}/{name}"] = hashlib.sha256(data).hexdigest()
    (folder / "checksums.json").write_text(json.dumps(sums, indent=1, sort_keys=True), encoding="utf-8")
    (folder / "checksums.json").chmod(0o444)
    return sums


def make_packages() -> int:
    """The packages from the pinned MedlinePlus file, whose text must be the one the first review had."""
    from .medlineplus_evidence import read_topics
    from .medlineplus_measure import PINNED, FrozenFileChanged, frozen

    frozen(CACHE / PINNED["source_file"], PINNED["source_sha256"])
    text = searchable(read_topics(CACHE / PINNED["source_file"])[1])
    if hashlib.sha256(text).hexdigest() != SOURCE_TEXT_SHA256:
        raise FrozenFileChanged("the MedlinePlus text is not the one pinned: nothing is packaged")
    for name, sha in package(OUT, text).items():
        print(f"{name}: SHA-256 {sha}")
    print(f"written: {OUT / 'packages'} (read-only); nothing was sent and nothing was changed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
