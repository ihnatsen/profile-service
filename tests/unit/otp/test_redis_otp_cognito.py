"""
Unit tests for TemporaryUserCache (redis_rate_limiter),
OTPRepo, and CognitoService.
All Redis and AWS dependencies are fully mocked.
"""

import pytest
from unittest.mock import AsyncMock, patch
from botocore.exceptions import ClientError
from redis import RedisError

from app.infrastructure.redis.redis_rate_limiter import TemporaryUserCache
from app.otp.helpers.repo import OTPRepo
from app.core.exceptions.otp_exceptions import OTPStorageError
from app.services.auth.cognito_service import CognitoService
from app.core.exceptions.custom_exceptions import ValidationException


@pytest.fixture
def mock_redis():
    """Provide a mocked async Redis client for TemporaryUserCache tests."""
    r = AsyncMock()
    r.zremrangebyscore = AsyncMock(return_value=0)
    r.zcard = AsyncMock(return_value=0)
    r.zadd = AsyncMock(return_value=1)
    r.expire = AsyncMock(return_value=1)
    r.set = AsyncMock(return_value=True)
    r.ttl = AsyncMock(return_value=0)
    return r


@pytest.fixture
def cache(mock_redis):
    """Provide a TemporaryUserCache backed by a mocked Redis client."""
    return TemporaryUserCache(mock_redis)


@pytest.fixture
def redis_mock():
    """Provide a mocked async Redis client for OTPRepo tests."""
    r = AsyncMock()
    r.set = AsyncMock(return_value=True)
    r.get = AsyncMock(return_value=None)
    r.delete = AsyncMock(return_value=1)
    r.incr = AsyncMock(return_value=1)
    r.expire = AsyncMock(return_value=1)
    r.ttl = AsyncMock(return_value=0)
    return r


@pytest.fixture
def otp_repo(redis_mock):
    """Provide an OTPRepo backed by a mocked Redis client."""
    return OTPRepo(redis_mock)


@pytest.fixture
def cognito():
    """Provide a CognitoService instance with no client secret."""
    return CognitoService(
        user_pool_id="us-east-1_test",
        client_id="test-client-id",
        client_secret=None,
        region="us-east-1",
    )


def _cognito_error(code: str, message: str = "error") -> ClientError:
    """Build a ClientError with the given Cognito error code."""
    return ClientError({"Error": {"Code": code, "Message": message}}, "op")


def _make_cognito_client(side_effect=None, return_value=None):
    """Return a (context-manager, client) pair for patching _get_client."""
    client = AsyncMock()
    if side_effect:
        client.forgot_password = AsyncMock(side_effect=side_effect)
        client.confirm_forgot_password = AsyncMock(side_effect=side_effect)
        client.admin_set_user_password = AsyncMock(side_effect=side_effect)
    else:
        client.forgot_password = AsyncMock(return_value=return_value or {})
        client.confirm_forgot_password = AsyncMock(return_value=return_value or {})
        client.admin_set_user_password = AsyncMock(return_value=return_value or {})
    cm = AsyncMock()
    cm.__aenter__ = AsyncMock(return_value=client)
    cm.__aexit__ = AsyncMock(return_value=False)
    return cm, client


async def test_attempts_returns_zero_when_no_history(cache, mock_redis):
    """Should return hour=0 and day=0 when the user has no recorded attempts."""
    mock_redis.zcard = AsyncMock(return_value=0)
    result = await cache.attempts("user@example.com")
    assert result == {"hour": 0, "day": 0}


async def test_attempts_returns_correct_counts(cache, mock_redis):
    """Should return the correct hour and day attempt counts from Redis."""
    mock_redis.zcard = AsyncMock(side_effect=[3, 5])  # hour=3, day=5
    result = await cache.attempts("user@example.com")
    assert result["hour"] == 3
    assert result["day"] == 5


