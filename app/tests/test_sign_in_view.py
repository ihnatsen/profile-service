import logging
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

CHALLENGE_SESSION = "test-cognito-session"
ACCESS_TOKEN = "test-access-token"
REFRESH_TOKEN = "test-refresh-token"


def _challenge_adapter_response():
    return {
        "authenticationResult": None,
        "session": CHALLENGE_SESSION,
        "status": "NEW_PASSWORD_REQUIRED",
    }


def _success_adapter_response():
    return {
        "authenticationResult": {
            "accessToken": ACCESS_TOKEN,
            "expiresIn": 3600,
            "refreshToken": REFRESH_TOKEN,
        },
        "session": None,
        "status": "SUCCESS",
    }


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


def _mock_login_dependencies(monkeypatch, adapter_response):
    monkeypatch.setattr(
        auth_view_module.AuthService, "_check_signin_rate_limit", AsyncMock()
    )
    monkeypatch.setattr(
        auth_view_module.AuthService,
        "_get_redis_connection",
        AsyncMock(return_value=None),
    )
    monkeypatch.setattr(
        "app.api.services.auth_service.initiate_auth_async",
        AsyncMock(return_value=adapter_response),
    )
    monkeypatch.setattr(
        auth_view_module, "async_session_local", _make_db_context(AsyncMock())
    )
    monkeypatch.setattr(
        auth_view_module.user_repository,
        "find_by_email",
        AsyncMock(return_value=MagicMock()),
    )


@pytest.mark.asyncio
async def test_authenticate_user_converts_new_password_challenge_to_login_response(
    monkeypatch, caplog
):
    _mock_login_dependencies(monkeypatch, _challenge_adapter_response())

    with caplog.at_level(logging.DEBUG):
        result = await auth_view_module.AuthService.authenticate_user(
            "user@example.com", "sentinel-password"
        )

    assert isinstance(result, LoginResponse)
    assert result.status == "NEW_PASSWORD_REQUIRED"
    assert result.authenticationResult is None
    assert result.session == CHALLENGE_SESSION
    assert "sentinel-password" not in caplog.text
    assert CHALLENGE_SESSION not in caplog.text


@pytest.mark.asyncio
async def test_authenticate_user_rejects_malformed_adapter_response(monkeypatch):
    malformed_response = {
        "authenticationResult": None,
        "status": "NEW_PASSWORD_REQUIRED",
    }
    _mock_login_dependencies(monkeypatch, malformed_response)

    with pytest.raises(ValidationError):
        await auth_view_module.AuthService.authenticate_user(
            "user@example.com", "ValidPass1!"
        )


class TestUserLogInView:
    @pytest.mark.asyncio
    async def test_new_password_required_preserves_session_and_redirect(
        self, monkeypatch
    ):
        _mock_login_dependencies(monkeypatch, _challenge_adapter_response())
        request = InitiateAuthRequest(
            email="user@example.com",
            password="ValidPass1!",
            redirectTarget="/deposits/123",
        )
        response = MagicMock()

        result = await user_log_in_view(request, response)

        assert isinstance(result, LoginResponse)
        assert result.status == "NEW_PASSWORD_REQUIRED"
        assert result.authenticationResult is None
        assert result.session == CHALLENGE_SESSION
        assert result.redirect_target == "/deposits/123"
        assert response.status_code == status.HTTP_200_OK

    @pytest.mark.asyncio
    async def test_successful_login_preserves_tokens_and_redirect(self, monkeypatch):
        _mock_login_dependencies(monkeypatch, _success_adapter_response())
        request = InitiateAuthRequest(
            email="user@example.com",
            password="ValidPass1!",
            redirectTarget="/deposits/123",
        )

        result = await user_log_in_view(request, MagicMock())

        assert isinstance(result, LoginResponse)
        assert result.status == "SUCCESS"
        assert result.session is None
        assert result.authenticationResult is not None
        assert result.authenticationResult.accessToken == ACCESS_TOKEN
        assert result.authenticationResult.refreshToken == REFRESH_TOKEN
        assert result.authenticationResult.expiresIn == 3600
        assert result.redirect_target == "/deposits/123"

    @pytest.mark.parametrize(
        ("redirect_target", "expected"),
        [
            (None, None),
            ("", None),
            ("/deposits/123", "/deposits/123"),
            ("https://evil.example/deposits/123", None),
            ("//evil.example/deposits/123", None),
            ("/accounts/123", None),
        ],
    )
    @pytest.mark.asyncio
    async def test_redirect_target_handling(
        self, monkeypatch, redirect_target, expected
    ):
        _mock_login_dependencies(monkeypatch, _challenge_adapter_response())
        request = InitiateAuthRequest(
            email="user@example.com",
            password="ValidPass1!",
            redirectTarget=redirect_target,
        )

        result = await user_log_in_view(request, MagicMock())

        assert result.redirect_target == expected

    @pytest.mark.asyncio
    async def test_omitted_redirect_target_is_none(self, monkeypatch):
        _mock_login_dependencies(monkeypatch, _challenge_adapter_response())
        request = InitiateAuthRequest(
            email="user@example.com",
            password="ValidPass1!",
        )

        result = await user_log_in_view(request, MagicMock())

        assert result.redirect_target is None

    @pytest.mark.asyncio
    async def test_sign_in_route_serializes_new_password_challenge(
        self, monkeypatch, async_client
    ):
        _mock_login_dependencies(monkeypatch, _challenge_adapter_response())

        response = await async_client.post(
            "/auth/sign-in",
            json={
                "email": "user@example.com",
                "password": "ValidPass1!",
                "redirectTarget": "/deposits/123",
            },
        )

        assert response.status_code == status.HTTP_200_OK
        assert response.json() == {
            "authenticationResult": None,
            "session": CHALLENGE_SESSION,
            "status": "NEW_PASSWORD_REQUIRED",
            "redirectTarget": "/deposits/123",
        }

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
    async def test_sign_in_email_not_found_returns_401(self, monkeypatch):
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

        assert exc_info.value.status_code == status.HTTP_401_UNAUTHORIZED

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
