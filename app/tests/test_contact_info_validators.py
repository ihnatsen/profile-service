import pytest

from app.core.enums.errors import ErrorReason
from app.tests.validation_error_collect_helper import collect_field_errors
from app.profile.helpers.contact_info_validators import (
    validate_email,
    validate_phone,
)


# ──────────────────────────────────────────────
# validate_email – happy path
# ──────────────────────────────────────────────

@pytest.mark.parametrize(
    "raw,expected",
    [
        ("user@example.com", "user@example.com"),
        ("  user@example.com  ", "user@example.com"),   # strips whitespace
        ("User@Example.COM", "User@Example.COM"),
    ],
)
def test_validate_email_valid(raw, expected):
    result = validate_email(raw)
    assert result == expected


# ──────────────────────────────────────────────
# validate_email – missing @ symbol
# ──────────────────────────────────────────────

@pytest.mark.parametrize(
    "raw",
    [
        "userexample.com",
        "nodomain",
    ],
)
def test_validate_email_missing_at(raw):
    errors = collect_field_errors(validate_email, raw)
    reasons = {e.reason for e in errors}
    messages = [e.message for e in errors]

    assert ErrorReason.AT in reasons
    assert any("@" in msg for msg in messages)


# ──────────────────────────────────────────────
# validate_email – missing dot in domain
# ──────────────────────────────────────────────

def test_validate_email_missing_dot_in_domain():
    errors = collect_field_errors(validate_email, "user@domaincom")
    reasons = {e.reason for e in errors}
    messages = [e.message for e in errors]

    assert ErrorReason.DOT in reasons
    assert any("." in msg for msg in messages)


# ──────────────────────────────────────────────
# validate_email – wrong format (general)
# ──────────────────────────────────────────────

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
    errors = collect_field_errors(validate_email, raw)
    reasons = {e.reason for e in errors}

    assert ErrorReason.FORMAT in reasons


# ──────────────────────────────────────────────
# validate_email – length boundaries
# ──────────────────────────────────────────────

def test_validate_email_too_short():
    errors = collect_field_errors(validate_email, "a@b")
    reasons = {e.reason for e in errors}
    assert ErrorReason.FORMAT in reasons


def test_validate_email_too_long():
    long_email = "a" * 200 + "@example.com"
    errors = collect_field_errors(validate_email, long_email)
    reasons = {e.reason for e in errors}
    assert ErrorReason.FORMAT in reasons


# ──────────────────────────────────────────────
# validate_phone – happy path
# ──────────────────────────────────────────────

@pytest.mark.parametrize(
    "raw",
    [
        "+48123456789",   # Poland
    ],
)
def test_validate_phone_valid_poland(raw):
    result = validate_phone(raw)
    # Result should be E.164 format
    assert result.startswith("+")
    assert result.replace("+", "").isdigit()


# ──────────────────────────────────────────────
# validate_phone – missing leading +
# ──────────────────────────────────────────────

@pytest.mark.parametrize(
    "raw",
    [
        "48123456789",
        "0048123456789",
        "123456789",
    ],
)
def test_validate_phone_missing_plus(raw):
    errors = collect_field_errors(validate_phone, raw)
    reasons = {e.reason for e in errors}

    assert ErrorReason.FORMAT in reasons


# ──────────────────────────────────────────────
# validate_phone – non-digit characters
# ──────────────────────────────────────────────

def test_validate_phone_non_digits():
    errors = collect_field_errors(validate_phone, "+48abc123456")
    reasons = {e.reason for e in errors}

    assert ErrorReason.DIGITS in reasons


# ──────────────────────────────────────────────
# validate_phone – too short
# ──────────────────────────────────────────────

def test_validate_phone_too_short():
    errors = collect_field_errors(validate_phone, "+4812")
    reasons = {e.reason for e in errors}

    assert ErrorReason.MIN_LENGTH in reasons


# ──────────────────────────────────────────────
# validate_phone – too long
# ──────────────────────────────────────────────

def test_validate_phone_too_long():
    errors = collect_field_errors(validate_phone, "+" + "4" * 20)
    reasons = {e.reason for e in errors}

    assert ErrorReason.FORMAT in reasons


# ──────────────────────────────────────────────
# validate_phone – None / empty value
# ──────────────────────────────────────────────

def test_validate_phone_none_value():
    errors = collect_field_errors(validate_phone, None)
    reasons = {e.reason for e in errors}

    assert ErrorReason.FORMAT in reasons


def test_validate_phone_empty_string():
    errors = collect_field_errors(validate_phone, "")
    reasons = {e.reason for e in errors}

    assert ErrorReason.FORMAT in reasons


# ──────────────────────────────────────────────
# validate_phone – disallowed region
# ──────────────────────────────────────────────

def test_validate_phone_disallowed_region():
    # +1 is USA – check if it is outside ALLOWED_REGIONS
    from app.core.utils.contact_info_constants import ALLOWED_REGIONS
    if "US" not in ALLOWED_REGIONS:
        errors = collect_field_errors(validate_phone, "+12025550123")
        reasons = {e.reason for e in errors}
        assert ErrorReason.FORMAT in reasons