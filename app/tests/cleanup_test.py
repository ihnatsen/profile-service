"""Tests for the temporary profile cleanup task."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.tasks.cleanup import delete_expired_temporary_users


@pytest.mark.asyncio
async def test_delete_expired_temporary_users_deletes_rows():
    """Cleanup executes a DELETE and commits when expired users exist."""
    mock_result = MagicMock()
    mock_result.rowcount = 3

    mock_session = AsyncMock()
    mock_session.execute = AsyncMock(return_value=mock_result)
    mock_session.commit = AsyncMock()
    mock_session.__aenter__ = AsyncMock(return_value=mock_session)
    mock_session.__aexit__ = AsyncMock(return_value=False)

    with patch("app.tasks.cleanup.async_session_local", return_value=mock_session):
        await delete_expired_temporary_users()

    mock_session.execute.assert_called_once()
    mock_session.commit.assert_called_once()


@pytest.mark.asyncio
async def test_delete_expired_temporary_users_no_rows():
    """Cleanup commits even when no expired users exist."""
    mock_result = MagicMock()
    mock_result.rowcount = 0

    mock_session = AsyncMock()
    mock_session.execute = AsyncMock(return_value=mock_result)
    mock_session.commit = AsyncMock()
    mock_session.__aenter__ = AsyncMock(return_value=mock_session)
    mock_session.__aexit__ = AsyncMock(return_value=False)

    with patch("app.tasks.cleanup.async_session_local", return_value=mock_session):
        await delete_expired_temporary_users()

    mock_session.execute.assert_called_once()
    mock_session.commit.assert_called_once()
