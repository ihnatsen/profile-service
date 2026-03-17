from datetime import datetime, timedelta, timezone

from app.infrastructure.redis.redis_rate_limiter import TemporaryUserCache
from app.api.repository.user_repository import UserRepository
from app.api.services.auth_service import AuthService
from app.core.enums.errors import ErrorMessage
from app.core.constants import MAX_ATTEMPTS_PER_HOUR, MAX_ATTEMPTS_PER_DAY, COUNTDOWN_SECONDS
from app.core.exceptions.custom_exceptions import (
    TooManyRequestsError,
    InternalServerError,
    CooldownError,
)
from app.core.utils.user_utils import generate_auth_password, hash_password


class ResendTemporaryPasswordService:
    """Service to handle resending temporary passwords with
    rate limiting.
    """

    MAX_HOUR = MAX_ATTEMPTS_PER_HOUR
    MAX_DAY = MAX_ATTEMPTS_PER_DAY

    def __init__(
        self, cache: TemporaryUserCache, user_repository: UserRepository
    ):
        self.cache = cache
        self.user_repository = user_repository

    async def resend_temporary_password(self, email: str) -> bool:
        """
        Resend a temporary password to the user's email with rate limiting.
        """
        # Check if user exists (security: don't reveal if user doesn't exist)
        user = await self.user_repository.get_by_email(email)
        if not user:
            # Do not reveal account absence
            return False

        # Get current attempts for the email
        attempts = await self.cache.attempts(email)

        # Check if attempts exceed limits
        if attempts["hour"] >= self.MAX_HOUR:
            raise TooManyRequestsError()

        if attempts["day"] >= self.MAX_DAY:
            raise TooManyRequestsError()

        # Check if cooldown is active for this email
        cooldown = await self.cache.get_cooldown(email)

        if cooldown > 0:
            # Cooldown is active, inform user to wait before trying again
            raise CooldownError(seconds=cooldown)

        # Generate a new temporary password (do not persist yet)
        new_password = await generate_auth_password()

        # Try to send the temporary password email first. Only if the
        # email send succeeds do we persist the hashed password. This
        # avoids a situation where the DB is updated but the user never
        # receives the password due to an email failure.
        try:
            await AuthService.send_temporary_password_email(
                email, new_password
            )
        except RuntimeError:
            # Email sending failed in AuthService
            raise InternalServerError(
                message=ErrorMessage.EMAIL_SERVICE_UNAVAILABLE
            )
        except Exception:
            raise InternalServerError(message=ErrorMessage.INTERNAL_ERROR)

        # Email was sent successfully; now hash and persist the temporary
        # password and its expiry time.
        hashed_password = await hash_password(new_password)
        expires_at = datetime.now(timezone.utc) + timedelta(hours=24)

        await self.user_repository.update_temporary_password(
            user_id=user.id,
            hashed_password=hashed_password,
            expires_at=expires_at,
        )

        # Log the attempt in the cache
        await self.cache.add_attempt(email)

        return True
