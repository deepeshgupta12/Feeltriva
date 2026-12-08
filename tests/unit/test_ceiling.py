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
