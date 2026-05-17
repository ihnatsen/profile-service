"""
Unit tests for AuthService.
All Cognito/AWS and email dependencies are fully mocked.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from botocore.exceptions import ClientError

from app.api.services.auth_service import AuthService
from app.core.exceptions.custom_exceptions import (
    UnauthorizedException,
    NotFoundException,
    ValidationException,
)


def _make_client_error(code: str, message: str = "error") -> ClientError:
    return ClientError(
        {"Error": {"Code": code, "Message": message}},
        "operation",
    )


# ──────────────────────────────────────────────
# create_user_with_temporary_password
# ──────────────────────────────────────────────


async def test_create_user_returns_password():
    with (
        patch("app.api.services.auth_service.generate_auth_password", new_callable=AsyncMock, return_value="ValidPass1!"),
        patch("app.api.services.auth_service.validate_password"),
        patch("app.api.services.auth_service.admin_create_user_async", new_callable=AsyncMock),
    ):
        result = await AuthService.create_user_with_temporary_password("user@example.com")
    assert result == "ValidPass1!"



async def test_create_user_username_exists_raises_validation():
    with (
        patch("app.api.services.auth_service.generate_auth_password", new_callable=AsyncMock, return_value="ValidPass1!"),
        patch("app.api.services.auth_service.validate_password"),
        patch(
            "app.api.services.auth_service.admin_create_user_async",
            new_callable=AsyncMock,
            side_effect=_make_client_error("UsernameExistsException"),
        ),
    ):
        with pytest.raises(ValidationException):
            await AuthService.create_user_with_temporary_password("user@example.com")



async def test_create_user_cognito_error_raises_runtime():
    with (
        patch("app.api.services.auth_service.generate_auth_password", new_callable=AsyncMock, return_value="ValidPass1!"),
        patch("app.api.services.auth_service.validate_password"),
        patch(
            "app.api.services.auth_service.admin_create_user_async",
            new_callable=AsyncMock,
            side_effect=_make_client_error("SomeOtherError"),
        ),
    ):
        with pytest.raises(RuntimeError, match="Failed to create user"):
            await AuthService.create_user_with_temporary_password("user@example.com")



async def test_create_user_password_validation_error_raises_runtime():
    from app.api.user.validators import PasswordValidationError
    with (
        patch("app.api.services.auth_service.generate_auth_password", new_callable=AsyncMock, return_value="weak"),
        patch("app.api.services.auth_service.validate_password", side_effect=PasswordValidationError(["too weak"])),
    ):
        with pytest.raises(RuntimeError, match="invalid"):
            await AuthService.create_user_with_temporary_password("user@example.com")


# ──────────────────────────────────────────────
# set_temporary_password
# ──────────────────────────────────────────────


async def test_set_temporary_password_success():
    with (
        patch("app.api.services.auth_service.validate_password"),
        patch("app.api.services.auth_service.admin_set_temporary_password_async", new_callable=AsyncMock),
    ):
        await AuthService.set_temporary_password("user@example.com", "ValidPass1!")



async def test_set_temporary_password_user_not_found_raises_not_found():
    with (
        patch("app.api.services.auth_service.validate_password"),
        patch(
            "app.api.services.auth_service.admin_set_temporary_password_async",
            new_callable=AsyncMock,
            side_effect=_make_client_error("UserNotFoundException"),
        ),
    ):
        with pytest.raises(NotFoundException):
            await AuthService.set_temporary_password("user@example.com", "ValidPass1!")



async def test_set_temporary_password_invalid_raises_runtime():
    from app.api.user.validators import PasswordValidationError
    with patch("app.api.services.auth_service.validate_password", side_effect=PasswordValidationError(["weak"])):
        with pytest.raises(RuntimeError, match="invalid"):
            await AuthService.set_temporary_password("user@example.com", "weak")



async def test_set_temporary_password_cognito_error_raises_runtime():
    with (
        patch("app.api.services.auth_service.validate_password"),
        patch(
            "app.api.services.auth_service.admin_set_temporary_password_async",
            new_callable=AsyncMock,
            side_effect=_make_client_error("InternalError"),
        ),
    ):
        with pytest.raises(RuntimeError, match="Failed to update"):
            await AuthService.set_temporary_password("user@example.com", "ValidPass1!")


# ──────────────────────────────────────────────
# send_temporary_password_email
# ──────────────────────────────────────────────


async def test_send_temporary_password_email_success():
    with (
        patch(
            "app.api.services.auth_service.temporary_password_template",
            new_callable=AsyncMock,
            return_value=("Subject", "text", "<html>"),
        ),
        patch(
            "app.api.services.auth_service.email_service.async_send_email",
            new_callable=AsyncMock,
            return_value={"MessageId": "msg-123"},
        ),
    ):
        await AuthService.send_temporary_password_email("user@example.com", "TempPass1!")



async def test_send_temporary_password_email_ses_error_raises_runtime():
    with (
        patch(
            "app.api.services.auth_service.temporary_password_template",
            new_callable=AsyncMock,
            return_value=("Subject", "text", "<html>"),
        ),
        patch(
            "app.api.services.auth_service.email_service.async_send_email",
            new_callable=AsyncMock,
            side_effect=_make_client_error("SESError", "SES failed"),
        ),
    ):
        with pytest.raises(RuntimeError, match="Failed to send email"):
            await AuthService.send_temporary_password_email("user@example.com", "TempPass1!")



async def test_send_temporary_password_email_unexpected_error_raises_runtime():
    with (
        patch(
            "app.api.services.auth_service.temporary_password_template",
            new_callable=AsyncMock,
            return_value=("Subject", "text", "<html>"),
        ),
        patch(
            "app.api.services.auth_service.email_service.async_send_email",
            new_callable=AsyncMock,
            side_effect=Exception("unexpected"),
        ),
    ):
        with pytest.raises(RuntimeError, match="Failed to send email"):
            await AuthService.send_temporary_password_email("user@example.com", "TempPass1!")


# ──────────────────────────────────────────────
# authenticate_user
# ──────────────────────────────────────────────


async def test_authenticate_user_success():
    fake_response = {"AuthenticationResult": {"AccessToken": "token"}}
    with patch(
        "app.api.services.auth_service.initiate_auth_async",
        new_callable=AsyncMock,
        return_value=fake_response,
    ):
        result = await AuthService.authenticate_user("user@example.com", "Pass1!")
    assert result == fake_response



async def test_authenticate_user_not_authorized_raises_unauthorized():
    with patch(
        "app.api.services.auth_service.initiate_auth_async",
        new_callable=AsyncMock,
        side_effect=_make_client_error("NotAuthorizedException"),
    ):
        with pytest.raises(UnauthorizedException):
            await AuthService.authenticate_user("user@example.com", "wrong")



async def test_authenticate_user_not_found_raises_unauthorized():
    with patch(
        "app.api.services.auth_service.initiate_auth_async",
        new_callable=AsyncMock,
        side_effect=_make_client_error("UserNotFoundException"),
    ):
        with pytest.raises(UnauthorizedException):
            await AuthService.authenticate_user("ghost@example.com", "pass")



async def test_authenticate_user_other_error_raises_runtime():
    with patch(
        "app.api.services.auth_service.initiate_auth_async",
        new_callable=AsyncMock,
        side_effect=_make_client_error("InternalError"),
    ):
        with pytest.raises(RuntimeError, match="Authentication failed"):
            await AuthService.authenticate_user("user@example.com", "pass")


# ──────────────────────────────────────────────
# sign_out
# ──────────────────────────────────────────────


async def test_sign_out_success():
    with patch("app.api.services.auth_service.global_sign_out_async", new_callable=AsyncMock):
        await AuthService.sign_out("access-token-abc")



async def test_sign_out_error_raises_runtime():
    with patch(
        "app.api.services.auth_service.global_sign_out_async",
        new_callable=AsyncMock,
        side_effect=_make_client_error("InvalidParameterException"),
    ):
        with pytest.raises(RuntimeError, match="Failed to sign out"):
            await AuthService.sign_out("bad-token")


# ──────────────────────────────────────────────
# set_new_password
# ──────────────────────────────────────────────


async def test_set_new_password_success():
    fake_response = {"ChallengeName": None}
    with (
        patch("app.api.services.auth_service.validate_password"),
        patch(
            "app.api.services.auth_service.user_set_password_async",
            new_callable=AsyncMock,
            return_value=fake_response,
        ),
    ):
        result = await AuthService.set_new_password("user@example.com", "NewPass1!", "session-abc")
    assert result == fake_response



async def test_set_new_password_validation_error_raises_validation_exception():
    from app.api.user.validators import PasswordValidationError
    with patch("app.api.services.auth_service.validate_password", side_effect=PasswordValidationError(["too short"])):
        with pytest.raises(ValidationException):
            await AuthService.set_new_password("user@example.com", "weak", "session")



async def test_set_new_password_none_response_raises_permission_error():
    with (
        patch("app.api.services.auth_service.validate_password"),
        patch(
            "app.api.services.auth_service.user_set_password_async",
            new_callable=AsyncMock,
            return_value=None,
        ),
    ):
        with pytest.raises(PermissionError):
            await AuthService.set_new_password("user@example.com", "NewPass1!", "session")



async def test_set_new_password_not_authorized_raises_unauthorized():
    with (
        patch("app.api.services.auth_service.validate_password"),
        patch(
            "app.api.services.auth_service.user_set_password_async",
            new_callable=AsyncMock,
            side_effect=_make_client_error("NotAuthorizedException"),
        ),
    ):
        with pytest.raises(UnauthorizedException):
            await AuthService.set_new_password("user@example.com", "NewPass1!", "session")



async def test_set_new_password_user_not_found_raises_not_found():
    with (
        patch("app.api.services.auth_service.validate_password"),
        patch(
            "app.api.services.auth_service.user_set_password_async",
            new_callable=AsyncMock,
            side_effect=_make_client_error("UserNotFoundException"),
        ),
    ):
        with pytest.raises(NotFoundException):
            await AuthService.set_new_password("user@example.com", "NewPass1!", "session")



async def test_set_new_password_param_error_raises_permission_error():
    from botocore.exceptions import ParamValidationError
    with (
        patch("app.api.services.auth_service.validate_password"),
        patch(
            "app.api.services.auth_service.user_set_password_async",
            new_callable=AsyncMock,
            side_effect=ParamValidationError(report="bad param"),
        ),
    ):
        with pytest.raises(PermissionError, match="Wrong session"):
            await AuthService.set_new_password("user@example.com", "NewPass1!", "bad-session")
