"""M4: the figures of training, testing and evaluation, in one folder for the README and for articles.

    uv run python -m feeltriva_training.figures            # writes docs/images/m4/*.svg and summary.html
    (apps/web) pnpm figures:png ../../docs/images/m4       # draws a PNG of each, with the Chrome of the browser tests

What is drawn, from the run records of M4.4 and the reports of M4.5 (measures only, never a case):

- `validation-top1-by-model.svg`: for each source, how often each of the four models names the right label first,
  on the validation partition;
- `test-top1-with-intervals.svg`: for each source, the chosen model and always the most common label on the test
  partition, with the 95 % interval by resampling whole groups;
- `training-time.svg`: seconds per run;
- for each source's chosen model: reliability, risk and coverage, the most frequent confusions and the learning
  curve, copied from `docs/model_cards/` under steady names;
- `summary.html`: the results as one table (drawn to PNG like the charts).

Every figure carries the footer "not a clinical result". Archive 15 is simulated (E55), and its figures say so.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from html import escape
from pathlib import Path
from typing import Any

from .cards import CARDS, FOOTER, _svg, card_stem

REPOSITORY = Path(__file__).resolve().parents[3]
OUTPUT = REPOSITORY / "docs" / "images" / "m4"
MODELS = ("most_common", "nearest_profile", "logistic_regression", "gradient_boosted_trees")
NAMES = {
    "most_common": "most common label",
    "nearest_profile": "nearest profile",
    "logistic_regression": "logistic regression",
    "gradient_boosted_trees": "gradient-boosted trees",
}
COLOURS = ("#9aa5ad", "#c45a1a", "#1b6e8f", "#4c8c2b")
SIMULATED = {"archive 15": " (simulated)"}


def grouped_bars(groups: dict[str, dict[str, float]], title: str, unit: str = "%", scale: float = 100.0) -> str:
    """Bars per group (source) and series (model); values 0 to 1 drawn as per cent."""
    w, h, left, top, bottom = 900, 380, 60, 50, 80
    names = [m for m in MODELS if any(m in g for g in groups.values())]
    pw, ph = w - left - 20, h - top - bottom
    slot = pw / max(1, len(groups))
    bar = slot * 0.8 / max(1, len(names))
    top_value = max([v for g in groups.values() for v in g.values()] + [1e-9]) * scale
    ceiling = 100.0 if unit == "%" else top_value * 1.1
    body = [f'<line x1="{left}" y1="{top + ph}" x2="{left + pw}" y2="{top + ph}" stroke="#999"/>']
    for k in range(6):
        y = top + ph * (1 - k / 5)
        body.append(f'<text x="{left - 6}" y="{y + 4}" text-anchor="end">{ceiling * k / 5:.0f}{escape(unit)}</text>')
        body.append(f'<line x1="{left}" y1="{y}" x2="{left + pw}" y2="{y}" stroke="#eee"/>')
    for n, (group, values) in enumerate(groups.items()):
        x0 = left + n * slot + slot * 0.1
        for k, name in enumerate(names):
            if name not in values:
                continue
            value = values[name] * scale
            height = ph * value / ceiling
            x = x0 + k * bar
            body.append(
                f'<rect x="{x:.1f}" y="{top + ph - height:.1f}" width="{bar - 2:.1f}" height="{height:.1f}" '
                f'fill="{COLOURS[MODELS.index(name)]}"/>'
            )
            body.append(
                f'<text x="{x + bar / 2:.1f}" y="{top + ph - height - 3:.1f}" text-anchor="middle" '
                f'font-size="10">{value:.2f}</text>'
            )
        body.append(
            f'<text x="{x0 + slot * 0.4:.1f}" y="{top + ph + 16}" text-anchor="middle">'
            f"{escape(group + SIMULATED.get(group, ''))}</text>"
        )
    for k, name in enumerate(names):
        x = left + k * 190
        body.append(f'<rect x="{x}" y="{h - 40}" width="12" height="12" fill="{COLOURS[MODELS.index(name)]}"/>')
        body.append(f'<text x="{x + 16}" y="{h - 30}">{escape(NAMES[name])}</text>')
    return _svg(w, h, body, title)


def intervals(rows: list[tuple[str, float, float, float, str]], title: str) -> str:
    """One bar per row with its 95 % interval drawn as a whisker; values 0 to 1 as per cent."""
    w, row_h, left = 960, 34, 360
    h = 50 + row_h * len(rows) + 50
    pw = w - left - 230  # room on the right for the value and its interval
    body = []
    for k in range(6):
        x = left + pw * k / 5
        body.append(f'<line x1="{x}" y1="40" x2="{x}" y2="{h - 48}" stroke="#eee"/>')
        body.append(f'<text x="{x}" y="{h - 32}" text-anchor="middle">{20 * k}%</text>')
    for n, (name, value, low, high, colour) in enumerate(rows):
        y = 46 + n * row_h
        body.append(f'<text x="{left - 8}" y="{y + 16}" text-anchor="end">{escape(name)}</text>')
        body.append(f'<rect x="{left}" y="{y + 4}" width="{pw * value:.1f}" height="{row_h - 12}" fill="{colour}"/>')
        body.append(
            f'<line x1="{left + pw * low:.1f}" y1="{y + 15}" x2="{left + pw * high:.1f}" y2="{y + 15}" '
            'stroke="black" stroke-width="2"/>'
        )
        body.append(
            f'<text x="{left + pw * max(value, high) + 6:.1f}" y="{y + 18}">{100 * value:.2f}% '
            f"({100 * low:.1f} to {100 * high:.1f})</text>"
        )
    return _svg(w, h, body, title)


def _records(runs: Path) -> list[dict[str, Any]]:
    return [json.loads(p.read_text()) for p in sorted((runs / "runs").glob("*.json"))]


def write(runs: Path, reports: Path, cards: Path, out: Path) -> list[str]:
    out.mkdir(parents=True, exist_ok=True)
    records = [r for r in _records(runs) if r["missing"] == "as recorded"]
    written: list[str] = []
    by_source: dict[str, dict[str, float]] = {}
    seconds: dict[str, dict[str, float]] = {}
    for r in sorted(records, key=lambda r: r["source"]):
        # Each model's best run on validation (several settings were tried for logistic regression, M4.4).
        best = by_source.setdefault(r["source"], {})
        if r["validation"]["top1_accuracy"] > best.get(r["model"], -1.0):
            best[r["model"]] = r["validation"]["top1_accuracy"]
            seconds.setdefault(r["source"], {})[r["model"]] = r["seconds"]
    (out / "validation-top1-by-model.svg").write_text(
        grouped_bars(by_source, "Validation: first choice right, by source and model (each model's best run)")
    )
    longest = max([v for g in seconds.values() for v in g.values()] + [1.0])
    (out / "training-time.svg").write_text(
        grouped_bars(
            {s: {m: v / longest for m, v in g.items()} for s, g in seconds.items()},
            f"Training time per run (share of the longest, {longest / 60:.0f} minutes)",
        )
    )
    written += ["validation-top1-by-model.svg", "training-time.svg"]
    rows, table = [], []
    for report_path in sorted(reports.glob("report-*.json")):
        report = json.loads(report_path.read_text())
        source, t = report["source"], report["test"]
        i = t["intervals_95"]
        label = source + SIMULATED.get(source, "")
        rows.append(
            (
                f"{label}: {NAMES[report['chosen']]}",
                t["chosen"]["top1"],
                i["top1"]["low"],
                i["top1"]["high"],
                COLOURS[MODELS.index(report["chosen"])],
            )
        )
        rows.append(
            (
                f"{label}: most common label",
                t["most_common_label"]["top1"],
                i["most_common_label_top1"]["low"],
                i["most_common_label_top1"]["high"],
                COLOURS[0],
            )
        )
        table.append(
            (
                label,
                NAMES[report["chosen"]],
                report["validation"]["top1_accuracy"],
                t["chosen"]["top1"],
                t["chosen"].get("top3"),
                t["chosen"]["macro_f1"],
                t["most_common_label"]["top1"],
                t["chosen"]["cases"],
            )
        )
        chosen_record = next(r for r in _records(runs) if r["run_id"] == report["run_id"])
        stem = card_stem(chosen_record)
        for chart in ("reliability", "risk-coverage", "confusions", "learning-curve"):
            found = cards / f"{stem}--{chart}.svg"
            if found.exists():
                name = f"{source.replace(' ', '-')}-{chart}.svg"
                shutil.copyfile(found, out / name)
                written.append(name)
    if rows:
        (out / "test-top1-with-intervals.svg").write_text(
            intervals(rows, "Test: first choice right, chosen model against the most common label (95 % interval)")
        )
        written.append("test-top1-with-intervals.svg")
    (out / "summary.html").write_text(_table(table))
    written.append("summary.html")
    return written


def _table(rows: list[tuple[Any, ...]]) -> str:
    def pct(v: Any) -> str:
        return f"{100 * v:.2f} %" if isinstance(v, (int, float)) else "—"

    body = "".join(
        f"<tr><td>{escape(s)}</td><td>{escape(m)}</td><td>{pct(v)}</td><td>{pct(t1)}</td><td>{pct(t3)}</td>"
        f"<td>{f1:.3f}</td><td>{pct(b)}</td><td>{n:,}</td></tr>"
        for s, m, v, t1, t3, f1, b, n in rows
    )
    return (
        "<!doctype html><meta charset='utf-8'><title>Feeltriva M4 results</title>"
        "<style>body{font-family:sans-serif;margin:16px}table{border-collapse:collapse}td,th{border:1px solid #ccc;"
        "padding:6px 10px;text-align:right}td:first-child,td:nth-child(2),th{text-align:left}"
        "p{color:#777;font-size:12px}</style>"
        "<h2>Feeltriva M4: the chosen model of each source, tested once</h2><table><tr><th>Source</th><th>Chosen on "
        "validation</th><th>Validation top-1</th><th>Test top-1</th><th>Test top-3</th><th>Test macro F1</th>"
        "<th>Most common label, test</th><th>Test cases</th></tr>" + body + "</table>"
        f"<p>{escape(FOOTER)}. Archive 15's cases are simulated by their publisher (DDXPlus, CC BY 4.0).</p>"
    )


def main() -> int:
    parser = argparse.ArgumentParser(prog="feeltriva_training.figures")
    parser.add_argument("--runs", type=Path, default=REPOSITORY / "data" / "derived" / "m4_4")
    parser.add_argument("--reports", type=Path, default=REPOSITORY / "data" / "derived" / "m4_5")
    parser.add_argument("--cards", type=Path, default=CARDS)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    for name in write(args.runs, args.reports, args.cards, args.output):
        print(f"written: {args.output / name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
