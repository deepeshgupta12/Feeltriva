"""Milestone 4A (the owner's audit of 2026-12-24): how consistently the symptom concepts of the serving bundle are named,
asked, screened and linked. Reads the bundle only; sends nothing; changes nothing.

Concepts from several sources can be shown to a person in the same words, or in words that may mean the same. Each group
of such concepts is listed with what differs between them: which urgency rules name them, which questions ask about them,
how many conditions they are linked to, and which conditions are linked to more than one of them (a detail that could be
counted twice). Nothing is merged: whether two concepts are one is a reviewer's decision, entered through the reviewed merge
of items (`feature_merges`, M2.20), which keeps every identifier and its history.

    uv run python -m feeltriva_api.concept_audit --report docs/review/concept_consistency.md
"""

from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

from feeltriva_clinical import Facts, ReleaseBundle
from feeltriva_clinical.engine import next_question
from feeltriva_clinical.rules import referenced_features

from .alike import twins

BUNDLE = Path("data/derived/serving_bundle.json")
_STOP = {"a", "an", "the", "of", "in", "on", "my", "your", "being", "having", "feeling", "feel", "to", "with", "or", "and",
         "from", "inside", "this", "that", "do", "you", "have", "are", "is", "any", "linked", "symptom", "it"}  # fmt: skip
# Lexical aids for finding candidates to review only; never used to decide that two concepts are one.
_SAME_WORD = {"difficulty": "trouble", "problem": "trouble", "problems": "trouble", "stomach": "belly", "abdomen": "belly",
              "abdominal": "belly", "tummy": "belly", "shortness": "short", "breathlessness": "short breath",
              "bloated": "bloat", "bloating": "bloat", "swollen": "swell", "swelling": "swell"}  # fmt: skip


def shown(text: str) -> str:
    return re.sub(r"[\s_]+", " ", text).strip().lower()


def loose(text: str) -> frozenset[str]:
    words = re.sub(r"[^a-z ]+", " ", shown(text)).split()
    out = []
    for word in words:
        for part in _SAME_WORD.get(word, word).split():
            if part not in _STOP:
                out.append(re.sub(r"(ness|ing|ed|s)$", "", part) if len(part) > 4 else part)
    return frozenset(out)


def load_bundle(path: Path = BUNDLE) -> ReleaseBundle:
    return ReleaseBundle.model_validate(json.loads(path.read_text(encoding="utf-8")))


