"""Tests for orphan-recovery in AuthService.create_user_with_temporary_password."""

from unittest.mock import AsyncMock, patch

import pytest
from botocore.exceptions import ClientError

from app.api.services.auth_service import AuthService
from app.profile.schemas.user_lifecycle import CognitoUserCreated
from app.core.exceptions.custom_exceptions import ValidationException
from app.enums.user_enums import UserErrorCode


def _username_exists():
    return ClientError(
        {"Error": {"Code": UserErrorCode.USERNAME_EXISTS, "Message": "exists"}},
        "AdminCreateUser",
    )


@pytest.mark.asyncio
async def test_create_user_raises_validation_when_no_orphan_recovery():
    """Default behaviour: existing Cognito user blocks creation with 409."""
    with (
        patch(
            "app.api.services.auth_service.admin_create_user_async",
            new_callable=AsyncMock,
            side_effect=_username_exists(),
        ),
        patch(
            "app.api.services.auth_service.admin_delete_user_async",
            new_callable=AsyncMock,
        ) as mock_delete,
        patch(
            "app.api.services.auth_service.generate_auth_password",
            new_callable=AsyncMock,
            return_value="ValidPass1!",
        ),
        patch("app.api.services.auth_service.validate_password"),
    ):
        with pytest.raises(ValidationException):
            await AuthService.create_user_with_temporary_password(
                "exists@example.com"
            )

    mock_delete.assert_not_awaited()


@pytest.mark.asyncio
async def test_create_user_recovers_orphan_when_flag_enabled():
    """Sign-up path: delete the Cognito orphan and recreate."""
    create_calls = []
    cognito_response = {
        "User": {"Attributes": [{"Name": "sub", "Value": "sub-new"}]}
    }

    async def _create(password, email):
        create_calls.append(email)
        if len(create_calls) == 1:
            raise _username_exists()
        return cognito_response

    with (
        patch(
            "app.api.services.auth_service.admin_create_user_async",
            new=AsyncMock(side_effect=_create),
        ),
        patch(
            "app.api.services.auth_service.admin_delete_user_async",
            new_callable=AsyncMock,
        ) as mock_delete,
        patch(
            "app.api.services.auth_service.generate_auth_password",
            new_callable=AsyncMock,
            return_value="ValidPass1!",
        ),
        patch("app.api.services.auth_service.validate_password"),
    ):
        created = await AuthService.create_user_with_temporary_password(
            "orphan@example.com",
            allow_orphan_recovery=True,
        )

    assert created == CognitoUserCreated(
        temporary_password="ValidPass1!", cognito_sub="sub-new"
    )
    mock_delete.assert_awaited_once_with("orphan@example.com")
    assert len(create_calls) == 2


@pytest.mark.asyncio
async def test_orphan_recovery_raises_runtime_error_if_delete_fails():
    delete_fail = ClientError(
        {"Error": {"Code": "InternalErrorException", "Message": "boom"}},
        "AdminDeleteUser",
    )

    with (
        patch(
            "app.api.services.auth_service.admin_create_user_async",
            new_callable=AsyncMock,
            side_effect=_username_exists(),
        ),
        patch(
            "app.api.services.auth_service.admin_delete_user_async",
            new_callable=AsyncMock,
            side_effect=delete_fail,
        ),
        patch(
            "app.api.services.auth_service.generate_auth_password",
            new_callable=AsyncMock,
            return_value="ValidPass1!",
        ),
        patch("app.api.services.auth_service.validate_password"),
    ):
        with pytest.raises(RuntimeError, match="orphaned"):
            await AuthService.create_user_with_temporary_password(
                "stuck@example.com",
                allow_orphan_recovery=True,
            )
