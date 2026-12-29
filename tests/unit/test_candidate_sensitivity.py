"""E209: the measure of urgent outcomes that depend on one condition, on invented cases and conditions."""

from __future__ import annotations

from types import SimpleNamespace as NS

from feeltriva_clinical.bundle import load_fixture_bundle

from evaluations.candidate_sensitivity import proposals, relevant, report, targets, without


def test_only_urgent_outcomes_reached_after_a_question_are_measured():
    results = [{"path": "urgent", "questions": [{"feature": "a"}]}, {"path": "urgent", "questions": []},
               {"path": "routine", "questions": [{"feature": "a"}]}]  # fmt: skip
    assert targets({"results": results}, [{"n": 1}, {"n": 2}, {"n": 3}]) == [({"n": 1}, results[0])]


def test_a_condition_is_relevant_when_it_links_a_detail_the_person_has_or_was_asked():
    def c(d, *f):
        return NS(disease_id=d, condition_ast={"features": list(f)})

    bundle = NS(questioning=[c("P", "a"), c("Q", "b"), c("R", "z")], candidates=[])
    assert relevant(bundle, {"truth": ["a"]}, {"questions": [{"feature": "b"}]}) == ["P", "Q"]


def test_a_condition_is_taken_out_of_what_is_shown_and_of_what_chooses_the_questions():
    fixture = load_fixture_bundle()
    gone = fixture.candidates[0].disease_id
    smaller = without(fixture, gone)
    assert gone not in {c.disease_id for c in smaller.candidates}
    assert gone not in {c.disease_id for c in smaller.questioning}
    assert len(fixture.candidates) == len(smaller.candidates) + 1


def test_every_proposal_is_pending_and_names_no_code():
    bundle = NS(candidates=[NS(disease_id="dis_x", name="invented poisoning")])
    result = {"label": "x", "cases": ["c1"], "runs": 1, "dependencies": [
        {"case_id": "c1", "message": "I have invented dizziness.", "before": "emergency", "after": "not_assessed",
         "removed": "dis_x", "case_condition": "dis_x", "signs_asked": ["do you have invented trouble?"]}]}  # fmt: skip
    text = proposals(result, bundle)
    assert "| I have invented dizziness. | do you have invented trouble? | invented poisoning | pending |" in text
    assert "dis_x" not in text and "dis_x" not in report(result, bundle)


def test_the_report_counts_each_consultation_once_and_names_the_persons_own_condition():
    """The owner's audit of cc8b383: the consultation lost through any of many conditions has its own among them; it is
    counted apart from those that depend on one condition, never twice."""
    names = {
        d: NS(disease_id=d, name=d.removeprefix("dis_")) for d in ("dis_own", "dis_other", "dis_x", "dis_y", "dis_z")
    }
    bundle = NS(candidates=list(names.values()))

    def dep(case, removed, own):
        return {"case_id": case, "message": "I have invented.", "before": "urgent", "after": "not_assessed",
                "removed": removed, "case_condition": own, "signs_asked": []}  # fmt: skip

    deps = [dep("c1", "dis_own", "dis_own"), dep("c2", "dis_other", "dis_own"),
            *(dep("c3", d, "dis_x") for d in ("dis_x", "dis_y", "dis_z"))]  # fmt: skip
    text = report({"label": "x", "cases": ["c1", "c2", "c3", "c4"], "runs": 5, "dependencies": deps}, bundle)
    assert "(1) 1 consultation(s) depend on one condition only, the synthetic person's own" in text
    assert (
        "(2) 1 consultation(s) depend on one condition only, not the person's own: other (the person has own)" in text
    )
    assert "c3: any one of 3, the person's own condition among them" in text
