import pytest
from fastapi import HTTPException
from fastapi.exceptions import RequestValidationError
from starlette import status

from app.api.schemas.user_address_schema import AddressInfo
from app.api.services import user_address_service
from app.tests.fixtures.constants import (
    ErrorConstants,
    RedisKeyConstants,
    RouteConstants,
)
from app.tests.tests.helpers.error_builders import (
    create_expected_error_detail,
    create_http_exception_with_structured_detail,
    create_validation_error_with_city_error,
)


class TestPostalCodeValidation:

    @pytest.mark.asyncio
    async def test_validate_postal_matches_city_returns_postal_mismatch_for_city_postal_pair(
        self, monkeypatch, fake_db_session
    ):
        monkeypatch.setattr(
            user_address_service,
            "async_session_local",
            lambda: fake_db_session(["Bialystok"]),
        )

        with pytest.raises(HTTPException) as exc_info:
            await user_address_service.validate_postal_matches_city(
                "Registration", "15-001", "Warszawa"
            )

        assert exc_info.value.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert exc_info.value.detail == ErrorConstants.POSTAL_CODE_MISMATCH

    @pytest.mark.asyncio
    async def test_does_not_raise_for_valid_postal_city_pair(
        self, monkeypatch, fake_db_session
    ):
        monkeypatch.setattr(
            user_address_service,
            "async_session_local",
            lambda: fake_db_session(["Warszawa"]),
        )

        await user_address_service.validate_postal_matches_city(
            "Registration", "00-001", "Warszawa"
        )

    @pytest.mark.asyncio
    async def test_raises_when_postal_not_found_in_db(
        self, monkeypatch, fake_db_session
    ):
        monkeypatch.setattr(
            user_address_service,
            "async_session_local",
            lambda: fake_db_session([]),
        )

        with pytest.raises(HTTPException) as exc_info:
            await user_address_service.validate_postal_matches_city(
                "Registration", "99-999", "Warszawa"
            )

        assert exc_info.value.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert exc_info.value.detail == ErrorConstants.POSTAL_CODE_MISMATCH

    @pytest.mark.asyncio
    async def test_raises_when_postal_is_empty(self):
        with pytest.raises(HTTPException) as exc_info:
            await user_address_service.validate_postal_matches_city(
                "Registration", "", "Warszawa"
            )

        assert exc_info.value.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert exc_info.value.detail == ErrorConstants.POSTAL_CODE_MISMATCH


class TestValidateAndSaveAddress:

    @pytest.mark.asyncio
    async def test_validate_and_save_address_uses_postal_code_field_for_mismatch(
        self, monkeypatch, complete_address_info
    ):
        async def _raise_mismatch(*_args, **_kwargs):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=ErrorConstants.POSTAL_CODE_MISMATCH,
            )

        monkeypatch.setattr(
            user_address_service,
            "validate_postal_matches_city",
            _raise_mismatch,
        )

        body = AddressInfo.model_validate(complete_address_info())

        with pytest.raises(HTTPException) as exc_info:
            await user_address_service.validate_and_save_address(body)

        assert exc_info.value.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert exc_info.value.detail == create_expected_error_detail()

    @pytest.mark.asyncio
    async def test_does_not_raise_for_valid_address(
        self, monkeypatch, complete_address_info
    ):
        async def _no_error(*_args, **_kwargs):
            pass

        monkeypatch.setattr(
            user_address_service,
            "validate_postal_matches_city",
            _no_error,
        )

        body = AddressInfo.model_validate(complete_address_info())

        await user_address_service.validate_and_save_address(body)

    @pytest.mark.asyncio
    async def test_billing_mismatch_raises_for_billing_address_postal_field(
        self,
        monkeypatch,
        complete_address_info,
        billing_address_data,
        valid_address_data,
    ):
        call_count = 0

        async def _raise_on_billing(*_args, **_kwargs):
            nonlocal call_count
            call_count += 1
            if call_count > 1:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=ErrorConstants.POSTAL_CODE_MISMATCH,
                )

        monkeypatch.setattr(
            user_address_service,
            "validate_postal_matches_city",
            _raise_on_billing,
        )

        body = AddressInfo.model_validate(
            complete_address_info(
                registration_data=valid_address_data,
                billing_data=billing_address_data,
                billing_same=False,
            )
        )

        with pytest.raises(HTTPException) as exc_info:
            await user_address_service.validate_and_save_address(body)

        assert exc_info.value.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        assert (
            ErrorConstants.BILLING_ADDRESS_POSTAL_CODE
            in exc_info.value.detail["details"]
        )


