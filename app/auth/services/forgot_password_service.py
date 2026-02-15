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
        Validate email, check profile, and send Cognito reset code.
        """
        # Validate email
        try:
            email_str = validate_email(str(email))
        except ValidationException as exc:
            raise exc

        # Check user profile
        profile = await self.profile_service.get_user_by_email(email_str, db)
        collector = ValidationErrorCollector()

        if profile and (profile.type == "temporary" or profile.is_blocked):
            collector.add_error(
                reason=ErrorReason.BLOCKED,
                message="Password recovery is not available. Please contact support."
            )
            collector.raise_if_errors()

        # Send reset code via Cognito
        try:
            await self.cognito.send_reset_code(email_str)
        except CognitoError:
            # Do not leak email existence
            pass

        return None
