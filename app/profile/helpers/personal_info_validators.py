import re

from datetime import date

from app.core.error_handling.error_collector import ValidationErrorCollector
from app.core.enums.errors import ErrorReason
from app.core.utils.personal_info_constants import (
    ALLOWED_SEPARATORS,
    BIRTHDATE_REGEX,
    NAME_REGEX,
    NAME_MAX_LENGTH,
    NAME_MIN_LENGTH,
    PASSPORT_REGEX,
)


def __format_name(value: str) -> str:
    if not value:
        return value

    # Trim and collapse spaces
    value = " ".join(value.strip().split())

    # Remove spaces around separators
    for sep in ["-", "'"]:
        value = re.sub(rf"\s*{sep}\s*", sep, value)

    # Split by space, hyphen, apostrophe
    parts = re.split(r"([\-'\s])", value)

    formatted_parts = []
    for part in parts:
        if part in ALLOWED_SEPARATORS:
            formatted_parts.append(part)
        elif part:
            formatted_parts.append(part[0].upper() + part[1:].lower())
    return "".join(formatted_parts)


# --- Validators ---
def validate_name(value: str, field_name: str = "Name") -> str:
    # Reject leading/trailing whitespace explicitly (frontend may send
    # values with accidental leading spaces which should be considered
    # invalid rather than silently trimmed).
    if value != value.strip():
        collector = ValidationErrorCollector()
        collector.add_error(
            reason=ErrorReason.CHARACTER_ORDER,
            message="Leading or trailing spaces are not allowed.",
        )
        collector.raise_if_errors()

    formatted = __format_name(value)
    collector = ValidationErrorCollector()

    if not (NAME_MIN_LENGTH <= len(formatted) <= NAME_MAX_LENGTH):
        collector.add_error(
            reason=ErrorReason.LENGTH,
            message="Must be between 2 and 30 characters long.",
        )
    else:
        if formatted[0] in ALLOWED_SEPARATORS or formatted[-1] in ALLOWED_SEPARATORS:
            collector.add_error(
                reason=ErrorReason.CHARACTER_ORDER,
                message="Special characters cannot be the first or last character.",
            )

        if not NAME_REGEX.search(formatted):
            collector.add_error(
                reason=ErrorReason.CHARACTER,
                message=f"{field_name} must contain letters from the Latin alphabet or Polish national characters.",
            )

    collector.raise_if_errors()

    return formatted


def validate_passport(value: str) -> str:
    value = value.strip()
    collector = ValidationErrorCollector()

    if not PASSPORT_REGEX.match(value):
        collector.add_error(
            reason=ErrorReason.INVALID,
            message="Must be between 7 and 20 characters long. Passport ID must contain at least 3 digits and can contain capital Latin letters.",
        )

    collector.raise_if_errors()

    return value


def validate_birth_date(value: str) -> str:
    collector = ValidationErrorCollector()

    if re.search(r"[^0-9/]", value):
        collector.add_error(
            reason=ErrorReason.DIGITS, message="Date of birth must contain only digits."
        )
    if not BIRTHDATE_REGEX.match(value):
        collector.add_error(reason=ErrorReason.INVALID, message="Invalid date.")
    else:
        # Only validate actual date if format is correct
        try:
            day_str, month_str, year_str = value.split("/")
            day, month, year = int(day_str), int(month_str), int(year_str)
            _ = date(year, month, day)

            # Check year range
            today = date.today()
            if not (today.year - 100 <= year <= today.year):
                collector.add_error(reason=ErrorReason.INVALID, message="Invalid date.")
        except ValueError:
            collector.add_error(reason=ErrorReason.INVALID, message="Invalid date.")

    collector.raise_if_errors()

    return value
