from fastapi import APIRouter
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from redis.exceptions import RedisError

from app.db.database import async_session_local
from app.core.redis import redis_client

router = APIRouter()


@router.get("/health")
async def healthcheck():
    service_ok = True

    db_ok = False
    redis_ok = False

    try:
        async with async_session_local() as session:
            await session.execute(text("SELECT 1"))
            db_ok = True
    except SQLAlchemyError:
        pass

    try:
        await redis_client.ping()
        redis_ok = True
    except RedisError:
        pass

    return {
        "cards": {
            "service": service_ok,
            "db": db_ok,
            "redis": redis_ok,
        }
    }
