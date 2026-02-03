import re
from typing import Any, Dict, List
from app.core.enums.contact_enum import ErrorCode
from app.core.mappers.contact_error import build_error
from app.registration.exceptions import ValidationError
from app.core.utils.contact_info_constants import (
    PHONE_REGEX,
    PHONE_MIN_LENGTH,
    EMAIL_REGEX,
    EMAIL_MIN_LENGTH,
    EMAIL_MAX_LENGTH,
)


def _build_validation_response(field: str, errors: List[Dict[str, str]]) -> Dict[str, Any]:
    cleaned_errors = [{"key": e["key"], "message": e["message"], "code": e.get("code")} for e in errors]
    return {
        "code": ErrorCode.VALIDATION_ERROR,
        "message": "Validation failed",
        "details": {field: cleaned_errors},
    }


async def validate_email(email: str) -> str:
    email = str(email).strip()
    errors: List[Dict[str, str]] = []

    if not (EMAIL_MIN_LENGTH <= len(email) <= EMAIL_MAX_LENGTH):
        errors.append(build_error("validation.email.format"))

    if "@" not in email:
        errors.append(build_error("validation.email.at"))

    else:
        domain_part = email.split("@", 1)[1]
        if "." not in domain_part:
            errors.append(build_error("validation.email.dot"))

    if not EMAIL_REGEX.fullmatch(email):
        errors.append(build_error("validation.email.format"))

    errors = list({e["key"]: e for e in errors}.values())

    if errors:
        raise ValidationError(**_build_validation_response("email", errors))

    return email


async def validate_phone(value: Any) -> str:
    print("64646464")
    value = str(value).strip()
    errors: List[Dict[str, str]] = []

    digits_only = value[1:] if value.startswith("+") else value

    if not digits_only.isdigit():
        errors.append(build_error("validation.phone.digits"))

    if len(digits_only) < PHONE_MIN_LENGTH:
        errors.append(build_error("validation.phone.min_length"))

    if not re.fullmatch(PHONE_REGEX, value):
        errors.append(build_error("validation.phone.format"))

    if errors:
        raise ValidationError(**_build_validation_response("phone", errors))

    return "+" + digits_only if value.startswith("+") else digits_only