async def test_get_hour_attempts_calls_redis(cache, mock_redis):
    """Should prune stale entries and return the current hour attempt count."""
    mock_redis.zcard = AsyncMock(return_value=2)
    result = await cache._get_hour_attempts("user@example.com")
    assert result == 2
    mock_redis.zremrangebyscore.assert_called_once()


async def test_get_day_attempts_calls_redis(cache, mock_redis):
    """Should return the total day attempt count from Redis."""
    mock_redis.zcard = AsyncMock(return_value=4)
    result = await cache._get_day_attempts("user@example.com")
    assert result == 4


async def test_get_cooldown_returns_zero_when_no_cooldown(cache, mock_redis):
    """Should return 0 when no cooldown key exists in Redis."""
    mock_redis.ttl = AsyncMock(return_value=0)
    result = await cache.get_cooldown("user@example.com")
    assert result == 0


async def test_get_cooldown_returns_remaining_seconds(cache, mock_redis):
    """Should return the remaining cooldown TTL in seconds."""
    mock_redis.ttl = AsyncMock(return_value=45)
    result = await cache.get_cooldown("user@example.com")
    assert result == 45


async def test_get_cooldown_returns_zero_for_negative_ttl(cache, mock_redis):
    """Should treat a negative TTL (key missing or no expiry) as zero cooldown."""
    mock_redis.ttl = AsyncMock(return_value=-1)
    result = await cache.get_cooldown("user@example.com")
    assert result == 0


async def test_add_attempt_records_day_and_hour(cache, mock_redis):
    """Should write to both day and hour sorted sets and set a cooldown key."""
    await cache.add_attempt("user@example.com")
    assert mock_redis.zadd.call_count == 2  # day + hour
    assert mock_redis.expire.call_count == 2
    mock_redis.set.assert_called_once()


async def test_add_attempt_sets_cooldown_key(cache, mock_redis):
    """Should set a Redis key containing 'last_attempt' as the cooldown marker."""
    await cache.add_attempt("user@example.com")
    call_args = mock_redis.set.call_args
    assert "last_attempt" in call_args[0][0]


async def test_store_calls_redis_set(otp_repo, redis_mock):
    """Should call Redis SET with the correct key, value, and TTL."""
    await otp_repo.store("otp:user@example.com", "123456", 300)
    redis_mock.set.assert_called_once_with("otp:user@example.com", "123456", ex=300)


async def test_store_raises_otp_storage_error_on_redis_error(otp_repo, redis_mock):
    """Should raise OTPStorageError when Redis raises a RedisError on store."""
    redis_mock.set = AsyncMock(side_effect=RedisError("connection failed"))
    with pytest.raises(OTPStorageError):
        await otp_repo.store("otp:user@example.com", "123456", 300)


async def test_get_returns_stored_otp(otp_repo, redis_mock):
    """Should return the OTP string stored under the given key."""
    redis_mock.get = AsyncMock(return_value="123456")
    result = await otp_repo.get("otp:user@example.com")
    assert result == "123456"


async def test_get_returns_none_when_not_found(otp_repo, redis_mock):
    """Should return None when no OTP is stored for the given key."""
    redis_mock.get = AsyncMock(return_value=None)
    result = await otp_repo.get("otp:user@example.com")
    assert result is None


async def test_get_raises_otp_storage_error_on_redis_error(otp_repo, redis_mock):
    """Should raise OTPStorageError when Redis raises a RedisError on get."""
    redis_mock.get = AsyncMock(side_effect=RedisError("connection failed"))
    with pytest.raises(OTPStorageError):
        await otp_repo.get("otp:user@example.com")


async def test_delete_calls_redis_delete(otp_repo, redis_mock):
    """Should call Redis DELETE with the exact key provided."""
    await otp_repo.delete("otp:user@example.com")
    redis_mock.delete.assert_called_once_with("otp:user@example.com")


