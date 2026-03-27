from app.logger import logger
from redis.asyncio import Redis
from redis import RedisError

from app.otp.exceptions import OTPStorageError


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
