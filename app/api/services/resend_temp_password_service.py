from datetime import datetime, timedelta, timezone
import logging

from app.infrastructure.redis.redis_rate_limiter import TemporaryUserCache
from app.api.repository.user_repository import UserRepository
from app.api.services.auth_service import AuthService
from app.captcha.helpers.deps import get_captcha_service
from app.core.enums.errors import ErrorMessage
from app.core.exceptions.custom_exceptions import NotFoundException
from app.core.constants import MAX_ATTEMPTS_PER_HOUR, MAX_ATTEMPTS_PER_DAY
from app.core.exceptions.custom_exceptions import (
    InternalServerError,
)
from app.core.exceptions.custom_exceptions import (
    ResendCaptchaRequiredError,
    ResendSpamError,
    ResendCooldownError,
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
        self.logger = logging.getLogger(__name__)

    async def resend_temporary_password(
        self,
        email: str,
        captcha_token: str | None = None,
        remote_ip: str | None = None,
    ) -> bool:
        """
        Resend a temporary password to the user's email with rate limiting.
        """
        # Check if user exists (security: don't reveal if user doesn't exist)
        user = await self.user_repository.get_by_email(email)
        if not user:
            # Return 404 when the user is not found by email
            raise NotFoundException(message=ErrorMessage.USER_NOT_FOUND)

        # Get current attempts for the email
        attempts = await self.cache.attempts(email)
        self.logger.debug("Resend attempts for %s: %s", email, attempts)

        # 1) Hard limits: if user already exceeded allowed attempts (6th+),
        # block immediately with TooManyRequestsError (429).
        if attempts["hour"] >= self.MAX_HOUR:
            self.logger.warning("Hourly limit exceeded for %s", email)
            raise ResendSpamError()

        if attempts["day"] >= self.MAX_DAY:
            self.logger.warning("Daily limit exceeded for %s", email)
            raise ResendSpamError()

        # 2) CAPTCHA requirement only on the threshold attempt itself
        # (the 5th in an hour or the 10th in a day). Use exact equality
        # so only that attempt prompts CAPTCHA.
        captcha_required = (
            (attempts["hour"] + 1) == self.MAX_HOUR
            or (attempts["day"] + 1) == self.MAX_DAY
        )

        if captcha_required:
            if not captcha_token:
                self.logger.info("CAPTCHA required for %s", email)
                raise ResendCaptchaRequiredError()

            # Validate captcha lazily only when required.
            try:
                captcha_service = get_captcha_service()
                result = await captcha_service.validate_captcha(
                    response=captcha_token, remote_ip=remote_ip
                )
            except Exception:
                self.logger.exception(
                    "Captcha provider error while validating for %s", email
                )
                raise InternalServerError(message=ErrorMessage.INTERNAL_ERROR)

            if not result.success:
                self.logger.warning("Invalid CAPTCHA for %s", email)
                from app.core.exceptions.custom_exceptions import (
                    ResendCaptchaInvalidError,
                )

                raise ResendCaptchaInvalidError()

        # 3) Check if cooldown is active for this email
        cooldown = await self.cache.get_cooldown(email)

        if cooldown > 0:
            # Cooldown is active, inform user to wait before trying again
            self.logger.info("Cooldown active for %s: %s", email, cooldown)
            raise ResendCooldownError(seconds=cooldown)

        # Generate a new temporary password (do not persist yet)
        new_password = await generate_auth_password()

        # Update Cognito before sending the email so the previous temporary
        # password is invalid as soon as a new one is requested.
        try:
            await AuthService.set_temporary_password(email, new_password)
        except NotFoundException:
            raise
        except RuntimeError:
            raise InternalServerError(message=ErrorMessage.INTERNAL_ERROR)
        except Exception:
            raise InternalServerError(message=ErrorMessage.INTERNAL_ERROR)

        hashed_password = await hash_password(new_password)
        expires_at = datetime.now(timezone.utc) + timedelta(hours=24)

        await self.user_repository.update_temporary_password(
            user_id=user.id,
            hashed_password=hashed_password,
            expires_at=expires_at,
        )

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

        # Log the attempt in the cache
        await self.cache.add_attempt(email)

        return True
