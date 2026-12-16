"""M4.6: model cards, charts, learning curves and the promotion decision.

    uv run python -m feeltriva_training.cards --views data/derived/m4_3/<manifest>

- A card for **every** trained model of M4.4 (`docs/model_cards/<source>--<model>--<reading>.md`): its data, settings,
  features, validation measures, and for each source's chosen model what M4.5 measured on calibration and test.
- Charts for each chosen model, drawn as SVG from the numbers of the reports: reliability, risk and coverage, the
  most frequent confusions, and a learning curve (the model fitted again on 10, 25, 50 and 100 % of the training
  groups, measured on validation).
- The promotion decision (`promotion`): a model is a candidate only if it beats the simpler model on the test
  partition (95 % intervals apart), was tested on independent data, and safety measures exist for it; without the
  comparison with the simpler model, no decision is made at all. Otherwise it is not a candidate, with the reasons.

The failure sample of M4.5 stays outside Git (it holds case rows) and has not been reviewed by a person; the cards
say so. Cards and charts hold measures only, no case. No score is shown to anyone as a probability of a disease.
"""

from __future__ import annotations

import argparse
import json
import sys
from html import escape
from pathlib import Path
from typing import Any

import numpy as np

from . import train
from .features import load_source

REPOSITORY = Path(__file__).resolve().parents[3]
CARDS = REPOSITORY / "docs" / "model_cards"
UNAVAILABLE = "unavailable"
FOOTER = "Feeltriva · M4 · measures only, no case · not a clinical result"
FRACTIONS = (0.1, 0.25, 0.5, 1.0)


class PromotionRefused(ValueError):
    """No promotion decision can be made: the comparison with the simpler model is missing."""


def promotion(report: dict[str, Any]) -> dict[str, Any]:
    test = report.get("test") or {}
    intervals = test.get("intervals_95") or {}
    if "chosen" not in test or "most_common_label" not in test or "most_common_label_top1" not in intervals:
        raise PromotionRefused("no decision without the comparison with the simpler model on the same test cases")
    reasons = []
    beats = intervals["top1"]["low"] > intervals["most_common_label_top1"]["high"]
    if not beats:
        reasons.append("it does not beat always naming the most common label on the test cases (intervals overlap)")
    if report.get("external_population", {}).get("value") == UNAVAILABLE:
        reasons.append("it was not tested on independent data: the owner's case set is not supplied (E35)")
    if report.get("urgency", {}).get("value") == UNAVAILABLE:
        reasons.append("no safety measure exists for it: the data hold no urgency labels")
    if report.get("source") == "archive 15":
        reasons.append("its cases are simulated (E55): a result on them is not a result on people")
    if report.get("source") == "archive 11":
        reasons.append(
            "how its labels were assigned is not known, and they do not sit where the same condition names sit in "
            "archives 12 and 16 (M4.2): what it learned may not be those conditions (E154)"
        )
    return {
        "candidate": not reasons,
        "beats_the_simpler_model_on_test": beats,
        "reasons_it_is_not": reasons,
        "decision": "candidate" if not reasons else "not a candidate",
    }


# ---- charts --------------------------------------------------------------------------------------------------
def _svg(width: int, height: int, body: list[str], title: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
        f'font-family="sans-serif" font-size="12"><title>{escape(title)}</title>'
        f'<rect width="{width}" height="{height}" fill="white"/>'
        f'<text x="10" y="18" font-size="14" font-weight="bold">{escape(title)}</text>'
        + "".join(body)
        + f'<text x="{width - 8}" y="{height - 6}" font-size="10" fill="#777" text-anchor="end">{escape(FOOTER)}</text>'
        + "</svg>\n"
    )


