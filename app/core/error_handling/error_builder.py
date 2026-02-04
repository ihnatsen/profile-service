from app.core.enums.errors import ErrorCategory, ErrorReason, ErrorField
from app.core.error_handling.error_model import ErrorDetail


class ErrorDetailBuilder:
    """Builder for constructing error details with structured keys"""

    @staticmethod
    def build_key(category: ErrorCategory, field: ErrorField, reason: ErrorReason) -> str:
        """Construct error key from components"""
        return f"{category.value}.{field.value}.{reason.value}"

    @staticmethod
    def create(
            category: ErrorCategory,
            field: ErrorField,
            reason: ErrorReason,
            message: str
    ) -> ErrorDetail:
        """Create an ErrorDetail with auto-generated key"""
        key = ErrorDetailBuilder.build_key(category, field, reason)
        return ErrorDetail(key=key, message=message)