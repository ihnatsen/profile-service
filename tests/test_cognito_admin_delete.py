"""Tests for Cognito admin_delete_user fallback behaviour."""

from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from app.core.enums.user_enums import UserErrorCode
from app.infrastructure.aws import cognito_services
from app.services.profile.user_delete_service import user_delete_service
from app.tests.factories.factories import UserFactory


def _client_error(code: str, operation: str = "Test") -> ClientError:
    return ClientError(
        {"Error": {"Code": code, "Message": code}},
        operation,
    )


def test_admin_delete_user_list_users_access_denied_treated_as_not_found():
    """Missing ListUsers IAM must not block delete when user is already absent."""
    mock_client = MagicMock()
    mock_client.admin_delete_user.side_effect = _client_error(
        UserErrorCode.USER_NOT_FOUND, "AdminDeleteUser"
    )
    mock_paginator = MagicMock()
    mock_client.get_paginator.return_value = mock_paginator
    mock_paginator.paginate.side_effect = _client_error(
        "AccessDeniedException", "ListUsers"
    )

    with patch.object(cognito_services, "client", mock_client):
        result = cognito_services.admin_delete_user(
            "orphan@example.com", cognito_sub="sub-orphan"
        )

    assert result is False


def test_admin_delete_user_list_users_other_errors_still_raise():
    """Non-access errors from ListUsers must propagate."""
    mock_client = MagicMock()
    mock_client.admin_delete_user.side_effect = _client_error(
        UserErrorCode.USER_NOT_FOUND, "AdminDeleteUser"
    )
    mock_paginator = MagicMock()
    mock_client.get_paginator.return_value = mock_paginator
    mock_paginator.paginate.side_effect = _client_error(
        "InternalErrorException", "ListUsers"
    )

    with patch.object(cognito_services, "client", mock_client):
        with pytest.raises(ClientError):
            cognito_services.admin_delete_user("user@example.com")


@pytest.mark.asyncio
async def test_delete_cognito_for_user_safe_succeeds_when_list_users_denied():
    """Cleanup may remove RDS rows when Cognito user is already gone."""
    user = UserFactory.build(email="orphan@example.com", cognito_sub="sub-orphan")

    with patch(
        "app.services.profile.user_delete_service.AuthService.admin_delete_user",
        return_value=False,
    ):
        assert await user_delete_service.delete_cognito_for_user_safe(user) is True
