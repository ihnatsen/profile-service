from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette import status

from app.core.exceptions.base_exceptions import AppException, FieldValidationError
from app.core.exceptions.custom_exceptions import ValidationException
from app.core.enums.errors import ErrorCategory, ErrorReason, ErrorField
from app.core.error_handling.error_builder import ErrorDetailBuilder
from app.core.mappers.error import ERROR_MESSAGES


def _is_registration_address_path(request: Request) -> bool:
    return request.url.path.endswith("/registration/address")


def _get_field_and_path(loc: tuple) -> tuple[str, str]:
    field = "unknown"
    field_path = ".".join(
        str(item)
        for item in loc
        if item not in ("body", "query", "path", "header", "cookie")
    )
    for item in reversed(loc):
        if isinstance(item, str) and item not in (
            "body", "query", "path", "header", "cookie"
        ):
            field = item
            break
    return field, field_path


def _get_error_field(field: str) -> ErrorField:
    try:
        return ErrorField(field)
    except ValueError:
        return ErrorField.BODY


def _handle_field_validation_error(
    field: str, ctx_error: FieldValidationError, details: dict
) -> None:
    error_field = _get_error_field(field)
    for validation_error in ctx_error.errors:
        details[field].append(
            ErrorDetailBuilder.create(
                ErrorCategory.VALIDATION,
                error_field,
                validation_error.reason,
                validation_error.message,
            )
        )


def _handle_single_error(
    field: str, error: dict, ctx_error, details: dict
) -> None:
    try:
        reason = ctx_error.reason if ctx_error else ErrorReason.INVALID
    except AttributeError:
        reason = ErrorReason.INVALID

    if "json_invalid" in error["type"]:
        reason = ErrorReason.REQUIRED

    error_field = _get_error_field(field)
    error_msg = error["msg"].removeprefix("Value error, ")
    details[field].append(
        ErrorDetailBuilder.create(
            ErrorCategory.VALIDATION, error_field, reason, error_msg
        )
    )


def _process_error(
    error: dict,
    details: dict,
    flat_validation_details: dict,
) -> bool:
    loc = error["loc"]
    field, field_path = _get_field_and_path(loc)

    if field not in details:
        details[field] = []

    error_msg = error["msg"].removeprefix("Value error, ")
    if error_msg.startswith("validation."):
        flat_validation_details[field_path] = {
            "key": error_msg,
            "message": ERROR_MESSAGES.get(error_msg, "Validation error"),
        }
        return True

    ctx_error = error.get("ctx", {}).get("error")
    if isinstance(ctx_error, FieldValidationError) and hasattr(ctx_error, "errors"):
        _handle_field_validation_error(field, ctx_error, details)
    else:
        _handle_single_error(field, error, ctx_error, details)
    return False


def register_exception_handlers(app: FastAPI):
    @app.exception_handler(AppException)
    async def app_exception_handler(_request: Request, exc: AppException):
        """Global exception handler for custom AppException"""
        return exc.to_response()

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        if _is_registration_address_path(request) and isinstance(exc.detail, dict) and {
            "code", "message", "details",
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
        details: dict = {}
        flat_validation_details: dict = {}
        has_flat_validation_errors = False

        for error in exc.errors():
            is_flat = _process_error(error, details, flat_validation_details)
            if is_flat:
                has_flat_validation_errors = True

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
