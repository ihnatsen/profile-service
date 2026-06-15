import asyncio

from fastapi import APIRouter
from redis.exceptions import RedisError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.db.database import async_session_local
from app.core.redis import redis_client

router = APIRouter()


@router.get("/health")
async def healthcheck():
    service_ok = True
    db_ok = False
    redis_ok = False

    # DB health (max 15s)
    try:
        async with asyncio.timeout(15):
            async with async_session_local() as session:
                await session.execute(text("SELECT 1"))
                db_ok = True
    except (SQLAlchemyError, TimeoutError):
        pass

    # Redis health (max 1s)
    try:
        async with asyncio.timeout(1):
            await redis_client.ping()
            redis_ok = True
    except (RedisError, TimeoutError):
        pass

    return {
        "service": service_ok,
        "db": db_ok,
        "redis": redis_ok,
    }
