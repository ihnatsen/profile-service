from redis.asyncio import Redis

from app.core.config import settings

redis_client = Redis.from_url(
    settings.redis.get_url(False),
    decode_responses=True,
    socket_connect_timeout=1,
    socket_timeout=1,
)