def audit(bundle: ReleaseBundle) -> dict[str, Any]:
    """The groups of concepts shown alike or possibly alike, and the measures of the bundle the owner asked for."""
    features = {f.feature_id: f for f in bundle.features}
    asked: dict[str, list[str]] = defaultdict(list)
    for q in bundle.questions:
        asked[q.feature_id].append(shown(q.wording))
    rules: dict[str, set[str]] = defaultdict(set)
    for r in bundle.rules:
        if r.action.type == "escalate":
            for f in referenced_features(r.condition_ast):
                rules[f].add(r.rule_id)
    linked: dict[str, set[str]] = defaultdict(set)
    for c in bundle.candidates:
        for f in referenced_features(c.condition_ast):
            linked[f].add(c.disease_id)

    relations: dict[tuple[str, str], set[str]] = defaultdict(set)

    def relate(key: Any, kind: str, ids: list[str]) -> None:
        for i, a in enumerate(ids):
            for b in ids[i + 1 :]:
                relations[tuple(sorted((a, b)))].add(kind)  # type: ignore[index]

    by_name, by_question, by_alias = defaultdict(list), defaultdict(list), defaultdict(list)
    for item in bundle.features:
        by_name[shown(item.preferred_name)].append(item.feature_id)
        for wording in set(asked.get(item.feature_id, [])):
            by_question[wording].append(item.feature_id)
        for alias in {shown(a) for a in item.aliases} | {shown(item.preferred_name)}:
            by_alias[alias].append(item.feature_id)
    for groups, kind in ((by_name, "same name"), (by_question, "same question"), (by_alias, "shared name or alias")):
        for key, ids in groups.items():
            ids = sorted(set(ids))
            if len(ids) > 1:
                relate(key, kind, ids)

    parent: dict[str, str] = {}

    def root(x: str) -> str:
        while parent.get(x, x) != x:
            x = parent[x]
        return x

    for a, b in relations:
        parent[root(a)] = root(b)
    members: dict[str, list[str]] = defaultdict(list)
    for fid in {x for pair in relations for x in pair}:
        members[root(fid)].append(fid)

    groups_out: list[dict[str, Any]] = []
    for ids in members.values():
        ids.sort()
        kinds = sorted({k for (a, b), ks in relations.items() if a in ids for k in ks})
        shared = defaultdict(set)
        for fid in ids:
            for disease in linked.get(fid, ()):
                shared[disease].add(fid)
        twice = sorted(d for d, fs in shared.items() if len(fs) > 1)
        groups_out.append({
            "kinds": kinds,
            "concepts": [{
                "feature_id": fid,
                "name": features[fid].preferred_name,
                "aliases": list(features[fid].aliases)[:4],
                "questions": sorted(set(asked.get(fid, []))),
                "rules": sorted(rules.get(fid, ())),
                "conditions": len(linked.get(fid, ())),
            } for fid in ids],
            "conditions_linked_to_more_than_one": len(twice),
            "differ_in_urgency": len({frozenset(rules.get(fid, ())) for fid in ids}) > 1,
        })  # fmt: skip
    order = {"same name": 0, "same question": 1, "shared name or alias": 2}
    groups_out.sort(key=lambda g: (min(order[k] for k in g["kinds"]), -len(g["concepts"]), g["concepts"][0]["name"]))

    wordings = [shown(q.wording) for q in bundle.questions]
    repeated = {w for w in wordings if wordings.count(w) > 1}
    detailed = [q for q in bundle.questions if q.applicability is not None]
    return {
        "concepts": len(bundle.features),
        "questions": len(bundle.questions),
        "unique_wordings": len(set(wordings)),
        "repeated_wordings": len(repeated),
        "questions_in_repetitions": sum(1 for w in wordings if w in repeated),
        "detailed_questions": len(detailed),
        "detailed_triggers": sorted({f for q in detailed for f in referenced_features(q.applicability or {})}),
        "groups": groups_out,
        "possibly_alike": possibly_alike(bundle, {x for pair in relations for x in pair}, rules, linked),
        "twins": twins(bundle),
    }


# A word that says little on its own: a wording made of it alone is not compared.
_GENERIC = {"pain", "ache", "trouble", "sore", "hurt", "short", "feel", "problem", "swell", "weak"}


def possibly_alike(bundle: ReleaseBundle, grouped: set[str], rules: dict[str, set[str]],
                   linked: dict[str, set[str]]) -> list[dict[str, Any]]:  # fmt: skip
    """Pairs of concepts whose words may mean the same: the words of one wording all within another's, the shorter not
    made of a generic word alone. Pairs, never chained into groups: "pain" is in too many. For a reviewer only."""
    words: dict[str, set[frozenset[str]]] = defaultdict(set)
    for f in bundle.features:
        for text in {f.preferred_name, *f.aliases}:
            if loose(text):
                words[f.feature_id].add(loose(text))
    ids = sorted(words)
    out = []
    for i, a in enumerate(ids):
        for b in ids[i + 1 :]:
            if any(x <= y or y <= x for x in words[a] for y in words[b]
                   if min(x, y, key=len) - _GENERIC):  # fmt: skip
                shared = linked.get(a, set()) & linked.get(b, set())
                out.append({"a": a, "b": b, "differ_in_urgency": rules.get(a, set()) != rules.get(b, set()),
                            "conditions_linked_to_both": len(shared)})  # fmt: skip
    return out


# Milestone 4C: what a question asks about, read from its wording (an aid to count coverage, never a clinical label).
DIMENSIONS = {
    "onset and duration": r"how long|since when|when did|start|began|begin|how many (days|weeks|hours)",
    "severity": r"how (strong|bad|severe|intense)|scale of|severity|intensity",
    "progression": r"getting (worse|better)|worse over|changed|progress|increas|decreas",
    "location and radiation": r"\bwhere\b|spread|radiat|which part",
    "frequency and recurrence": r"how often|come and go|recur|episodes|frequen|several times|again",
    "aggravating and relieving factors": r"worse when|makes it worse|better when|reliev|eases|triggered|after (eating|exercise)",
    "history and context": r"have you ever|in the past|history|diagnosed|been treated|family member|recently",
}


