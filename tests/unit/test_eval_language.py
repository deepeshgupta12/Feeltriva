"""M5.5: the harness of the language and search measurements, with stand-ins; nothing is sent and no database read."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from feeltriva_llm import (
    ExplainedSentence,
    ExplanationResult,
    ExtractedObservation,
    ExtractionError,
    ExtractionResult,
    VocabularyTerm,
)

from evaluations import language as ev

VOCAB = [
    VocabularyTerm("f1", ("cough",)),
    VocabularyTerm("f2", ("fever", "high fever")),
    VocabularyTerm("f3", ("rash",)),
]
NAMES = {"f1": "cough", "f2": "fever", "f3": "rash"}


class Reader:
    def __init__(self, answers):
        self.answers, self.calls = answers, []

    def extract(self, message, vocabulary):
        self.calls.append({"input_tokens": 100, "output_tokens": 10, "seconds": 1.0})
        outcome = self.answers[message]
        if isinstance(outcome, Exception):
            raise outcome
        found = []
        for quote, feature, presence, when in outcome:
            start = message.index(quote)
            found.append(ExtractedObservation(feature, start, start + len(quote), quote, presence, time=when))
        return ExtractionResult(tuple(found), "stand-in")


def test_the_gold_set_is_well_formed():
    gold = ev.load_gold(ev.GOLD)
    assert len(gold["cases"]) == 61
    for case in gold["cases"]:
        for item in case["items"]:
            assert item["names"] and item["presence"] in ("present", "absent", "uncertain")
            assert item["experiencer"] in ("self", "other") and isinstance(item["time"], bool)


def test_extraction_is_scored_and_a_failure_counts_against_it():
    cases = [
        {"id": "a", "text": "I have a cough since Monday", "items": [ev_item(["cough"], time=True)]},
        {"id": "b", "text": "no fever", "items": [ev_item(["fever", "high fever"], "absent")]},
        {"id": "c", "text": "a rash", "items": [ev_item(["rash"])]},
    ]
    reader = Reader(
        {
            "I have a cough since Monday": [("cough", "f1", "present", "since Monday")],
            "no fever": [("fever", "f2", "absent", None)],
            "a rash": ExtractionError("the provider did not answer in time"),
        }
    )
    run = ev.run_extraction(reader, cases, VOCAB, NAMES)
    assert run["scores"]["items"] == {"tp": 2, "fp": 0, "fn": 1, "precision": 1.0, "recall": 2 / 3, "f1": 0.8}
    assert run["failures"] == ["c"] and run["scores"]["time"]["recall"] == 1.0


def test_a_resumed_run_scores_the_cases_already_answered_with_the_new_ones():
    cases = [
        {"id": "a", "text": "I have a cough", "items": [ev_item(["cough"])]},
        {"id": "c", "text": "a rash", "items": [ev_item(["rash"])]},
    ]
    earlier = {
        "scores": {},
        "failures": ["c"],
        "cases": [
            {
                "id": "a",
                "category": None,
                "gold": cases[0]["items"],
                "predicted": [ev_item(["cough"]) | {"name": "cough"}],
            },
            {"id": "c", "category": None, "gold": cases[1]["items"], "predicted": []},
        ],
    }
    reader = Reader({"a rash": [("rash", "f3", "present", None)]})
    run = ev.run_extraction(reader, cases, VOCAB, NAMES, earlier=earlier)
    assert len(reader.calls) == 1  # only the case that had failed is sent again
    assert run["scores"]["items"]["tp"] == 2 and run["failures"] == []
    assert [c["id"] for c in run["cases"]] == ["a", "c"]


def ev_item(names, presence="present", experiencer="self", time=False):
    return {"names": names, "presence": presence, "experiencer": experiencer, "time": time}


def test_search_is_measured_from_the_conditions_found():
    queries = [
        {"condition_id": "d1", "query": "cough, fever", "relevant_in_index": 2},
        {"condition_id": "d2", "query": "rash", "relevant_in_index": 1},
    ]
    found = {"cough, fever": ["d9", "d1", "d1"], "rash": ["d9", "d8"]}
    run = ev.run_search(queries, lambda q: found[q])
    assert run["queries"] == 2
    assert (run["success_at_1"], run["success_at_5"], run["mrr"]) == (0.0, 0.5, 0.25)
    assert run["precision_at_5"] == pytest.approx((2 / 3 + 0 / 2) / 2)


def test_explanations_go_through_the_check_of_m5_3():
    class Writer:
        calls: list = []

        def explain(self, assessment, evidence):
            text = "A cough is common here." if assessment["possible_explanation"] == "d one" else "Nothing named."
            return ExplanationResult((ExplainedSentence(text, (evidence[0].evidence_id,)),), "stand-in")

    items = [
        {"condition": "d one", "details": ["cough"], "evidence": [("p1", "A cough is often seen.")]},
        {"condition": "d two", "details": ["rash"], "evidence": [("p2", "A rash.")]},
    ]
    run = ev.run_explanations(Writer(), items, symptoms=["cough", "rash"], conditions=["d one", "d two", "d three"])
    assert (run["explanations"], run["refused"], run["sentences_kept"], run["sentences_withheld"]) == (2, 1, 1, 1)
    assert run["written"] == [  # each kept, to judge each refusal by reading it
        {
            "condition": "d one",
            "evidence": [["p1", "A cough is often seen."]],
            "sentences": [{"text": "A cough is common here.", "evidence_ids": ["p1"]}],
            "shown": "A cough is common here.",
            "refused_because": None,
        },
        {
            "condition": "d two",
            "evidence": [["p2", "A rash."]],
            "sentences": [{"text": "Nothing named.", "evidence_ids": ["p2"]}],
            "shown": None,
            "refused_because": "no sentence is supported by its evidence",
        },
    ]


def test_costs_come_from_the_tokens_and_the_prices_given():
    calls = [{"input_tokens": 1_000_000, "output_tokens": 500_000, "seconds": 2.0}]
    prices = {"input": 2.0, "output": 10.0}
    assert ev.cost(calls, prices) == {
        "requests": 1,
        "input_tokens": 1_000_000,
        "output_tokens": 500_000,
        "money": 7.0,
        "seconds_p50": 2.0,
        "seconds_p95": 2.0,
    }
    assert ev.cost(calls, None)["money"] is None


def test_the_report_names_its_versions(tmp_path: Path):
    versions = ev.versions(model="m", embedding="e", rerank="r", mapping="map.r2", knowledge="know.r1")
    assert set(versions) >= {"model", "extraction_prompt_sha256", "explanation_prompt_sha256", "gold_sha256", "commit"}
    path = ev.write_report({"versions": versions, "extraction": None}, tmp_path)
    assert json.loads(path.read_text())["versions"]["knowledge_release"] == "know.r1"


def test_costs_count_the_reads_and_writes_of_the_cache_and_give_no_money_without_their_price():
    """E2E1p2: tokens read from the cache and written to it are priced apart; a count without its price gives no money,
    never a total that leaves it out."""
    calls = [
        {"input_tokens": 1_000_000, "output_tokens": 100_000, "cache_read_input_tokens": 2_000_000,
         "cache_write_5m_input_tokens": 1_000_000, "cache_write_1h_input_tokens": 500_000, "seconds": 1.0},
    ]  # fmt: skip
    prices = {"input": 4.0, "output": 20.0, "cache_read": 0.2, "cache_write_5m": 5.0, "cache_write_1h": 8.0}
    totals = ev.cost(calls, prices)
    assert totals["money"] == pytest.approx(4.0 + 2.0 + 0.4 + 5.0 + 4.0)
    assert (totals["cache_read_input_tokens"], totals["cache_write_5m_input_tokens"]) == (2_000_000, 1_000_000)
    assert totals["cache_write_1h_input_tokens"] == 500_000
    assert ev.cost(calls, {"input": 4.0, "output": 20.0})["money"] is None
