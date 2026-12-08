"""M4.4: the ceiling of first-choice accuracy, on invented cases worked out by hand."""

from __future__ import annotations

from feeltriva_training.ceiling import ceiling, profiles
from feeltriva_training.features import SourceData


def test_identical_profiles_with_different_labels_set_the_ceiling():
    data = SourceData.from_records(
        "archive 12",
        labels=["Flu", "Flu", "Cold", "Measles", "Measles"],
        partitions=["train"] * 5,
        values=[{"cough": "present"}, {"cough": "present"}, {"cough": "present"}, {"rash": "present"}, {}],
        missing_means={"cough": "no", "rash": "no"},
    )
    # Three cases share the profile "cough": at best Flu is named for all three, right twice.
    found = ceiling(data)
    assert found["profiles"] == 3 and found["profiles_with_more_than_one_label"] == 1 and found["cases_in_them"] == 3
    assert found["ceiling_first_choice"] == 4 / 5


def test_a_profile_is_what_the_models_see_conflicts_answers_age_and_sex_included():
    data = SourceData.from_records(
        "archive 15",
        labels=["A", "B", "C", "D"],
        partitions=["train"] * 4,
        values=[{"cough": "present"}, {"cough": "conflicting"}, {"cough": "present"}, {"cough": "present"}],
        missing_means={"cough": "no"},
        answers=[{}, {}, {"where": {"head"}}, {}],
        demographic=["F", "F", "F", "M"],
        age=[30.0, 30.0, 30.0, 30.0],
    )
    assert len(set(profiles(data))) == 4  # a conflict, an answer and another sex each make another profile
    assert ceiling(data)["ceiling_first_choice"] == 1.0


def test_labels_read_as_their_conditions_after_a_merge_raise_the_ceiling_and_the_pairs_are_listed():
    from feeltriva_training.ceiling import collisions

    data = SourceData.from_records(
        "archive 12",
        labels=["Flu", "Flu", "Influenza", "Cold", "Measles"],
        partitions=["train"] * 5,
        values=[{"cough": "present"}] * 4 + [{"rash": "present"}],
        missing_means={"cough": "no", "rash": "no"},
    )
    # The profile "cough" holds Flu twice, Influenza and Cold once: Flu is named, two cases are lost.
    before = collisions(data)
    assert before["ceiling_first_choice_after_reviewed_merges"] == 3 / 5
    assert before["pairs_most_cases_lost"] == [
        {"labels": ["Cold", "Flu"], "cases": 1},
        {"labels": ["Flu", "Influenza"], "cases": 1},
    ]
    assert before["profiles_with_more_than_one_label_by_number_of_items"] == {"1": 1}
    # Reviewed as two names of one condition, Flu and Influenza count as one: only Cold is lost.
    after = collisions(data, {"Flu": "d.flu", "Influenza": "d.flu"})
    assert after["labels"] == 4 and after["conditions_after_reviewed_merges"] == 3
    assert after["ceiling_first_choice_after_reviewed_merges"] == 4 / 5
    assert after["pairs_most_cases_lost"] == before["pairs_most_cases_lost"]  # the labels themselves are not changed
