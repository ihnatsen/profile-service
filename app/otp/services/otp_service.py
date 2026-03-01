from app.core.logging import logger
from app.otp.exceptions import OTPStorageError, OTPNotFoundError, OTPInvalidError
from app.otp.helpers.generate_otp import generate_otp
from app.otp.helpers.repo import OTPRepo



class OTPService:
    def __init__(self, redis):
        self.repo = OTPRepo(redis)
        self.otp_ttl = 15 * 60  # 15 minutes

    async def generate(self, identifier: str) -> str:
        otp = generate_otp()
        key = f"otp:{identifier}"

        try:
            await self.repo.store(key, otp, self.otp_ttl)
        except OTPStorageError:
            logger.exception("Failed to store OTP for user: %s", identifier)
            raise

        logger.info("OTP generated for user: %s", identifier)
        return otp

    async def validate(self, identifier: str, otp: str) -> bool:
        key = f"otp:{identifier}"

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