def line_chart(series: dict[str, list[tuple[float, float]]], title: str, x_label: str, y_label: str) -> str:
    """Lines on axes from 0 to 1 (x may run to its largest value)."""
    w, h, left, top, right, bottom = 520, 350, 60, 40, 150, 70
    xs = [x for points in series.values() for x, _ in points] or [1.0]
    x_max = max(1.0, max(xs))
    pw, ph = w - left - right, h - top - bottom

    def at(x: float, y: float) -> tuple[float, float]:
        return left + pw * x / x_max, top + ph * (1 - y)

    body = [f'<rect x="{left}" y="{top}" width="{pw}" height="{ph}" fill="none" stroke="#999"/>']
    for k in range(6):
        y = k / 5
        _, py = at(0, y)
        body.append(f'<text x="{left - 8}" y="{py + 4}" text-anchor="end">{y:.1f}</text>')
        body.append(f'<line x1="{left}" y1="{py}" x2="{left + pw}" y2="{py}" stroke="#eee"/>')
    for k in range(5):
        x = x_max * k / 4
        px, _ = at(x, 0)
        tick = f"{x / 1000:.0f}k" if x_max >= 1000 else f"{x:.2g}"
        body.append(f'<text x="{px}" y="{top + ph + 16}" text-anchor="middle">{tick}</text>')
    body.append(f'<text x="{left + pw / 2}" y="{top + ph + 36}" text-anchor="middle">{escape(x_label)}</text>')
    body.append(
        f'<text x="14" y="{top + ph / 2}" transform="rotate(-90 14 {top + ph / 2})" text-anchor="middle">'
        f"{escape(y_label)}</text>"
    )
    colours = ["#1b6e8f", "#c45a1a", "#4c8c2b", "#7a4b9c"]
    for n, (name, points) in enumerate(series.items()):
        colour = colours[n % len(colours)]
        path = " ".join(f"{px:.1f},{py:.1f}" for px, py in (at(x, y) for x, y in points))
        body.append(f'<polyline points="{path}" fill="none" stroke="{colour}" stroke-width="2"/>')
        for px, py in (at(x, y) for x, y in points):
            body.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3" fill="{colour}"/>')
        body.append(f'<text x="{left + pw + 10}" y="{top + 16 + 18 * n}" fill="{colour}">{escape(name)}</text>')
    return _svg(w, h, body, title)


def bar_chart(rows: list[tuple[str, float]], title: str) -> str:
    """Horizontal bars, longest first (the most frequent confusions)."""
    w, row_h, left = 720, 20, 420
    h = 40 + row_h * max(1, len(rows)) + 10
    top_value = max([v for _, v in rows] or [1.0])
    body = []
    for n, (name, value) in enumerate(rows):
        y = 34 + n * row_h
        width = (w - left - 60) * value / top_value
        body.append(f'<text x="{left - 6}" y="{y + 13}" text-anchor="end">{escape(name[:70])}</text>')
        body.append(f'<rect x="{left}" y="{y + 2}" width="{width:.1f}" height="{row_h - 6}" fill="#1b6e8f"/>')
        body.append(f'<text x="{left + width + 4:.1f}" y="{y + 13}">{value:g}</text>')
    return _svg(w, h, body, title)


# ---- learning curve ------------------------------------------------------------------------------------------
def learning_curve(
    views: Path, record: dict[str, Any], seed: int = 42, cache: Path | None = None
) -> list[dict[str, Any]]:
    """The chosen model fitted again on growing parts of the training groups; validation top-1 for each. The point at
    100 % is the run itself (same rows, settings and seed; repeats of a run give the same metrics, M4.4), so it is
    taken from the run record and not fitted again. Each point is saved to `cache` as soon as it is known, so that an
    interrupted run goes on where it stopped."""
    import pyarrow.parquet as pq

    points: list[dict[str, Any]] = json.loads(cache.read_text()) if cache is not None and cache.exists() else []
    done = {p["share_of_training_groups"] for p in points}
    data = None
    for fraction in FRACTIONS:
        if fraction in done:
            continue
        if fraction == 1.0:
            points.append(
                {
                    "share_of_training_groups": 1.0,
                    "training_cases": record["training_cases"],
                    "validation_top1": record["validation"]["top1_accuracy"],
                    "from": "the run itself",
                }
            )
        else:
            if data is None:
                data = load_source(views, record["source"])
                groups = pq.read_table(
                    views / "model_cases.parquet",
                    columns=["case_id", "group"],
                    filters=[("source", "=", record["source"]), ("partition", "=", "train")],
                ).to_pydict()
                group_of = dict(zip(groups["case_id"], groups["group"], strict=True))
                train_rows = data.rows("train")
                keys = sorted({group_of[data.case_ids[i]] for i in train_rows})
                order = np.random.default_rng(seed).permutation(len(keys))
                rank = {key: int(order[n]) for n, key in enumerate(keys)}
            limit = int(round(fraction * len(keys)))
            rows = [i for i in train_rows if rank[group_of[data.case_ids[i]]] < limit]
            result = train.train_one(
                data, record["model"], seed, record["missing"], train_rows=rows, settings=record["settings"]
            )
            points.append(
                {
                    "share_of_training_groups": fraction,
                    "training_cases": len(rows),
                    "validation_top1": result["validation"]["top1_accuracy"],
                }
            )
        points.sort(key=lambda p: p["share_of_training_groups"])
        if cache is not None:
            cache.write_text(json.dumps(points, indent=2) + "\n")
    return points


