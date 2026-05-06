import secrets
from datetime import datetime, timedelta, timezone

from pydantic import EmailStr
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.helpers.reset_link import build_reset_link
from app.auth.models.password_reset_token import PasswordResetToken
from app.auth.services.cognito_service import CognitoService
from app.core.config import settings
from app.core.enums.errors import ErrorMessage
from app.core.error_handling.error_model import ErrorDetail
from app.core.exceptions.base_exceptions import FieldValidationError
from app.core.exceptions.custom_exceptions import ValidationException
from app.logger import logger
from app.otp.helpers.send_email import async_send_email
from app.profile.helpers.contact_info_validators import validate_email
from app.templates.email_template import password_reset_link_template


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
        profile = await self.profile_service.get_user_by_email(email_str, db)

        # If email not found in DB, or account is temporary/blocked —
        # return generic response, do not create token or send email
        if not profile or profile.type.upper() == "TEMPORARY" or profile.is_blocked:
            return

        # Rate limit: if an active token already exists within the last 20 minutes —
        # do not create a new token, return generic response
        existing = await db.execute(
            select(PasswordResetToken)
            .where(PasswordResetToken.email == email_str)
            .where(PasswordResetToken.used_at.is_(None))
            .where(PasswordResetToken.expires_at > datetime.now(timezone.utc))
        )
        if existing.scalar_one_or_none():
            return

        # Generate secure token
        token = secrets.token_urlsafe(32)
        expires_at = datetime.now(timezone.utc) + timedelta(
            minutes=settings.PASSWORD_RESET_TOKEN_EXPIRE_MINUTES
        )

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
        reset_link = build_reset_link(token)
        subject, text, html = password_reset_link_template(reset_link)

        try:
            await async_send_email(to=email_str, subject=subject, text=text, html=html)
        except Exception:
            logger.warning("Failed to send password reset email to %s", email_str)

    async def validate_token(self, token: str, db: AsyncSession) -> str:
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
        if new_password != confirm_password:
            raise ValidationException(
                details={"confirmPassword": [ErrorDetail(key="confirmPassword", message="Passwords do not match.")]},
                message=ErrorMessage.VALIDATION_ERROR,
            )

        email = await self.validate_token(token, db)

        await self.cognito.reset_password_with_token(email, new_password)

        await db.execute(
            update(PasswordResetToken)
            .where(PasswordResetToken.token == token)
            .values(used_at=datetime.now(timezone.utc))
        )
        await db.commit()

    def _validate_email(self, email: EmailStr) -> str:
        try:
            return validate_email(str(email))
        except FieldValidationError as e:
            raise ValidationException(
                details={"email": [ErrorDetail(key="email", message=e.message)]},
                message=ErrorMessage.VALIDATION_ERROR,
            )