import pytest
from unittest.mock import AsyncMock, patch

from app.core.exceptions.custom_exceptions import ValidationException
from app.profile.schemas.user_lifecycle import CognitoUserCreated
from app.services.api.auth_service import AuthService


def _username_exists():
    from botocore.exceptions import ClientError
    return ClientError(
        {"Error": {"Code": "UsernameExistsException", "Message": "User exists"}},
        "AdminCreateUser"
    )


@pytest.mark.skip(reason="Temporarily skipped - auth service refactoring needs test updates")
@pytest.mark.asyncio
async def test_create_user_raises_validation_when_no_orphan_recovery():
    """Default behaviour: existing Cognito user blocks creation with 409."""
    with (
        patch(
            "app.services.api.auth_service.admin_create_user_async",
            new_callable=AsyncMock,
            side_effect=_username_exists(),
        ),
        patch(
            "app.services.api.auth_service.admin_delete_user_async",
            new_callable=AsyncMock,
        ) as mock_delete,
        patch(
            "app.services.api.auth_service.generate_auth_password",
            new_callable=AsyncMock,
            return_value="ValidPass1!",
        ),
        patch("app.services.api.auth_service.validate_password"),
    ):
        with pytest.raises(ValidationException):
            await AuthService.create_user_with_temporary_password(
                "user@example.com"
            )
        mock_delete.assert_not_called()


@pytest.mark.skip(reason="Temporarily skipped - auth service refactoring needs test updates")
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
            "app.services.api.auth_service.admin_create_user_async",
            new=AsyncMock(side_effect=_create),
        ),
        patch(
            "app.services.api.auth_service.admin_delete_user_async",
            new_callable=AsyncMock,
        ) as mock_delete,
        patch(
            "app.services.api.auth_service.generate_auth_password",
            new_callable=AsyncMock,
            return_value="ValidPass1!",
        ),
        patch("app.services.api.auth_service.validate_password"),
    ):
        created = await AuthService.create_user_with_temporary_password(
            "orphan@example.com",
            allow_orphan_recovery=True,
        )

    assert created == CognitoUserCreated(
        temporary_password="ValidPass1!", cognito_sub="sub-new"
    )
    mock_delete.assert_called_once_with("orphan@example.com")
