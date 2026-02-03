from typing import Any, Dict


class ContactError(Exception):
    """Base exception for registration-related errors."""


class ContactStorageError(ContactError):
    """Raised when storing or retrieving registration info fails."""


class ContactNotFoundError(ContactError):
    """Raised when registration info does not exist or has expired."""


class ValidationError(Exception):
    """Custom validation error with structured response."""

    def __init__(self, *, code: str, message: str, details: Dict[str, Any]):
        self.code = code
        self.message = message
        self.details = details
        super().__init__(message)
