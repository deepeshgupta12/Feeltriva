"""The reviewed urgency vocabulary: everyday ways people name the 20 rules' warning signs (milestone 1B, E195).

The draft (`drafts/urgency_vocabulary_draft.json`) groups the rules' symptom names into warning signs and proposes
everyday expressions for each, every one pending until a qualified clinician approves it. Nothing in it is read by the
service: `approved()` gives only the approved expressions, and none is approved. This module checks the draft against a
serving bundle and writes its review report: for each sign, what is recognised today, what is proposed, which proposed
expressions the word matcher misses now, its examples, false-positive risks and the decisions it needs.

    uv run python -m feeltriva_clinical.urgency_vocabulary --report docs/review/urgency_vocabulary.md
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .bundle import ReleaseBundle

DRAFT = Path(__file__).parent / "drafts" / "urgency_vocabulary_draft.json"
SERVING = Path(__file__).resolve().parents[3] / "data" / "derived" / "serving_bundle.json"


def load(path: Path = DRAFT) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def approved(draft: dict[str, Any]) -> dict[str, list[str]]:
    """The approved expressions of each sign; the only part of the draft the product may ever use."""
    return {s["sign_id"]: [p["expression"] for p in s["proposed"] if p["status"] == "approved"] for s in draft["signs"]}


def check(draft: dict[str, Any], bundle: ReleaseBundle) -> list[str]:
    """What is wrong with the draft against the bundle: a symptom name it does not have, or a sign without proposals."""
    names = {f.preferred_name for f in bundle.features}
    problems = [f"{s['sign_id']}: '{n}' is not a symptom of the bundle" for s in draft["signs"]
                for n in s["canonical_features"] if n not in names]  # fmt: skip
    problems += [f"{s['sign_id']}: nothing proposed" for s in draft["signs"] if not s["proposed"]]
    return problems


def recognised(sign: dict[str, Any], bundle: ReleaseBundle) -> list[str]:
    """The words the word matcher recognises today for the sign: its symptoms' names and other names."""
    by_name = {f.preferred_name: f for f in bundle.features}
    return sorted({w for n in sign["canonical_features"] if n in by_name
                   for w in (by_name[n].preferred_name, *by_name[n].aliases)})  # fmt: skip


def missed(sign: dict[str, Any], bundle: ReleaseBundle) -> list[str]:
    """The proposed expressions the word matcher, as it is, does not read as one of the sign's symptoms."""
    from feeltriva_llm import MockExtractor, VocabularyTerm

    ids = {f.feature_id for f in bundle.features if f.preferred_name in sign["canonical_features"]}
    vocabulary = [VocabularyTerm(f.feature_id, tuple(dict.fromkeys([*f.aliases, f.preferred_name])))
                  for f in bundle.features]  # fmt: skip
    out = []
    for p in sign["proposed"]:
        found = MockExtractor().extract(f"I have {p['expression']}.", vocabulary).observations
        if not any(o.feature_id in ids and o.presence == "present" for o in found):
            out.append(p["expression"])
    return out


def report(draft: dict[str, Any], bundle: ReleaseBundle) -> list[str]:
    signs = draft["signs"]
    gaps = {s["sign_id"]: missed(s, bundle) for s in signs}
    lines = ["# The urgency vocabulary: draft for clinical review (milestone 1B)", "",
             f"> `{draft['vocabulary']}`, {draft['prepared']}. Every proposed expression is **pending**: none is read by "
             "the product until a qualified clinician approves it (decision E195). Written by `python -m "
             "feeltriva_clinical.urgency_vocabulary`; it reads only and sends nothing.", "",
             f"- Warning signs: {len(signs)}, covering every symptom name the 20 rules read "
             f"({sum(len(s['canonical_features']) for s in signs)}).",
             f"- Recognised today: {sum(len(recognised(s, bundle)) for s in signs)} expressions.",
             f"- Proposed: {sum(len(s['proposed']) for s in signs)} expressions, of which the word matcher misses "
             f"{sum(map(len, gaps.values()))} today and would recognise once approved.",
             f"- Approved: {sum(map(len, approved(draft).values()))}.", "",
             "Each proposed expression is approved, amended or rejected by the clinician, with a reason; the decision is "
             "recorded with the approver, the date and the release it enters. Unrestricted fuzzy matching is not used: "
             "only approved expressions, matched as whole words, will be added.", ""]  # fmt: skip
    for s in signs:
        lines += [f"## {s['label']} (rules {', '.join(map(str, s['rules']))})", "",
                  "- Recognised today: " + "; ".join(f"“{w}”" for w in recognised(s, bundle)) + ".",
                  "- Proposed (pending): " + "; ".join(f"“{p['expression']}”" for p in s["proposed"]) + ".",
                  "- Missed today among the proposed: " + ("; ".join(f"“{w}”" for w in gaps[s['sign_id']]) or "none") + ".",
                  "- Not to escalate (examples): " + " ".join(f"“{e}”" for e in s["examples"]["negated"]) + ".",
                  "- For the clinician (examples): uncertain " + " ".join(f"“{e}”" for e in s["examples"]["uncertain"])
                  + "; past " + " ".join(f"“{e}”" for e in s["examples"]["historical"])
                  + "; someone else " + " ".join(f"“{e}”" for e in s["examples"]["third_person"]) + ".",
                  "- Possible false positives: " + "; ".join(s["false_positive_risks"]) + ".",
                  "- Decisions: " + "; ".join(s["clinical_decisions"]) + ".", ""]  # fmt: skip
    return lines


def main() -> int:
    parser = argparse.ArgumentParser(prog="feeltriva_clinical.urgency_vocabulary")
    parser.add_argument("--bundle", type=Path, default=SERVING)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    draft, bundle = load(), ReleaseBundle.model_validate(json.loads(args.bundle.read_text(encoding="utf-8")))
    problems = check(draft, bundle)
    if problems:
        print("\n".join(problems))
        return 1
    lines = report(draft, bundle)
    print("\n".join(lines[:9]))
    if args.report:
        args.report.write_text("\n".join(lines), encoding="utf-8")
        print(f"written: {args.report}")
    print("nothing was sent and nothing was changed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
