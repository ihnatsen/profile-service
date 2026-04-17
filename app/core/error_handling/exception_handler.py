from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette import status

from app.core.exceptions.base_exceptions import AppException, FieldValidationError
from app.core.exceptions.custom_exceptions import ValidationException
from app.core.enums.errors import ErrorCategory, ErrorReason, ErrorField
from app.core.error_handling.error_builder import ErrorDetailBuilder
from app.core.mappers.error import ERROR_MESSAGES


def register_exception_handlers(app: FastAPI):
    def _is_registration_address_path(request: Request) -> bool:
        return request.url.path.endswith("/registration/address")

    @app.exception_handler(AppException)
    async def app_exception_handler(_request: Request, exc: AppException):
        """Global exception handler for custom AppException"""
        return exc.to_response()

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        if _is_registration_address_path(request) and isinstance(exc.detail, dict) and {
            "code",
            "message",
            "details",
        }.issubset(exc.detail.keys()):
            return JSONResponse(status_code=exc.status_code, content=exc.detail)

        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail},
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ):
        """
        Convert FastAPI/Pydantic validation errors to our custom format.
        Note: This handler should primarily catch errors from custom validators.
        All validation logic and error messages should be defined in field validators.
        """
        details: dict = {}
        flat_validation_details: dict = {}
        has_flat_validation_errors = False

        for error in exc.errors():
            loc = error["loc"]
            field = "unknown"
            field_path = ".".join(
                str(item)
                for item in loc
                if item not in ("body", "query", "path", "header", "cookie")
            )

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
            if error_msg.startswith("validation."):
                flat_validation_details[field_path] = {
                    "key": error_msg,
                    "message": ERROR_MESSAGES.get(error_msg, "Validation error"),
                }
                has_flat_validation_errors = True
                continue

            # Check if this is our custom FieldValidationError with multiple errors
            ctx_error = error.get("ctx", {}).get("error")

            if isinstance(ctx_error, FieldValidationError) and hasattr(
                ctx_error, "errors"
            ):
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
                            validation_error.message,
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
                        ErrorCategory.VALIDATION, error_field, reason, error_msg
                    )
                )

        if _is_registration_address_path(request) and has_flat_validation_errors:
            return JSONResponse(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                content={
                    "code": "VALIDATION_ERROR",
                    "message": "Validation fails",
                    "details": flat_validation_details,
                },
            )

        exception = ValidationException(details=details)
        return exception.to_response()
