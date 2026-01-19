from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError

from app.core.exceptions import AppException, ValidationException
from app.core.enums.errors import ErrorCategory, ErrorReason, ErrorField
from app.api.services.error_builder import ErrorDetailBuilder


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
            loc = error['loc']
            field = 'unknown'

            for item in reversed(loc):
                if isinstance(item, str) and item not in ('body', 'query', 'path', 'header', 'cookie'):
                    field = item
                    break

            if field not in details:
                details[field] = []

            error_type = error['type']
            error_msg = error['msg'].removeprefix("Value error, ")


            # For value_error type (raised by custom validators), use the custom message
            # To use custom messages avoid Pydantic validations and create proper validators
            if 'value_error' in error_type:
                reason = ErrorReason.INVALID
            else:
                # Pydantic built-in validation caught something
                # This shouldn't happen often if all validation is in custom validators
                reason = ErrorReason.INVALID
                if 'json_invalid' in error_type:
                    reason = ErrorReason.REQUIRED


            try:
                error_field = ErrorField(field)
            except ValueError:
                error_field = ErrorField.BODY  # fallback for when field is not identified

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