# ---- cards ---------------------------------------------------------------------------------------------------
def card_stem(record: dict[str, Any]) -> str:
    """A card's file name: source, model, reading of missing cells, and for logistic regression its C and, when it
    is not the default, its iteration limit, so that runs with other settings never overwrite each other's card."""
    stem = f"{record['source'].replace(' ', '-')}--{record['model']}--{record['missing'].replace(' ', '-')}"
    settings = record["settings"]
    if record["model"] == "logistic_regression":
        stem += f"--C{settings['C']:g}"
        if settings.get("max_iter") != train.SETTINGS["logistic_regression"]["max_iter"]:
            stem += f"--iter{settings['max_iter']}"
    return stem


def _pct(value: Any) -> str:
    return f"{100 * value:.2f} %" if isinstance(value, (int, float)) else str(value)


def model_card(
    record: dict[str, Any],
    report: dict[str, Any] | None,
    decision: dict[str, Any] | None,
    curve: list[dict[str, Any]] | None,
    charts: list[str],
) -> str:
    v, f = record["validation"], record["features"]
    lines = [
        f"# Model card: {record['source']}, {record['model'].replace('_', ' ')} ({record['missing']})",
        "",
        "Written by `python -m feeltriva_training.cards` from the run record of M4.4 and the report of M4.5. Not a "
        "clinical result. No score of this model is shown to anyone as a probability of a disease.",
        "",
        f"- **Run:** `{record['run_id']}`, seed {record['seed']}, data hash `{record['data_hash'][:16]}`",
        f"- **Settings:** `{json.dumps(record['settings'])}`",
        f"- **Libraries:** {', '.join(f'{k} {val}' for k, val in record['versions'].items())}",
        f"- **Features:** {f['columns']} columns ({f['items']} items, {f['answer_columns']} answer columns"
        f"{', age' if f['age'] else ''}{', ' + '/'.join(f['demographic_values']) if f['demographic_values'] else ''});"
        f" missing cells read {f['missing']}; {f['labels']} labels; learned from {f['fitted_on_training_rows']} training"
        " cases only",
        f"- **Trained on** {record['training_cases']} cases, **measured on** {record['validation_cases']} validation "
        f"cases, in {record['seconds']} s",
        "",
        "| Validation | Value |",
        "|---|---|",
        f"| first choice right | {_pct(v['top1_accuracy'])} |",
        f"| right among the first three | {_pct(v.get('top3_accuracy', UNAVAILABLE))} |",
        f"| macro F1 | {v['macro_f1']:.4f} |",
        f"| balanced accuracy | {v['balanced_accuracy']:.4f} |"
        if isinstance(v["balanced_accuracy"], float)
        else f"| balanced accuracy | {v['balanced_accuracy']} |",
        f"| log loss (labels seen in training) | {v.get('log_loss_on_seen_labels', UNAVAILABLE)} |",
        "",
    ]
    if report is None:
        lines.append("Not this source's chosen model, so not calibrated or tested (M4.5 tests the chosen model only).")
        return "\n".join(lines) + "\n"
    t = report["test"]
    c, b, i = t["chosen"], t["most_common_label"], t["intervals_95"]
    lines += [
        "## Chosen for its source, then calibrated and tested once (M4.5)",
        "",
        f"Chosen on validation top-1. Calibration partition ({report['calibration']['cases']} cases): temperature "
        f"{report['calibration'].get('temperature')}. Frozen before the test partition was read: "
        f"`{json.dumps(report['frozen_before_test'])}`.",
        "",
        "| Test | This model | Always the most common label |",
        "|---|---|---|",
        f"| first choice right | {_pct(c['top1'])} ({_pct(i['top1']['low'])} to {_pct(i['top1']['high'])}) | "
        f"{_pct(b['top1'])} ({_pct(i['most_common_label_top1']['low'])} to {_pct(i['most_common_label_top1']['high'])}) |",
        f"| right among the first three / five | {_pct(c['top3'])} / {_pct(c['top5'])} | — |",
        f"| macro F1 | {c['macro_f1']:.4f} | {b['macro_f1']:.4f} |",
        f"| rare labels right | {_pct(c['rare_label_recall'].get('value'))} | {_pct(b['rare_label_recall'].get('value'))} |",
        f"| Brier score / log loss | {c['brier']} / {c['log_loss']} | — |",
        f"| expected calibration error | {c['expected_calibration_error']} | — |",
        "",
        f"Test cases: {c['cases']}; 95 % intervals by resampling whole groups ({i['top1']['groups']} groups).",
        "",
    ]
    if "abstention_at_frozen_threshold" in t:
        a = t["abstention_at_frozen_threshold"]
        lines.append(
            f"Abstaining below the frozen top score: answers {_pct(a['share_answered'])} of the test cases, "
            f"right for {_pct(a['first_choice_right_when_answered'])} of those."
        )
    m = t["missingness"]
    lines.append(
        f"Missingness ({m['cases']} test cases): right {_pct(m['none_hidden'])} with nothing hidden, "
        + ", ".join(
            f"{_pct(val)} with {int(float(k) * 100)} % of the known cells hidden"
            for k, val in m["known_cells_hidden"].items()
        )
        + "."
    )
    if isinstance(t["slices"], dict):
        lines += ["", "| Slice | Test cases | First choice right |", "|---|---|---|"]
        lines += [
            f"| {name} | {s['cases']} | {_pct(s['top1'])}{' (inconclusive: few cases)' if s.get('inconclusive') else ''} |"
            for name, s in t["slices"].items()
        ]
    else:
        lines.append("Slices by sex and age: unavailable (the source records neither).")
    lines += [
        "",
        "Not measurable here: "
        + "; ".join(
            f"{name.replace('_', ' ')}: {report[name]['why']}"
            for name in ("leave_one_source_out", "urgency", "external_population")
        ),
    ]
    if "contaminated_published_test" in report:
        k = report["contaminated_published_test"]
        lines.append(
            f"Archive 15's published test cases whose profile is in training ({k['cases']}): right "
            f"{_pct(k['top1'])}, reported apart; contaminated, not a test result."
        )
    fs = t["failure_sample"]
    lines += [
        "",
        f"Failure sample: {fs['cases']} of the {fs['of_wrong']} wrongly named test cases, written outside Git "
        "for a person to review; **not yet reviewed by a person**.",
    ]
    if curve:
        lines += [
            "",
            "Learning curve (validation top-1): "
            + ", ".join(f"{_pct(p['validation_top1'])} with {p['training_cases']} cases" for p in curve)
            + ".",
        ]
    if decision is not None:
        lines += ["", f"## Promotion decision: {decision['decision']}", ""]
        lines += [f"- {reason}" for reason in decision["reasons_it_is_not"]] or ["- every condition holds"]
    if charts:
        lines += ["", *[f"![{name}]({name})" for name in charts]]
    return "\n".join(lines) + "\n"


