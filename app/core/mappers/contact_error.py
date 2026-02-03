from pydantic import BaseModel
from app.core.enums.contact_enum import ErrorCode
from app.core.utils.contact_info_constants import PHONE_MIN_LENGTH

class ErrorSchema(BaseModel):
    key: str
    code: ErrorCode
    message: str

ERRORS: dict[str, ErrorSchema] = {
    "validation.email.at": ErrorSchema(
        key="validation.email.at",
        code=ErrorCode.VALIDATION_ERROR,
        message="Email wrong format. Try adding a '@' symbol",
    ),
    "validation.email.dot": ErrorSchema(
        key="validation.email.dot",
        code=ErrorCode.VALIDATION_ERROR,
        message="Email wrong format. Try adding a '.' symbol",
    ),
    "validation.email.format": ErrorSchema(
        key="validation.email.format",
        code=ErrorCode.VALIDATION_ERROR,
        message="Email wrong format",
    ),
    "validation.email.conflict": ErrorSchema(
        key="validation.email.conflict",
        code=ErrorCode.ROW_ALREADY_EXISTS,
        message="User profile with this email already exists. Please enter another email or log in.",
    ),
    "validation.phone.format": ErrorSchema(
        key="validation.phone.format",
        code=ErrorCode.VALIDATION_ERROR,
        message="Phone number wrong format",
    ),
    "validation.phone.digits": ErrorSchema(
        key="validation.phone.digits",
        code=ErrorCode.VALIDATION_ERROR,
        message="Phone number must contain only digits",
    ),
    "validation.phone.min_length": ErrorSchema(
        key="validation.phone.min_length",
        code=ErrorCode.VALIDATION_ERROR,
        message=f"Phone number should be at least {PHONE_MIN_LENGTH} symbols",
    ),
    "validation.phone.conflict": ErrorSchema(
        key="validation.phone.conflict",
        code=ErrorCode.ROW_ALREADY_EXISTS,
        message="User profile with this phone already exists. Please enter another phone number or log in.",
    ),
}

def build_error(error_key: str) -> dict:
    """
    Return error as dictionary from ERRORS by key.
    """
    return ERRORS[error_key].model_dump()
