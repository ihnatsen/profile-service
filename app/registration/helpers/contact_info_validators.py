import re
from typing import Any, Dict, List

from app.core.utils.contact_info_constants import (
    PHONE_REGEX,
    PHONE_MIN_LENGTH,
    EMAIL_REGEX,
    EMAIL_MIN_LENGTH,
    EMAIL_MAX_LENGTH,
)
from app.core.error_handling.error_collector import ValidationErrorCollector
from app.core.enums.errors import ErrorReason

async def validate_email(email: str) -> str:
    collector = ValidationErrorCollector()

    email = str(email).strip()

    if not (EMAIL_MIN_LENGTH <= len(email) <= EMAIL_MAX_LENGTH):
        collector.add_error(
            reason= ErrorReason.FORMAT,
            message= "Email wrong format"
        )

    if "@" not in email:
        collector.add_error(
            reason= ErrorReason.AT,
            message= "Email wrong format. Try adding a '@' symbol"
        )

    else:
        domain_part = email.split("@", 1)[1]
        if "." not in domain_part:
            collector.add_error(
                reason=ErrorReason.DOT,
                message="Email wrong format. Try adding a '.' symbol"
            )

    if not EMAIL_REGEX.fullmatch(email):
        collector.add_error(
            reason=ErrorReason.FORMAT,
            message="Email wrong format"
        )

    collector.raise_if_errors()

    return email


async def validate_phone(value: Any) -> str:
    collector = ValidationErrorCollector()

    value = str(value).strip()
    digits_only = value[1:] if value.startswith("+") else value

    if not digits_only.isdigit():
        collector.add_error(
            reason=ErrorReason.DIGITS,
            message="Phone number must contain only digits"
        )

    if len(digits_only) < PHONE_MIN_LENGTH:
        collector.add_error(
            reason=ErrorReason.MIN_LENGTH,
            message=f"Phone number should be at least {PHONE_MIN_LENGTH} symbols"
        )

    if not re.fullmatch(PHONE_REGEX, value):
        collector.add_error(
            reason=ErrorReason.FORMAT,
            message="Phone number wrong format"
        )

    collector.raise_if_errors()

    return "+" + digits_only if value.startswith("+") else digits_only

