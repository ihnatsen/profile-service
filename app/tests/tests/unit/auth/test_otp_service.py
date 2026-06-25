from unittest.mock import AsyncMock, patch

import pytest

from app.core.exceptions.custom_exceptions import (
    ResendCaptchaRequiredError,
    ResendCooldownError,
    ResendSpamError,
)
from app.otp.exceptions import (
    OTPEmailSendError,
    OTPExpiredError,
    OTPInvalidError,
    OTPLockedError,
    OTPNotFoundError,
    OTPStorageError,
)
from app.otp.services.otp_service import OTPService


@pytest.fixture
def mock_redis():
    return AsyncMock()


@pytest.fixture
def otp_service(mock_redis):
    service = OTPService(mock_redis)
    service.otp_ttl = 300
    return service


def _make_repo(lock_ttl=0, stored_otp=None, wrong_attempts=0):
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


async def test_generate_otp_success(otp_service):
    """OTPService generates and stores an OTP, returning the generated code."""
    otp_service.repo = _make_repo(lock_ttl=0)

    with (
        patch(
            "app.otp.services.otp_service.TemporaryUserCache",
            return_value=_make_cache(),
        ),
        patch("app.otp.services.otp_service.generate_otp", return_value="123456"),
        patch(
            "app.otp.services.otp_service.otp_email_template",
            return_value=("Subject", "text", "<html>"),
        ),
        patch("app.otp.services.otp_service.async_send_email", new_callable=AsyncMock),
    ):
        result = await otp_service.generate("user@example.com")

    assert result == "123456"
    otp_service.repo.store.assert_called_once()


async def test_generate_raises_locked_when_user_is_locked(otp_service):
    """OTPService raises OTPLockedError when the user is temporarily locked."""
    otp_service.repo = _make_repo(lock_ttl=300)

    with pytest.raises(OTPLockedError):
        await otp_service.generate("user@example.com")


async def test_generate_raises_spam_when_hourly_limit_exceeded(otp_service):
    """OTPService raises ResendSpamError when the hourly resend limit is exceeded."""
    from app.core.constants import MAX_ATTEMPTS_PER_HOUR

    otp_service.repo = _make_repo(lock_ttl=0)

    with patch(
        "app.otp.services.otp_service.TemporaryUserCache",
        return_value=_make_cache(hour=MAX_ATTEMPTS_PER_HOUR, day=0),
    ):
        with pytest.raises(ResendSpamError):
            await otp_service.generate("user@example.com")


async def test_generate_raises_spam_when_daily_limit_exceeded(otp_service):
    """OTPService raises ResendSpamError when the daily resend limit is exceeded."""
    from app.core.constants import MAX_ATTEMPTS_PER_DAY

    otp_service.repo = _make_repo(lock_ttl=0)

    with patch(
        "app.otp.services.otp_service.TemporaryUserCache",
        return_value=_make_cache(hour=0, day=MAX_ATTEMPTS_PER_DAY),
    ):
        with pytest.raises(ResendSpamError):
            await otp_service.generate("user@example.com")


async def test_generate_raises_cooldown_when_active(otp_service):
    """OTPService raises ResendCooldownError when a cooldown period is active."""
    otp_service.repo = _make_repo(lock_ttl=0)

    with patch(
        "app.otp.services.otp_service.TemporaryUserCache",
        return_value=_make_cache(hour=0, day=0, cooldown=30),
    ):
        with pytest.raises(ResendCooldownError):
            await otp_service.generate("user@example.com")


async def test_generate_raises_email_error_when_send_fails(otp_service):
    """OTPService raises OTPEmailSendError when the email delivery fails."""
    otp_service.repo = _make_repo(lock_ttl=0)

    with (
        patch(
            "app.otp.services.otp_service.TemporaryUserCache",
            return_value=_make_cache(),
        ),
        patch("app.otp.services.otp_service.generate_otp", return_value="123456"),
        patch(
            "app.otp.services.otp_service.otp_email_template",
            return_value=("Subject", "text", "<html>"),
        ),
        patch(
            "app.otp.services.otp_service.async_send_email",
            new_callable=AsyncMock,
            side_effect=Exception("SMTP error"),
        ),
    ):
        with pytest.raises(OTPEmailSendError):
            await otp_service.generate("user@example.com")


async def test_generate_raises_captcha_required_when_at_threshold(otp_service):
    """OTPService raises ResendCaptchaRequiredError when the attempt count reaches the CAPTCHA threshold."""
    from app.core.constants import MAX_ATTEMPTS_PER_HOUR

    otp_service.repo = _make_repo(lock_ttl=0)

    with patch(
        "app.otp.services.otp_service.TemporaryUserCache",
        return_value=_make_cache(hour=MAX_ATTEMPTS_PER_HOUR - 1, day=0, cooldown=0),
    ):
        with pytest.raises(ResendCaptchaRequiredError):
            await otp_service.generate("user@example.com", captcha_token=None)


async def test_validate_otp_success(otp_service):
    """OTPService returns True and cleans up state when a correct OTP is provided."""
    otp_service.repo = _make_repo(lock_ttl=0, stored_otp="123456")

    result = await otp_service.validate("user@example.com", "123456")

    assert result is True
    otp_service.repo.delete.assert_called_once()
    otp_service.repo.reset_wrong_attempts.assert_called_once()


