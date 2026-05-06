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
from app.core.enums.errors import ErrorMessage, ErrorReason
from app.core.error_handling.error_collector import ValidationErrorCollector
from app.core.error_handling.error_model import ErrorDetail
from app.core.exceptions.custom_exceptions import ValidationException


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

    if collector.has_errors():
        first_error = collector.get_errors()[0]
        raise ValidationException(
            details={"email": [ErrorDetail(key="email", message=first_error.message)]},
            message=ErrorMessage.VALIDATION_ERROR,
        )

    return email


def validate_phone(value: Any) -> str:
    collector = ValidationErrorCollector()

    raw = "" if value is None else str(value).strip()

    # must start with +
    if not raw.startswith("+"):
        collector.add_error(
            reason=ErrorReason.FORMAT,
            message="Phone number wrong format",
        )

    # only digits allowed
    if raw and not PHONE_REGEX.fullmatch(raw):
        collector.add_error(
            reason=ErrorReason.DIGITS,
            message="Phone number must contain only digits",
        )

    # length validation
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

    # parse number
    try:
        num = phonenumbers.parse(raw, None)
    except NumberParseException:
        collector.add_error(
            reason=ErrorReason.FORMAT,
            message="Phone number wrong format",
        )
        collector.raise_if_errors()
        return raw

    # region validation
    region = phonenumbers.region_code_for_number(num)
    if region not in ALLOWED_REGIONS:
        collector.add_error(
            reason=ErrorReason.FORMAT,
            message=f"Phone number region '{region}' is not allowed",
        )

    collector.raise_if_errors()

    # return normalized number
    return phonenumbers.format_number(num, phonenumbers.PhoneNumberFormat.E164)