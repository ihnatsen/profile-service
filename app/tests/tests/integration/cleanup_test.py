"""Tests for the temporary profile cleanup task."""

from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from app.profile.models import User
from app.tasks.cleanup import delete_expired_temporary_users


@pytest.mark.asyncio
async def test_delete_expired_temporary_users_deletes_rows():
    """Cleanup removes Cognito users then expired RDS rows."""
    user = MagicMock(spec=User)
    user.id = uuid4()
    user.email = "expired@example.com"
    user.cognito_sub = "sub-expired"

    mock_scalars = MagicMock()
    mock_scalars.all.return_value = [user]
    mock_scalars.unique.return_value = mock_scalars
    mock_select_result = MagicMock()
    mock_select_result.scalars.return_value = mock_scalars

    mock_delete_result = MagicMock()
    mock_delete_result.rowcount = 1

    mock_session = AsyncMock()
    mock_session.execute = AsyncMock(
        side_effect=[mock_select_result, mock_delete_result]
    )
    mock_session.commit = AsyncMock()
    mock_session.__aenter__ = AsyncMock(return_value=mock_session)
    mock_session.__aexit__ = AsyncMock(return_value=False)

    with (
        patch("app.tasks.cleanup.async_session_local", return_value=mock_session),
        patch(
            "app.tasks.cleanup.user_delete_service.delete_cognito_for_user_safe",
            new_callable=AsyncMock,
            return_value=True,
        ) as mock_cognito_delete,
    ):
        deleted = await delete_expired_temporary_users()

    assert deleted == 1
    mock_cognito_delete.assert_awaited_once_with(user)
    assert mock_session.execute.await_count == 2
    mock_session.commit.assert_called_once()


@pytest.mark.asyncio
async def test_delete_expired_temporary_users_skips_db_when_cognito_fails():
    """If Cognito delete fails, RDS row is kept for a later retry."""
    user = MagicMock(spec=User)
    user.id = uuid4()
    user.email = "stuck@example.com"
    user.cognito_sub = "sub-stuck"

    mock_scalars = MagicMock()
    mock_scalars.all.return_value = [user]
    mock_scalars.unique.return_value = mock_scalars
    mock_select_result = MagicMock()
    mock_select_result.scalars.return_value = mock_scalars

    mock_session = AsyncMock()
    mock_session.execute = AsyncMock(return_value=mock_select_result)
    mock_session.commit = AsyncMock()
    mock_session.__aenter__ = AsyncMock(return_value=mock_session)
    mock_session.__aexit__ = AsyncMock(return_value=False)

    with (
        patch("app.tasks.cleanup.async_session_local", return_value=mock_session),
        patch(
            "app.tasks.cleanup.user_delete_service.delete_cognito_for_user_safe",
            new_callable=AsyncMock,
            return_value=False,
        ),
    ):
        deleted = await delete_expired_temporary_users()

    assert deleted == 0
    mock_session.execute.assert_awaited_once()
    mock_session.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_delete_expired_temporary_users_deletes_rds_when_cognito_absent():
    """RDS cleanup proceeds when Cognito user is already gone (ListUsers denied)."""
    user = MagicMock(spec=User)
    user.id = uuid4()
    user.email = "orphan@example.com"
    user.cognito_sub = "sub-orphan"

    mock_scalars = MagicMock()
    mock_scalars.all.return_value = [user]
    mock_scalars.unique.return_value = mock_scalars
    mock_select_result = MagicMock()
    mock_select_result.scalars.return_value = mock_scalars

    mock_delete_result = MagicMock()
    mock_delete_result.rowcount = 1

    mock_session = AsyncMock()
    mock_session.execute = AsyncMock(
        side_effect=[mock_select_result, mock_delete_result]
    )
    mock_session.commit = AsyncMock()
    mock_session.__aenter__ = AsyncMock(return_value=mock_session)
    mock_session.__aexit__ = AsyncMock(return_value=False)

    with (
        patch("app.tasks.cleanup.async_session_local", return_value=mock_session),
        patch(
            "app.profile.services.user_delete_service.AuthService.admin_delete_user",
            return_value=False,
        ),
    ):
        deleted = await delete_expired_temporary_users()

    assert deleted == 1
    assert mock_session.execute.await_count == 2
    mock_session.commit.assert_called_once()
