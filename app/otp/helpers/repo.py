from app.logger import logger
from redis.asyncio import Redis
from redis import RedisError

from app.core.exceptions.otp_exceptions import OTPStorageError


class OTPRepo:
    def __init__(self, redis: Redis):
        self.redis = redis

    async def store(self, key: str, otp: str, ttl: int) -> None:
        try:
            await self.redis.set(key, otp, ex=ttl)
        except RedisError as e:
            logger.exception("Failed to store OTP in Redis for key: %s", key)
            raise OTPStorageError("Failed to store OTP in Redis") from e

    async def get(self, key: str) -> str | None:
        try:
            return await self.redis.get(key)
        except RedisError as e:
            logger.exception("Failed to fetch OTP from Redis for key: %s", key)
            raise OTPStorageError("Failed to fetch OTP from Redis") from e

    async def delete(self, key: str) -> int:
        try:
            return await self.redis.delete(key)
        except RedisError as e:
            logger.exception(
                "Failed to delete OTP from Redis for key: %s", key
            )
            raise OTPStorageError("Failed to delete OTP from Redis") from e

    # OTP-specific attempt/lock helpers
    async def incr_wrong_attempts(self, email: str, window: int = 300) -> int:
        """Increment wrong-attempt counter and set expiry window (seconds).

        Returns current count after increment. Returns 0 on Redis error.
        """
        key = f"user:{email}:otp:wrong"
        try:
            count = await self.redis.incr(key)
            # If this is the first increment, set expiry window
            if int(count) == 1:
                await self.redis.expire(key, window)
            return int(count)
        except RedisError:
            logger.exception(
                "Failed to increment wrong attempts for %s", email
            )
            return 0

    async def reset_wrong_attempts(self, email: str) -> None:
        try:
            await self.redis.delete(f"user:{email}:otp:wrong")
        except RedisError:
            logger.exception("Failed to reset wrong attempts for %s", email)
            # best-effort
            pass

    async def set_lock(self, email: str, seconds: int) -> None:
        try:
            await self.redis.set(f"user:{email}:otp:lock", 1, ex=seconds)
        except RedisError:
            logger.exception("Failed to set OTP lock for %s", email)
            pass

    async def get_lock_ttl(self, email: str) -> int:
        try:
            ttl = await self.redis.ttl(f"user:{email}:otp:lock")
        except RedisError:
            logger.exception("Failed to get OTP lock ttl for %s", email)
            return 0
        return max(ttl, 0)
