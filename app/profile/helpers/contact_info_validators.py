import phonenumbers
import logging
import re
from phonenumbers.phonenumberutil import NumberParseException
from phonenumbers import is_possible_number
from typing import Any

from app.core.utils.contact_info_constants import (
    PHONE_REGEX,
    PHONE_MIN_LENGTH,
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


def validate_phone(value: Any) -> str:
    collector = ValidationErrorCollector()

    raw = "" if value is None else str(value).strip()

    # must start with +
    if not raw.startswith("+"):
        collector.add_error(
            reason=ErrorReason.FORMAT,
            message="Phone number wrong format",
        )

    # if letters / weird symbols
    if raw and not PHONE_REGEX.fullmatch(raw):
        collector.add_error(
            reason=ErrorReason.DIGITS,
            message="Phone number must contain only digits",
        )

    # min 11 digits (ignore separators and +)
    digits = re.sub(r"\D", "", raw)
    if len(digits) < PHONE_MIN_LENGTH:
        collector.add_error(
            reason=ErrorReason.MIN_LENGTH,
            message=f"Phone number should be at least {PHONE_MIN_LENGTH} symbols",
        )

    # parse + validate via numbering plans
    try:
        num = phonenumbers.parse(raw, None)  # None is fine because we require "+"
    except NumberParseException:
        collector.add_error(
            reason=ErrorReason.FORMAT,
            message="Phone number wrong format",
        )
        collector.raise_if_errors()
        return raw  # not reached

    region = phonenumbers.region_code_for_number(num)
    if region not in ALLOWED_REGIONS:
        collector.add_error(
            reason=ErrorReason.FORMAT,
            message=f"Phone number region '{region}' is not allowed",
        )

    # Distinguish between 'possible but not valid' and 'impossible' numbers so
    # logs and analytics can show precise reasons.
    if phonenumbers.is_valid_number(num):
        # fully valid -> ok
        pass
    elif is_possible_number(num):
        # Structurally possible but not strictly valid per numbering plans.
        logging.getLogger(__name__).debug(
            "Phone number marked possible but not strictly valid: %s", raw
        )
    else:
        # Neither valid nor possible -> definite format error
        collector.add_error(
            reason=ErrorReason.FORMAT,
            message="Phone number wrong format",
        )

    collector.raise_if_errors()

    # canonical output
    return phonenumbers.format_number(num, phonenumbers.PhoneNumberFormat.E164)