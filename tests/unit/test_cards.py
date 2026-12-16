"""M4.6: the promotion decision and the model cards, on invented runs and reports."""

from __future__ import annotations

import copy

import pytest
from feeltriva_training import cards, evaluate, train

from tests.unit.test_evaluation import _views

GOOD = {
    "source": "archive 14",
    "test": {
        "chosen": {"top1": 0.8},
        "most_common_label": {"top1": 0.3},
        "intervals_95": {"top1": {"low": 0.75, "high": 0.85}, "most_common_label_top1": {"low": 0.25, "high": 0.35}},
    },
    "external_population": {"value": 0.7},
    "urgency": {"value": 0.9},
}


def test_no_promotion_decision_without_the_comparison_with_the_simpler_model():
    for missing in ("most_common_label",):
        report = copy.deepcopy(GOOD)
        del report["test"][missing]
        with pytest.raises(cards.PromotionRefused):
            cards.promotion(report)
    report = copy.deepcopy(GOOD)
    del report["test"]["intervals_95"]["most_common_label_top1"]
    with pytest.raises(cards.PromotionRefused):
        cards.promotion(report)
    with pytest.raises(cards.PromotionRefused):
        cards.promotion({})


def test_a_model_is_a_candidate_only_when_every_condition_holds():
    assert cards.promotion(GOOD) == {
        "candidate": True,
        "beats_the_simpler_model_on_test": True,
        "reasons_it_is_not": [],
        "decision": "candidate",
    }
    overlapping = copy.deepcopy(GOOD)
    overlapping["test"]["intervals_95"]["top1"]["low"] = 0.30
    assert cards.promotion(overlapping)["candidate"] is False
    for name, why in (("external_population", "independent data"), ("urgency", "safety measure")):
        report = copy.deepcopy(GOOD)
        report[name] = {"value": "unavailable"}
        decided = cards.promotion(report)
        assert decided["decision"] == "not a candidate" and any(why in r for r in decided["reasons_it_is_not"])
    simulated = copy.deepcopy(GOOD)
    simulated["source"] = "archive 15"
    assert cards.promotion(simulated)["candidate"] is False
    # E154: archive 11 is measured, and what M4.2 measured on it stands beside its score.
    eleven = copy.deepcopy(GOOD)
    eleven["source"] = "archive 11"
    decided = cards.promotion(eleven)
    assert decided["candidate"] is False and any("M4.2" in reason for reason in decided["reasons_it_is_not"])


def test_every_trained_model_gets_a_card_and_the_chosen_one_its_test_charts_and_decision(tmp_path):
    views, runs, reports, out = tmp_path / "views", tmp_path / "runs", tmp_path / "reports", tmp_path / "cards"
    views.mkdir()
    _views(views)
    records = train.run(views, sources=["archive 14"], output=runs, say=lambda _: None)
    report = evaluate.evaluate_source(views, "archive 14", runs=runs, output=reports)
    decisions = cards.write_cards(views, runs, reports, out)
    written = sorted(p.name for p in out.glob("*.md"))
    assert len(written) == len(records) == 4
    chosen = cards.card_stem(next(r for r in records if r["run_id"] == report["run_id"]))
    text = (out / f"{chosen}.md").read_text()
    assert "Promotion decision: not a candidate" in text and "not yet reviewed by a person" in text
    assert "independent data" in text and (out / f"{chosen}--learning-curve.svg").exists()
    assert (out / f"{chosen}--confusions.svg").read_text().startswith("<svg")
    others = [n for n in written if not n.startswith(chosen)]
    assert all("Not this source's chosen model" in (out / n).read_text() for n in others)
    assert decisions == [{"source": "archive 14", "model": report["chosen"], **cards.promotion(report)}]


def test_runs_with_other_settings_get_cards_of_their_own():
    base = {"source": "archive 12", "model": "logistic_regression", "missing": "as recorded"}
    names = {
        cards.card_stem({**base, "settings": {**train.SETTINGS["logistic_regression"], "C": c}})
        for c in (0.3, 1.0, 3.0)
    }
    names.add(
        cards.card_stem({**base, "settings": {**train.SETTINGS["logistic_regression"], "C": 3.0, "max_iter": 1000}})
    )
    assert len(names) == 4 and "archive-12--logistic_regression--as-recorded--C3--iter1000" in names


def test_a_learning_curve_goes_on_where_it_stopped_and_takes_the_full_point_from_the_run(tmp_path, monkeypatch):
    import json

    views, runs = tmp_path / "views", tmp_path / "runs"
    views.mkdir()
    _views(views)
    (record,) = train.run(
        views, sources=["archive 14"], models=["logistic_regression"], output=runs, say=lambda _: None
    )
    cache = tmp_path / "curve.json"
    cache.write_text(json.dumps([{"share_of_training_groups": 0.1, "training_cases": 1, "validation_top1": 0.123}]))
    fitted: list[int] = []
    real = train.train_one
    monkeypatch.setattr(train, "train_one", lambda *a, **k: (fitted.append(len(k["train_rows"])), real(*a, **k))[1])
    curve = cards.learning_curve(views, record, cache=cache)
    assert [p["share_of_training_groups"] for p in curve] == [0.1, 0.25, 0.5, 1.0]
    assert curve[0]["validation_top1"] == 0.123  # the saved point is kept, not fitted again
    assert len(fitted) == 2  # only 25 and 50 % were fitted
    assert curve[-1] == {
        "share_of_training_groups": 1.0,
        "training_cases": record["training_cases"],
        "validation_top1": record["validation"]["top1_accuracy"],
        "from": "the run itself",
    }
    assert json.loads(cache.read_text()) == curve


def test_the_model_served_to_order_says_so_with_what_it_does_on_few_details_and_that_it_has_no_test(tmp_path):
    """E2E1f3c1 (E171): the owner chose to serve a model to order possible explanations only; its card says so, that
    it has no test result (E141), that its cases are simulated, and how it does with few details known (validation)."""
    import json

    from feeltriva_training import few_details

    views, runs, reports, out = tmp_path / "views", tmp_path / "runs", tmp_path / "reports", tmp_path / "cards"
    views.mkdir()
    _views(views)
    records = train.run(views, sources=["archive 14"], models=["gradient_boosted_trees"], output=runs, missing="unknown",
                        say=lambda _: None)  # fmt: skip
    run_id = records[0]["run_id"]
    found = few_details.measure(views, run_id, runs, sample=50)
    assert set(found) >= {"kept_3", "kept_5", "kept_10", "kept_all", "most_common_label_top1"}
    assert found["partition"] == "validation"
    (runs / f"few-details-{run_id}.json").write_text(json.dumps(found))
    cards.write_cards(views, runs, reports, out, served={run_id: "E171"})
    text = (out / f"{cards.card_stem(records[0])}.md").read_text()
    assert "Served to order possible explanations only (E171)" in text
    assert "no test result" in text and "simulated" in text and "not a probability" in text
    assert "with 3 things said" in text
