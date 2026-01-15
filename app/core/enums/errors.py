from enum import Enum
from typing import Dict
from http import HTTPStatus


class ErrorCode(str, Enum):
    """Error codes for API responses"""

    # Validation errors (400)
    VALIDATION_ERROR = "VALIDATION_ERROR"
    INVALID_INPUT = "INVALID_INPUT"
    MISSING_REQUIRED_FIELD = "MISSING_REQUIRED_FIELD"

    # Authentication errors (401)
    UNAUTHORIZED = "UNAUTHORIZED"
    INVALID_CREDENTIALS = "INVALID_CREDENTIALS"
    INVALID_TOKEN = "INVALID_TOKEN"
    TOKEN_EXPIRED = "TOKEN_EXPIRED"
    TOKEN_MISSING = "TOKEN_MISSING"

    # Authorization errors (403)
    FORBIDDEN = "FORBIDDEN"
    INSUFFICIENT_PERMISSIONS = "INSUFFICIENT_PERMISSIONS"
    ACCOUNT_DISABLED = "ACCOUNT_DISABLED"
    ACCOUNT_NOT_VERIFIED = "ACCOUNT_NOT_VERIFIED"

    # Resource errors (404)
    NOT_FOUND = "NOT_FOUND"
    USER_NOT_FOUND = "USER_NOT_FOUND"
    RESOURCE_NOT_FOUND = "RESOURCE_NOT_FOUND"
    ENDPOINT_NOT_FOUND = "ENDPOINT_NOT_FOUND"

    # Conflict errors (409)
    ALREADY_EXISTS = "ALREADY_EXISTS"
    DUPLICATE_ENTRY = "DUPLICATE_ENTRY"
    CONFLICT = "CONFLICT"

    # Business logic errors (400/422)
    BUSINESS_RULE_VIOLATION = "BUSINESS_RULE_VIOLATION"
    INSUFFICIENT_BALANCE = "INSUFFICIENT_BALANCE"
    OPERATION_NOT_ALLOWED = "OPERATION_NOT_ALLOWED"
    INVALID_STATE_TRANSITION = "INVALID_STATE_TRANSITION"
    QUOTA_EXCEEDED = "QUOTA_EXCEEDED"

    # Rate limiting (429)
    RATE_LIMIT_EXCEEDED = "RATE_LIMIT_EXCEEDED"
    TOO_MANY_REQUESTS = "TOO_MANY_REQUESTS"

    # External service errors (502/503)
    EXTERNAL_SERVICE_ERROR = "EXTERNAL_SERVICE_ERROR"
    PAYMENT_GATEWAY_ERROR = "PAYMENT_GATEWAY_ERROR"
    EMAIL_SERVICE_ERROR = "EMAIL_SERVICE_ERROR"

    # Database errors (500)
    DATABASE_ERROR = "DATABASE_ERROR"
    DATABASE_CONNECTION_ERROR = "DATABASE_CONNECTION_ERROR"

    # Server errors (500)
    INTERNAL_ERROR = "INTERNAL_ERROR"
    UNHANDLED_ERROR = "UNHANDLED_ERROR"
    SERVICE_UNAVAILABLE = "SERVICE_UNAVAILABLE"
    CONFIGURATION_ERROR = "CONFIGURATION_ERROR"


class ErrorMessage(str, Enum):
    """Default error messages"""

    # Validation
    VALIDATION_FAILED = "Validation failed"
    INVALID_INPUT = "Invalid input provided"

    # Authentication
    UNAUTHORIZED_ACCESS = "Authentication required"
    INVALID_CREDENTIALS = "Invalid email or password"
    TOKEN_EXPIRED = "Your session has expired"

    # Authorization
    FORBIDDEN_ACTION = "You don't have permission to perform this action"
    ACCOUNT_DISABLED = "Your account has been disabled"

    # Resources
    RESOURCE_NOT_FOUND = "Resource not found"
    USER_NOT_FOUND = "User not found"

    # Conflicts
    RESOURCE_ALREADY_EXISTS = "Resource already exists"

    # Business logic
    OPERATION_NOT_ALLOWED = "This operation is not allowed"
    INSUFFICIENT_BALANCE = "Insufficient balance"

    # Server
    INTERNAL_SERVER_ERROR = "Internal server error"
    SERVICE_UNAVAILABLE_MSG = "Service temporarily unavailable"
    EXTERNAL_SERVICE_ERROR_MSG = "External service error"


