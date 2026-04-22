import secrets
from datetime import datetime, timedelta, timezone

from pydantic import EmailStr
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.exceptions import CognitoError
from app.auth.models.password_reset_token import PasswordResetToken
from app.auth.services.cognito_service import CognitoService
from app.core.config import settings
from app.core.enums.errors import ErrorMessage, ErrorReason
from app.core.error_handling.error_collector import ValidationErrorCollector
from app.core.error_handling.error_model import ErrorDetail
from app.core.exceptions.custom_exceptions import ValidationException
from app.otp.helpers.send_email import async_send_email
from app.profile.helpers.contact_info_validators import validate_email
from app.templates.email_template import password_reset_link_template

TOKEN_EXPIRE_MINUTES = 30


class ForgotPasswordService:
    def __init__(self, cognito: CognitoService, profile_service):
        self.cognito = cognito
        self.profile_service = profile_service

    async def request_reset(self, email: EmailStr, db: AsyncSession) -> None:
        """
        Validates email and profile, generates a secure token,
        stores it in DB, and sends reset link via email.
        """
        email_str = self._validate_email(email)
        await self._validate_profile(email_str, db)

        # Generate secure token
        token = secrets.token_urlsafe(32)
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=TOKEN_EXPIRE_MINUTES)

        # Store token in DB
        reset_token = PasswordResetToken(
            email=email_str,
            token=token,
            expires_at=expires_at,
            used_at=None,
            created_at=datetime.now(timezone.utc),
        )
        db.add(reset_token)
        await db.commit()

        # Send reset link via email
        reset_link = f"{settings.accounts_url}reset-password?token={token}"
        subject, text, html = password_reset_link_template(reset_link)

        try:
            await async_send_email(to=email_str, subject=subject, text=text, html=html)
        except Exception:
            # Do not expose email sending failure
            pass

    async def validate_token(self, token: str, db: AsyncSession) -> str:
        """
        Validates token — checks existence, expiry, and single-use.
        Returns email if valid.
        Raises ValidationException if invalid.
        """
        result = await db.execute(
            select(PasswordResetToken).where(PasswordResetToken.token == token)
        )
        record = result.scalar_one_or_none()

        if not record:
            raise ValidationException(
                details={"token": [ErrorDetail(key="token", message="Invalid or expired reset link.")]},
                message=ErrorMessage.VALIDATION_ERROR,
            )

        if record.used_at is not None:
            raise ValidationException(
                details={"token": [ErrorDetail(key="token", message="This reset link has already been used.")]},
                message=ErrorMessage.VALIDATION_ERROR,
            )

        if datetime.now(timezone.utc) > record.expires_at:
            raise ValidationException(
                details={"token": [ErrorDetail(key="token", message="This reset link has expired.")]},
                message=ErrorMessage.VALIDATION_ERROR,
            )

        return record.email

    async def reset_password_with_token(
        self, token: str, new_password: str, confirm_password: str, db: AsyncSession
    ) -> None:
        """
        Validates token, checks passwords match, resets password via Cognito,
        and marks token as used.
        """
        if new_password != confirm_password:
            raise ValidationException(
                details={"confirmPassword": [ErrorDetail(key="confirmPassword", message="Passwords do not match.")]},
                message=ErrorMessage.VALIDATION_ERROR,
            )

        email = await self.validate_token(token, db)

        # Reset password via Cognito
        await self.cognito.reset_password_with_token(email, new_password)

        # Mark token as used — single-use behavior
        await db.execute(
            update(PasswordResetToken)
            .where(PasswordResetToken.token == token)
            .values(used_at=datetime.now(timezone.utc))
        )
        await db.commit()

    def _validate_email(self, email: EmailStr) -> str:
        return validate_email(str(email))

    async def _validate_profile(self, email: str, db: AsyncSession) -> None:
        profile = await self.profile_service.get_user_by_email(email, db)
        collector = ValidationErrorCollector()

        if profile and (profile.type == "temporary" or profile.is_blocked):
            collector.add_error(
                reason=ErrorReason.BLOCKED,
                message="Password recovery is not available. Please contact support.",
            )

        collector.raise_if_errors()