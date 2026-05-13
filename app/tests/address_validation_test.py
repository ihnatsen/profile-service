import pytest
from fastapi import HTTPException, Request
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from starlette import status
from unittest.mock import AsyncMock

from app.api.schemas.user_address_schema import AddressInfo
from app.api.services import user_address_service
from app.api.services.user_address_service import (
    validate_and_save_address,
    validate_postal_matches_city,
    save_temp_address,
    get_temp_address,
    clear_temp_address,
)
from app.core.error_handling.exception_handler import register_exception_handlers


_VALID_ADDRESS_DATA = {
    "street": "Centralna",
    "houseNumber": "10A",
    "apartment": "4B",
    "country": "Poland",
    "postalCode": "00-001",
    "city": "Warszawa",
    "type": "registration",
}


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
            "path": "/registration/address",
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
        '"details":{"city":[]}}'
    )


class TestTempAddressRedisOperations:
    @pytest.mark.asyncio
    async def test_save_temp_address_stores_data_in_redis(self, monkeypatch):
        mock_redis = AsyncMock()
        monkeypatch.setattr(user_address_service, "redis_client", mock_redis)
        address = AddressInfo.model_validate({
            "registrationAddress": _VALID_ADDRESS_DATA,
            "billingAddress": _VALID_ADDRESS_DATA,
            "billingSameAsRegistration": True,
        })

        await save_temp_address("session-abc", address)

        mock_redis.set.assert_called_once()
        key = mock_redis.set.call_args[0][0]
        assert key == "registration:session-abc:address"

    @pytest.mark.asyncio
    async def test_get_temp_address_returns_address_when_cached(self, monkeypatch):
        address = AddressInfo.model_validate({
            "registrationAddress": _VALID_ADDRESS_DATA,
            "billingAddress": _VALID_ADDRESS_DATA,
            "billingSameAsRegistration": True,
        })
        mock_redis = AsyncMock()
        mock_redis.get.return_value = address.model_dump_json()
        monkeypatch.setattr(user_address_service, "redis_client", mock_redis)

        result = await get_temp_address("session-abc")

        assert result is not None
        assert result.registration_address.city == "Warszawa"

    @pytest.mark.asyncio
    async def test_get_temp_address_returns_none_when_not_cached(self, monkeypatch):
        mock_redis = AsyncMock()
        mock_redis.get.return_value = None
        monkeypatch.setattr(user_address_service, "redis_client", mock_redis)

        result = await get_temp_address("session-abc")

        assert result is None

    @pytest.mark.asyncio
    async def test_clear_temp_address_deletes_redis_key(self, monkeypatch):
        mock_redis = AsyncMock()
        monkeypatch.setattr(user_address_service, "redis_client", mock_redis)

        await clear_temp_address("session-abc")

        mock_redis.delete.assert_called_once_with("registration:session-abc:address")


class TestValidatePostalMatchesCity:
    @pytest.mark.asyncio
    async def test_does_not_raise_for_valid_postal_city_pair(self, monkeypatch):
        monkeypatch.setattr(
            user_address_service,
            "async_session_local",
            lambda: _FakeSession(["Warszawa"]),
        )

        await validate_postal_matches_city("Registration", "00-001", "Warszawa")

    @pytest.mark.asyncio
    async def test_raises_when_postal_not_found_in_db(self, monkeypatch):
        monkeypatch.setattr(
            user_address_service,
            "async_session_local",
            lambda: _FakeSession([]),
        )

        with pytest.raises(HTTPException) as exc_info:
            await validate_postal_matches_city("Registration", "99-999", "Warszawa")

        assert exc_info.value.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert exc_info.value.detail == "validation.postalCode.mismatch"

    @pytest.mark.asyncio
    async def test_raises_when_postal_is_empty(self):
        with pytest.raises(HTTPException) as exc_info:
            await validate_postal_matches_city("Registration", "", "Warszawa")

        assert exc_info.value.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert exc_info.value.detail == "validation.postalCode.mismatch"


class TestValidateAndSaveAddress:
    @pytest.mark.asyncio
    async def test_does_not_raise_for_valid_address(self, monkeypatch):
        async def _no_error(*_args, **_kwargs):
            pass

        monkeypatch.setattr(
            user_address_service,
            "validate_postal_matches_city",
            _no_error,
        )
        body = AddressInfo.model_validate({
            "registrationAddress": _VALID_ADDRESS_DATA,
            "billingAddress": _VALID_ADDRESS_DATA,
            "billingSameAsRegistration": True,
        })

        await validate_and_save_address(body)

    @pytest.mark.asyncio
    async def test_billing_mismatch_raises_for_billing_address_postal_field(self, monkeypatch):
        call_count = 0

        async def _raise_on_billing(*_args, **_kwargs):
            nonlocal call_count
            call_count += 1
            if call_count > 1:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="validation.postalCode.mismatch",
                )

        monkeypatch.setattr(
            user_address_service,
            "validate_postal_matches_city",
            _raise_on_billing,
        )
        body = AddressInfo.model_validate({
            "registrationAddress": _VALID_ADDRESS_DATA,
            "billingAddress": {
                "street": "Polna",
                "houseNumber": "5",
                "apartment": "1A",
                "country": "Poland",
                "postalCode": "15-001",
                "city": "Bialystok",
                "type": "billing",
            },
            "billingSameAsRegistration": False,
        })

        with pytest.raises(HTTPException) as exc_info:
            await validate_and_save_address(body)

        assert exc_info.value.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert "billingAddress.postalCode" in exc_info.value.detail["details"]
