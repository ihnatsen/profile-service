from app.logger import logger
from app.otp.exceptions import (
    OTPStorageError,
    OTPNotFoundError,
    OTPInvalidError,
    OTPLockedError,
    OTPEmailSendError,
)
from app.otp.helpers.generate_otp import generate_otp
from app.otp.helpers.repo import OTPRepo
from app.core.config import settings
from app.profile.helpers.contact_info_validators import validate_email
from app.otp.helpers.send_email import async_send_email
from app.templates.email_template import otp_email_template
from app.infrastructure.redis.redis_rate_limiter import TemporaryUserCache
from app.core.constants import MAX_ATTEMPTS_PER_HOUR, MAX_ATTEMPTS_PER_DAY
from app.core.exceptions.custom_exceptions import (
    ResendCaptchaRequiredError,
    ResendCaptchaInvalidError,
    ResendSpamError,
    ResendCooldownError,
)
from app.captcha.helpers.deps import get_captcha_service


class OTPService:
    OTP_KEY_PREFIX: str = "otp:"

    def __init__(self, redis):
        self.repo = OTPRepo(redis)
        self.otp_ttl = settings.OTP_TTL_SECONDS

    async def generate(
        self,
        identifier: str,
        captcha_token: str | None = None,
        remote_ip: str | None = None,
    ) -> str:
        if not validate_email(identifier):
            # Raise when identifier is malformed
            raise OTPInvalidError("Invalid email address")

        # If user is temporarily locked due to multiple wrong OTP entries,
        # block resends as well.
        try:
            lock_ttl = await self.repo.get_lock_ttl(identifier)
        except Exception:
            lock_ttl = 0

        if lock_ttl and lock_ttl > 0:
            # Reuse ResendCooldownError so front-end sees seconds and disables
            # the resend button during lockout.
            raise ResendCooldownError(seconds=lock_ttl)

        # Rate limiter / cooldown checks using TemporaryUserCache
        cache = TemporaryUserCache(self.repo.redis)
        attempts = await cache.attempts(identifier)
        logger.debug("OTP resend attempts for %s: %s", identifier, attempts)

        # Hard limits: if already exceeded, raise spam error
        if (
            attempts["hour"] >= MAX_ATTEMPTS_PER_HOUR
            or attempts["day"] >= MAX_ATTEMPTS_PER_DAY
        ):
            logger.warning("Resend limits exceeded for %s", identifier)
            raise ResendSpamError()

        # Check if this attempt requires CAPTCHA (exact threshold attempt)
        captcha_required = (
            (attempts["hour"] + 1) == MAX_ATTEMPTS_PER_HOUR
            or (attempts["day"] + 1) == MAX_ATTEMPTS_PER_DAY
        )

        # If CAPTCHA required, the caller must provide token; validate it
        if captcha_required:
            if not captcha_token:
                raise ResendCaptchaRequiredError()

            captcha_service = get_captcha_service()
            result = await captcha_service.validate_captcha(
                response=captcha_token, remote_ip=remote_ip
            )

            if not result.success:
                raise ResendCaptchaInvalidError()

        # Check cooldown
        cooldown = await cache.get_cooldown(identifier)
        if cooldown > 0:
            logger.info("Cooldown active for %s: %s", identifier, cooldown)
            raise ResendCooldownError(seconds=cooldown)

        # Generate OTP and attempt send
        otp = generate_otp()
        key = f"{self.OTP_KEY_PREFIX}{identifier}"

        # Store OTP only after successful send to avoid persisting when
        # email fails
        subject, text, html = otp_email_template(otp)
        try:
            await async_send_email(
                to=identifier, subject=subject, text=text, html=html
            )
        except Exception:
            logger.exception("Failed to send OTP email to: %s", identifier)
            raise OTPEmailSendError("Failed to send OTP email")

        # On successful email send, persist OTP and add attempt
        try:
            await self.repo.store(key, otp, self.otp_ttl)
        except OTPStorageError:
            logger.exception("Failed to store OTP for user: %s", identifier)
            # Do not add attempt if storage fails
            raise

        # Log attempt in rate limiter (sets cooldown)
        await cache.add_attempt(identifier)

        logger.info("OTP generated and emailed to user: %s", identifier)
        return otp

    async def validate(self, identifier: str, otp: str) -> bool:
        key = f"{self.OTP_KEY_PREFIX}{identifier}"

        # Check if user is temporarily locked due to previous wrong attempts
        try:
            lock_ttl = await self.repo.get_lock_ttl(identifier)
        except Exception:
            # If Redis error, proceed to attempt validation which will
            # surface as OTPStorageError if needed.
            lock_ttl = 0

        if lock_ttl and lock_ttl > 0:
            raise OTPLockedError(lock_ttl)

        try:
            stored = await self.repo.get(key)
        except OTPStorageError:
            logger.exception("Failed to retrieve OTP for user: %s", identifier)
            raise

        if stored is None:
            raise OTPNotFoundError("OTP expired or not found")

        if stored != otp:
            # increment wrong attempts and possibly lock the user
            try:
                count = await self.repo.incr_wrong_attempts(identifier)
            except Exception:
                count = 0
            if count and count >= 3:
                # set lock for 5 minutes (300 seconds)
                try:
                    await self.repo.set_lock(identifier, 300)
                    await self.repo.reset_wrong_attempts(identifier)
                except Exception:
                    pass
                raise OTPLockedError(300)

            # compute attempts remaining (3 allowed, lock at >=3)
            attempts_remaining = max(0, 3 - int(count)) if count else None
            raise OTPInvalidError("Invalid OTP code", attempts_remaining=attempts_remaining)

        try:
            await self.repo.delete(key)
        except OTPStorageError:
            logger.warning("Failed to delete OTP for user: %s", identifier)
        # On successful validation, reset wrong-attempts counter (best-effort)
        try:
            await self.repo.reset_wrong_attempts(identifier)
        except Exception:
            logger.exception("Failed to reset wrong attempts for %s", identifier)
            # best-effort; do not block successful flow

        logger.info("OTP validated successfully for user: %s", identifier)
        return True
