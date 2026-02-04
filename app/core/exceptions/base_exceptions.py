from fastapi import status
from fastapi.responses import JSONResponse
from typing import Dict, Optional, List

from app.core.enums.errors import ErrorCode, ErrorMessage, ErrorReason
from app.core.error_handling.error_model import ErrorDetail, ErrorResponse

class FieldValidationError(ValueError):
    """
    Must be used in validators to ensure proper error structure
    """

    def __init__(self, *, reason: ErrorReason, message: str, errors: Optional[List['FieldValidationError']] = None):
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
            details: Optional[Dict[str, List[ErrorDetail]]] = None
    ):
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details
        super().__init__(message)

    def to_response(self) -> JSONResponse:
        """Convert exception to JSONResponse"""
        error_response = ErrorResponse(
            code=self.code,
            message=self.message,
            details=self.details
        )
        return JSONResponse(
            status_code=self.status_code,
            content=error_response.model_dump(exclude_none=True)
        )
