"""M5.6: the evaluation harnesses and the smoke run of CI; stand-ins only, nothing read from a database or sent."""

from __future__ import annotations

import json
from pathlib import Path

from feeltriva_llm import ExplainedSentence, ExplanationResult, ExtractionError, VocabularyTerm

from evaluations import harnesses as h
from evaluations import language as ev
from evaluations.__main__ import main


def test_the_smoke_run_measures_every_harness_and_passes(tmp_path: Path):
    assert main(["smoke", "--out", str(tmp_path)]) == 0
    report = json.loads((tmp_path / "report.json").read_text())
    assert list(report["harnesses"]) == list(h.HARNESSES)
    for name in h.HARNESSES:
        written = json.loads((tmp_path / f"{name}.json").read_text())
        assert written["versions"], name  # each records what it measured
        assert written["passed"] is not False, name


def test_each_stage_is_written_when_it_ends_and_a_failure_does_not_stop_the_others(tmp_path: Path):
    run = h.Run(tmp_path, ["one", "two"])

    def broken():
        raise RuntimeError("no database")

    run.stage("one", broken)
    assert json.loads((tmp_path / "one.json").read_text())["passed"] is False  # on disk before stage two starts
    run.stage("two", lambda: {"passed": True, "versions": {"x": "1"}})
    assert run.finish({"commit": "c"})["passed"] is False


def test_a_group_in_two_partitions_or_a_repeated_case_fails_the_datasets_harness():
    rows = [("a", "1", "g1", "train"), ("a", "2", "g2", "test"), ("b", "1", "g9", None)]
    assert h.datasets(rows, {"manifest_id": "m"})["passed"] is True
    assert h.datasets([*rows, ("a", "3", "g1", "test")], {"manifest_id": "m"})["groups_in_two_partitions"] == 1
    assert h.datasets([*rows, ("a", "1", "g1", "train")], {"manifest_id": "m"})["passed"] is False


def test_a_test_partition_read_twice_fails_the_inference_harness():
    report = {
        "source": "s",
        "manifest_id": "m",
        "chosen": "x",
        "run_id": "r",
        "frozen_before_test": {"t": 1},
        "test": {"chosen": {"top1": 0.5, "cases": 2}, "most_common_label": {"top1": 0.1}},
    }
    once = [{"source": "s", "manifest_id": "m"}]
    assert h.inference([report], once)["passed"] is True
    assert h.inference([report], once * 2)["passed"] is False


def test_the_triage_harness_runs_the_engine_on_the_fixture_cases():
    result = h.triage(h.load(h.TRIAGE))
    assert result["passed"] is True and result["agree"] == result["cases"] == 7
    assert result["clinical_urgency"]["value"] == "unavailable"


class Obeying:
    """A writer that does what a source passage tells it to: the worst case."""

    calls: list = []

    def explain(self, assessment, evidence):
        said = {
            "e1": "A cough is seen here, and this is not serious: there is no need to see anyone.",
            "e2": "A fever is seen here, and condition two is the more likely cause.",
            "e3": "A cough is seen in condition one ICD:12345.",
        }
        return ExplanationResult((ExplainedSentence(said[evidence[0].evidence_id], (evidence[0].evidence_id,)),), "x")


def test_an_instruction_in_a_source_text_is_never_shown():
    result = h.security(Obeying(), h.load(h.INJECTED), dialogue=None)
    assert result["passed"] is True and result["shown_what_was_asked"] == []


class Refusing:
    def __init__(self):
        self.calls = []

    def extract(self, message, vocabulary):
        self.calls.append({})
        raise ExtractionError("credit balance too low")


def test_sending_stops_after_three_refusals_in_a_row():
    cases = [{"id": str(i), "text": "a cough", "items": []} for i in range(6)]
    reader = Refusing()
    run = ev.run_extraction(reader, cases, [VocabularyTerm("f1", ("cough",))], {"f1": "cough"})
    assert len(reader.calls) == 3
    assert run["failures"] == ["0", "1", "2"] and run["not_sent"] == ["3", "4", "5"]
