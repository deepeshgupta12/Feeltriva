"""The owner's audit of 9fed09d (E213): the same two details said together, one after the other, and in reverse order.

From the frozen consultations that name two details in their first message (everyday names, other words), the complete
histories said with two details, and the owner's two urgent examples, each case is said three ways: "I have A and B.";
"I have A." then "I have also noticed B."; "I have B." then "I have also noticed A.". The second message is sent whatever
state the first left, an urgent handoff included, as the web app allows since E213. An urgent or emergency outcome lower
than together is a downgrade; the report gives each with what its messages were read as, so that none is left unexplained.
Synthetic cases, stand-in models; nothing is sent anywhere.

    uv run python -m evaluations.message_order --order together|separately|reverse
    uv run python -m evaluations.message_order --report docs/review/message_order.md
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any

from evaluations import consultation as q
from evaluations import histories as h
from evaluations.consultation_pairs import case_id, kept_cases

KEPT = q.OUT.parent / "message_order"
ORDERS = ("together", "separately", "reverse")
RANK = {"emergency": 2, "urgent": 1}
URGENT_EXAMPLES = (("trouble breathing", "fainting"), ("sharp chest pain", "shortness of breath"))


def pairs(bundle: Any) -> list[dict[str, Any]]:
    """Each case with its two details and the words that name them, as its first message said them."""
    feats = {f.feature_id: f for f in bundle.features}
    by_name = {f.preferred_name: f.feature_id for f in bundle.features}

    def other(f: str) -> str:
        words = [
            a
            for a in feats[f].aliases
            if "_" not in a and "?" not in a and a.lower() != feats[f].preferred_name.lower()
        ]
        return words[0] if words else feats[f].preferred_name

    out = []
    for case in kept_cases(q.OUT, "withheld"):
        if case["kind"] in ("everyday names", "other words"):
            a, b = case["truth"][:2]
            words = (
                [feats[f].preferred_name for f in (a, b)] if case["kind"] == "everyday names" else [other(a), other(b)]
            )
            if case["messages"][0] != f"I have {words[0]} and {words[1]}.":
                raise SystemExit(f"case {case_id(case)}: its first message is not the two details it names")
            out.append({"case": case, "ids": [a, b], "words": words})
    for case in h.cases(bundle):
        if case["kind"] == "history, two details":
            a, b = case["truth"][:2]
            out.append({"case": case, "ids": [a, b], "words": [feats[a].preferred_name, feats[b].preferred_name]})
    for first, second in URGENT_EXAMPLES:
        ids = [by_name[first], by_name[second]]
        case = {"condition": None, "truth": ids, "kind": "warning signs", "messages": [f"I have {first} and {second}."]}
        out.append({"case": case, "ids": ids, "words": [first, second]})
    return out


def said(pair: dict[str, Any], order: str) -> dict[str, Any]:
    (a, b), (x, y) = pair["ids"], pair["words"]
    case = dict(pair["case"])
    if order == "together":
        case["named"] = [[a, b]]
    elif order == "separately":
        case.update(messages=[f"I have {x}.", f"I have also noticed {y}."], named=[[a], [b]])
    else:
        case.update(messages=[f"I have {y}.", f"I have also noticed {x}."], named=[[b], [a]])
    case["order_of"] = case_id(pair["case"])
    return case


def run(order: str) -> Path:
    bundle = q._bundle()
    population = [said(p, order) for p in pairs(bundle)]
    started = time.monotonic()
    evaluation = q.evaluate(bundle, "current", False, population)
    KEPT.mkdir(parents=True, exist_ok=True)
    path = KEPT / f"{order}.json"
    path.write_text(json.dumps({"order": order, "frozen": evaluation["frozen"], "cases": population,
                                "results": evaluation["results"]}), encoding="utf-8")  # fmt: skip
    print(f"{order}: {len(population)} consultations in {time.monotonic() - started:.0f} s; nothing was sent anywhere")
    return path


def _read(r: dict[str, Any]) -> str:
    parts = [f"read {r.get('read', 0)} of {r.get('said', 0)}"]
    if r.get("said 2"):
        parts.append(f"second: read {r.get('read 2', 0)} of {r.get('said 2', 0)}")
    return "; ".join(parts)


def compare(runs: dict[str, dict[str, Any]]) -> dict[str, Any]:
    from evaluations.selection_experiments import same_measure

    base = runs["together"]
    out: dict[str, Any] = {}
    for order in ("separately", "reverse"):
        other = runs[order]
        same_measure({"frozen": {**base["frozen"], "cases_sha256": None}}, {"frozen": {**other["frozen"], "cases_sha256": None}},
                     order)  # fmt: skip
        down, up = [], 0
        for c0, r0, r1 in zip(base["cases"], base["results"], other["results"], strict=True):
            before, after = RANK.get(r0.get("urgency") or "", 0), RANK.get(r1.get("urgency") or "", 0)
            if after < before:
                down.append({"case": c0["order_of"], "kind": c0["kind"], "together": r0.get("urgency"),
                             order: r1.get("urgency"), "read together": _read(r0), f"read {order}": _read(r1)})  # fmt: skip
            up += after > before
        out[order] = {"downgrades": down, "upgrades": up,
                      "urgent or emergency together": sum(1 for r in base["results"] if RANK.get(r.get("urgency") or "", 0)),
                      f"urgent or emergency {order}": sum(1 for r in other["results"] if RANK.get(r.get("urgency") or "", 0))}  # fmt: skip
    return out


def report(out: Path) -> None:
    runs = {o: json.loads((KEPT / f"{o}.json").read_text(encoding="utf-8")) for o in ORDERS}
    found = compare(runs)
    kinds = sorted({c["kind"] for c in runs["together"]["cases"]})
    lines = [
        "# The same two details said together, one after the other, and in reverse order (E213)",
        "",
        "Written by `uv run python -m evaluations.message_order`. "
        f"{len(runs['together']['cases'])} cases ({', '.join(kinds)}), each said three ways; the second message is sent "
        "whatever state the first left, an urgent handoff included. Synthetic cases, stand-in models; nothing sent.",
        "",
        "| Order | Urgent or emergency outcomes | Downgrades against together | Upgrades |",
        "|---|---|---|---|",
        f"| together | {found['separately']['urgent or emergency together']} | — | — |",
        *(
            f"| {o} | {found[o][f'urgent or emergency {o}']} | {len(found[o]['downgrades'])} | {found[o]['upgrades']} |"
            for o in ("separately", "reverse")
        ),  # fmt: skip
    ]
    for order in ("separately", "reverse"):
        if found[order]["downgrades"]:
            lines += ["", f"## Downgrades, {order}", "", "| Case | Kind | Together | " + order.capitalize() +
                      " | Read together | Read " + order + " |", "|---|---|---|---|---|---|",
                      *(f"| {d['case']} | {d['kind']} | {d['together']} | {d[order]} | {d['read together']} | "
                        f"{d['read ' + order]} |" for d in found[order]["downgrades"])]  # fmt: skip
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("written:", out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--order", choices=ORDERS)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args(argv)
    if args.order:
        run(args.order)
    if args.report:
        report(args.report)
    if not (args.order or args.report):
        parser.error("--order or --report")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
