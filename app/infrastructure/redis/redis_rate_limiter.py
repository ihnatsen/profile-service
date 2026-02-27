import time
from uuid import uuid4

from redis.asyncio import Redis


class TemporaryUserCache:
    def __init__(self, redis: Redis):
        self.redis = redis

    async def _get_day_attempts(self, email: str, window: int = 86400) -> int:
        key = f"user:{email}:attempts:day"
        now = int(time.time())

        # Delete exceeded attempts
        await self.redis.zremrangebyscore(key, 0, now - window)

        # Count attempts in last 24h
        return await self.redis.zcard(key)

    async def _get_hour_attempts(self, email: str, window: int = 3600) -> int:
        key = f"user:{email}:attempts:hour"
        now = int(time.time())

        # Delete exceeded attempts
        await self.redis.zremrangebyscore(key, 0, now - window)

        # Count attempts in last hour
        return await self.redis.zcard(key)

    # Summary. Checking if there is any exceed in attempts
    async def attempts(self, email: str) -> dict:
        attempts: dict = {
            "hour": await self._get_hour_attempts(email),
            "day": await self._get_day_attempts(email)
        }

        return attempts

    async def add_attempt(self, email: str):

        # last attempt
        ok = await self.redis.set(
            f"user:{email}:last_attempt",
            1,
            ex=30,
            nx=True,
        )
        if not ok:
            return

        now = int(time.time())
        member = f"{now}:{uuid4().hex}"

        # day (24 hours for exceed, 10 attempts max)
        await self.redis.zadd(
            f"user:{email}:attempts:day",
            {member: now}
        )

        # hour (1 hour for exceed, 5 attempts max)
        await self.redis.zadd(
            f"user:{email}:attempts:hour",
            {member: now}
        )