async def test_delete_raises_otp_storage_error_on_redis_error(otp_repo, redis_mock):
    """Should raise OTPStorageError when Redis raises a RedisError on delete."""
    redis_mock.delete = AsyncMock(side_effect=RedisError("connection failed"))
    with pytest.raises(OTPStorageError):
        await otp_repo.delete("otp:user@example.com")


async def test_incr_wrong_attempts_returns_count(otp_repo, redis_mock):
    """Should increment the counter and set an expiry on the first wrong attempt."""
    redis_mock.incr = AsyncMock(return_value=1)
    result = await otp_repo.incr_wrong_attempts("user@example.com")
    assert result == 1
    redis_mock.expire.assert_called_once()


async def test_incr_wrong_attempts_no_expire_after_first(otp_repo, redis_mock):
    """Should not reset expiry on subsequent wrong attempts (count > 1)."""
    redis_mock.incr = AsyncMock(return_value=2)
    result = await otp_repo.incr_wrong_attempts("user@example.com")
    assert result == 2
    redis_mock.expire.assert_not_called()


async def test_incr_wrong_attempts_returns_zero_on_redis_error(otp_repo, redis_mock):
    """Should return 0 without raising when Redis fails during increment."""
    redis_mock.incr = AsyncMock(side_effect=RedisError("fail"))
    result = await otp_repo.incr_wrong_attempts("user@example.com")
    assert result == 0


async def test_reset_wrong_attempts_calls_delete(otp_repo, redis_mock):
    """Should delete the wrong-attempts key containing 'wrong' in its name."""
    await otp_repo.reset_wrong_attempts("user@example.com")
    redis_mock.delete.assert_called_once()
    call_key = redis_mock.delete.call_args[0][0]
    assert "wrong" in call_key


async def test_set_lock_calls_redis_set(otp_repo, redis_mock):
    """Should set a Redis lock key containing 'lock' with the specified TTL."""
    await otp_repo.set_lock("user@example.com", 300)
    redis_mock.set.assert_called_once()
    call_args = redis_mock.set.call_args
    assert "lock" in call_args[0][0]
    assert call_args[1]["ex"] == 300


async def test_get_lock_ttl_returns_remaining(otp_repo, redis_mock):
    """Should return the remaining TTL of the lock key in seconds."""
    redis_mock.ttl = AsyncMock(return_value=120)
    result = await otp_repo.get_lock_ttl("user@example.com")
    assert result == 120


async def test_get_lock_ttl_returns_zero_when_no_lock(otp_repo, redis_mock):
    """Should return 0 when the lock key does not exist."""
    redis_mock.ttl = AsyncMock(return_value=0)
    result = await otp_repo.get_lock_ttl("user@example.com")
    assert result == 0


async def test_get_lock_ttl_returns_zero_on_redis_error(otp_repo, redis_mock):
    """Should return 0 without raising when Redis fails during TTL lookup."""
    redis_mock.ttl = AsyncMock(side_effect=RedisError("fail"))
    result = await otp_repo.get_lock_ttl("user@example.com")
    assert result == 0


def test_generate_secret_hash_returns_none_without_secret(cognito):
    """Should return None when the service has no client secret configured."""
    result = cognito.generate_secret_hash("user@example.com")
    assert result is None


def test_generate_secret_hash_returns_string_with_secret():
    """Should return a non-empty HMAC string when a client secret is configured."""
    svc = CognitoService("pool", "client", client_secret="secret123")
    result = svc.generate_secret_hash("user@example.com")
    assert isinstance(result, str)
    assert len(result) > 0


async def test_send_reset_code_success(cognito):
    """Should call Cognito forgot_password once on a successful reset-code request."""
    cm, client = _make_cognito_client()
    with patch.object(cognito, "_get_client", return_value=cm):
        await cognito.send_reset_code("user@example.com")
    client.forgot_password.assert_called_once()


