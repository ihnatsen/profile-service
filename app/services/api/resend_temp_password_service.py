import logging

from app.infrastructure.redis.redis_rate_limiter import TemporaryUserCache
from app.repositories.user_repository import UserRepository
from app.core.validators.captcha.deps import get_captcha_service
from app.core.enums.errors import ErrorMessage
from app.core.exceptions.custom_exceptions import NotFoundException
from app.core.constants import MAX_ATTEMPTS_PER_HOUR, MAX_ATTEMPTS_PER_DAY
from app.core.exceptions.custom_exceptions import (
    InternalServerError,
    ResendCaptchaRequiredError,
    ResendSpamError,
    ResendCooldownError,
)
from app.services.profile.temporary_password_delivery import (
    deliver_new_temporary_password,
)


class ResendTemporaryPasswordService:
    """Service to handle resending temporary passwords with rate limiting."""

    MAX_HOUR = MAX_ATTEMPTS_PER_HOUR
    MAX_DAY = MAX_ATTEMPTS_PER_DAY

    def __init__(
        self, cache: TemporaryUserCache, user_repository: UserRepository
    ):
        self.cache = cache
        self.user_repository = user_repository
        self.logger = logging.getLogger(__name__)

    def _check_rate_limits(self, email: str, attempts: dict) -> None:
        if attempts["hour"] >= self.MAX_HOUR:
            self.logger.warning("Hourly limit exceeded for %s", email)
            raise ResendSpamError()
        if attempts["day"] >= self.MAX_DAY:
            self.logger.warning("Daily limit exceeded for %s", email)
            raise ResendSpamError()

    def _is_captcha_required(self, attempts: dict) -> bool:
        return (
            (attempts["hour"] + 1) == self.MAX_HOUR
            or (attempts["day"] + 1) == self.MAX_DAY
        )

    async def _validate_captcha(
        self, email: str, captcha_token: str | None, remote_ip: str | None
    ) -> None:
        if not captcha_token:
            self.logger.info("CAPTCHA required for %s", email)
            raise ResendCaptchaRequiredError()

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
            from app.core.exceptions.custom_exceptions import ResendCaptchaInvalidError
            raise ResendCaptchaInvalidError()

    async def _deliver_password(self, email: str, user) -> None:
        try:
            await deliver_new_temporary_password(
                self.user_repository.db,
                email=email,
                user_id=user.id,
            )
        except NotFoundException:
            raise
        except Exception:
            raise InternalServerError(message=ErrorMessage.INTERNAL_ERROR)

    async def resend_temporary_password(
        self,
        email: str,
        captcha_token: str | None = None,
        remote_ip: str | None = None,
    ) -> bool:
        """Resend a temporary password to the user's email with rate limiting."""
        user = await self.user_repository.get_by_email(email)
        if not user:
            raise NotFoundException(message=ErrorMessage.USER_NOT_FOUND)

        attempts = await self.cache.attempts(email)
        self.logger.debug("Resend attempts for %s: %s", email, attempts)

        self._check_rate_limits(email, attempts)

        if self._is_captcha_required(attempts):
            await self._validate_captcha(email, captcha_token, remote_ip)

        cooldown = await self.cache.get_cooldown(email)
        if cooldown > 0:
            self.logger.info("Cooldown active for %s: %s", email, cooldown)
            raise ResendCooldownError(seconds=cooldown)

        await self._deliver_password(email, user)
        await self.cache.add_attempt(email)

        return True
