from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException, status
from pydantic import ValidationError

import app.api.view.auth_view as auth_view_module
from app.api.user.schemas.request import InitiateAuthRequest
from app.api.user.schemas.user import AuthenticationResultModel, LoginResponse
from app.api.view.auth_view import user_log_in_view
from app.core.exceptions.custom_exceptions import UnauthorizedException


def _make_db_context(session):
    @asynccontextmanager
    async def mock_db():
        yield session

    return mock_db


def _fake_login_response():
    return LoginResponse(
        authenticationResult=AuthenticationResultModel(
            accessToken="access-token-xyz",
            expiresIn=3600,
            refreshToken="refresh-token-xyz",
        ),
        session=None,
        status="SUCCESS",
    )


class TestUserLogInView:

    @pytest.mark.asyncio
    async def test_sign_in_success(self, monkeypatch):
        monkeypatch.setattr(
            auth_view_module.AuthService, "_check_signin_rate_limit", AsyncMock()
        )
        monkeypatch.setattr(
            auth_view_module.AuthService, "_handle_failed_signin", AsyncMock()
        )
        mock_session = AsyncMock()
        monkeypatch.setattr(
            auth_view_module, "async_session_local", _make_db_context(mock_session)
        )
        monkeypatch.setattr(
            auth_view_module.user_repository,
            "find_by_email",
            AsyncMock(return_value=MagicMock()),
        )
        fake_result = _fake_login_response()
        monkeypatch.setattr(
            auth_view_module.AuthService,
            "authenticate_user",
            AsyncMock(return_value=fake_result),
        )

        request = InitiateAuthRequest(email="user@example.com", password="ValidPass1!")
        response = MagicMock()

        result = await user_log_in_view(request, response)

        assert result == fake_result
        assert response.status_code == status.HTTP_200_OK

    @pytest.mark.asyncio
    async def test_sign_in_email_not_found_returns_404(self, monkeypatch):
        monkeypatch.setattr(
            auth_view_module.AuthService, "_check_signin_rate_limit", AsyncMock()
        )
        monkeypatch.setattr(
            auth_view_module.AuthService, "_handle_failed_signin", AsyncMock()
        )
        mock_session = AsyncMock()
        monkeypatch.setattr(
            auth_view_module, "async_session_local", _make_db_context(mock_session)
        )
        monkeypatch.setattr(
            auth_view_module.user_repository,
            "find_by_email",
            AsyncMock(return_value=None),
        )

        request = InitiateAuthRequest(email="ghost@example.com", password="ValidPass1!")
        response = MagicMock()

        with pytest.raises(HTTPException) as exc_info:
            await user_log_in_view(request, response)

        assert exc_info.value.status_code == status.HTTP_404_NOT_FOUND

    @pytest.mark.asyncio
    async def test_sign_in_wrong_password_raises_unauthorized(self, monkeypatch):
        monkeypatch.setattr(
            auth_view_module.AuthService, "_check_signin_rate_limit", AsyncMock()
        )
        monkeypatch.setattr(
            auth_view_module.AuthService, "_handle_failed_signin", AsyncMock()
        )
        mock_session = AsyncMock()
        monkeypatch.setattr(
            auth_view_module, "async_session_local", _make_db_context(mock_session)
        )
        monkeypatch.setattr(
            auth_view_module.user_repository,
            "find_by_email",
            AsyncMock(return_value=MagicMock()),
        )
        monkeypatch.setattr(
            auth_view_module.AuthService,
            "authenticate_user",
            AsyncMock(side_effect=UnauthorizedException()),
        )

        request = InitiateAuthRequest(email="user@example.com", password="WrongPass1!")
        response = MagicMock()

        with pytest.raises(UnauthorizedException):
            await user_log_in_view(request, response)

    @pytest.mark.asyncio
    async def test_sign_in_cognito_error_returns_500(self, monkeypatch):
        monkeypatch.setattr(
            auth_view_module.AuthService, "_check_signin_rate_limit", AsyncMock()
        )
        monkeypatch.setattr(
            auth_view_module.AuthService, "_handle_failed_signin", AsyncMock()
        )
        mock_session = AsyncMock()
        monkeypatch.setattr(
            auth_view_module, "async_session_local", _make_db_context(mock_session)
        )
        monkeypatch.setattr(
            auth_view_module.user_repository,
            "find_by_email",
            AsyncMock(return_value=MagicMock()),
        )
        monkeypatch.setattr(
            auth_view_module.AuthService,
            "authenticate_user",
            AsyncMock(side_effect=RuntimeError("Authentication failed")),
        )

        request = InitiateAuthRequest(email="user@example.com", password="ValidPass1!")
        response = MagicMock()

        with pytest.raises(HTTPException) as exc_info:
            await user_log_in_view(request, response)

        assert exc_info.value.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR


def test_sign_in_request_rejects_empty_password():
    with pytest.raises(ValidationError):
        InitiateAuthRequest(email="user@example.com", password="")
