import time
from typing import TYPE_CHECKING, Any
from uuid import uuid4

# Import Redis only for type checking to avoid static-import errors
if TYPE_CHECKING:  # pragma: no cover - typing only
    from redis.asyncio import Redis  # type: ignore
else:
    Redis = Any


class TemporaryUserCache:
    def __init__(self, redis: Redis):
        self.redis = redis

    async def _get_day_attempts(self, email: str, window: int = 86400) -> int:
        key = f"user:{email}:attempts:day"
        now = int(time.time())

        try:
            await self.redis.zremrangebyscore(key, 0, now - window)
            return await self.redis.zcard(key)
        except Exception:  # pragma: no cover - best-effort fallback
            return 0

    async def _get_hour_attempts(self, email: str, window: int = 3600) -> int:
        key = f"user:{email}:attempts:hour"
        now = int(time.time())

        try:
            await self.redis.zremrangebyscore(key, 0, now - window)
            return await self.redis.zcard(key)
        except Exception:  # pragma: no cover - best-effort fallback
            return 0

    # Summary. Checking if there is any exceed in attempts
    async def attempts(self, email: str) -> dict:
        # If Redis fails, _get_* will return 0, making the rate limiter
        # permissive instead of failing hard.
        try:
            attempts: dict = {
                "hour": await self._get_hour_attempts(email),
                "day": await self._get_day_attempts(email),
            }
        except Exception:  # pragma: no cover - defensive
            attempts = {"hour": 0, "day": 0}

        return attempts

    async def add_attempt(self, email: str):

        # last attempt
        try:
            ok = await self.redis.set(
                f"user:{email}:last_attempt", 1, ex=30, nx=True
            )
            if not ok:
                return
        except Exception:  # pragma: no cover - resilient fallback
            return

        now = int(time.time())
        member = f"{now}:{uuid4().hex}"

        # day (24 hours for exceed, 10 attempts max)
        try:
            await self.redis.zadd(f"user:{email}:attempts:day", {member: now})
        except Exception:  # pragma: no cover - best-effort fallback
            return

        # hour (1 hour for exceed, 5 attempts max)
        try:
            await self.redis.zadd(f"user:{email}:attempts:hour", {member: now})
        except Exception:  # pragma: no cover - best-effort fallback
            return
