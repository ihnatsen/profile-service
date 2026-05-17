"""
Unit tests for ResendTemporaryPasswordService, user_utils, and db_validators.
All external dependencies are fully mocked.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timezone

from app.api.services.resend_temp_password_service import ResendTemporaryPasswordService
from app.core.exceptions.custom_exceptions import (
    NotFoundException,
    ResendSpamError,
    ResendCooldownError,
    ResendCaptchaRequiredError,
    InternalServerError,
)


# ════════════════════════════════════════════════
# Fixtures
# ════════════════════════════════════════════════

def _make_cache(hour=0, day=0, cooldown=0):
    cache = AsyncMock()
    cache.attempts = AsyncMock(return_value={"hour": hour, "day": day})
    cache.get_cooldown = AsyncMock(return_value=cooldown)
    cache.add_attempt = AsyncMock()
    return cache


def _make_user_repo(user=None):
    repo = AsyncMock()
    fake_user = user or MagicMock()
    fake_user.id = "user-uuid-123"
    repo.get_by_email = AsyncMock(return_value=fake_user)
    repo.update_temporary_password = AsyncMock()
    return repo


@pytest.fixture
def service():
    return ResendTemporaryPasswordService(
        cache=_make_cache(),
        user_repository=_make_user_repo(),
    )


# ════════════════════════════════════════════════
# resend_temporary_password
# ════════════════════════════════════════════════

# ── user not found ─────────────────────────────

async def test_resend_raises_not_found_when_user_missing():
    repo = AsyncMock()
    repo.get_by_email = AsyncMock(return_value=None)
    svc = ResendTemporaryPasswordService(cache=_make_cache(), user_repository=repo)

    with pytest.raises(NotFoundException):
        await svc.resend_temporary_password("ghost@example.com")


# ── hourly spam limit ──────────────────────────

async def test_resend_raises_spam_when_hourly_limit_exceeded():
    from app.core.constants import MAX_ATTEMPTS_PER_HOUR
    svc = ResendTemporaryPasswordService(
        cache=_make_cache(hour=MAX_ATTEMPTS_PER_HOUR),
        user_repository=_make_user_repo(),
    )
    with pytest.raises(ResendSpamError):
        await svc.resend_temporary_password("user@example.com")


# ── daily spam limit ───────────────────────────

async def test_resend_raises_spam_when_daily_limit_exceeded():
    from app.core.constants import MAX_ATTEMPTS_PER_DAY
    svc = ResendTemporaryPasswordService(
        cache=_make_cache(day=MAX_ATTEMPTS_PER_DAY),
        user_repository=_make_user_repo(),
    )
    with pytest.raises(ResendSpamError):
        await svc.resend_temporary_password("user@example.com")


# ── captcha required ───────────────────────────

async def test_resend_raises_captcha_required_at_threshold():
    from app.core.constants import MAX_ATTEMPTS_PER_HOUR
    svc = ResendTemporaryPasswordService(
        cache=_make_cache(hour=MAX_ATTEMPTS_PER_HOUR - 1),
        user_repository=_make_user_repo(),
    )
    with pytest.raises(ResendCaptchaRequiredError):
        await svc.resend_temporary_password("user@example.com", captcha_token=None)


# ── cooldown active ────────────────────────────

async def test_resend_raises_cooldown_when_active():
    svc = ResendTemporaryPasswordService(
        cache=_make_cache(cooldown=30),
        user_repository=_make_user_repo(),
    )
    with (
        patch("app.api.services.resend_temp_password_service.generate_auth_password", new_callable=AsyncMock, return_value="TempPass1!"),
        patch("app.api.services.resend_temp_password_service.AuthService.set_temporary_password", new_callable=AsyncMock),
        patch("app.api.services.resend_temp_password_service.hash_password", new_callable=AsyncMock, return_value="hashed"),
    ):
        with pytest.raises(ResendCooldownError):
            await svc.resend_temporary_password("user@example.com")


# ── happy path ─────────────────────────────────

async def test_resend_success_returns_true():
    svc = ResendTemporaryPasswordService(
        cache=_make_cache(),
        user_repository=_make_user_repo(),
    )
    with (
        patch("app.api.services.resend_temp_password_service.generate_auth_password", new_callable=AsyncMock, return_value="TempPass1!"),
        patch("app.api.services.resend_temp_password_service.AuthService.set_temporary_password", new_callable=AsyncMock),
        patch("app.api.services.resend_temp_password_service.hash_password", new_callable=AsyncMock, return_value="hashed"),
        patch("app.api.services.resend_temp_password_service.AuthService.send_temporary_password_email", new_callable=AsyncMock),
    ):
        result = await svc.resend_temporary_password("user@example.com")

    assert result is True


# ── cognito set password fails ─────────────────

async def test_resend_raises_internal_error_when_cognito_fails():
    svc = ResendTemporaryPasswordService(
        cache=_make_cache(),
        user_repository=_make_user_repo(),
    )
    with (
        patch("app.api.services.resend_temp_password_service.generate_auth_password", new_callable=AsyncMock, return_value="TempPass1!"),
        patch("app.api.services.resend_temp_password_service.AuthService.set_temporary_password", new_callable=AsyncMock, side_effect=RuntimeError("cognito error")),
    ):
        with pytest.raises(InternalServerError):
            await svc.resend_temporary_password("user@example.com")


# ── email send fails ───────────────────────────

async def test_resend_raises_internal_error_when_email_fails():
    svc = ResendTemporaryPasswordService(
        cache=_make_cache(),
        user_repository=_make_user_repo(),
    )
    with (
        patch("app.api.services.resend_temp_password_service.generate_auth_password", new_callable=AsyncMock, return_value="TempPass1!"),
        patch("app.api.services.resend_temp_password_service.AuthService.set_temporary_password", new_callable=AsyncMock),
        patch("app.api.services.resend_temp_password_service.hash_password", new_callable=AsyncMock, return_value="hashed"),
        patch("app.api.services.resend_temp_password_service.AuthService.send_temporary_password_email", new_callable=AsyncMock, side_effect=RuntimeError("smtp error")),
    ):
        with pytest.raises(InternalServerError):
            await svc.resend_temporary_password("user@example.com")


# ════════════════════════════════════════════════
# user_utils
# ════════════════════════════════════════════════

from app.core.utils.user_utils import generate_auth_password, generate_secret_hash, hash_password


async def test_generate_auth_password_returns_string():
    result = await generate_auth_password()
    assert isinstance(result, str)
    assert len(result) >= 8


async def test_generate_auth_password_meets_policy():
    result = await generate_auth_password()
    assert any(c.isupper() for c in result)
    assert any(c.islower() for c in result)
    assert any(c.isdigit() for c in result)


async def test_hash_password_returns_hashed_string():
    result = await hash_password("TestPass1!")
    assert isinstance(result, str)
    assert result != "TestPass1!"
    assert result.startswith("$2")  # bcrypt prefix


async def test_hash_password_different_each_time():
    hash1 = await hash_password("TestPass1!")
    hash2 = await hash_password("TestPass1!")
    assert hash1 != hash2  # bcrypt uses random salt


def test_generate_secret_hash_returns_base64_string():
    result = generate_secret_hash("user@example.com", "client-id", "secret")
    assert isinstance(result, str)
    assert len(result) > 0


def test_generate_secret_hash_deterministic():
    h1 = generate_secret_hash("user@example.com", "client-id", "secret")
    h2 = generate_secret_hash("user@example.com", "client-id", "secret")
    assert h1 == h2


def test_generate_secret_hash_different_for_different_emails():
    h1 = generate_secret_hash("user1@example.com", "client-id", "secret")
    h2 = generate_secret_hash("user2@example.com", "client-id", "secret")
    assert h1 != h2


# ════════════════════════════════════════════════
# db_validators
# ════════════════════════════════════════════════

from app.core.utils.db_validators import passport_exists, email_exists, phone_exists


def _make_db(scalar_value=None):
    db = AsyncMock()
    result = MagicMock()
    result.scalar.return_value = scalar_value
    db.execute = AsyncMock(return_value=result)
    return db


async def test_passport_exists_returns_true_when_found():
    db = _make_db(scalar_value="some-uuid")
    result = await passport_exists(db, "ABC1234567")
    assert result is True


async def test_passport_exists_returns_false_when_not_found():
    db = _make_db(scalar_value=None)
    result = await passport_exists(db, "ABC1234567")
    assert result is False


async def test_email_exists_returns_true_when_found():
    db = _make_db(scalar_value="some-uuid")
    result = await email_exists(db, "user@example.com")
    assert result is True


async def test_email_exists_returns_false_when_not_found():
    db = _make_db(scalar_value=None)
    result = await email_exists(db, "user@example.com")
    assert result is False


async def test_phone_exists_returns_true_when_found():
    db = _make_db(scalar_value="some-uuid")
    result = await phone_exists(db, "+48123456789")
    assert result is True


async def test_phone_exists_returns_false_when_not_found():
    db = _make_db(scalar_value=None)
    result = await phone_exists(db, "+48123456789")
    assert result is False


# ── captcha validation flow ────────────────────

async def test_resend_raises_internal_error_when_captcha_service_throws():
    from app.core.constants import MAX_ATTEMPTS_PER_HOUR
    svc = ResendTemporaryPasswordService(
        cache=_make_cache(hour=MAX_ATTEMPTS_PER_HOUR - 1),
        user_repository=_make_user_repo(),
    )
    with patch(
        "app.api.services.resend_temp_password_service.get_captcha_service",
        side_effect=Exception("captcha error"),
    ):
        with pytest.raises(InternalServerError):
            await svc.resend_temporary_password(
                "user@example.com", captcha_token="token"
            )


async def test_resend_raises_captcha_invalid_when_captcha_fails():
    from app.core.constants import MAX_ATTEMPTS_PER_HOUR
    from app.core.exceptions.custom_exceptions import ResendCaptchaInvalidError

    svc = ResendTemporaryPasswordService(
        cache=_make_cache(hour=MAX_ATTEMPTS_PER_HOUR - 1),
        user_repository=_make_user_repo(),
    )
    mock_captcha = AsyncMock()
    mock_captcha.validate_captcha = AsyncMock(return_value=MagicMock(success=False))

    with patch(
        "app.api.services.resend_temp_password_service.get_captcha_service",
        return_value=mock_captcha,
    ):
        with pytest.raises(ResendCaptchaInvalidError):
            await svc.resend_temporary_password(
                "user@example.com", captcha_token="bad-token"
            )


async def test_resend_success_with_valid_captcha():
    from app.core.constants import MAX_ATTEMPTS_PER_HOUR

    svc = ResendTemporaryPasswordService(
        cache=_make_cache(hour=MAX_ATTEMPTS_PER_HOUR - 1),
        user_repository=_make_user_repo(),
    )
    mock_captcha = AsyncMock()
    mock_captcha.validate_captcha = AsyncMock(return_value=MagicMock(success=True))

    with (
        patch("app.api.services.resend_temp_password_service.get_captcha_service", return_value=mock_captcha),
        patch("app.api.services.resend_temp_password_service.generate_auth_password", new_callable=AsyncMock, return_value="TempPass1!"),
        patch("app.api.services.resend_temp_password_service.AuthService.set_temporary_password", new_callable=AsyncMock),
        patch("app.api.services.resend_temp_password_service.hash_password", new_callable=AsyncMock, return_value="hashed"),
        patch("app.api.services.resend_temp_password_service.AuthService.send_temporary_password_email", new_callable=AsyncMock),
    ):
        result = await svc.resend_temporary_password(
            "user@example.com", captcha_token="good-token"
        )

    assert result is True