def write_cards(
    views: Path, runs: Path, reports: Path, out: Path, curves: bool = True, served: dict[str, str] | None = None
) -> list[dict[str, Any]]:
    out.mkdir(parents=True, exist_ok=True)
    records = [json.loads(p.read_text()) for p in sorted((runs / "runs").glob("*.json"))]
    decisions = []
    for record in records:
        stem = card_stem(record)
        report_path = reports / f"report-{record['source'].replace(' ', '-')}.json"
        report = json.loads(report_path.read_text()) if report_path.exists() else None
        if report is not None and report["run_id"] != record["run_id"]:
            report = None
        decision = promotion(report) if report is not None else None
        charts, curve = [], None
        if report is not None:
            t = report["test"]
            if "reliability" in t:
                (out / f"{stem}--reliability.svg").write_text(
                    line_chart(
                        {
                            "this model": [(r["mean_top_score"], r["first_choice_right"]) for r in t["reliability"]],
                            "perfectly calibrated": [(0.0, 0.0), (1.0, 1.0)],
                        },
                        f"Reliability on test, {record['source']}",
                        "top score (not a probability)",
                        "first choice right",
                    )
                )
                (out / f"{stem}--risk-coverage.svg").write_text(
                    line_chart(
                        {"this model": [(r["coverage"], r["first_choice_right"]) for r in t["risk_coverage"]]},
                        f"Risk and coverage on test, {record['source']}",
                        "share of cases answered",
                        "first choice right",
                    )
                )
                charts += [f"{stem}--reliability.svg", f"{stem}--risk-coverage.svg"]
            (out / f"{stem}--confusions.svg").write_text(
                bar_chart(
                    [(f"{c['right']} named as {c['named']}", c["cases"]) for c in t["confusions"]],
                    f"Most frequent confusions on test, {record['source']}",
                )
            )
            charts.append(f"{stem}--confusions.svg")
            if curves:
                # Kept beside the reports, so that writing the cards again does not fit the models again.
                curve = learning_curve(views, record, cache=reports / f"learning-curve-{record['run_id']}.json")
                (out / f"{stem}--learning-curve.svg").write_text(
                    line_chart(
                        {"validation": [(p["training_cases"], p["validation_top1"]) for p in curve]},
                        f"Learning curve, {record['source']}",
                        "training cases",
                        "first choice right",
                    )
                )
                charts.append(f"{stem}--learning-curve.svg")
            decisions.append({"source": record["source"], "model": record["model"], **(decision or {})})
        text = model_card(record, report, decision, curve, charts)
        decided = (SERVED_FOR_ORDERING if served is None else served).get(record["run_id"])
        if decided is not None:
            text += served_note(decided, runs / f"few-details-{record['run_id']}.json")
        (out / f"{stem}.md").write_text(text)
    return decisions


