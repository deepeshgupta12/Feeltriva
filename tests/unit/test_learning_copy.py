"""L1b (E156): the pieces of the learning copy that need no database: the one-way code of a conversation, the age
range, and the check on a message with its identifiers removed. Invented texts."""

from __future__ import annotations

import uuid

import pytest
from feeltriva_api.learning import age_range, checked_redaction, code_of

MESSAGE = "I'm Ravi Kumar from Pune, call me on +91 98765 43210 or ravi.k@example.com; my chest hurts since Monday."
REDACTED = "I'm [name] from [place], call me on [phone] or [email]; my chest hurts since Monday."


def test_a_conversation_gets_the_same_code_every_time_and_the_code_is_not_its_number():
    session = uuid.uuid4()
    code = code_of(session, "a-key")
    assert code == code_of(session, "a-key") and str(session) not in code and session.hex not in code
    assert code != code_of(uuid.uuid4(), "a-key") and code != code_of(session, "another-key")


@pytest.mark.parametrize(("age", "band"), [(None, None), (17, "10-19"), (30, "30-39"), (39, "30-39"), (95, "90+")])
def test_the_exact_age_becomes_a_range(age, band):
    assert age_range(age) == band


def test_a_redaction_that_only_replaced_identifiers_is_kept():
    assert checked_redaction(MESSAGE, REDACTED) == REDACTED


@pytest.mark.parametrize(
    "redacted",
    [
        None,
        "I'm [name] from [place], call me on +91 98765 43210 or [email]; my chest hurts since Monday.",  # a number left
        "I'm [name] from [place], call me on [phone] or ravi.k@example.com; my chest hurts since Monday.",  # an email
        "I'm [name] from [place], call me on [phone] or [email]; my chest and back hurt since Monday.",  # words added
        "I'm [name]; my chest hurts.",  # words of the person dropped that were no identifier
    ],
)
def test_a_redaction_that_changed_anything_else_or_left_a_number_is_not_kept(redacted):
    assert checked_redaction(MESSAGE, redacted) is None


def test_without_a_redaction_from_the_model_only_what_code_finds_is_not_enough():
    # Code finds emails and phone numbers but not names or places: without the model's redaction nothing is kept.
    assert checked_redaction("my chest hurts", None) is None
