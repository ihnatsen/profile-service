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


class TooManyRequestsError(AppException):
    """Exception for rate limiting"""

    def __init__(
        self,
        details: Optional[Dict[str, List[ErrorDetail]]] = None,
        message: ErrorMessage = ErrorMessage.TOO_MANY_REQUESTS,
    ):
        super().__init__(
            code=ErrorCode.TOO_MANY_REQUESTS,
            message=message,
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            details=details,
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


class CooldownError(TooManyRequestsError):
    """Exception raised when cooldown period is active."""

    def __init__(self, seconds: int):
        self.seconds = seconds
        detail = ErrorDetail(key="cooldown_seconds", message=str(seconds))
        super().__init__(
            details={"cooldown": [detail]},
            message=ErrorMessage.TOO_MANY_REQUESTS,
        )
