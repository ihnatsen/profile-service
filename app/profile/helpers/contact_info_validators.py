import phonenumbers
import re
from phonenumbers.phonenumberutil import NumberParseException
from typing import Any
from app.core.utils.contact_info_constants import (
    PHONE_REGEX,
    PHONE_MIN_LENGTH,
    PHONE_MAX_LENGTH,
    ALLOWED_REGIONS,
    EMAIL_REGEX,
    EMAIL_MIN_LENGTH,
    EMAIL_MAX_LENGTH,
)
from app.core.error_handling.error_collector import ValidationErrorCollector
from app.core.enums.errors import ErrorReason


def validate_email(email: str) -> str:
    collector = ValidationErrorCollector()
    email = str(email).strip()
    if not (EMAIL_MIN_LENGTH <= len(email) <= EMAIL_MAX_LENGTH):
        collector.add_error(reason=ErrorReason.FORMAT, message="Email wrong format")
    elif not EMAIL_REGEX.fullmatch(email):
        if "@" not in email:
            collector.add_error(
                reason=ErrorReason.AT,
                message="Email wrong format. Try adding a '@' symbol"
            )
        elif "." not in email.split("@", 1)[1]:
            collector.add_error(
                reason=ErrorReason.DOT,
                message="Email wrong format. Try adding a '.' symbol",
            )
        else:
            collector.add_error(
                reason=ErrorReason.FORMAT,
                message="Email wrong format"
            )
    collector.raise_if_errors()
    return email


def _validate_phone_format(raw: str, collector: ValidationErrorCollector) -> None:
    if not raw.startswith("+"):
        collector.add_error(
            reason=ErrorReason.FORMAT,
            message="Phone number wrong format",
        )
    if raw and not PHONE_REGEX.fullmatch(raw):
        collector.add_error(
            reason=ErrorReason.DIGITS,
            message="Phone number must contain only digits",
        )


def _validate_phone_length(raw: str, collector: ValidationErrorCollector) -> None:
    digits = re.sub(r"\D", "", raw)
    if len(digits) < PHONE_MIN_LENGTH:
        collector.add_error(
            reason=ErrorReason.MIN_LENGTH,
            message=f"Phone number should be at least {PHONE_MIN_LENGTH} digits",
        )
    if len(digits) > PHONE_MAX_LENGTH:
        collector.add_error(
            reason=ErrorReason.FORMAT,
            message="Phone number wrong format",
        )


def _parse_and_validate_region(
    raw: str, collector: ValidationErrorCollector
) -> "phonenumbers.PhoneNumber | None":
    try:
        num = phonenumbers.parse(raw, None)
    except NumberParseException:
        collector.add_error(
            reason=ErrorReason.FORMAT,
            message="Phone number wrong format",
        )
        return None
    region = phonenumbers.region_code_for_number(num)
    if region not in ALLOWED_REGIONS:
        collector.add_error(
            reason=ErrorReason.FORMAT,
            message=f"Phone number region '{region}' is not allowed",
        )
    return num


def validate_phone(value: Any) -> str:
    collector = ValidationErrorCollector()
    raw = "" if value is None else str(value).strip()

    _validate_phone_format(raw, collector)
    _validate_phone_length(raw, collector)

    num = _parse_and_validate_region(raw, collector)
    if num is None:
        collector.raise_if_errors()
        return raw

    collector.raise_if_errors()
    return phonenumbers.format_number(num, phonenumbers.PhoneNumberFormat.E164)