async def test_send_reset_code_raises_cognito_error_on_failure(cognito):
    """Should raise CognitoError when Cognito returns any ClientError."""
    from app.core.exceptions.auth_exceptions import CognitoError
    cm, _ = _make_cognito_client(side_effect=_cognito_error("SomeError", "failed"))
    with patch.object(cognito, "_get_client", return_value=cm):
        with pytest.raises(CognitoError):
            await cognito.send_reset_code("user@example.com")


async def test_reset_password_success(cognito):
    """Should call Cognito confirm_forgot_password once on a successful password reset."""
    cm, client = _make_cognito_client()
    with patch.object(cognito, "_get_client", return_value=cm):
        await cognito.reset_password("user@example.com", "123456", "NewPass1!")
    client.confirm_forgot_password.assert_called_once()


async def test_reset_password_code_mismatch_raises_validation(cognito):
    """Should raise ValidationException with 'confirmation_code' detail on CodeMismatchException."""
    cm, _ = _make_cognito_client(side_effect=_cognito_error("CodeMismatchException"))
    with patch.object(cognito, "_get_client", return_value=cm):
        with pytest.raises(ValidationException) as exc_info:
            await cognito.reset_password("user@example.com", "wrong", "NewPass1!")
    assert "confirmation_code" in exc_info.value.details


async def test_reset_password_expired_code_raises_validation(cognito):
    """Should raise ValidationException with 'confirmation_code' detail on ExpiredCodeException."""
    cm, _ = _make_cognito_client(side_effect=_cognito_error("ExpiredCodeException"))
    with patch.object(cognito, "_get_client", return_value=cm):
        with pytest.raises(ValidationException) as exc_info:
            await cognito.reset_password("user@example.com", "expired", "NewPass1!")
    assert "confirmation_code" in exc_info.value.details


async def test_reset_password_user_not_found_raises_validation(cognito):
    """Should raise ValidationException with 'email' detail on UserNotFoundException."""
    cm, _ = _make_cognito_client(side_effect=_cognito_error("UserNotFoundException"))
    with patch.object(cognito, "_get_client", return_value=cm):
        with pytest.raises(ValidationException) as exc_info:
            await cognito.reset_password("ghost@example.com", "123456", "NewPass1!")
    assert "email" in exc_info.value.details


async def test_reset_password_unknown_error_raises_validation(cognito):
    """Should raise ValidationException for any unrecognised Cognito error."""
    cm, _ = _make_cognito_client(side_effect=_cognito_error("InternalError"))
    with patch.object(cognito, "_get_client", return_value=cm):
        with pytest.raises(ValidationException):
            await cognito.reset_password("user@example.com", "123456", "NewPass1!")


async def test_reset_password_with_token_success(cognito):
    """Should call Cognito admin_set_user_password once on a successful token-based reset."""
    cm, client = _make_cognito_client()
    with patch.object(cognito, "_get_client", return_value=cm):
        await cognito.reset_password_with_token("user@example.com", "NewPass1!")
    client.admin_set_user_password.assert_called_once()


async def test_reset_password_with_token_user_not_found_raises_validation(cognito):
    """Should raise ValidationException with 'email' detail when the user does not exist."""
    cm, _ = _make_cognito_client(side_effect=_cognito_error("UserNotFoundException"))
    with patch.object(cognito, "_get_client", return_value=cm):
        with pytest.raises(ValidationException) as exc_info:
            await cognito.reset_password_with_token("ghost@example.com", "NewPass1!")
    assert "email" in exc_info.value.details


async def test_reset_password_with_token_other_error_raises_validation(cognito):
    """Should raise ValidationException with 'token' detail for any other Cognito error."""
    cm, _ = _make_cognito_client(side_effect=_cognito_error("InternalError"))
    with patch.object(cognito, "_get_client", return_value=cm):
        with pytest.raises(ValidationException) as exc_info:
            await cognito.reset_password_with_token("user@example.com", "NewPass1!")
    assert "token" in exc_info.value.details
