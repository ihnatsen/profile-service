import re
from datetime import date

from app.core.enums.errors import ErrorReason
from app.core.error_handling.error_collector import ValidationErrorCollector
from app.core.utils.personal_info_constants import (
    ALLOWED_SEPARATORS,
    BIRTHDATE_REGEX,
    MINIMUM_REGISTRATION_AGE,
    NAME_MAX_LENGTH,
    NAME_MIN_LENGTH,
    NAME_REGEX,
    PASSPORT_REGEX,
)


def _format_part(part: str) -> str:
    if part in ALLOWED_SEPARATORS:
        return part
    if part:
        return part[0].upper() + part[1:].lower()
    return part


def __format_name(value: str) -> str:
    if not value:
        return value

    value = " ".join(value.strip().split())

    for sep in ["-", "'"]:
        value = re.sub(rf"\s*{sep}\s*", sep, value)

    parts = re.split(r"([\-'\s])", value)
    return "".join(_format_part(p) for p in parts)


def validate_name(value: str, field_name: str = "Name") -> str:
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
            message=(
                "Must be between 7 and 20 characters long. "
                "Passport ID must contain at least 3 digits and can contain capital Latin letters."
            ),
        )

    collector.raise_if_errors()
    return value


def _validate_birth_date_format(
    value: str, collector: ValidationErrorCollector
) -> None:
    if "\\" not in value:
        collector.add_error(
            reason=ErrorReason.INVALID,
            message="Date must use '\\' as separator and follow DD\\MM\\YYYY format.",
        )
    if re.search(r"[^0-9\\]", value):
        collector.add_error(
            reason=ErrorReason.DIGITS,
            message="Date of birth must contain only digits and backslashes.",
        )


def _calculate_age(birth_date: date, today: date) -> int:
    return today.year - birth_date.year - (
        (today.month, today.day) < (birth_date.month, birth_date.day)
    )


def _validate_birth_date_value(m, collector: ValidationErrorCollector) -> date | None:
    from app.core.utils.personal_info_constants import MAX_BIRTHYEAR_RANGE_YEARS

    try:
        day = int(m.group(1))
        month = int(m.group(2))
        year = int(m.group(3))

        today = date.today()
        if not (today.year - MAX_BIRTHYEAR_RANGE_YEARS <= year <= today.year):
            collector.add_error(
                reason=ErrorReason.INVALID,
                message=f"Year must be within the last {MAX_BIRTHYEAR_RANGE_YEARS} years.",
            )
            return None

        return date(year, month, day)
    except ValueError:
        collector.add_error(reason=ErrorReason.INVALID, message="Invalid date.")
        return None


def _validate_birth_date_age(
    birth_date: date, collector: ValidationErrorCollector
) -> None:
    today = date.today()
    age = _calculate_age(birth_date, today)

    if age < MINIMUM_REGISTRATION_AGE:
        collector.add_error(
            reason=ErrorReason.INVALID,
            message="Registration is available only for users aged 18 and older",
        )


def validate_birth_date(value: str) -> str:
    collector = ValidationErrorCollector()

    _validate_birth_date_format(value, collector)

    m = BIRTHDATE_REGEX.match(value)
    if not m:
        collector.add_error(
            reason=ErrorReason.INVALID,
            message="Invalid date format. Expected DD\\MM\\YYYY.",
        )
    else:
        birth_date = _validate_birth_date_value(m, collector)
        if birth_date is not None:
            _validate_birth_date_age(birth_date, collector)

    collector.raise_if_errors()
    return value