def follow_up_coverage(bundle: ReleaseBundle) -> dict[str, Any]:
    """How many questions ask about each dimension of a complaint, how many of them follow a detail (and which), and the
    details that open the detailed questions without ever being asked or read."""
    out: dict[str, Any] = {}
    for dimension, pattern in DIMENSIONS.items():
        matching = [q for q in bundle.questions if re.search(pattern, q.wording, re.I)]
        out[dimension] = {"questions": len(matching),
                          "after a detail": sum(1 for q in matching if q.applicability is not None)}  # fmt: skip
    yes_no = [q for q in bundle.questions if q.answer_schema.get("type") == "yes_no_unsure"]
    out["associated symptoms (yes or no)"] = {"questions": len(yes_no), "after a detail": 0}
    asked = {q.feature_id for q in bundle.questions}
    gates = sorted({f for q in bundle.questions if q.applicability for f in referenced_features(q.applicability)})
    gate_rows = []
    for gate in gates:
        item = bundle.feature(gate)
        opened = [
            q.wording for q in bundle.questions if q.applicability and gate in referenced_features(q.applicability)
        ]
        gate_rows.append({"feature_id": gate, "name": item.preferred_name if item else gate,
                          "source_words": list(item.aliases)[:1] if item else [], "asked_by_a_question": gate in asked,
                          "opens": opened})  # fmt: skip
    return {"dimensions": out, "gates": gate_rows}


GATE_WORDS = {
    "feat_1d99742c1fc17ab4": r"\b(pain|painful|ache|aches|aching|hurts?|cramps?|soreness)\b|headache|toothache",
    "feat_1bcfa783297685f4": r"\b(rash|skin|itch\w*|lesions?|blisters?|spots?|redness|hives|sores?)\b",
    "feat_25ce4696ce9e0533": r"\b(swell\w*|swollen|puffy)\b",
}


def gate_proposals(bundle: ReleaseBundle) -> dict[str, Any]:
    """Milestone 4C (the owner's audit of 2026-12-24): for each detail that opens the detailed questions (pain, skin, swelling),
    the concepts a person may report whose names say the same kind of thing, proposed as reviewed mappings that would open
    those questions. All pending; nothing reads this file; a reviewer approves, amends or rejects each."""
    out = []
    for gate, pattern in GATE_WORDS.items():
        item = bundle.feature(gate)
        found = [{"feature_id": f.feature_id, "name": f.preferred_name, "status": "pending"} for f in bundle.features
                 if f.feature_id != gate and f.kind in ("symptom", "sign") and re.search(pattern, f.preferred_name, re.I)]  # fmt: skip
        out.append({"gate": gate, "gate_name": item.preferred_name if item else gate,
                    "opens": [q.wording for q in bundle.questions if q.applicability and gate in referenced_features(q.applicability)],
                    "proposed_triggers": found})  # fmt: skip
    return {"version": "detail-gates-draft-1", "status": "pending review (U19)", "decision": "E203", "gates": out}


BLOATING = ["feat_0badc2a131b279a2", "feat_561de3c6e9df45ef", "feat_8600ff50d9ff7af0", "feat_eaba6d9eacc773a6"]
BURNING = "feat_1184dd7c10c2f75a"  # burning pain in the belly


def bloating_replay(bundle: ReleaseBundle) -> list[dict[str, Any]]:
    """The owner's replay: burning belly pain with each bloating concept, then with two of them."""
    names = {f.feature_id: f.preferred_name for f in bundle.features}
    out = []
    for chosen in [[b] for b in BLOATING] + [["feat_8600ff50d9ff7af0", "feat_eaba6d9eacc773a6"]]:
        facts = Facts(dict.fromkeys([BURNING, *chosen], "present"), {})
        question = next_question(bundle, facts, 0)
        linked = sum(1 for c in bundle.candidates for b in chosen if b in referenced_features(c.condition_ast))
        out.append({
            "bloating": " + ".join(names.get(b, b) for b in chosen),
            "linked_conditions": linked,
            "first_question": question.wording if question else "none: the questioning stops",
        })  # fmt: skip
    return out


