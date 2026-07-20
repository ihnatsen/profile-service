from app.captcha.helpers.deps import get_captcha_service
from app.core.config import settings
from app.core.constants import MAX_ATTEMPTS_PER_DAY, MAX_ATTEMPTS_PER_HOUR
from app.core.exceptions.custom_exceptions import (
    ResendCaptchaInvalidError,
    ResendCaptchaRequiredError,
    ResendCooldownError,
    ResendSpamError,
)
from app.infrastructure.redis.redis_rate_limiter import TemporaryUserCache
from app.logger import logger
from app.otp.exceptions import (
    OTPEmailSendError,
    OTPInvalidError,
    OTPExpiredError,
    OTPLockedError,
    OTPStorageError,
)
from app.otp.helpers.generate_otp import generate_otp
from app.otp.helpers.repo import OTPRepo
from app.otp.helpers.send_email import async_send_email
from app.profile.helpers.contact_info_validators import validate_email
from app.templates.email_template import otp_email_template


class OTPService:
    OTP_KEY_PREFIX: str = "otp:"

    def __init__(self, redis):
        self.repo = OTPRepo(redis)
        self.otp_ttl = settings.OTP_TTL_SECONDS

    async def _check_lock(self, identifier: str) -> None:
        try:
            lock_ttl = await self.repo.get_lock_ttl(identifier)
        except Exception:
            lock_ttl = 0
        if lock_ttl and lock_ttl > 0:
            raise OTPLockedError(lock_ttl)

    async def _check_rate_limits(self, identifier: str) -> tuple:
        cache = TemporaryUserCache(self.repo.redis, namespace="otp")
        attempts = await cache.attempts(identifier)
        logger.debug("OTP resend attempts for %s: %s", identifier, attempts)

        if (
            attempts["hour"] >= MAX_ATTEMPTS_PER_HOUR
            or attempts["day"] >= MAX_ATTEMPTS_PER_DAY
        ):
            logger.warning("Resend limits exceeded for %s", identifier)
            raise ResendSpamError()

        captcha_required = (attempts["hour"] + 1) == MAX_ATTEMPTS_PER_HOUR or (
            attempts["day"] + 1
        ) == MAX_ATTEMPTS_PER_DAY
        return cache, captcha_required

    async def _validate_captcha_if_required(
        self,
        captcha_required: bool,
        captcha_token: str | None,
        remote_ip: str | None,
    ) -> None:
        if not captcha_required:
            return
        if not captcha_token:
            raise ResendCaptchaRequiredError()
        captcha_service = get_captcha_service()
        result = await captcha_service.validate_captcha(
            response=captcha_token, remote_ip=remote_ip
        )
        if not result.success:
            raise ResendCaptchaInvalidError()

    async def _send_otp_email(self, identifier: str, otp: str) -> None:
        subject, text, html = otp_email_template(otp)
        try:
            await async_send_email(to=identifier, subject=subject, text=text, html=html)
        except Exception:
            logger.exception("Failed to send OTP email to: %s", identifier)
            raise OTPEmailSendError("Failed to send OTP email")

    async def _store_otp(self, identifier: str, otp: str, key: str) -> None:
        try:
            await self.repo.store(key, otp, self.otp_ttl)
        except OTPStorageError:
            logger.exception("Failed to store OTP for user: %s", identifier)
            raise

    async def _handle_invalid_otp(self, identifier: str, count) -> None:
        if count and count >= 3:
            try:
                await self.repo.set_lock(identifier, 300)
                await self.repo.reset_wrong_attempts(identifier)
            except Exception:
                pass
            raise OTPLockedError(300)
        attempts_remaining = max(0, 3 - int(count)) if count else None
        raise OTPInvalidError("Invalid OTP code", attempts_remaining=attempts_remaining)

    async def _get_stored_otp(self, identifier: str, key: str) -> str:
        try:
            stored = await self.repo.get(key)
        except OTPStorageError:
            logger.exception("Failed to retrieve OTP for user: %s", identifier)
            raise
        if stored is None:
            raise OTPExpiredError("OTP code has expired")
        return stored

    async def _cleanup_after_validation(self, identifier: str, key: str) -> None:
        try:
            await self.repo.delete(key)
        except OTPStorageError:
            logger.warning("Failed to delete OTP for user: %s", identifier)
        try:
            await self.repo.reset_wrong_attempts(identifier)
        except Exception:
            logger.exception("Failed to reset wrong attempts for %s", identifier)

    async def generate(
        self,
        identifier: str,
        captcha_token: str | None = None,
        remote_ip: str | None = None,
        *,
        storage_identifier: str | None = None,
    ) -> str:
        if not validate_email(identifier):
            raise OTPInvalidError("Invalid email address")

        await self._check_lock(identifier)

        cache, captcha_required = await self._check_rate_limits(identifier)
        await self._validate_captcha_if_required(
            captcha_required, captcha_token, remote_ip
        )

        cooldown = await cache.get_cooldown(identifier)
        if cooldown > 0:
            logger.info("Cooldown active for %s: %s", identifier, cooldown)
            raise ResendCooldownError(seconds=cooldown)

        otp = generate_otp()
        key = f"{self.OTP_KEY_PREFIX}{storage_identifier or identifier}"

        await self._send_otp_email(identifier, otp)
        await self._store_otp(identifier, otp, key)
        await cache.add_attempt(identifier)

        logger.info("OTP generated and emailed to user: %s", identifier)
        return otp

    async def validate(
        self, identifier: str, otp: str, *, storage_identifier: str | None = None
    ) -> bool:
        key = f"{self.OTP_KEY_PREFIX}{storage_identifier or identifier}"

        await self._check_lock(identifier)

        stored = await self._get_stored_otp(identifier, key)

        if stored != otp:
            try:
                count = await self.repo.incr_wrong_attempts(identifier)
            except Exception:
                count = 0
            await self._handle_invalid_otp(identifier, count)

        await self._cleanup_after_validation(identifier, key)

        logger.info("OTP validated successfully for user: %s", identifier)
        return True