# Map error codes to HTTP status codes
ERROR_CODE_TO_STATUS: Dict[ErrorCode, int] = {
    # 400 Bad Request
    ErrorCode.VALIDATION_ERROR: HTTPStatus.BAD_REQUEST,
    ErrorCode.INVALID_INPUT: HTTPStatus.BAD_REQUEST,
    ErrorCode.MISSING_REQUIRED_FIELD: HTTPStatus.BAD_REQUEST,
    ErrorCode.BUSINESS_RULE_VIOLATION: HTTPStatus.BAD_REQUEST,

    # 401 Unauthorized
    ErrorCode.UNAUTHORIZED: HTTPStatus.UNAUTHORIZED,
    ErrorCode.INVALID_CREDENTIALS: HTTPStatus.UNAUTHORIZED,
    ErrorCode.INVALID_TOKEN: HTTPStatus.UNAUTHORIZED,
    ErrorCode.TOKEN_EXPIRED: HTTPStatus.UNAUTHORIZED,
    ErrorCode.TOKEN_MISSING: HTTPStatus.UNAUTHORIZED,

    # 403 Forbidden
    ErrorCode.FORBIDDEN: HTTPStatus.FORBIDDEN,
    ErrorCode.INSUFFICIENT_PERMISSIONS: HTTPStatus.FORBIDDEN,
    ErrorCode.ACCOUNT_DISABLED: HTTPStatus.FORBIDDEN,
    ErrorCode.ACCOUNT_NOT_VERIFIED: HTTPStatus.FORBIDDEN,

    # 404 Not Found
    ErrorCode.NOT_FOUND: HTTPStatus.NOT_FOUND,
    ErrorCode.USER_NOT_FOUND: HTTPStatus.NOT_FOUND,
    ErrorCode.RESOURCE_NOT_FOUND: HTTPStatus.NOT_FOUND,
    ErrorCode.ENDPOINT_NOT_FOUND: HTTPStatus.NOT_FOUND,

    # 409 Conflict
    ErrorCode.ALREADY_EXISTS: HTTPStatus.CONFLICT,
    ErrorCode.DUPLICATE_ENTRY: HTTPStatus.CONFLICT,
    ErrorCode.CONFLICT: HTTPStatus.CONFLICT,

    # 422 Unprocessable Entity
    ErrorCode.INSUFFICIENT_BALANCE: HTTPStatus.UNPROCESSABLE_ENTITY,
    ErrorCode.OPERATION_NOT_ALLOWED: HTTPStatus.UNPROCESSABLE_ENTITY,
    ErrorCode.INVALID_STATE_TRANSITION: HTTPStatus.UNPROCESSABLE_ENTITY,
    ErrorCode.QUOTA_EXCEEDED: HTTPStatus.UNPROCESSABLE_ENTITY,

    # 429 Too Many Requests
    ErrorCode.RATE_LIMIT_EXCEEDED: HTTPStatus.TOO_MANY_REQUESTS,
    ErrorCode.TOO_MANY_REQUESTS: HTTPStatus.TOO_MANY_REQUESTS,

    # 500 Internal Server Error
    ErrorCode.INTERNAL_ERROR: HTTPStatus.INTERNAL_SERVER_ERROR,
    ErrorCode.DATABASE_ERROR: HTTPStatus.INTERNAL_SERVER_ERROR,
    ErrorCode.DATABASE_CONNECTION_ERROR: HTTPStatus.INTERNAL_SERVER_ERROR,
    ErrorCode.UNHANDLED_ERROR: HTTPStatus.INTERNAL_SERVER_ERROR,
    ErrorCode.CONFIGURATION_ERROR: HTTPStatus.INTERNAL_SERVER_ERROR,

    # 502 Bad Gateway
    ErrorCode.EXTERNAL_SERVICE_ERROR: HTTPStatus.BAD_GATEWAY,
    ErrorCode.PAYMENT_GATEWAY_ERROR: HTTPStatus.BAD_GATEWAY,
    ErrorCode.EMAIL_SERVICE_ERROR: HTTPStatus.BAD_GATEWAY,

    # 503 Service Unavailable
    ErrorCode.SERVICE_UNAVAILABLE: HTTPStatus.SERVICE_UNAVAILABLE,
}


def get_status_code(error_code: ErrorCode) -> int:
    """Get HTTP status code for an error code"""
    return ERROR_CODE_TO_STATUS.get(error_code, HTTPStatus.INTERNAL_SERVER_ERROR)