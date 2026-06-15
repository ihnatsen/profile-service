import logging
import time
from typing import TYPE_CHECKING, Any
from uuid import uuid4

from app.core.constants import COUNTDOWN_SECONDS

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
            return 0

    async def _get_hour_attempts(self, email: str, window: int = 3600) -> int:
        key = f"user:{email}:{self.namespace}:attempts:hour"
        now = int(time.time())

        try:
            await self.redis.zremrangebyscore(key, 0, now - window)
            return await self.redis.zcard(key)
        except Exception:  # pragma: no cover - best-effort fallback
            return 0

    async def attempts(self, email: str) -> dict:
        try:
            attempts: dict = {
                "hour": await self._get_hour_attempts(email),
                "day": await self._get_day_attempts(email),
            }
        except Exception:  # pragma: no cover - defensive
            attempts = {"hour": 0, "day": 0}

        return attempts

    async def get_cooldown(self, email: str) -> int:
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
            return 0
        return max(ttl, 0)

    async def _record_day_attempt(self, email: str, member: str, now: int) -> None:
        try:
            day_key = f"user:{email}:{self.namespace}:attempts:day"
            await self.redis.zadd(day_key, {member: now})
            await self.redis.expire(day_key, 86400 + 3600)
        except Exception:  # pragma: no cover - best-effort fallback
            pass

    async def _record_hour_attempt(self, email: str, member: str, now: int) -> None:
        try:
            hour_key = f"user:{email}:{self.namespace}:attempts:hour"
            await self.redis.zadd(hour_key, {member: now})
            await self.redis.expire(hour_key, 3600 + 60)
        except Exception:  # pragma: no cover - best-effort fallback
            pass

    async def _set_cooldown(self, email: str) -> None:
        try:
            await self.redis.set(
                f"user:{email}:{self.namespace}:last_attempt", 1, ex=COUNTDOWN_SECONDS
            )
        except Exception:  # pragma: no cover - resilient fallback
            pass

    async def add_attempt(self, email: str):
        now = int(time.time())
        member = f"{now}:{uuid4().hex}"

        await self._record_day_attempt(email, member, now)
        await self._record_hour_attempt(email, member, now)
        await self._set_cooldown(email)
