"""
Unit tests for ForgotPasswordService.
DB session, CognitoService, and email are fully mocked.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timedelta, timezone
from passlib.context import CryptContext

from app.auth.services.forgot_password_service import ForgotPasswordService
from app.core.exceptions.custom_exceptions import ValidationException


_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


@pytest.fixture
def mock_cognito():
    """Provide a mocked CognitoService with an async reset_password_with_token."""
    cognito = AsyncMock()
    cognito.reset_password_with_token = AsyncMock()
    return cognito


@pytest.fixture
def mock_profile_service():
    """Provide a mocked profile service."""
    svc = AsyncMock()
    return svc


@pytest.fixture
def service(mock_cognito, mock_profile_service):
    """Provide a ForgotPasswordService backed by mocked dependencies."""
    return ForgotPasswordService(mock_cognito, mock_profile_service)


@pytest.fixture
def mock_db():
    """Provide a mocked AsyncSession with add, commit, and execute helpers."""
    db = AsyncMock()
    db.add = MagicMock()
    db.commit = AsyncMock()
    result = MagicMock()
    result.fetchall.return_value = []
    result.scalar_one_or_none.return_value = None
    db.execute = AsyncMock(return_value=result)
    return db


def _make_profile(profile_type="FULL", is_blocked=False):
    """Build a minimal mock profile with the given type and blocked status."""
    p = MagicMock()
    p.type = profile_type
    p.is_blocked = is_blocked
    return p


def _make_token_record(
    used_at=None,
    expires_at=None,
    email="user@example.com",
    token="valid-token",
):
    """Build a mock password-reset token record."""
    record = MagicMock()
    record.used_at = used_at
    record.expires_at = expires_at or (datetime.now(timezone.utc) + timedelta(hours=1))
    record.email = email
    record.token = token
    return record


def test_validate_email_valid(service):
    """Should return the normalised email when the address is valid."""
    result = service._validate_email("user@example.com")
    assert result == "user@example.com"


def test_validate_email_invalid_raises_validation_exception(service):
    """Should raise ValidationException when the email address is malformed."""
    with pytest.raises(ValidationException):
        service._validate_email("not-an-email")


async def test_request_reset_unknown_email_returns_silently(service, mock_db):
    """Should return without raising when no account exists for the given email."""
    service.profile_service.get_user_by_email = AsyncMock(return_value=None)

    await service.request_reset("unknown@example.com", mock_db)


async def test_request_reset_temporary_profile_raises_validation(service, mock_db):
    """Should raise ValidationException with 'email' detail for temporary profiles."""
    service.profile_service.get_user_by_email = AsyncMock(
        return_value=_make_profile(profile_type="TEMPORARY")
    )

    with pytest.raises(ValidationException) as exc_info:
        await service.request_reset("temp@example.com", mock_db)

    assert "email" in exc_info.value.details


async def test_request_reset_blocked_user_raises_validation(service, mock_db):
    """Should raise ValidationException with 'email' detail for blocked users."""
    service.profile_service.get_user_by_email = AsyncMock(
        return_value=_make_profile(profile_type="FULL", is_blocked=True)
    )

    with pytest.raises(ValidationException) as exc_info:
        await service.request_reset("blocked@example.com", mock_db)

    assert "email" in exc_info.value.details


async def test_request_reset_rate_limit_raises_validation(service, mock_db):
    """Should raise ValidationException when the reset request rate limit is exceeded."""
    service.profile_service.get_user_by_email = AsyncMock(
        return_value=_make_profile(profile_type="FULL")
    )

    now = datetime.now(timezone.utc)
    attempts = [now - timedelta(minutes=i) for i in range(5)]
    attempts.reverse()

    result = MagicMock()
    result.fetchall.return_value = [(a,) for a in attempts]
    mock_db.execute = AsyncMock(return_value=result)

    with pytest.raises(ValidationException):
        await service.request_reset("user@example.com", mock_db)


async def test_request_reset_success_sends_email(service, mock_db):
    """Should persist a reset token and send an email on a valid reset request."""
    service.profile_service.get_user_by_email = AsyncMock(
        return_value=_make_profile(profile_type="FULL")
    )

    result = MagicMock()
    result.fetchall.return_value = []
    mock_db.execute = AsyncMock(return_value=result)

    with (
        patch("app.auth.services.forgot_password_service.build_reset_link", return_value="https://example.com/reset?token=abc"),
        patch("app.auth.services.forgot_password_service.password_reset_link_template", return_value=("Subject", "text", "<html>")),
        patch("app.auth.services.forgot_password_service.async_send_email", new_callable=AsyncMock),
    ):
        await service.request_reset("user@example.com", mock_db)

    mock_db.add.assert_called_once()
    mock_db.commit.assert_called()


async def test_validate_token_success(service, mock_db):
    """Should return the associated email when the token is valid and unexpired."""
    record = _make_token_record()
    result = MagicMock()
    result.scalar_one_or_none.return_value = record
    mock_db.execute = AsyncMock(return_value=result)

    email = await service.validate_token("valid-token", mock_db)
    assert email == "user@example.com"


async def test_validate_token_not_found_raises_validation(service, mock_db):
    """Should raise ValidationException with 'token' detail when the token does not exist."""
    result = MagicMock()
    result.scalar_one_or_none.return_value = None
    mock_db.execute = AsyncMock(return_value=result)

    with pytest.raises(ValidationException) as exc_info:
        await service.validate_token("bad-token", mock_db)

    assert "token" in exc_info.value.details


async def test_validate_token_already_used_raises_validation(service, mock_db):
    """Should raise ValidationException with 'token' detail when the token has already been used."""
    record = _make_token_record(used_at=datetime.now(timezone.utc) - timedelta(hours=1))
    result = MagicMock()
    result.scalar_one_or_none.return_value = record
    mock_db.execute = AsyncMock(return_value=result)

    with pytest.raises(ValidationException) as exc_info:
        await service.validate_token("used-token", mock_db)

    assert "token" in exc_info.value.details


async def test_validate_token_expired_raises_validation(service, mock_db):
    """Should raise ValidationException with 'token' detail when the token has expired."""
    record = _make_token_record(expires_at=datetime.now(timezone.utc) - timedelta(hours=1))
    result = MagicMock()
    result.scalar_one_or_none.return_value = record
    mock_db.execute = AsyncMock(return_value=result)

    with pytest.raises(ValidationException) as exc_info:
        await service.validate_token("expired-token", mock_db)

    assert "token" in exc_info.value.details


async def test_reset_password_mismatch_raises_validation(service, mock_db):
    """Should raise ValidationException with 'confirmPassword' detail when passwords do not match."""
    with pytest.raises(ValidationException) as exc_info:
        await service.reset_password_with_token("token", "Pass1!", "Pass2!", mock_db)

    assert "confirmPassword" in exc_info.value.details


async def test_reset_password_with_token_success(service, mock_db):
    """Should call Cognito and commit the session on a successful token-based password reset."""

    # 1-ci execute: validate_token → PasswordResetToken record-u qaytarır
    token_result = MagicMock()
    token_result.scalar_one_or_none.return_value = _make_token_record()

    # 2-ci execute: User sorğusu → None (user yoxdur, hash yoxlanmır)
    user_result = MagicMock()
    user_result.scalar_one_or_none.return_value = None

    mock_db.execute = AsyncMock(side_effect=[token_result, user_result])

    await service.reset_password_with_token("valid-token", "NewPass1!", "NewPass1!", mock_db)

    service.cognito.reset_password_with_token.assert_called_once_with(
        "user@example.com", "NewPass1!"
    )
    mock_db.commit.assert_called()


async def test_reset_password_same_as_current_raises(service, mock_db):
    """Should raise ValidationException when new password matches the current password."""

    old_password = "OldPass1!"

    # 1-ci execute: validate_token → PasswordResetToken record-u
    token_result = MagicMock()
    token_result.scalar_one_or_none.return_value = _make_token_record()

    # 2-ci execute: User sorğusu → mock user
    user_result = MagicMock()
    mock_user = MagicMock()
    mock_user.id = 1
    user_result.scalar_one_or_none.return_value = mock_user

    # 3-cü execute: AuthCredential sorğusu → real bcrypt hash ilə
    cred_result = MagicMock()
    mock_cred = MagicMock()
    mock_cred.permanent_password_hash = _pwd_context.hash(old_password)
    cred_result.scalar_one_or_none.return_value = mock_cred

    mock_db.execute = AsyncMock(side_effect=[token_result, user_result, cred_result])

    with pytest.raises(ValidationException) as exc_info:
        await service.reset_password_with_token(
            "valid-token", old_password, old_password, mock_db
        )

    assert "newPassword" in exc_info.value.details