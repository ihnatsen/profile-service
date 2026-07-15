from dataclasses import dataclass

from botocore.exceptions import ClientError  # type: ignore
from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.api.repository.user_repository import UserRepository
from app.api.services.resend_temp_password_service import ResendTemporaryPasswordService
from app.core.db.deps import get_db
from app.core.redis import redis_client
from app.infrastructure.aws.cognito_services import get_user_async
from app.infrastructure.redis.redis_rate_limiter import TemporaryUserCache

http_bearer = HTTPBearer(
    auto_error=False,
    description="Cognito access token (JWT only — do not include 'Bearer ').",
)


@dataclass
class CurrentUser:
    email: str
    access_token: str
    cognito_sub: str = ""


def get_temporary_user_cache() -> TemporaryUserCache:
    """Dependency injector for TemporaryUserCache."""
    return TemporaryUserCache(redis_client)


async def get_user_repository(db=Depends(get_db)) -> UserRepository:
    """Dependency injector for UserRepository."""
    return UserRepository(db)


async def get_resend_temp_password_service(
    cache: TemporaryUserCache = Depends(get_temporary_user_cache),
    user_repository: UserRepository = Depends(get_user_repository),
) -> ResendTemporaryPasswordService:
    """Dependency injector for ResendTemporaryPasswordService."""
    return ResendTemporaryPasswordService(cache=cache, user_repository=user_repository)


def _strip_bearer_prefix(value: str) -> str:
    """Remove one or more leading 'Bearer ' prefixes (Swagger often doubles it)."""
    token = value.strip()
    while token.lower().startswith("bearer "):
        token = token[7:].strip()
    return token


def _extract_access_token(
    credentials: HTTPAuthorizationCredentials | None,
    authorization: str | None,
) -> str | None:
    """Resolve Cognito access token from HTTPBearer or Authorization header."""
    if credentials and credentials.credentials.strip():
        return _strip_bearer_prefix(credentials.credentials) or None

    if authorization and authorization.strip():
        auth = authorization.strip()
        if auth.lower().startswith("bearer "):
            return _strip_bearer_prefix(auth) or None
        if auth.startswith("eyJ"):
            return auth

    return None


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(http_bearer),
    authorization: str | None = Header(
        default=None,
        alias="Authorization",
        description=(
            "Cognito access token: `Bearer <JWT>` or raw JWT (`eyJ...`). "
            "Alternatively use Authorize (paste JWT only, without 'Bearer ')."
        ),
    ),
) -> CurrentUser:
    """Validate Cognito Bearer token and return current user info."""
    token = _extract_access_token(credentials, authorization)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization header format",
        )

    try:
        user = await get_user_async(token)
        attributes = {
            item["Name"]: item["Value"] for item in user.get("UserAttributes", [])
        }
        return CurrentUser(
            email=attributes.get("email", user["Username"]),
            access_token=token,
            cognito_sub=attributes.get("sub", user["Username"]),
        )
    except ClientError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )


async def get_optional_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(http_bearer),
    authorization: str | None = Header(default=None, alias="Authorization"),
) -> CurrentUser | None:
    if _extract_access_token(credentials, authorization) is None:
        return None
    return await get_current_user(credentials, authorization)