def report(bundle: ReleaseBundle) -> str:
    found = audit(bundle)
    names = {f.feature_id: f.preferred_name for f in bundle.features}
    alike_groups = found["groups"]
    possible = found["possibly_alike"]
    replay = bloating_replay(bundle)
    lines = [
        "# Symptom concepts: consistency of names, questions, urgency and links (milestone 4A)",
        "",
        "> Written by `uv run python -m feeltriva_api.concept_audit` from the serving bundle (the owner's audit of 2026-12-24,",
        "> decision E200). It changes nothing and sends nothing. **Nothing is merged**: whether two concepts are one is a",
        "> reviewer's decision, entered through the reviewed merge of items (M2.20), which keeps every identifier and its",
        "> history. Only the twins of urgency signs below are screened alike, because they are shown in the same words.",
        "",
        "## The bundle",
        "",
        "| Measure | Count |",
        "|---|---|",
        f"| Symptom and other concepts | {found['concepts']} |",
        f"| Follow-up questions | {found['questions']} |",
        f"| Distinct wordings of those questions | {found['unique_wordings']} |",
        f"| Wordings asked of more than one concept | {found['repeated_wordings']} ({found['questions_in_repetitions']} questions) |",
        f"| Detailed questions (asked after another detail) | {found['detailed_questions']}, opened by "
        f"{len(found['detailed_triggers'])} details: {', '.join(names.get(f, f) for f in found['detailed_triggers'])} |",
        f"| Groups shown alike (same name, same question or a shared name) | {len(alike_groups)} |",
        f"| Pairs possibly alike (words that may mean the same) | {len(possible)}, of which "
        f"{sum(p['differ_in_urgency'] for p in possible)} differ in urgency coverage and "
        f"{sum(1 for p in possible if p['conditions_linked_to_both'])} share linked conditions |",
        f"| Groups whose concepts differ in urgency coverage | {sum(g['differ_in_urgency'] for g in found['groups'])} |",
        f"| Groups with conditions linked to more than one of their concepts | "
        f"{sum(1 for g in found['groups'] if g['conditions_linked_to_more_than_one'])} |",
        "",
        "## Urgency signs with a twin shown in the same words (screened alike since E200)",
        "",
        "| Sign an urgency rule names | Twin no rule named | Shown as |",
        "|---|---|---|",
    ]
    for sign, found_twins in found["twins"].items():
        for twin in found_twins:
            lines.append(f"| `{sign}` | `{twin}` | {names.get(sign, sign)} |")
    lines += [
        "",
        "## The bloating case (the owner's replay)",
        "",
        "Burning belly pain with each bloating concept, through the question engine as it is:",
        "",
        "| Bloating concept | Conditions linked | First question |",
        "|---|---|---|",
        *(f"| {r['bloating']} | {r['linked_conditions']} | {r['first_question']} |" for r in replay),
        "",
        (
            f'With two bloating concepts the first question is now "{replay[-1]["first_question"]}": before milestone 4B the'
            ' leading conditions counted three matching details and the questioning stopped at once. "bloating" and "a'
            ' bloated belly" are not shown alike (different names and questions), so they are still two details; whether they'
            " are one concept is a reviewer's decision (they are in the review list below)."
            if not replay[-1]["first_question"].startswith("none")
            else "With two bloating concepts the leading conditions count three matching details and the questioning stops at once:"
            " a double count, until a reviewer decides whether the concepts are one (they are in the review list below)."
        ),
        "",
    ]

    def table(groups: list[dict[str, Any]], title: str) -> None:
        nonlocal lines
        lines += [f"## {title}", "",
                  "| Group | Concept | Name | Questions | Urgency rules | Conditions | Linked to more than one |",
                  "|---|---|---|---|---|---|---|"]  # fmt: skip
        for n, g in enumerate(groups, 1):
            for c in g["concepts"]:
                lines.append(
                    f"| {n} ({', '.join(g['kinds'])}) | `{c['feature_id']}` | {c['name']} | "
                    f"{'; '.join(c['questions']) or '—'} | {', '.join(c['rules']) or '—'} | {c['conditions']} | "
                    f"{g['conditions_linked_to_more_than_one']} |"
                )
        lines.append("")

    table(alike_groups, "Concepts shown alike (for the reviewer: merge, keep apart, or link)")
    lines += ["## Concepts possibly alike (for the reviewer; words only, no meaning decided)", "",
              "Those that differ in urgency coverage first, then those sharing linked conditions.", "",
              "| Concept | Name | Other concept | Name | Differ in urgency | Conditions linked to both |",
              "|---|---|---|---|---|---|"]  # fmt: skip
    for p in sorted(
        possible, key=lambda p: (not p["differ_in_urgency"], -p["conditions_linked_to_both"], names[p["a"]])
    ):
        lines.append(f"| `{p['a']}` | {names[p['a']]} | `{p['b']}` | {names[p['b']]} | "
                     f"{'yes' if p['differ_in_urgency'] else 'no'} | {p['conditions_linked_to_both']} |")  # fmt: skip
    lines.append("")
    lines += [
        "## Contextual follow-ups: coverage (milestone 4C)",
        "",
        "Counted from the wording of the 658 questions (an aid to see coverage; nothing is labelled clinically):",
        "",
        "| What the question asks about | Questions | Of them asked after a detail |",
        "|---|---|---|",
        *(
            f"| {k} | {v['questions']} | {v['after a detail']} |"
            for k, v in follow_up_coverage(bundle)["dimensions"].items()
        ),
        "",
        "The detailed questions are opened by these details, none of which any question asks; the reader produces them only",
        "if a person says the source's whole sentence. So the questions they open are never reached:",
        "",
        "| Detail that opens them | In the source's words | Asked by a question | Opens |",
        "|---|---|---|---|",
        *(
            f"| {g['name']} | {'; '.join(g['source_words'])} | {'yes' if g['asked_by_a_question'] else 'no'} | "
            f"{'; '.join(g['opens'])} |"
            for g in follow_up_coverage(bundle)["gates"]
        ),
        "",
        "**Proposed for review, not activated:** (a) ask each of these details with a yes-or-no question in the source's own",
        "words (the sentence above), or (b) a reviewed mapping by which a pain, skin or swelling detail the person reports",
        "opens the questions that follow it. Either adds to what the person is asked, so a reviewer decides. Missing",
        "dimensions (onset, severity, progression and frequency for most symptoms) need new questions from an authoritative",
        "source; none is added without the owner's approval of the source and a clinician's review of the questions.",
        "",
        "## What the reviewer decides",
        "",
        "For each group: whether its concepts are one (merged through the reviewed merge of items, the identifiers and history",
        "kept), related but different (kept apart), or different. Until then the product screens the twins of urgency signs",
        "alike (E200), asks a question worded exactly alike once and counts concepts shown alike once (E201); it counts",
        "nothing as one that is only possibly alike.",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--bundle", type=Path, default=BUNDLE)
    parser.add_argument("--report", type=Path)
    parser.add_argument(
        "--gate-proposals", type=Path, help="write the draft mappings that would open the detailed questions"
    )
    args = parser.parse_args(argv)
    bundle = load_bundle(args.bundle)
    found = audit(bundle)
    print(json.dumps({k: v for k, v in found.items() if k not in ("groups", "twins")}, indent=1))
    print("groups:", len(found["groups"]), "twins of urgency signs:", sum(len(v) for v in found["twins"].values()))
    if args.report:
        args.report.write_text(report(bundle), encoding="utf-8")
        print("written:", args.report)
    if args.gate_proposals:
        drafted = gate_proposals(bundle)
        args.gate_proposals.write_text(json.dumps(drafted, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print("written:", args.gate_proposals, {g["gate_name"]: len(g["proposed_triggers"]) for g in drafted["gates"]})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
