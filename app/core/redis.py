from redis.asyncio import Redis
from app.core.constatns import (
    SOCKET_CONNECT_TIMEOUT,
    SOCKET_TIMEOUT
)

from app.core.config import settings

redis_client = Redis.from_url(
    settings.redis_url,
    decode_responses=True,
    socket_connect_timeout=SOCKET_CONNECT_TIMEOUT,
    socket_timeout=SOCKET_TIMEOUT,
)
