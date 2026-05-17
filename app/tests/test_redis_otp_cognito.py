"""
Unit tests for TemporaryUserCache (redis_rate_limiter),
OTPRepo, and CognitoService.
All Redis and AWS dependencies are fully mocked.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from botocore.exceptions import ClientError
from redis import RedisError

from app.infrastructure.redis.redis_rate_limiter import TemporaryUserCache
from app.otp.helpers.repo import OTPRepo
from app.otp.exceptions import OTPStorageError


# ════════════════════════════════════════════════
# TemporaryUserCache
# ════════════════════════════════════════════════

@pytest.fixture
def mock_redis():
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
    return TemporaryUserCache(mock_redis)


# ── attempts ──────────────────────────────────

async def test_attempts_returns_zero_when_no_history(cache, mock_redis):
    mock_redis.zcard = AsyncMock(return_value=0)
    result = await cache.attempts("user@example.com")
    assert result == {"hour": 0, "day": 0}


async def test_attempts_returns_correct_counts(cache, mock_redis):
    mock_redis.zcard = AsyncMock(side_effect=[3, 5])  # hour=3, day=5
    result = await cache.attempts("user@example.com")
    assert result["hour"] == 3
    assert result["day"] == 5


async def test_get_hour_attempts_calls_redis(cache, mock_redis):
    mock_redis.zcard = AsyncMock(return_value=2)
    result = await cache._get_hour_attempts("user@example.com")
    assert result == 2
    mock_redis.zremrangebyscore.assert_called_once()


async def test_get_day_attempts_calls_redis(cache, mock_redis):
    mock_redis.zcard = AsyncMock(return_value=4)
    result = await cache._get_day_attempts("user@example.com")
    assert result == 4


# ── get_cooldown ───────────────────────────────

async def test_get_cooldown_returns_zero_when_no_cooldown(cache, mock_redis):
    mock_redis.ttl = AsyncMock(return_value=0)
    result = await cache.get_cooldown("user@example.com")
    assert result == 0


async def test_get_cooldown_returns_remaining_seconds(cache, mock_redis):
    mock_redis.ttl = AsyncMock(return_value=45)
    result = await cache.get_cooldown("user@example.com")
    assert result == 45


async def test_get_cooldown_returns_zero_for_negative_ttl(cache, mock_redis):
    mock_redis.ttl = AsyncMock(return_value=-1)
    result = await cache.get_cooldown("user@example.com")
    assert result == 0


# ── add_attempt ────────────────────────────────

async def test_add_attempt_records_day_and_hour(cache, mock_redis):
    await cache.add_attempt("user@example.com")
    assert mock_redis.zadd.call_count == 2  # day + hour
    assert mock_redis.expire.call_count == 2
    mock_redis.set.assert_called_once()


async def test_add_attempt_sets_cooldown_key(cache, mock_redis):
    await cache.add_attempt("user@example.com")
    call_args = mock_redis.set.call_args
    assert "last_attempt" in call_args[0][0]


# ════════════════════════════════════════════════
# OTPRepo
# ════════════════════════════════════════════════

@pytest.fixture
def redis_mock():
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
    return OTPRepo(redis_mock)


# ── store ──────────────────────────────────────

async def test_store_calls_redis_set(otp_repo, redis_mock):
    await otp_repo.store("otp:user@example.com", "123456", 300)
    redis_mock.set.assert_called_once_with("otp:user@example.com", "123456", ex=300)


async def test_store_raises_otp_storage_error_on_redis_error(otp_repo, redis_mock):
    redis_mock.set = AsyncMock(side_effect=RedisError("connection failed"))
    with pytest.raises(OTPStorageError):
        await otp_repo.store("otp:user@example.com", "123456", 300)


# ── get ────────────────────────────────────────

async def test_get_returns_stored_otp(otp_repo, redis_mock):
    redis_mock.get = AsyncMock(return_value="123456")
    result = await otp_repo.get("otp:user@example.com")
    assert result == "123456"


async def test_get_returns_none_when_not_found(otp_repo, redis_mock):
    redis_mock.get = AsyncMock(return_value=None)
    result = await otp_repo.get("otp:user@example.com")
    assert result is None


async def test_get_raises_otp_storage_error_on_redis_error(otp_repo, redis_mock):
    redis_mock.get = AsyncMock(side_effect=RedisError("connection failed"))
    with pytest.raises(OTPStorageError):
        await otp_repo.get("otp:user@example.com")


# ── delete ─────────────────────────────────────

async def test_delete_calls_redis_delete(otp_repo, redis_mock):
    await otp_repo.delete("otp:user@example.com")
    redis_mock.delete.assert_called_once_with("otp:user@example.com")


async def test_delete_raises_otp_storage_error_on_redis_error(otp_repo, redis_mock):
    redis_mock.delete = AsyncMock(side_effect=RedisError("connection failed"))
    with pytest.raises(OTPStorageError):
        await otp_repo.delete("otp:user@example.com")


# ── incr_wrong_attempts ────────────────────────

async def test_incr_wrong_attempts_returns_count(otp_repo, redis_mock):
    redis_mock.incr = AsyncMock(return_value=1)
    result = await otp_repo.incr_wrong_attempts("user@example.com")
    assert result == 1
    redis_mock.expire.assert_called_once()  # first attempt sets expiry


async def test_incr_wrong_attempts_no_expire_after_first(otp_repo, redis_mock):
    redis_mock.incr = AsyncMock(return_value=2)
    result = await otp_repo.incr_wrong_attempts("user@example.com")
    assert result == 2
    redis_mock.expire.assert_not_called()


async def test_incr_wrong_attempts_returns_zero_on_redis_error(otp_repo, redis_mock):
    redis_mock.incr = AsyncMock(side_effect=RedisError("fail"))
    result = await otp_repo.incr_wrong_attempts("user@example.com")
    assert result == 0


# ── reset_wrong_attempts ───────────────────────

async def test_reset_wrong_attempts_calls_delete(otp_repo, redis_mock):
    await otp_repo.reset_wrong_attempts("user@example.com")
    redis_mock.delete.assert_called_once()
    call_key = redis_mock.delete.call_args[0][0]
    assert "wrong" in call_key


# ── set_lock ───────────────────────────────────

async def test_set_lock_calls_redis_set(otp_repo, redis_mock):
    await otp_repo.set_lock("user@example.com", 300)
    redis_mock.set.assert_called_once()
    call_args = redis_mock.set.call_args
    assert "lock" in call_args[0][0]
    assert call_args[1]["ex"] == 300


# ── get_lock_ttl ───────────────────────────────

async def test_get_lock_ttl_returns_remaining(otp_repo, redis_mock):
    redis_mock.ttl = AsyncMock(return_value=120)
    result = await otp_repo.get_lock_ttl("user@example.com")
    assert result == 120


async def test_get_lock_ttl_returns_zero_when_no_lock(otp_repo, redis_mock):
    redis_mock.ttl = AsyncMock(return_value=0)
    result = await otp_repo.get_lock_ttl("user@example.com")
    assert result == 0


async def test_get_lock_ttl_returns_zero_on_redis_error(otp_repo, redis_mock):
    redis_mock.ttl = AsyncMock(side_effect=RedisError("fail"))
    result = await otp_repo.get_lock_ttl("user@example.com")
    assert result == 0


# ════════════════════════════════════════════════
# CognitoService
# ════════════════════════════════════════════════

from app.auth.services.cognito_service import CognitoService
from app.core.exceptions.custom_exceptions import ValidationException


@pytest.fixture
def cognito():
    return CognitoService(
        user_pool_id="us-east-1_test",
        client_id="test-client-id",
        client_secret=None,
        region="us-east-1",
    )


def _cognito_error(code: str, message: str = "error") -> ClientError:
    return ClientError({"Error": {"Code": code, "Message": message}}, "op")


def _make_cognito_client(side_effect=None, return_value=None):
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


# ── generate_secret_hash ───────────────────────

def test_generate_secret_hash_returns_none_without_secret(cognito):
    result = cognito.generate_secret_hash("user@example.com")
    assert result is None


def test_generate_secret_hash_returns_string_with_secret():
    svc = CognitoService("pool", "client", client_secret="secret123")
    result = svc.generate_secret_hash("user@example.com")
    assert isinstance(result, str)
    assert len(result) > 0


# ── send_reset_code ────────────────────────────

async def test_send_reset_code_success(cognito):
    cm, client = _make_cognito_client()
    with patch.object(cognito, "_get_client", return_value=cm):
        await cognito.send_reset_code("user@example.com")
    client.forgot_password.assert_called_once()


async def test_send_reset_code_raises_cognito_error_on_failure(cognito):
    from app.auth.exceptions import CognitoError
    cm, _ = _make_cognito_client(side_effect=_cognito_error("SomeError", "failed"))
    with patch.object(cognito, "_get_client", return_value=cm):
        with pytest.raises(CognitoError):
            await cognito.send_reset_code("user@example.com")


# ── reset_password ─────────────────────────────

async def test_reset_password_success(cognito):
    cm, client = _make_cognito_client()
    with patch.object(cognito, "_get_client", return_value=cm):
        await cognito.reset_password("user@example.com", "123456", "NewPass1!")
    client.confirm_forgot_password.assert_called_once()


async def test_reset_password_code_mismatch_raises_validation(cognito):
    cm, _ = _make_cognito_client(side_effect=_cognito_error("CodeMismatchException"))
    with patch.object(cognito, "_get_client", return_value=cm):
        with pytest.raises(ValidationException) as exc_info:
            await cognito.reset_password("user@example.com", "wrong", "NewPass1!")
    assert "confirmation_code" in exc_info.value.details


async def test_reset_password_expired_code_raises_validation(cognito):
    cm, _ = _make_cognito_client(side_effect=_cognito_error("ExpiredCodeException"))
    with patch.object(cognito, "_get_client", return_value=cm):
        with pytest.raises(ValidationException) as exc_info:
            await cognito.reset_password("user@example.com", "expired", "NewPass1!")
    assert "confirmation_code" in exc_info.value.details


async def test_reset_password_user_not_found_raises_validation(cognito):
    cm, _ = _make_cognito_client(side_effect=_cognito_error("UserNotFoundException"))
    with patch.object(cognito, "_get_client", return_value=cm):
        with pytest.raises(ValidationException) as exc_info:
            await cognito.reset_password("ghost@example.com", "123456", "NewPass1!")
    assert "email" in exc_info.value.details


async def test_reset_password_unknown_error_raises_validation(cognito):
    cm, _ = _make_cognito_client(side_effect=_cognito_error("InternalError"))
    with patch.object(cognito, "_get_client", return_value=cm):
        with pytest.raises(ValidationException):
            await cognito.reset_password("user@example.com", "123456", "NewPass1!")


# ── reset_password_with_token ──────────────────

async def test_reset_password_with_token_success(cognito):
    cm, client = _make_cognito_client()
    with patch.object(cognito, "_get_client", return_value=cm):
        await cognito.reset_password_with_token("user@example.com", "NewPass1!")
    client.admin_set_user_password.assert_called_once()


async def test_reset_password_with_token_user_not_found_raises_validation(cognito):
    cm, _ = _make_cognito_client(side_effect=_cognito_error("UserNotFoundException"))
    with patch.object(cognito, "_get_client", return_value=cm):
        with pytest.raises(ValidationException) as exc_info:
            await cognito.reset_password_with_token("ghost@example.com", "NewPass1!")
    assert "email" in exc_info.value.details


async def test_reset_password_with_token_other_error_raises_validation(cognito):
    cm, _ = _make_cognito_client(side_effect=_cognito_error("InternalError"))
    with patch.object(cognito, "_get_client", return_value=cm):
        with pytest.raises(ValidationException) as exc_info:
            await cognito.reset_password_with_token("user@example.com", "NewPass1!")
    assert "token" in exc_info.value.details