import pytest
from fastapi import HTTPException
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from starlette import status

from app.api.schemas.user_address_schema import AddressInfo
from app.tests.fixtures.constants import ErrorConstants


def create_validation_error_with_city_error():
    try:
        AddressInfo.model_validate(
            {
                "registrationAddress": {
                    "street": "Centralna",
                    "houseNumber": "10A",
                    "apartment": "4B",
                    "country": "Poland",
                    "postalCode": "00-001",
                    "city": "W@rszawa",
                    "type": "registration",
                },
                "billingAddress": {
                    "street": "Centralna",
                    "houseNumber": "10A",
                    "apartment": "4B",
                    "country": "Poland",
                    "postalCode": "00-001",
                    "city": "Warszawa",
                    "type": "registration",
                },
                "billingSameAsRegistration": True,
            }
        )
        pytest.fail("Expected validation error for invalid city")
    except ValidationError as exc:
        return RequestValidationError(exc.errors())


def create_http_exception_with_structured_detail():
    return HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        detail={
            "code": ErrorConstants.VALIDATION_ERROR_CODE,
            "message": ErrorConstants.VALIDATION_FAILS,
            "details": {
                ErrorConstants.REGISTRATION_ADDRESS_POSTAL_CODE: {
                    "key": ErrorConstants.POSTAL_CODE_MISMATCH,
                    "message": ErrorConstants.INVALID_POSTAL_CODE,
                }
            },
        },
    )


def create_expected_error_detail():
    return {
        "code": ErrorConstants.VALIDATION_ERROR_CODE,
        "message": ErrorConstants.VALIDATION_FAILS,
        "details": {
            ErrorConstants.REGISTRATION_ADDRESS_POSTAL_CODE: {
                "key": ErrorConstants.POSTAL_CODE_MISMATCH,
                "message": ErrorConstants.INVALID_POSTAL_CODE,
            }
        },
    }
