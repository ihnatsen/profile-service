from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError

from app.core.exceptions.base_exceptions import AppException, FieldValidationError
from app.core.exceptions.custom_exceptions import ValidationException
from app.core.enums.errors import ErrorCategory, ErrorReason, ErrorField
from app.core.error_handling.error_builder import ErrorDetailBuilder


def register_exception_handlers(app: FastAPI):
    @app.exception_handler(AppException)
    async def app_exception_handler(_request: Request, exc: AppException):
        """Global exception handler for custom AppException"""
        return exc.to_response()

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(_request: Request, exc: RequestValidationError):
        """
        Convert FastAPI/Pydantic validation errors to our custom format.
        Note: This handler should primarily catch errors from custom validators.
        All validation logic and error messages should be defined in field validators.
        """
        details: dict = {}

        for error in exc.errors():
            loc = error["loc"]
            field = "unknown"

            for item in reversed(loc):
                if isinstance(item, str) and item not in (
                    "body",
                    "query",
                    "path",
                    "header",
                    "cookie",
                ):
                    field = item
                    break

            if field not in details:
                details[field] = []

            error_type = error["type"]
            error_msg = error["msg"].removeprefix("Value error, ")

            # Check if this is our custom FieldValidationError with multiple errors
            ctx_error = error.get("ctx", {}).get("error")

            if isinstance(ctx_error, FieldValidationError) and hasattr(ctx_error, 'errors'):
                # Handle multiple errors from the same field
                try:
                    error_field = ErrorField(field)
                except ValueError:
                    error_field = ErrorField.BODY

                for validation_error in ctx_error.errors:
                    details[field].append(
                        ErrorDetailBuilder.create(
                            ErrorCategory.VALIDATION,
                            error_field,
                            validation_error.reason,
                            validation_error.message
                        )
                    )
            else:
                # Handle single error (legacy or standard Pydantic errors)
                try:
                    reason = ctx_error.reason if ctx_error else ErrorReason.INVALID
                except AttributeError:
                    reason = ErrorReason.INVALID

                if "json_invalid" in error_type:
                    reason = ErrorReason.REQUIRED

                try:
                    error_field = ErrorField(field)
                except ValueError:
                    error_field = ErrorField.BODY

                details[field].append(
                    ErrorDetailBuilder.create(
                        ErrorCategory.VALIDATION,
                        error_field,
                        reason,
                        error_msg
                    )
                )

        exception = ValidationException(details=details)
        return exception.to_response()
