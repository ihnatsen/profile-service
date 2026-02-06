from fastapi import status
from fastapi.responses import JSONResponse
from typing import Dict, Optional, List

from app.core.enums.errors import ErrorCode, ErrorMessage, ErrorReason
from app.db.models.error_model import ErrorDetail, ErrorResponse


class FieldValidationError(ValueError):
    """
    Must be used in validators.py to ensure proper error structure
    """

    def __init__(
        self,
        *,
        reason: ErrorReason,
        message: str,
        errors: Optional[List["FieldValidationError"]] = None,
    ):
        self.reason = reason
        self.message = message
        self.errors = errors or [self]
        super().__init__(message)


class AppException(Exception):
    """Base exception for all application errors"""

    def __init__(
        self,
        code: ErrorCode,
        message: ErrorMessage,
        status_code: int,
        details: Optional[Dict[str, List[ErrorDetail]]] = None,
    ):
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details
        super().__init__(message)

    def to_response(self) -> JSONResponse:
        """Convert exception to JSONResponse"""
        error_response = ErrorResponse(
            code=self.code, message=self.message, details=self.details
        )
        return JSONResponse(
            status_code=self.status_code,
            content=error_response.model_dump(exclude_none=True),
        )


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
