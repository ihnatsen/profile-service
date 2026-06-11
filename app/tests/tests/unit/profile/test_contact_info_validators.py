import pytest

from app.core.enums.errors import ErrorReason
from app.tests.tests.unit.utils.validation_error_collect_helper import collect_field_errors
from app.profile.helpers.contact_info_validators import (
    validate_email,
    validate_phone,
)


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("user@example.com", "user@example.com"),
        ("  user@example.com  ", "user@example.com"),
        ("User@Example.COM", "User@Example.COM"),
    ],
)
def test_validate_email_valid(raw, expected):
    """Should return the normalised email for valid inputs."""
    result = validate_email(raw)
    assert result == expected


@pytest.mark.parametrize(
    "raw",
    [
        "userexample.com",
        "nodomain",
    ],
)
def test_validate_email_missing_at(raw):
    """Should raise an AT error when the email contains no @ symbol."""
    errors = collect_field_errors(validate_email, raw)
    reasons = {e.reason for e in errors}
    messages = [e.message for e in errors]

    assert ErrorReason.AT in reasons
    assert any("@" in msg for msg in messages)


def test_validate_email_missing_dot_in_domain():
    """Should raise a DOT error when the domain part contains no dot."""
    errors = collect_field_errors(validate_email, "user@domaincom")
    reasons = {e.reason for e in errors}
    messages = [e.message for e in errors]

    assert ErrorReason.DOT in reasons
    assert any("." in msg for msg in messages)


@pytest.mark.parametrize(
    "raw",
    [
        "user@.com",
        "@example.com",
        "user@exam ple.com",
        "user@@example.com",
    ],
)
def test_validate_email_wrong_format(raw):
    """Should raise a FORMAT error for generally malformed email addresses."""
    errors = collect_field_errors(validate_email, raw)
    reasons = {e.reason for e in errors}

    assert ErrorReason.FORMAT in reasons


def test_validate_email_too_short():
    """Should raise a FORMAT error when the email is below the minimum length."""
    errors = collect_field_errors(validate_email, "a@b")
    reasons = {e.reason for e in errors}
    assert ErrorReason.FORMAT in reasons


def test_validate_email_too_long():
    """Should raise a FORMAT error when the email exceeds the maximum length."""
    long_email = "a" * 200 + "@example.com"
    errors = collect_field_errors(validate_email, long_email)
    reasons = {e.reason for e in errors}
    assert ErrorReason.FORMAT in reasons


@pytest.mark.parametrize(
    "raw",
    [
        "+48123456789",
    ],
)
def test_validate_phone_valid_poland(raw):
    """Should return a valid E.164 formatted number for a Polish phone number."""
    result = validate_phone(raw)
    assert result.startswith("+")
    assert result.replace("+", "").isdigit()


@pytest.mark.parametrize(
    "raw",
    [
        "48123456789",
        "0048123456789",
        "123456789",
    ],
)
def test_validate_phone_missing_plus(raw):
    """Should raise a FORMAT error when the phone number has no leading +."""
    errors = collect_field_errors(validate_phone, raw)
    reasons = {e.reason for e in errors}

    assert ErrorReason.FORMAT in reasons


def test_validate_phone_non_digits():
    """Should raise a DIGITS error when the phone number contains non-digit characters."""
    errors = collect_field_errors(validate_phone, "+48abc123456")
    reasons = {e.reason for e in errors}

    assert ErrorReason.DIGITS in reasons


def test_validate_phone_too_short():
    """Should raise a MIN_LENGTH error when the phone number is too short."""
    errors = collect_field_errors(validate_phone, "+4812")
    reasons = {e.reason for e in errors}

    assert ErrorReason.MIN_LENGTH in reasons


def test_validate_phone_too_long():
    """Should raise a FORMAT error when the phone number exceeds the maximum length."""
    errors = collect_field_errors(validate_phone, "+" + "4" * 20)
    reasons = {e.reason for e in errors}

    assert ErrorReason.FORMAT in reasons


def test_validate_phone_none_value():
    """Should raise a FORMAT error when None is passed as the phone number."""
    errors = collect_field_errors(validate_phone, None)
    reasons = {e.reason for e in errors}

    assert ErrorReason.FORMAT in reasons


def test_validate_phone_empty_string():
    """Should raise a FORMAT error when an empty string is passed as the phone number."""
    errors = collect_field_errors(validate_phone, "")
    reasons = {e.reason for e in errors}

    assert ErrorReason.FORMAT in reasons


def test_validate_phone_disallowed_region():
    """Should raise a FORMAT error when the phone number belongs to a disallowed region."""
    from app.core.utils.contact_info_constants import ALLOWED_REGIONS
    if "US" not in ALLOWED_REGIONS:
        errors = collect_field_errors(validate_phone, "+12025550123")
        reasons = {e.reason for e in errors}
        assert ErrorReason.FORMAT in reasons
