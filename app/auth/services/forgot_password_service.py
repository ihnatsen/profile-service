from pydantic import EmailStr
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.services.cognito_service import CognitoService, CognitoError
from app.profile.helpers.contact_info_validators import validate_email
from app.core.error_handling.error_collector import ValidationErrorCollector
from app.core.enums.errors import ErrorReason
from app.core.exceptions.custom_exceptions import ValidationException


class ForgotPasswordService:
    def __init__(self, cognito: CognitoService, profile_service):
        self.cognito = cognito
        self.profile_service = profile_service

    async def request_reset(self, email: EmailStr, db: AsyncSession) -> None:
        """
        Validate input and send reset code.
        """
        email_str = self._validate_email(email)
        await self._validate_profile(email_str, db)

        try:
            await self.cognito.send_reset_code(email_str)
        except CognitoError:
            pass

    def _validate_email(self, email: EmailStr) -> str:
        """
        Validates email format.
        """
        try:
            return validate_email(str(email))
        except ValidationException as exc:
            raise exc

    async def _validate_profile(self, email: str, db: AsyncSession) -> None:
        """
        Validates user profile for password reset eligibility.
        """
        profile = await self.profile_service.get_user_by_email(email, db)
        collector = ValidationErrorCollector()

        if profile and (profile.type == "temporary" or profile.is_blocked):
            collector.add_error(
                reason=ErrorReason.BLOCKED,
                message="Password recovery is not available. Please contact support."
            )

        collector.raise_if_errors()