class TestHTTPExceptionHandler:

    @pytest.mark.asyncio
    async def test_http_exception_handler_unwraps_structured_payload(
        self, exception_handlers, mock_request
    ):
        request = mock_request(RouteConstants.ADDRESS_REGISTRATION_PATH)
        response = await exception_handlers[HTTPException](
            request,
            create_http_exception_with_structured_detail(),
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        response_body = response.body.decode()
        assert f'"code":"{ErrorConstants.VALIDATION_ERROR_CODE}"' in response_body
        assert f'"key":"{ErrorConstants.POSTAL_CODE_MISMATCH}"' in response_body

    @pytest.mark.asyncio
    async def test_http_exception_handler_keeps_legacy_detail_for_non_address_paths(
        self, exception_handlers, mock_request
    ):
        request = mock_request(RouteConstants.AUTH_SIGN_IN_PATH)
        response = await exception_handlers[HTTPException](
            request,
            create_http_exception_with_structured_detail(),
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        response_body = response.body.decode()
        assert '"detail":{' in response_body
        assert f'"code":"{ErrorConstants.VALIDATION_ERROR_CODE}"' in response_body


class TestRequestValidationHandler:

    @pytest.mark.asyncio
    async def test_request_validation_handler_returns_frontend_friendly_city_payload(
        self, exception_handlers, mock_request
    ):
        request = mock_request(RouteConstants.ADDRESS_REGISTRATION_PATH)
        response = await exception_handlers[RequestValidationError](
            request,
            create_validation_error_with_city_error(),
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        response_body = response.body.decode()
        assert f'"code":"{ErrorConstants.VALIDATION_ERROR_CODE}"' in response_body
        assert '"key":"validation.city"' in response_body
        assert '"message":"Invalid city name"' in response_body

    @pytest.mark.asyncio
    async def test_request_validation_handler_keeps_default_shape_for_non_address_paths(
        self, exception_handlers, mock_request
    ):
        request = mock_request(RouteConstants.AUTH_SIGN_UP_PATH)
        response = await exception_handlers[RequestValidationError](
            request,
            create_validation_error_with_city_error(),
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        response_body = response.body.decode()
        assert f'"code":"{ErrorConstants.VALIDATION_ERROR_CODE}"' in response_body
        assert '"message":"Validation Error"' in response_body
        assert '"details":{"city":[]}' in response_body


class TestTempAddressRedisOperations:

    @pytest.mark.asyncio
    async def test_save_temp_address_stores_data_in_redis(
        self, monkeypatch, mock_redis_client, complete_address_info
    ):
        monkeypatch.setattr(user_address_service, "redis_client", mock_redis_client)
        address = AddressInfo.model_validate(complete_address_info())

        await user_address_service.save_temp_address("session-abc", address)

        mock_redis_client.set.assert_called_once()
        key = mock_redis_client.set.call_args[0][0]
        expected_key = RedisKeyConstants.REGISTRATION_ADDRESS_KEY.format("session-abc")
        assert key == expected_key

    @pytest.mark.asyncio
    async def test_get_temp_address_returns_address_when_cached(
        self, monkeypatch, mock_redis_client, complete_address_info
    ):
        address = AddressInfo.model_validate(complete_address_info())
        mock_redis_client.get.return_value = address.model_dump_json()
        monkeypatch.setattr(user_address_service, "redis_client", mock_redis_client)

        result = await user_address_service.get_temp_address("session-abc")

        assert result is not None
        assert result.registration_address.city == "Warszawa"

    @pytest.mark.asyncio
    async def test_get_temp_address_returns_none_when_not_cached(
        self, monkeypatch, mock_redis_client
    ):
        mock_redis_client.get.return_value = None
        monkeypatch.setattr(user_address_service, "redis_client", mock_redis_client)

        result = await user_address_service.get_temp_address("session-abc")

        assert result is None

    @pytest.mark.asyncio
    async def test_clear_temp_address_deletes_redis_key(
        self, monkeypatch, mock_redis_client
    ):
        monkeypatch.setattr(user_address_service, "redis_client", mock_redis_client)

        await user_address_service.clear_temp_address("session-abc")

        expected_key = RedisKeyConstants.REGISTRATION_ADDRESS_KEY.format("session-abc")
        mock_redis_client.delete.assert_called_once_with(expected_key)


def test_expected_payload_shape_for_postal_mismatch_reference():
    expected_payload = {
        "code": ErrorConstants.VALIDATION_ERROR_CODE,
        "message": ErrorConstants.VALIDATION_FAILS,
        "details": {
            ErrorConstants.REGISTRATION_ADDRESS_POSTAL_CODE: {
                "key": ErrorConstants.POSTAL_CODE_MISMATCH,
                "message": ErrorConstants.INVALID_POSTAL_CODE,
            }
        },
    }
    assert expected_payload["code"] == ErrorConstants.VALIDATION_ERROR_CODE
    assert (
        ErrorConstants.REGISTRATION_ADDRESS_POSTAL_CODE in expected_payload["details"]
    )
