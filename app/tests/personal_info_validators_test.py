import pytest
from datetime import date


from app.profile.helpers.personal_info_validators import (
    validate_name,
    validate_passport,
    validate_birth_date,
)

from app.core.enums.errors import ErrorReason
from app.tests.validation_error_collect_helper import collect_field_errors


# Test name validation
@pytest.mark.parametrize(
    "raw,expected",
    [
        ("Alice", "Alice"),
        (" alice ", "Alice"),  # trim + capitalize
        ("joHN", "John"),
        ("john o'connor", "John O'Connor"),  # apostrophe handling
        ("  john   o'connor-smith  ", "John O'Connor-Smith"),
    ],
)
def test_validate_name_valid(raw, expected):
    result = validate_name(raw)
    assert result == expected


@pytest.mark.parametrize(
    "raw,expected_reason,expected_message_snippet",
    [
        # too short
        ("A", ErrorReason.LENGTH, "between 2 and 30 characters"),
        # too long
        ("A" * 40, ErrorReason.LENGTH, "between 2 and 30 characters"),
        # separator at start
        ("-Alice", ErrorReason.CHARACTER_ORDER, "first or last character"),
        ("'Alice", ErrorReason.CHARACTER_ORDER, "first or last character"),
        # separator at end
        ("Alice-", ErrorReason.CHARACTER_ORDER, "first or last character"),
        # invalid characters
        ("Al1ce", ErrorReason.CHARACTER, "must contain letters"),
    ],
)
def test_validate_name_invalid_single_error(
    raw, expected_reason, expected_message_snippet
):
    errors = collect_field_errors(validate_name, raw)

    # In single-error cases collector likely has exactly 1 error
    assert len(errors) >= 1

    reasons = {e.reason for e in errors}
    messages = [e.message for e in errors]

    assert expected_reason in reasons
    assert any(expected_message_snippet in msg for msg in messages)


def test_validate_name_multiple_errors():
    # Starts with separator, not letters-only, and probably fails length constraints
    raw = "-1"

    errors = collect_field_errors(validate_name, raw)

    reasons = {e.reason for e in errors}
    messages = [e.message for e in errors]

    # At least these two should show up:
    assert ErrorReason.CHARACTER_ORDER in reasons
    assert any("first or last character" in msg for msg in messages)

    assert ErrorReason.CHARACTER in reasons
    assert any("must contain letters" in msg for msg in messages)


# Test passport_id validation
@pytest.mark.parametrize(
    "raw,expected",
    [
        ("ab123456", "AB123456"),
        ("  ab123456  ", "AB123456"),
        ("ABC1234567", "ABC1234567"),
    ],
)
def test_validate_passport_valid(raw, expected):
    result = validate_passport(raw)
    assert result == expected


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "123",  #to short
        "ABCDEFG",  # only letters so invalid
        "ABCDEFGH",  # only capital latin letters, invalid
        "ab12",  # too short
        "a" * 30,  # too long
        "abc-12345",  # invalid char
        "ABCDEF12",  # only 2 digits, invalid
    ],
)
def test_validate_passport_invalid(raw):
    errors = collect_field_errors(validate_passport, raw)

    reasons = {e.reason for e in errors}
    messages = [e.message for e in errors]

    assert ErrorReason.INVALID in reasons
    assert any("7 and 20 characters long" in msg for msg in messages)
    assert any("at least 3 digits and can contain" in msg for msg in messages)


# Test birth_date validation
@pytest.mark.parametrize(
    "raw",
    [
        "01/01/1990",
        "31/12/2000",
        "29/02/2004",  # leap year
    ],
)
def test_validate_birth_date_valid(raw):
    result = validate_birth_date(raw)
    assert result == raw  # function returns original string


@pytest.mark.parametrize("raw", ["01-01-1990", "01/0a/1990", "xx/yy/zzzz"])
def test_validate_birth_date_invalid_characters(raw):
    errors = collect_field_errors(validate_birth_date, raw)

    reasons = {e.reason for e in errors}
    messages = [e.message for e in errors]

    assert ErrorReason.DIGITS in reasons
    assert any("invalid" in msg or "only digits" in msg for msg in messages)


@pytest.mark.parametrize(
    "raw",
    [
        "32/01/1990",  # day too big
        "00/01/1990",  # day zero
        "31/13/1990",  # month too big
        "29/02/2001",  # not leap year
        "1990/01/01",  # wrong format (if regex expects dd/mm/yyyy)
    ],
)
def test_validate_birth_date_invalid_values(raw):
    errors = collect_field_errors(validate_birth_date, raw)

    reasons = {e.reason for e in errors}
    messages = [e.message for e in errors]

    assert ErrorReason.INVALID in reasons
    assert any("Invalid date." in msg for msg in messages)


def test_validate_birth_date_year_too_old():
    today = date.today()
    year = today.year - 150
    raw = f"01/01/{year}"

    errors = collect_field_errors(validate_birth_date, raw)

    reasons = {e.reason for e in errors}
    messages = [e.message for e in errors]

    assert ErrorReason.INVALID in reasons
    assert any("Invalid date." in msg for msg in messages)


def test_validate_birth_date_year_in_future():
    today = date.today()
    year = today.year + 1
    raw = f"01/01/{year}"

    errors = collect_field_errors(validate_birth_date, raw)

    reasons = {e.reason for e in errors}
    messages = [e.message for e in errors]

    assert ErrorReason.INVALID in reasons
    assert any("Invalid date." in msg for msg in messages)
