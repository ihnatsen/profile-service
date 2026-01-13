from typing import Union
from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette import status
from starlette.responses import Response

ERROR_MESSAGES = {
    "validation.city": "Invalid city name",
    "validation.street": "Invalid street name",
    "validation.houseNumber": "Invalid house number",
    "validation.apartment": "Invalid flat number",
    "validation.postalCode.format": "Wrong postal code format",
    "validation.postalCode.mismatch": "Invalid postal code for this city",
}


async def validation_exception_handler(
        request: Request,
        exc: RequestValidationError  # type: ignore[override]
) -> Response:
    """
    Custom handler for Pydantic validation errors.
    Converts default Pydantic errors to the custom format required.
    """
    formatted_errors = {}

    for error in exc.errors():
        loc = error["loc"]
        msg = error["msg"]

        # Skip 'body' from location path
        if loc[0] == "body":
            loc = loc[1:]

        # Build field path
        field_path = ".".join(str(part) for part in loc)

        # Map field names to match frontend naming convention
        field_path = field_path.replace("registration", "registrationAddress")
        field_path = field_path.replace("billing", "billingAddress")
        field_path = field_path.replace("house_number", "houseNumber")
        field_path = field_path.replace("postal_code", "postalCode")

        # Extract error key from message if it's our custom validation
        # Our validators raise ValueError with the key as the message
        error_key = msg if msg.startswith("validation.") else "validation.unknown"

        formatted_errors[field_path] = {
            "key": error_key,
            "message": ERROR_MESSAGES.get(error_key, "Validation error")
        }

    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "code": "VALIDATION_ERROR",
            "message": "Validation failed",
            "details": formatted_errors
        }
    )