async def test_validate_raises_locked_when_user_is_locked(otp_service):
    """OTPService raises OTPLockedError before validating when the user is locked."""
    otp_service.repo = _make_repo(lock_ttl=300)

    with pytest.raises(OTPLockedError):
        await otp_service.validate("user@example.com", "123456")


async def test_validate_raises_expired_when_otp_missing(otp_service):
    """OTPService raises OTPExpiredError when no OTP exists for the identifier."""
    otp_service.repo = _make_repo(lock_ttl=0, stored_otp=None)

    with pytest.raises(OTPExpiredError):
        await otp_service.validate("user@example.com", "123456")


async def test_validate_raises_invalid_on_wrong_otp(otp_service):
    """OTPService raises OTPInvalidError when the provided OTP does not match."""
    otp_service.repo = _make_repo(lock_ttl=0, stored_otp="123456", wrong_attempts=1)

    with pytest.raises(OTPInvalidError):
        await otp_service.validate("user@example.com", "999999")


async def test_validate_locks_user_after_3_wrong_attempts(otp_service):
    """OTPService locks the user and raises OTPLockedError after 3 consecutive wrong attempts."""
    otp_service.repo = _make_repo(lock_ttl=0, stored_otp="123456", wrong_attempts=3)

    with pytest.raises(OTPLockedError):
        await otp_service.validate("user@example.com", "999999")

    otp_service.repo.set_lock.assert_called_once()


async def test_validate_raises_storage_error_on_redis_failure(otp_service):
    """OTPService propagates OTPStorageError when Redis fails during OTP retrieval."""
    otp_service.repo = _make_repo(lock_ttl=0)
    otp_service.repo.get = AsyncMock(side_effect=OTPStorageError("redis down"))

    with pytest.raises(OTPStorageError):
        await otp_service.validate("user@example.com", "123456")


async def test_generate_storage_error_raised(otp_service):
    """OTPService propagates OTPStorageError when Redis fails during OTP storage."""
    otp_service.repo = _make_repo(lock_ttl=0)
    otp_service.repo.store = AsyncMock(side_effect=OTPStorageError("store failed"))

    with (
        patch(
            "app.otp.services.otp_service.TemporaryUserCache",
            return_value=_make_cache(),
        ),
        patch("app.otp.services.otp_service.generate_otp", return_value="123456"),
        patch(
            "app.otp.services.otp_service.otp_email_template",
            return_value=("Subject", "text", "<html>"),
        ),
        patch("app.otp.services.otp_service.async_send_email", new_callable=AsyncMock),
    ):
        with pytest.raises(OTPStorageError):
            await otp_service.generate("user@example.com")


async def test_validate_wrong_otp_zero_attempts(otp_service):
    """OTPService raises OTPInvalidError with None attempts_remaining on first wrong attempt."""
    otp_service.repo = _make_repo(lock_ttl=0, stored_otp="123456", wrong_attempts=0)

    with pytest.raises(OTPInvalidError) as exc_info:
        await otp_service.validate("user@example.com", "999999")

    assert exc_info.value.attempts_remaining is None


async def test_validate_delete_fails_silently(otp_service):
    """OTPService returns True even when OTP deletion from Redis fails."""
    otp_service.repo = _make_repo(lock_ttl=0, stored_otp="123456")
    otp_service.repo.delete = AsyncMock(side_effect=OTPStorageError("delete failed"))

    result = await otp_service.validate("user@example.com", "123456")
    assert result is True


async def test_validate_reset_wrong_attempts_fails_silently(otp_service):
    """OTPService returns True even when resetting wrong-attempt counter fails."""
    otp_service.repo = _make_repo(lock_ttl=0, stored_otp="123456")
    otp_service.repo.reset_wrong_attempts = AsyncMock(
        side_effect=Exception("reset failed")
    )

    result = await otp_service.validate("user@example.com", "123456")
    assert result is True


async def test_generate_lock_ttl_redis_error(otp_service):
    """OTPService proceeds with OTP generation when lock TTL check fails with Redis error."""
    otp_service.repo = _make_repo(lock_ttl=0)
    otp_service.repo.get_lock_ttl = AsyncMock(side_effect=Exception("redis error"))

    with (
        patch(
            "app.otp.services.otp_service.TemporaryUserCache",
            return_value=_make_cache(),
        ),
        patch("app.otp.services.otp_service.generate_otp", return_value="123456"),
        patch(
            "app.otp.services.otp_service.otp_email_template",
            return_value=("Subject", "text", "<html>"),
        ),
        patch("app.otp.services.otp_service.async_send_email", new_callable=AsyncMock),
    ):
        result = await otp_service.generate("user@example.com")

    assert result == "123456"


async def test_validate_lock_ttl_redis_error(otp_service):
    """OTPService proceeds with validation when lock TTL check fails with Redis error."""
    otp_service.repo = _make_repo(lock_ttl=0, stored_otp="123456")
    otp_service.repo.get_lock_ttl = AsyncMock(side_effect=Exception("redis error"))

    result = await otp_service.validate("user@example.com", "123456")
    assert result is True
