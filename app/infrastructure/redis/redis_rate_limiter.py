import time
import logging
from typing import TYPE_CHECKING, Any
from uuid import uuid4
from app.core.constants import COUNTDOWN_SECONDS

# Import Redis only for type checking to avoid static-import errors
if TYPE_CHECKING:  # pragma: no cover - typing only
    from redis.asyncio import Redis  # type: ignore
else:
    Redis = Any


class TemporaryUserCache:
    def __init__(self, redis: Redis, namespace: str = "resend"):
        self.redis = redis
        self.namespace = namespace
        self.logger = logging.getLogger(__name__)

    async def _get_day_attempts(self, email: str, window: int = 86400) -> int:
        key = f"user:{email}:{self.namespace}:attempts:day"
        now = int(time.time())

        try:
            await self.redis.zremrangebyscore(key, 0, now - window)
            return await self.redis.zcard(key)
        except Exception:  # pragma: no cover - best-effort fallback
            # Fail-open: if Redis errors occur, return 0 so we don't
            # block users.
            return 0

    async def _get_hour_attempts(self, email: str, window: int = 3600) -> int:
        key = f"user:{email}:{self.namespace}:attempts:hour"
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
        key = f"user:{email}:{self.namespace}:last_attempt"
        try:
            ttl = await self.redis.ttl(key)
        except Exception as exc:  # pragma: no cover - fail-open on Redis error
            try:
                self.logger.exception(
                    "Redis error getting cooldown for %s: %s", email, exc
                )
            except Exception:
                pass
            # If Redis is unavailable, return 0 to avoid blocking users.
            return 0
        return max(ttl, 0)

    async def add_attempt(self, email: str):
        # Always record the successful send in the sorted-sets so
        # hour/day counters reflect actual sent emails (not clicks).
        now = int(time.time())
        member = f"{now}:{uuid4().hex}"

        # day (24 hours for exceed)
        try:
            day_key = f"user:{email}:{self.namespace}:attempts:day"
            await self.redis.zadd(day_key, {member: now})
            # set an expiry slightly longer than the window to avoid leakage
            await self.redis.expire(day_key, 86400 + 3600)
        except Exception:  # pragma: no cover - best-effort fallback
            # Best-effort: swallow Redis errors to keep flow resilient.
            pass

        # hour (1 hour for exceed)
        try:
            hour_key = f"user:{email}:{self.namespace}:attempts:hour"
            await self.redis.zadd(hour_key, {member: now})
            await self.redis.expire(hour_key, 3600 + 60)
        except Exception:  # pragma: no cover - best-effort fallback
            pass

        # Finally, set/update the cooldown key TTL. We don't use NX here
        # because we want the TTL to start from the last successful send.
        try:
            await self.redis.set(
                f"user:{email}:{self.namespace}:last_attempt", 1, ex=COUNTDOWN_SECONDS
            )
        except Exception:  # pragma: no cover - resilient fallback
            pass
