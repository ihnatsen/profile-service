from redis.asyncio import Redis

from app.core.config import settings


redis_client = Redis.from_url(
    settings.redis_url,
    decode_responses=True,
    socket_connect_timeout=settings.redis.socket_connect_timeout,
    socket_timeout=settings.redis.socket_timeout,
)


def get_redis() -> Redis:
    return redis_client
