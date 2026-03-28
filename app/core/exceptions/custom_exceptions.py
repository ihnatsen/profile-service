from fastapi import status
from typing import Dict, List, Optional

from app.core.error_handling.error_model import ErrorDetail
from app.core.enums.errors import ErrorCode, ErrorMessage
from app.core.exceptions.base_exceptions import AppException


class ValidationException(AppException):
    """Exception for validation errors"""

    def __init__(
        self,
        details: Dict[str, List[ErrorDetail]],
        message: ErrorMessage = ErrorMessage.VALIDATION_ERROR,
    ):
        super().__init__(
            code=ErrorCode.VALIDATION_ERROR,
            message=message,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            details=details,
        )


class ConflictException(AppException):
    """Exception for conflict errors (e.g., already exists)"""

    def __init__(
        self,
        details: Dict[str, List[ErrorDetail]],
        message: ErrorMessage = ErrorMessage.RESOURCE_ALREADY_EXISTS,
    ):
        super().__init__(
            code=ErrorCode.ALREADY_EXISTS,
            message=message,
            status_code=status.HTTP_409_CONFLICT,
            details=details,
        )


class NotFoundException(AppException):
    """Exception for not found errors"""

    def __init__(
        self,
        details: Optional[Dict[str, List[ErrorDetail]]] = None,
        message: ErrorMessage = ErrorMessage.RESOURCE_NOT_FOUND,
    ):
        super().__init__(
            code=ErrorCode.NOT_FOUND,
            message=message,
            status_code=status.HTTP_404_NOT_FOUND,
            details=details,
        )


class UnauthorizedException(AppException):
    """Exception for unauthorized errors"""

    def __init__(
        self,
        details: Optional[Dict[str, List[ErrorDetail]]] = None,
        message: ErrorMessage = ErrorMessage.EMAIL_OR_PASSWORD_INCORRECT,
    ):
        super().__init__(
            code=ErrorCode.USER_NOT_AUTHORIZED,
            message=message,
            status_code=status.HTTP_401_UNAUTHORIZED,
            details=details,
        )



class ResendRateLimitBase(AppException):
    """Base class for resend password rate-limit related errors."""

    def __init__(
        self,
        detail_key: str,
        detail_message: str,
        message: ErrorMessage = ErrorMessage.RATE_LIMIT,
    ):
        detail = ErrorDetail(key=detail_key, message=detail_message)
        # Provide a list with one ErrorDetail to satisfy the typed
        # ErrorResponse (dict[str, List[ErrorDetail]]).
        super().__init__(
            code=ErrorCode.RATE_LIMIT_EXCEEDED,
            message=message,
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            details={"resendPassword": [detail]},
        )


class ResendCooldownError(ResendRateLimitBase):
    """Cooldown active: temporary UI disable with seconds info."""

    def __init__(self, seconds: int):
        message = (
            "Resend button is temporarily disabled. "
            f"Try again after {seconds} seconds"
        )
        # Use a stable key for frontend to interpret
        super().__init__(
            detail_key="resendPassword.resend_blocked",
            detail_message=message,
        )
        # expose numeric seconds for view-level responses
        self.seconds = seconds


class ResendCaptchaRequiredError(ResendRateLimitBase):
    """Captcha is required for this attempt."""

    def __init__(self):
        super().__init__(
            detail_key="resendPassword.captcha",
            detail_message="Captcha required.",
        )


class ResendSpamError(ResendRateLimitBase):
    """Too many attempts overall (blocked)."""

    def __init__(self):
        super().__init__(
            detail_key="resendPassword.spam",
            detail_message="Too many attempts. Please try again later.",
        )


class ResendCaptchaInvalidError(ResendRateLimitBase):
    """Captcha provided but validation failed."""

    def __init__(self):
        super().__init__(
            detail_key="resendPassword.captcha_invalid",
            detail_message="Captcha invalid.",
        )


class InternalServerError(AppException):
    """Exception for internal server errors"""

    def __init__(
        self,
        details: Optional[Dict[str, List[ErrorDetail]]] = None,
        message: ErrorMessage = ErrorMessage.INTERNAL_ERROR,
    ):
        super().__init__(
            code=ErrorCode.INTERNAL_ERROR,
            message=message,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            details=details,
        )