def main() -> int:
    parser = argparse.ArgumentParser(prog="feeltriva_training.cards")
    parser.add_argument("--views", type=Path, required=True)
    parser.add_argument("--runs", type=Path, default=REPOSITORY / "data" / "derived" / "m4_4")
    parser.add_argument("--reports", type=Path, default=REPOSITORY / "data" / "derived" / "m4_5")
    parser.add_argument("--output", type=Path, default=CARDS)
    parser.add_argument("--no-learning-curves", action="store_true")
    args = parser.parse_args()
    for d in write_cards(args.views, args.runs, args.reports, args.output, curves=not args.no_learning_curves):
        print(
            f"{d['source']} {d['model']}: {d['decision']}"
            + (f" ({'; '.join(d['reasons_it_is_not'])})" if d["reasons_it_is_not"] else "")
        )
    return 0


# E2E1f3c1 (E171): the run the owner chose to serve to order possible explanations only, with the decision that says so.
SERVED_FOR_ORDERING: dict[str, str] = {"2f49a2a9e1d75fad": "E171"}  # archive 15, trees, unknown cells unknown


def served_note(decision: str, few: Path) -> str:
    """What the card of a served model says of its use, and how it does with few details known."""
    lines = [
        "",
        f"## Served to order possible explanations only ({decision})",
        "",
        "The owner chose to serve this model in the assessment service. It orders only the conditions it knows among "
        "possible explanations that match the same number of a person's details, within the places they already hold. "
        "No score of it is shown to anyone; a score is not a probability of a disease. Its cases are simulated (E55): a "
        "result on them is not a result on people. Measured on validation only: the test partition was read once for "
        "the model chosen before (E141), so this model has no test result.",
    ]
    if few.exists():
        f = json.loads(few.read_text())
        lines += [
            "",
            f"With few details known ({f['cases']} validation cases, sex unknown, age kept): first choice right "
            + ", ".join(f"{_pct(f[f'kept_{k}']['top1'])} with {k} things said" for k in (3, 5, 10))
            + f", {_pct(f['kept_all']['top1'])} with everything said; always the most common label "
            f"{_pct(f['most_common_label_top1'])}.",
        ]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    sys.exit(main())
