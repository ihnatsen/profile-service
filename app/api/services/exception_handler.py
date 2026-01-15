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
        details = {}

        for error in exc.errors():
            # Extract field name from location tuple
            # loc can be like ('body', 'field_name') or ('body', 'nested', 0, 'field')
            # We want to get the actual field name, skipping 'body' and numeric indices
            loc = error['loc']
            field = 'unknown'

            # Find the first string field name that's not 'body', 'query', 'path', 'header'
            for item in reversed(loc):
                if isinstance(item, str) and item not in ('body', 'query', 'path', 'header', 'cookie'):
                    field = item
                    break

            if field not in details:
                details[field] = []

            # Get error message from custom validator (ValueError message)
            error_type = error['type']
            error_msg = error['msg'].removeprefix("Value error, ") #Getting rid of 'Value Error, ' part from the message


            # For value_error type (raised by custom validators), use the custom message
            # All other Pydantic errors should ideally not occur if validators are properly implemented
            if 'value_error' in error_type:
                # This is from our custom validator - use the message as-is
                reason = ErrorReason.INVALID
            else:
                # Pydantic built-in validation caught something
                # This shouldn't happen often if all validation is in custom validators
                # But we handle it gracefully
                reason = ErrorReason.INVALID
                if 'json_invalid' in error_type:
                    reason = ErrorReason.REQUIRED


            # Try to use the field as ErrorField enum, fallback to string
            try:
                error_field = ErrorField(field)
            except ValueError:
                # Field not in enum, use a generic field or add it to enum
                error_field = ErrorField.BODY  # fallback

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

