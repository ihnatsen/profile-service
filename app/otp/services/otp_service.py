from app.logger import logger
from app.otp.exceptions import (
    OTPStorageError,
    OTPNotFoundError,
    OTPInvalidError,
)
from app.otp.helpers.generate_otp import generate_otp
from app.otp.helpers.repo import OTPRepo
from app.core.config import settings
from app.profile.helpers.contact_info_validators import validate_email
from app.otp.exceptions import OTPEmailSendError
from app.otp.helpers.send_email import async_send_email
from botocore.exceptions import ClientError
from app.templates.email_template import otp_email_template


class OTPService:
    OTP_KEY_PREFIX: str = "otp:"

    def __init__(self, redis):
        self.repo = OTPRepo(redis)
        self.otp_ttl = settings.OTP_TTL_SECONDS

    async def generate(self, identifier: str) -> str:
        if not validate_email(identifier):
            # Raise when identifier is malformed
            raise OTPInvalidError("Invalid email address")

        otp = generate_otp()
        key = f"{self.OTP_KEY_PREFIX}{identifier}"

        try:
            await self.repo.store(key, otp, self.otp_ttl)
        except OTPStorageError:
            logger.exception("Failed to store OTP for user: %s", identifier)
            raise

        # Prepare and send email
        subject, text, html = otp_email_template(otp)
        try:
            await async_send_email(
                to=identifier, subject=subject, text=text, html=html
            )
        except ClientError:
            logger.exception("Failed to send OTP email to: %s", identifier)
            raise OTPEmailSendError("Failed to send OTP email")

        logger.info("OTP generated and emailed to user: %s", identifier)
        return otp

    async def validate(self, identifier: str, otp: str) -> bool:
        key = f"{self.OTP_KEY_PREFIX}{identifier}"

        try:
            stored = await self.repo.get(key)
        except OTPStorageError:
            logger.exception("Failed to retrieve OTP for user: %s", identifier)
            raise

        if stored is None:
            raise OTPNotFoundError("OTP expired or not found")

        if stored != otp:
            raise OTPInvalidError("Invalid OTP code")

        try:
            await self.repo.delete(key)
        except OTPStorageError:
            logger.warning("Failed to delete OTP for user: %s", identifier)

        logger.info("OTP validated successfully for user: %s", identifier)
        return True
