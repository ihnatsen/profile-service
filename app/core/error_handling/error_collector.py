from typing import List, Set, Tuple

from app.core.enums.errors import ErrorReason
from app.core.exceptions.base_exceptions import FieldValidationError


class ValidationErrorCollector:
    """Collects validation errors without immediately raising them"""

    def __init__(self) -> None:
        self.errors: List[FieldValidationError] = []
        self._seen: Set[Tuple[ErrorReason, str]] = set()  # Track unique errors

    def add_error(self, reason: ErrorReason, message: str) -> None:
        """Add a validation error to the collection (only if not duplicate)"""
        error_signature = (reason, message)

        # Only add if we haven't seen this exact error before
        if error_signature not in self._seen:
            self._seen.add(error_signature)
            self.errors.append(FieldValidationError(reason=reason, message=message))

    def has_errors(self) -> bool:
        """Check if any errors were collected"""
        return len(self.errors) > 0

    def get_errors(self) -> List[FieldValidationError]:
        """Get all collected errors"""
        return self.errors

    def raise_if_errors(self) -> None:
        """Raise an exception containing all collected errors"""
        if self.has_errors():
            # Create a single exception that holds all errors
            first_error = self.errors[0]
            raise FieldValidationError(
                reason=first_error.reason,
                message=first_error.message,
                errors=self.errors,  # Pass all unique errors
            )
