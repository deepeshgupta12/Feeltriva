"""M4: the figures for the README and articles, written from invented runs and reports."""

from __future__ import annotations

import re

from feeltriva_training import cards, evaluate, figures, train

from tests.unit.test_evaluation import _views


def test_the_figures_are_written_with_their_footer_and_hold_no_case(tmp_path):
    views, runs, reports, card_dir, out = (tmp_path / n for n in ("views", "runs", "reports", "cards", "images"))
    views.mkdir()
    _views(views)
    train.run(views, sources=["archive 14"], output=runs, say=lambda _: None)
    report = evaluate.evaluate_source(views, "archive 14", runs=runs, output=reports)
    cards.write_cards(views, runs, reports, card_dir)
    written = figures.write(runs, reports, card_dir, out)
    assert {"validation-top1-by-model.svg", "test-top1-with-intervals.svg", "training-time.svg", "summary.html"} <= set(
        written
    )
    assert "archive-14-confusions.svg" in written and "archive-14-learning-curve.svg" in written
    for name in written:
        text = (out / name).read_text()
        assert "not a clinical result" in text, name
        assert not re.search(r"\bc0\d{3}\b", text), name  # no identifier of the invented cases (c0000 to c0599)
    assert report["chosen"].replace("_", " ").split()[0] in (out / "summary.html").read_text().lower()
