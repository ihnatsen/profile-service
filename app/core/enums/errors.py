from enum import Enum


class ErrorCategory(str, Enum):
    """First part of the error key (e.g., 'validation', 'conflict')"""

    VALIDATION = "validation"
    CONFLICT = "conflict"
    NOT_FOUND = "not_found"
    UNAUTHORIZED = "unauthorized"
    FORBIDDEN = "forbidden"
    INTERNAL = "internal"


class ErrorField(str, Enum):
    """Second part of the error key (field name)"""

    FIRST_NAME = "first_name"
    LAST_NAME = "last_name"
    MIDDLE_NAME = "middle_name"
    PASSPORT_ID = "passport_id"
    BIRTH_DATE = "birth_date"
    PHONE = "phone"
    EMAIL = "email"
    USERNAME = "username"
    PASSWORD = "password"
    BODY = "body"
    NOT_FOUND = "not_found"
    # Add more fields as needed
    CREDENTIALS = "credentials"


class ErrorReason(str, Enum):
    """Third part of the error key (specific reason)"""

    # Validation reasons
    CHARACTER = "character"
    CHARACTER_ORDER = "character_order"
    LENGTH = "length"
    MIN_LENGTH = "min_length"
    MAX_LENGTH = "max_length"
    DIGITS = "digits"
    FORMAT = "format"
    POSSIBLE_NUMBER = "possible_number"
    REQUIRED = "required"
    INVALID = "invalid"
    BLOCKED = "blocked"

    # Conflict reasons
    ALREADY_EXISTS = "already_exists"
    DUPLICATE = "duplicate"
    CONFLICT = "conflict"

    # Not found reasons
    NOT_FOUND = "not_found"

    # Email reasons
    AT = "at"
    DOT = "dot"

    # Add more reasons as needed
    INVALID_CREDENTIALS = "invalid_credentials"


class ErrorCode(str, Enum):
    """High-level error codes for the response"""

    VALIDATION_ERROR = "VALIDATION_ERROR"
    ROW_ALREADY_EXISTS = "ROW_ALREADY_EXISTS"
    NOT_FOUND = "NOT_FOUND"
    UNAUTHORIZED = "UNAUTHORIZED"
    FORBIDDEN = "FORBIDDEN"
    INTERNAL_ERROR = "INTERNAL_ERROR"

    USERNAME_EXISTS = "USERNAME_ALREADY_EXISTS"
    USER_NOT_AUTHORIZED = "NOT_AUTHORIZED"
    USER_NOT_FOUND = "USER_NOT_FOUND"

    TOO_MANY_REQUESTS = "TOO_MANY_REQUESTS"
    RATE_LIMIT_EXCEEDED = "RATE_LIMIT_EXCEEDED"


class ErrorMessage(str, Enum):
    """Error messages for the response"""

    VALIDATION_ERROR = "Validation Error"
    EMPTY_FIELD = "Empty Field"

    RESOURCE_ALREADY_EXISTS = "Resource Already Exists"
    CONFLICT = "Conflict"
    RESOURCE_NOT_FOUND = "Resource Not Found"

    EMAIL_OR_PASSWORD_INCORRECT = "Email or password is incorrect"

    USER_NOT_FOUND = "User not found"

    TOO_MANY_REQUESTS = "Too many attempts. Please try again later."
    RATE_LIMIT = "Rate limit"
    INTERNAL_ERROR = "An internal error occurred. Please try again later."

    EMAIL_SERVICE_UNAVAILABLE = (
        "Email service is currently unavailable. Please try again later."
    )
