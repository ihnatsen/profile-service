import pytest
from fastapi import HTTPException, Request
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from starlette import status

from app.api.schemas.user_address_schema import AddressInfo
from app.api.services import user_address_service
from app.api.services.user_address_service import (
    validate_and_save_address,
    validate_postal_matches_city,
)
from app.core.error_handling.exception_handler import register_exception_handlers


class _FakeResult:
    def __init__(self, rows):
        self._rows = rows

    def scalars(self):
        return self

    def all(self):
        return self._rows


class _FakeSession:
    def __init__(self, rows):
        self._rows = rows

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return None

    async def execute(self, *_args, **_kwargs):
        return _FakeResult(self._rows)


@pytest.mark.asyncio
async def test_validate_postal_matches_city_returns_postal_mismatch_for_city_postal_pair(
    monkeypatch,
):
    monkeypatch.setattr(
        user_address_service,
        "async_session_local",
        lambda: _FakeSession(["Bialystok"]),
    )

    with pytest.raises(HTTPException) as exc_info:
        await validate_postal_matches_city("Registration", "15-001", "Warszawa")

    assert exc_info.value.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    assert exc_info.value.detail == "validation.postalCode.mismatch"


@pytest.mark.asyncio
async def test_validate_and_save_address_uses_postal_code_field_for_mismatch(monkeypatch):
    async def _raise_mismatch(*_args, **_kwargs):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="validation.postalCode.mismatch",
        )

    monkeypatch.setattr(
        user_address_service,
        "validate_postal_matches_city",
        _raise_mismatch,
    )

    body = AddressInfo.model_validate(
        {
            "registrationAddress": {
                "street": "Centralna",
                "houseNumber": "10A",
                "apartment": "4B",
                "country": "Poland",
                "postalCode": "15-001",
                "city": "Warszawa",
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

    with pytest.raises(HTTPException) as exc_info:
        await validate_and_save_address(body)

    assert exc_info.value.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    assert exc_info.value.detail == {
        "code": "VALIDATION_ERROR",
        "message": "Validation fails",
        "details": {
            "registrationAddress.postalCode": {
                "key": "validation.postalCode.mismatch",
                "message": "Invalid postal code for this city",
            }
        },
    }


@pytest.mark.asyncio
async def test_http_exception_handler_unwraps_structured_payload():
    captured_handlers = {}

    class _FakeApp:
        def exception_handler(self, exc_class):
            def decorator(func):
                captured_handlers[exc_class] = func
                return func

            return decorator

    register_exception_handlers(_FakeApp())

    request = Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/structured-error",
            "headers": [],
        }
    )
    response = await captured_handlers[HTTPException](
        request,
        HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "VALIDATION_ERROR",
                "message": "Validation fails",
                "details": {
                    "registrationAddress.postalCode": {
                        "key": "validation.postalCode.mismatch",
                        "message": "Invalid postal code for this city",
                    }
                },
            },
        ),
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    assert response.body.decode() == (
        '{"code":"VALIDATION_ERROR","message":"Validation fails",'
        '"details":{"registrationAddress.postalCode":'
        '{"key":"validation.postalCode.mismatch",'
        '"message":"Invalid postal code for this city"}}}'
    )


@pytest.mark.asyncio
async def test_http_exception_handler_keeps_legacy_detail_for_non_address_paths():
    captured_handlers = {}

    class _FakeApp:
        def exception_handler(self, exc_class):
            def decorator(func):
                captured_handlers[exc_class] = func
                return func

            return decorator

    register_exception_handlers(_FakeApp())

    request = Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/auth/sign-in",
            "headers": [],
        }
    )
    response = await captured_handlers[HTTPException](
        request,
        HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "VALIDATION_ERROR",
                "message": "Validation fails",
                "details": {
                    "registrationAddress.postalCode": {
                        "key": "validation.postalCode.mismatch",
                        "message": "Invalid postal code for this city",
                    }
                },
            },
        ),
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    assert response.body.decode() == (
        '{"detail":{"code":"VALIDATION_ERROR","message":"Validation fails",'
        '"details":{"registrationAddress.postalCode":'
        '{"key":"validation.postalCode.mismatch",'
        '"message":"Invalid postal code for this city"}}}}'
    )


def test_expected_payload_shape_for_postal_mismatch_reference():
    assert {
        "code": "VALIDATION_ERROR",
        "message": "Validation fails",
        "details": {
            "registrationAddress.postalCode": {
                "key": "validation.postalCode.mismatch",
                "message": "Invalid postal code for this city",
            }
        },
    }


@pytest.mark.asyncio
async def test_request_validation_handler_returns_frontend_friendly_city_payload():
    captured_handlers = {}

    class _FakeApp:
        def exception_handler(self, exc_class):
            def decorator(func):
                captured_handlers[exc_class] = func
                return func

            return decorator

    register_exception_handlers(_FakeApp())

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
        request_validation_error = RequestValidationError(exc.errors())

    request = Request(
        {
            "type": "http",
            "method": "POST",
            "path": "/registration/address",
            "headers": [],
        }
    )
    response = await captured_handlers[RequestValidationError](
        request,
        request_validation_error,
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    assert response.body.decode() == (
        '{"code":"VALIDATION_ERROR","message":"Validation fails",'
        '"details":{"registrationAddress.city":{"key":"validation.city",'
        '"message":"Invalid city name"}}}'
    )


@pytest.mark.asyncio
async def test_request_validation_handler_keeps_default_shape_for_non_address_paths():
    captured_handlers = {}

    class _FakeApp:
        def exception_handler(self, exc_class):
            def decorator(func):
                captured_handlers[exc_class] = func
                return func

            return decorator

    register_exception_handlers(_FakeApp())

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
        request_validation_error = RequestValidationError(exc.errors())

    request = Request(
        {
            "type": "http",
            "method": "POST",
            "path": "/auth/sign-up",
            "headers": [],
        }
    )
    response = await captured_handlers[RequestValidationError](
        request,
        request_validation_error,
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    assert response.body.decode() == (
        '{"code":"VALIDATION_ERROR","message":"Validation Error",'
        '"details":{"city":[{"key":"validation.body.invalid",'
        '"message":"validation.city"}]}}'
    )
