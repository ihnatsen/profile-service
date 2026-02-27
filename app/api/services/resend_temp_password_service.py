from datatime import datetime, timedelta, timezone

from pydantic import EmailStr

from app.infrastructure.redis.redis_rate_limiter import TemporaryUserCache
from app.api.repository.user_repository import UserRepository
from app.api.services.auth_service import AuthService
from app.core.enums.errors import ErrorMessage
from app.core.constants import MAX_ATTEMPTS_PER_HOUR, MAX_ATTEMPTS_PER_DAY
from app.core.exceptions.custom_exceptions import TooManyRequestsError, InternalServerError
from app.core.utils.user_utils import generate_auth_password, hash_password



class ResendTemporaryPasswordService:
    """Service to handle resending temporary passwords with rate limiting."""

    MAX_HOUR = MAX_ATTEMPTS_PER_HOUR
    MAX_DAY = MAX_ATTEMPTS_PER_DAY

    def __init__(self, cache: TemporaryUserCache):
        self.cache = cache

    async def resend_temporary_password(self, email: str):
        # Get current attempts for the email
        attempts = await self.cache.attempts(email)

        # Check if attempts exceed limits
        if attempts["hour"] >= self.MAX_HOUR:
            raise TooManyRequestsError()

        if attempts["day"] >= self.MAX_DAY:
            raise TooManyRequestsError()

        # Generate a new temporary password and hash it
        new_password = await generate_auth_password()
        hashed_password = await hash_password(new_password)

        try:
            # Send the temporary password email
            await AuthService.send_temporary_password_email(email, new_password)
            # Log the attempt in the cache
            await self.cache.add_attempt(email)
        except Exception:
            raise InternalServerError(message=ErrorMessage.EMAIL_SERVICE_UNAVAILABLE)

