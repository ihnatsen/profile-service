from fastapi import Depends
from app.infrastructure.redis.redis_rate_limiter import TemporaryUserCache
from app.core.redis import redis_client
from app.api.services.resend_temp_password_service import ResendTemporaryPasswordService
from app.api.repository.user_repository import UserRepository
from app.core.db.deps import get_db


def get_temporary_user_cache() -> TemporaryUserCache:
    """Dependency injector for TemporaryUserCache."""
    return TemporaryUserCache(redis_client)


async def get_user_repository(db=Depends(get_db)) -> UserRepository:
    """Dependency injector for UserRepository."""
    return UserRepository(db)


async def get_resend_temp_password_service(
    cache: TemporaryUserCache = Depends(get_temporary_user_cache),
    user_repository: UserRepository = Depends(get_user_repository)
) -> ResendTemporaryPasswordService:
    """Dependency injector for ResendTemporaryPasswordService."""
    return ResendTemporaryPasswordService(cache=cache, user_repository=user_repository)
