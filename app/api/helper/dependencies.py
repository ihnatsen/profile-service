from dataclasses import dataclass

from fastapi import Depends, Header, HTTPException, status
from botocore.exceptions import ClientError  # type: ignore
from app.infrastructure.redis.redis_rate_limiter import TemporaryUserCache
from app.core.redis import redis_client
from app.api.services.resend_temp_password_service import ResendTemporaryPasswordService
from app.api.repository.user_repository import UserRepository
from app.core.db.deps import get_db
from app.infrastructure.aws.cognito_services import get_user_async


@dataclass
class CurrentUser:
    email: str
    access_token: str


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


async def get_current_user(
    authorization: str | None = Header(default=None, alias="Authorization"),
) -> CurrentUser:
    """Validate Cognito Bearer token and return current user info."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization header format",
        )
    token = authorization.removeprefix("Bearer ").strip()
    try:
        user = await get_user_async(token)
        return CurrentUser(email=user["Username"], access_token=token)
    except ClientError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )
