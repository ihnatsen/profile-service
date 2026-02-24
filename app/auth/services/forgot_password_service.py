from pydantic import EmailStr
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.services.cognito_service import CognitoService, CognitoError
from app.profile.helpers.contact_info_validators import validate_email
from app.core.error_handling.error_collector import ValidationErrorCollector
from app.core.enums.errors import ErrorReason


class ForgotPasswordService:
    def __init__(self, cognito: CognitoService, profile_service):
        self.cognito = cognito
        self.profile_service = profile_service

    async def request_reset(self, email: EmailStr, db: AsyncSession) -> None:
        """
        Validates email and profile, then sends reset code.
        """
        email_str = self._validate_email(email)
        await self._validate_profile(email_str, db)

        # Attempt to send reset code but do not expose existence of email
        try:
            await self.cognito.send_reset_code(email_str)
        except CognitoError as e:
            # Handle the specific unverified email/phone case silently
            if "no registered/verified email or phone_number" in str(e):
                # Optionally log it for debugging, but do NOT expose to the user
                print(f"COGNITO WARNING: User {email_str} cannot reset password: no verified contact")
                return
            # Re-raise other Cognito errors
            raise

    def _validate_email(self, email: EmailStr) -> str:
        """
        Validates email format.
        """
        return validate_email(str(email))

    async def _validate_profile(self, email: str, db: AsyncSession) -> None:
        """
        Ensures the user profile is eligible for password reset.
        """
        profile = await self.profile_service.get_user_by_email(email, db)
        collector = ValidationErrorCollector()

        if profile and (profile.type == "temporary" or profile.is_blocked):
            collector.add_error(
                reason=ErrorReason.BLOCKED,
                message="Password recovery is not available. Please contact support."
            )

        collector.raise_if_errors()
