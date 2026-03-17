import time
from typing import TYPE_CHECKING, Any
from uuid import uuid4
from app.core.constants import COUNTDOWN_SECONDS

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

    async def get_cooldown(self, email: str) -> int:
        """
        Get remaining cooldown time in seconds for the given email.
        Returns 0 if no cooldown is active or if Redis fails.
        """
        key = f"user:{email}:last_attempt"
        ttl = await self.redis.ttl(key)
        return max(ttl, 0)  # Ensure non-negative cooldown

    async def add_attempt(self, email: str):
        # Always record the successful send in the sorted-sets so
        # hour/day counters reflect actual sent emails (not clicks).
        now = int(time.time())
        member = f"{now}:{uuid4().hex}"

        # day (24 hours for exceed)
        try:
            day_key = f"user:{email}:attempts:day"
            await self.redis.zadd(day_key, {member: now})
            # set an expiry slightly longer than the window to avoid leakage
            await self.redis.expire(day_key, 86400 + 3600)
        except Exception:  # pragma: no cover - best-effort fallback
            pass

        # hour (1 hour for exceed)
        try:
            hour_key = f"user:{email}:attempts:hour"
            await self.redis.zadd(hour_key, {member: now})
            await self.redis.expire(hour_key, 3600 + 60)
        except Exception:  # pragma: no cover - best-effort fallback
            pass

        # Finally, set/update the cooldown key TTL. We don't use NX here
        # because we want the TTL to start from the last successful send.
        try:
            await self.redis.set(
                f"user:{email}:last_attempt", 1, ex=COUNTDOWN_SECONDS
            )
        except Exception:  # pragma: no cover - resilient fallback
            pass
