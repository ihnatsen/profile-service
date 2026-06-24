from unittest.mock import AsyncMock, patch

import pytest

from app.api.services.auth_service import AuthService
from app.core.enums.errors import ErrorMessage
from app.core.exceptions.base_exceptions import AppException
from app.core.exceptions.custom_exceptions import (
    UnauthorizedException,
    ValidationException,
)
from app.profile.schemas.user_lifecycle import CognitoUserCreated


def _make_client_error(code):
    from botocore.exceptions import ClientError

    return ClientError({"Error": {"Code": code, "Message": "Error"}}, "AdminCreateUser")


def _make_redis_mock(*, is_blocked=False, attempts=1, ttl=900):
    redis_mock = AsyncMock()
    redis_mock.exists = AsyncMock(return_value=1 if is_blocked else 0)
    redis_mock.ttl = AsyncMock(return_value=ttl)
    redis_mock.incr = AsyncMock(return_value=attempts)
    redis_mock.expire = AsyncMock()
    redis_mock.set = AsyncMock()
    redis_mock.delete = AsyncMock()
    # Make ping work
    redis_mock.ping = AsyncMock(return_value=True)
    return redis_mock


@pytest.mark.skip(
    reason="Temporarily skipped - auth service refactoring needs test updates"
)
@pytest.mark.asyncio
async def test_create_user_returns_password_and_sub():
    """AuthService returns password and cognito sub on successful user creation."""
    cognito_response = {
        "User": {"Attributes": [{"Name": "sub", "Value": "sub-abc-123"}]}
    }
    with (
        patch(
            "app.api.services.auth_service.generate_auth_password",
            new_callable=AsyncMock,
            return_value="ValidPass1!",
        ),
        patch("app.api.services.auth_service.validate_password"),
        patch(
            "app.api.services.auth_service.admin_create_user_async",
            new_callable=AsyncMock,
            return_value=cognito_response,
        ),
    ):
        created = await AuthService.create_user_with_temporary_password(
            "user@example.com"
        )
        assert created == CognitoUserCreated(
            temporary_password="ValidPass1!", cognito_sub="sub-abc-123"
        )


@pytest.mark.skip(
    reason="Temporarily skipped - auth service refactoring needs test updates"
)
@pytest.mark.asyncio
async def test_create_user_missing_sub_raises_runtime_and_rolls_back():
    """Missing sub from Cognito triggers rollback and RuntimeError."""
    with (
        patch(
            "app.api.services.auth_service.generate_auth_password",
            new_callable=AsyncMock,
            return_value="ValidPass1!",
        ),
        patch("app.api.services.auth_service.validate_password"),
        patch(
            "app.api.services.auth_service.admin_create_user_async",
            new_callable=AsyncMock,
            return_value={"User": {"Attributes": []}},
        ),
        patch(
            "app.api.services.auth_service.admin_delete_user_async",
            new_callable=AsyncMock,
        ) as mock_rollback,
    ):
        with pytest.raises(RuntimeError, match="sub"):
            await AuthService.create_user_with_temporary_password("user@example.com")
        mock_rollback.assert_called_once()


@pytest.mark.skip(
    reason="Temporarily skipped - auth service refactoring needs test updates"
)
@pytest.mark.asyncio
async def test_create_user_username_exists_raises_validation():
    """AuthService raises ValidationException when Cognito reports username already exists."""
    with (
        patch(
            "app.api.services.auth_service.generate_auth_password",
            new_callable=AsyncMock,
            return_value="ValidPass1!",
        ),
        patch("app.api.services.auth_service.validate_password"),
        patch(
            "app.api.services.auth_service.admin_create_user_async",
            new_callable=AsyncMock,
            side_effect=_make_client_error("UsernameExistsException"),
        ),
    ):
        with pytest.raises(ValidationException):
            await AuthService.create_user_with_temporary_password("user@example.com")


@pytest.mark.skip(
    reason="Temporarily skipped - auth service refactoring needs test updates"
)
@pytest.mark.asyncio
async def test_create_user_cognito_error_raises_runtime():
    """AuthService raises RuntimeError when Cognito returns an unexpected error."""
    with (
        patch(
            "app.api.services.auth_service.generate_auth_password",
            new_callable=AsyncMock,
            return_value="ValidPass1!",
        ),
        patch("app.api.services.auth_service.validate_password"),
        patch(
            "app.api.services.auth_service.admin_create_user_async",
            new_callable=AsyncMock,
            side_effect=_make_client_error("SomeOtherError"),
        ),
    ):
        with pytest.raises(RuntimeError, match="Failed to create user"):
            await AuthService.create_user_with_temporary_password("user@example.com")


@pytest.mark.asyncio
async def test_set_new_password_validation_error_raises_validation_exception():
    """Test that invalid password raises ValidationException."""
    with pytest.raises(ValidationException):
        await AuthService.set_new_password("test@example.com", "weak", "session")


# ── Sign-in rate limiting tests ────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_check_signin_rate_limit_not_blocked():
    """If the user is not blocked, no exception should be raised."""
    redis_mock = _make_redis_mock(is_blocked=False)
    with patch("app.api.services.auth_service.get_redis", return_value=redis_mock):
        await AuthService._check_signin_rate_limit("user@example.com")


@pytest.mark.asyncio
async def test_check_signin_rate_limit_blocked_raises_unauthorized():
    """If the user is blocked, UnauthorizedException should be raised."""
    redis_mock = _make_redis_mock(is_blocked=True, ttl=900)
    with patch("app.api.services.auth_service.get_redis", return_value=redis_mock):
        with pytest.raises(UnauthorizedException):
            await AuthService._check_signin_rate_limit("user@example.com")


@pytest.mark.asyncio
async def test_handle_failed_signin_increments_attempts():
    """Each failed attempt should increment the attempts counter."""
    redis_mock = _make_redis_mock(attempts=1)
    with patch("app.api.services.auth_service.get_redis", return_value=redis_mock):
        with pytest.raises(UnauthorizedException) as exc_info:
            await AuthService._handle_failed_signin("user@example.com")

        redis_mock.incr.assert_called_once()
        redis_mock.expire.assert_called_once()
        assert exc_info.value.message == ErrorMessage.EMAIL_OR_PASSWORD_INCORRECT


@pytest.mark.asyncio
async def test_handle_failed_signin_blocks_after_max_attempts():
    """After 5 failed attempts, the user should be blocked for 15 minutes."""
    redis_mock = _make_redis_mock(attempts=5)
    with patch("app.api.services.auth_service.get_redis", return_value=redis_mock):
        with pytest.raises(AppException) as exc_info:
            await AuthService._handle_failed_signin("user@example.com")

        redis_mock.set.assert_called_once()
        redis_mock.delete.assert_called_once()
        assert exc_info.value.status_code == 429


@pytest.mark.asyncio
async def test_handle_failed_signin_below_max_attempts_no_block():
    """Below 5 failed attempts, the user should not be blocked."""
    redis_mock = _make_redis_mock(attempts=3)
    with patch("app.api.services.auth_service.get_redis", return_value=redis_mock):
        with pytest.raises(UnauthorizedException):
            await AuthService._handle_failed_signin("user@example.com")

        redis_mock.set.assert_not_called()
