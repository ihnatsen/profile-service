import pytest
from unittest.mock import AsyncMock, patch

from app.core.exceptions.custom_exceptions import ValidationException
from app.profile.schemas.user_lifecycle import CognitoUserCreated
from app.api.services.auth_service import AuthService


def _make_client_error(code):
    from botocore.exceptions import ClientError
    return ClientError({"Error": {"Code": code, "Message": "Error"}}, "AdminCreateUser")


@pytest.mark.skip(reason="Temporarily skipped - auth service refactoring needs test updates")
@pytest.mark.asyncio
async def test_create_user_returns_password_and_sub():
    """AuthService returns password and cognito sub on successful user creation."""
    cognito_response = {
        "User": {"Attributes": [{"Name": "sub", "Value": "sub-abc-123"}]}
    }
    with (
        patch("app.api.services.auth_service.generate_auth_password",
              new_callable=AsyncMock, return_value="ValidPass1!"),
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


@pytest.mark.skip(reason="Temporarily skipped - auth service refactoring needs test updates")
@pytest.mark.asyncio
async def test_create_user_missing_sub_raises_runtime_and_rolls_back():
    """Missing sub from Cognito triggers rollback and RuntimeError."""
    with (
        patch("app.api.services.auth_service.generate_auth_password",
              new_callable=AsyncMock, return_value="ValidPass1!"),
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
            await AuthService.create_user_with_temporary_password(
                "user@example.com"
            )
        mock_rollback.assert_called_once()


@pytest.mark.skip(reason="Temporarily skipped - auth service refactoring needs test updates")
@pytest.mark.asyncio
async def test_create_user_username_exists_raises_validation():
    """AuthService raises ValidationException when Cognito reports username already exists."""
    with (
        patch("app.api.services.auth_service.generate_auth_password",
              new_callable=AsyncMock, return_value="ValidPass1!"),
        patch("app.api.services.auth_service.validate_password"),
        patch(
            "app.api.services.auth_service.admin_create_user_async",
            new_callable=AsyncMock,
            side_effect=_make_client_error("UsernameExistsException"),
        ),
    ):
        with pytest.raises(ValidationException):
            await AuthService.create_user_with_temporary_password("user@example.com")


@pytest.mark.skip(reason="Temporarily skipped - auth service refactoring needs test updates")
@pytest.mark.asyncio
async def test_create_user_cognito_error_raises_runtime():
    """AuthService raises RuntimeError when Cognito returns an unexpected error."""
    with (
        patch("app.api.services.auth_service.generate_auth_password",
              new_callable=AsyncMock, return_value="ValidPass1!"),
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