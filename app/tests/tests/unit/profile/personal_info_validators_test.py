from datetime import date, timedelta

import pytest
from pydantic import ValidationError

from app.core.enums.errors import ErrorReason
from app.profile.helpers.personal_info_validators import (
    validate_birth_date,
    validate_name,
    validate_passport,
)
from app.profile.schemas.personal_info.request import PersonalInfoRequest
from app.tests.tests.unit.utils.validation_error_collect_helper import (
    collect_field_errors,
)


def _subtract_years(source: date, years: int) -> date:
    try:
        return source.replace(year=source.year - years)
    except ValueError:
        return source.replace(month=2, day=28, year=source.year - years)


def _format_birth_date(value: date) -> str:
    return value.strftime(r"%d\%m\%Y")


# Test name validation
@pytest.mark.parametrize(
    "raw,expected",
    [
        ("Alice", "Alice"),
        ("joHN", "John"),
        ("john o'connor", "John O'Connor"),
        ("john   o'connor-smith", "John O'Connor-Smith"),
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
        # leading/trailing whitespace
        (" alice ", ErrorReason.CHARACTER_ORDER, "Leading or trailing spaces"),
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

    assert ErrorReason.CHARACTER_ORDER in reasons
    assert any("first or last character" in msg for msg in messages)

    assert ErrorReason.CHARACTER in reasons
    assert any("must contain letters" in msg for msg in messages)


# Test passport_id validation
@pytest.mark.parametrize(
    "raw,expected",
    [
        ("1234567", "1234567"),
        ("ABC1234567", "ABC1234567"),
        ("  ABC1234567  ", "ABC1234567"),
    ],
)
def test_validate_passport_valid(raw, expected):
    result = validate_passport(raw)
    assert result == expected


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "123",  # too short
        "ABCDEFG",  # only letters so invalid
        "ABCDEFGH",  # only capital latin letters, invalid
        "ab12",  # too short
        "ab123456",  # lowercase letters are invalid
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
        "01\\01\\1990",
        "31\\12\\2000",
        "29\\02\\2004",  # leap year
    ],
)
def test_validate_birth_date_valid(raw):
    result = validate_birth_date(raw)
    assert result == raw


@pytest.mark.parametrize("raw", ["01-01-1990", "01/0a/1990", "xx/yy/zzzz"])
def test_validate_birth_date_invalid_characters(raw):
    errors = collect_field_errors(validate_birth_date, raw)

    reasons = {e.reason for e in errors}
    messages = [e.message for e in errors]

    assert ErrorReason.DIGITS in reasons
    assert any("invalid" in msg.lower() or "only digits" in msg for msg in messages)


@pytest.mark.parametrize(
    "raw",
    [
        "32\\01\\1990",  # day too big
        "00\\01\\1990",  # day zero
        "31\\13\\1990",  # month too big
        "29\\02\\2001",  # not leap year
        "1990\\01\\01",  # wrong format
    ],
)
def test_validate_birth_date_invalid_values(raw):
    errors = collect_field_errors(validate_birth_date, raw)

    reasons = {e.reason for e in errors}
    messages = [e.message for e in errors]

    assert ErrorReason.INVALID in reasons
    assert any("Invalid date" in msg for msg in messages)


def test_validate_birth_date_year_too_old():
    today = date.today()
    year = today.year - 150
    raw = f"01\\01\\{year}"

    errors = collect_field_errors(validate_birth_date, raw)

    reasons = {e.reason for e in errors}
    messages = [e.message for e in errors]

    assert ErrorReason.INVALID in reasons
    assert any("Year must be within" in msg for msg in messages)


def test_validate_birth_date_year_in_future():
    today = date.today()
    year = today.year + 1
    raw = f"01\\01\\{year}"

    errors = collect_field_errors(validate_birth_date, raw)

    reasons = {e.reason for e in errors}
    messages = [e.message for e in errors]

    assert ErrorReason.INVALID in reasons
    assert any("Year must be within" in msg for msg in messages)


def test_validate_birth_date_allows_user_who_turns_18_today():
    today = date.today()
    raw = _format_birth_date(_subtract_years(today, 18))

    result = validate_birth_date(raw)

    assert result == raw


def test_validate_birth_date_rejects_user_who_turns_18_tomorrow():
    today = date.today()
    birth_date = _subtract_years(today, 18) + timedelta(days=1)

    errors = collect_field_errors(validate_birth_date, _format_birth_date(birth_date))

    reasons = {e.reason for e in errors}
    messages = [e.message for e in errors]

    assert ErrorReason.INVALID in reasons
    assert any("18 and older" in msg for msg in messages)


def test_personal_info_request_rejects_underage_birth_date():
    today = date.today()
    underage_birth_date = _subtract_years(today, 18) + timedelta(days=1)

    with pytest.raises(ValidationError) as exc_info:
        PersonalInfoRequest(
            first_name="Alice",
            last_name="Smith",
            middle_name="Jane",
            passport_id="AB123456",
            birth_date=_format_birth_date(underage_birth_date),
        )

    assert "Registration is available only for users aged 18 and older" in str(
        exc_info.value
    )


