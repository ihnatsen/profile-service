"""
Unit tests for OTPService.
Redis and email dependencies are fully mocked.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.otp.services.otp_service import OTPService
from app.otp.exceptions import (
    OTPInvalidError,
    OTPNotFoundError,
    OTPLockedError,
    OTPStorageError,
    OTPEmailSendError,
)
from app.core.exceptions.custom_exceptions import (
    ResendSpamError,
    ResendCooldownError,
    ResendCaptchaRequiredError,
    ResendCaptchaInvalidError,
)


# ──────────────────────────────────────────────
# Fixtures
# ──────────────────────────────────────────────

@pytest.fixture
def mock_redis():
    return AsyncMock()


@pytest.fixture
def otp_service(mock_redis):
    service = OTPService(mock_redis)
    service.otp_ttl = 300
    return service


def _make_repo(
    lock_ttl=0,
    stored_otp=None,
    wrong_attempts=0,
):
    repo = AsyncMock()
    repo.get_lock_ttl = AsyncMock(return_value=lock_ttl)
    repo.get = AsyncMock(return_value=stored_otp)
    repo.store = AsyncMock()
    repo.delete = AsyncMock()
    repo.incr_wrong_attempts = AsyncMock(return_value=wrong_attempts)
    repo.set_lock = AsyncMock()
    repo.reset_wrong_attempts = AsyncMock()
    repo.redis = AsyncMock()
    return repo


def _make_cache(hour=0, day=0, cooldown=0):
    cache = AsyncMock()
    cache.attempts = AsyncMock(return_value={"hour": hour, "day": day})
    cache.get_cooldown = AsyncMock(return_value=cooldown)
    cache.add_attempt = AsyncMock()
    return cache


# ──────────────────────────────────────────────
# generate – happy path
# ──────────────────────────────────────────────


async def test_generate_otp_success(otp_service):
    otp_service.repo = _make_repo(lock_ttl=0)

    with (
        patch("app.otp.services.otp_service.TemporaryUserCache", return_value=_make_cache()),
        patch("app.otp.services.otp_service.generate_otp", return_value="123456"),
        patch("app.otp.services.otp_service.otp_email_template", return_value=("Subject", "text", "<html>")),
        patch("app.otp.services.otp_service.async_send_email", new_callable=AsyncMock),
    ):
        result = await otp_service.generate("user@example.com")

    assert result == "123456"
    otp_service.repo.store.assert_called_once()


# ──────────────────────────────────────────────
# generate – locked user
# ──────────────────────────────────────────────


async def test_generate_raises_locked_when_user_is_locked(otp_service):
    otp_service.repo = _make_repo(lock_ttl=300)

    with pytest.raises(OTPLockedError):
        await otp_service.generate("user@example.com")


# ──────────────────────────────────────────────
# generate – spam limits exceeded
# ──────────────────────────────────────────────


async def test_generate_raises_spam_when_hourly_limit_exceeded(otp_service):
    from app.core.constants import MAX_ATTEMPTS_PER_HOUR
    otp_service.repo = _make_repo(lock_ttl=0)

    with patch(
        "app.otp.services.otp_service.TemporaryUserCache",
        return_value=_make_cache(hour=MAX_ATTEMPTS_PER_HOUR, day=0),
    ):
        with pytest.raises(ResendSpamError):
            await otp_service.generate("user@example.com")



async def test_generate_raises_spam_when_daily_limit_exceeded(otp_service):
    from app.core.constants import MAX_ATTEMPTS_PER_DAY
    otp_service.repo = _make_repo(lock_ttl=0)

    with patch(
        "app.otp.services.otp_service.TemporaryUserCache",
        return_value=_make_cache(hour=0, day=MAX_ATTEMPTS_PER_DAY),
    ):
        with pytest.raises(ResendSpamError):
            await otp_service.generate("user@example.com")


# ──────────────────────────────────────────────
# generate – cooldown active
# ──────────────────────────────────────────────


async def test_generate_raises_cooldown_when_active(otp_service):
    otp_service.repo = _make_repo(lock_ttl=0)

    with patch(
        "app.otp.services.otp_service.TemporaryUserCache",
        return_value=_make_cache(hour=0, day=0, cooldown=30),
    ):
        with pytest.raises(ResendCooldownError):
            await otp_service.generate("user@example.com")


# ──────────────────────────────────────────────
# generate – email send fails
# ──────────────────────────────────────────────


async def test_generate_raises_email_error_when_send_fails(otp_service):
    otp_service.repo = _make_repo(lock_ttl=0)

    with (
        patch("app.otp.services.otp_service.TemporaryUserCache", return_value=_make_cache()),
        patch("app.otp.services.otp_service.generate_otp", return_value="123456"),
        patch("app.otp.services.otp_service.otp_email_template", return_value=("Subject", "text", "<html>")),
        patch("app.otp.services.otp_service.async_send_email", new_callable=AsyncMock, side_effect=Exception("SMTP error")),
    ):
        with pytest.raises(OTPEmailSendError):
            await otp_service.generate("user@example.com")


# ──────────────────────────────────────────────
# generate – captcha required
# ──────────────────────────────────────────────


async def test_generate_raises_captcha_required_when_at_threshold(otp_service):
    from app.core.constants import MAX_ATTEMPTS_PER_HOUR
    otp_service.repo = _make_repo(lock_ttl=0)

    # hour = MAX-1 so that hour+1 == MAX → captcha required
    with patch(
        "app.otp.services.otp_service.TemporaryUserCache",
        return_value=_make_cache(hour=MAX_ATTEMPTS_PER_HOUR - 1, day=0, cooldown=0),
    ):
        with pytest.raises(ResendCaptchaRequiredError):
            await otp_service.generate("user@example.com", captcha_token=None)


# ──────────────────────────────────────────────
# validate – happy path
# ──────────────────────────────────────────────


async def test_validate_otp_success(otp_service):
    otp_service.repo = _make_repo(lock_ttl=0, stored_otp="123456")

    result = await otp_service.validate("user@example.com", "123456")

    assert result is True
    otp_service.repo.delete.assert_called_once()
    otp_service.repo.reset_wrong_attempts.assert_called_once()


# ──────────────────────────────────────────────
# validate – locked user
# ──────────────────────────────────────────────


async def test_validate_raises_locked_when_user_is_locked(otp_service):
    otp_service.repo = _make_repo(lock_ttl=300)

    with pytest.raises(OTPLockedError):
        await otp_service.validate("user@example.com", "123456")


# ──────────────────────────────────────────────
# validate – OTP not found
# ──────────────────────────────────────────────


async def test_validate_raises_not_found_when_otp_missing(otp_service):
    otp_service.repo = _make_repo(lock_ttl=0, stored_otp=None)

    with pytest.raises(OTPNotFoundError):
        await otp_service.validate("user@example.com", "123456")


# ──────────────────────────────────────────────
# validate – wrong OTP, not yet locked
# ──────────────────────────────────────────────


async def test_validate_raises_invalid_on_wrong_otp(otp_service):
    otp_service.repo = _make_repo(lock_ttl=0, stored_otp="123456", wrong_attempts=1)

    with pytest.raises(OTPInvalidError):
        await otp_service.validate("user@example.com", "999999")


# ──────────────────────────────────────────────
# validate – wrong OTP triggers lock at 3 attempts
# ──────────────────────────────────────────────


async def test_validate_locks_user_after_3_wrong_attempts(otp_service):
    otp_service.repo = _make_repo(lock_ttl=0, stored_otp="123456", wrong_attempts=3)

    with pytest.raises(OTPLockedError):
        await otp_service.validate("user@example.com", "999999")

    otp_service.repo.set_lock.assert_called_once()


# ──────────────────────────────────────────────
# validate – storage error on get
# ──────────────────────────────────────────────


async def test_validate_raises_storage_error_on_redis_failure(otp_service):
    otp_service.repo = _make_repo(lock_ttl=0)
    otp_service.repo.get = AsyncMock(side_effect=OTPStorageError("redis down"))

    with pytest.raises(OTPStorageError):
        await otp_service.validate("user@example.com", "123456")

async def test_generate_storage_error_raised(otp_service):
    otp_service.repo = _make_repo(lock_ttl=0)
    otp_service.repo.store = AsyncMock(side_effect=OTPStorageError("store failed"))

    with (
        patch("app.otp.services.otp_service.TemporaryUserCache", return_value=_make_cache()),
        patch("app.otp.services.otp_service.generate_otp", return_value="123456"),
        patch("app.otp.services.otp_service.otp_email_template", return_value=("Subject", "text", "<html>")),
        patch("app.otp.services.otp_service.async_send_email", new_callable=AsyncMock),
    ):
        with pytest.raises(OTPStorageError):
            await otp_service.generate("user@example.com")


async def test_validate_wrong_otp_zero_attempts(otp_service):
    otp_service.repo = _make_repo(lock_ttl=0, stored_otp="123456", wrong_attempts=0)

    with pytest.raises(OTPInvalidError) as exc_info:
        await otp_service.validate("user@example.com", "999999")

    assert exc_info.value.attempts_remaining is None


async def test_validate_delete_fails_silently(otp_service):
    otp_service.repo = _make_repo(lock_ttl=0, stored_otp="123456")
    otp_service.repo.delete = AsyncMock(side_effect=OTPStorageError("delete failed"))

    result = await otp_service.validate("user@example.com", "123456")
    assert result is True


async def test_validate_reset_wrong_attempts_fails_silently(otp_service):
    otp_service.repo = _make_repo(lock_ttl=0, stored_otp="123456")
    otp_service.repo.reset_wrong_attempts = AsyncMock(side_effect=Exception("reset failed"))

    result = await otp_service.validate("user@example.com", "123456")
    assert result is True


async def test_generate_lock_ttl_redis_error(otp_service):
    otp_service.repo = _make_repo(lock_ttl=0)
    otp_service.repo.get_lock_ttl = AsyncMock(side_effect=Exception("redis error"))

    with (
        patch("app.otp.services.otp_service.TemporaryUserCache", return_value=_make_cache()),
        patch("app.otp.services.otp_service.generate_otp", return_value="123456"),
        patch("app.otp.services.otp_service.otp_email_template", return_value=("Subject", "text", "<html>")),
        patch("app.otp.services.otp_service.async_send_email", new_callable=AsyncMock),
    ):
        result = await otp_service.generate("user@example.com")

    assert result == "123456"


async def test_validate_lock_ttl_redis_error(otp_service):
    otp_service.repo = _make_repo(lock_ttl=0, stored_otp="123456")
    otp_service.repo.get_lock_ttl = AsyncMock(side_effect=Exception("redis error"))

    result = await otp_service.validate("user@example.com", "123456")
    assert result is True