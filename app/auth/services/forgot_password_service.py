import asyncio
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
from app.core.utils.user_utils import pwd_context
from app.logger import logger
from app.otp.helpers.send_email import async_send_email
from app.profile.helpers.contact_info_validators import validate_email
from app.profile.models import AuthCredential, User
from app.templates.email_template import password_reset_link_template

_RATE_LIMIT_WINDOW_MINUTES = 15
_RATE_LIMIT_MAX_ATTEMPTS = 5
_RATE_LIMIT_BLOCK_HOURS = 24


class ForgotPasswordService:
    def __init__(self, cognito: CognitoService, profile_service):
        self.cognito = cognito
        self.profile_service = profile_service

    async def request_reset(self, email: EmailStr, db: AsyncSession) -> None:
        email_str = self._validate_email(email)
        profile = await self.profile_service.get_user_by_email(email_str, db)

        if profile and (profile.type.upper() == "TEMPORARY" or profile.is_blocked):
            raise ValidationException(
                details={"email": [ErrorDetail(
                    key="email",
                    message="Password recovery is not available. Please contact our support team for assistance.",
                )]},
                message=ErrorMessage.VALIDATION_ERROR,
            )

        # If email not found in DB — return generic response
        if not profile:
            return

        block_window_start = datetime.now(timezone.utc) - timedelta(hours=_RATE_LIMIT_BLOCK_HOURS)

        recent_attempts_result = await db.execute(
            select(PasswordResetToken.created_at)
            .where(PasswordResetToken.email == email_str)
            .where(PasswordResetToken.created_at > block_window_start)
            .order_by(PasswordResetToken.created_at.asc())
        )
        recent_attempts = [row[0] for row in recent_attempts_result.fetchall()]

        is_blocked = False
        if len(recent_attempts) >= _RATE_LIMIT_MAX_ATTEMPTS:
            for i in range(len(recent_attempts) - _RATE_LIMIT_MAX_ATTEMPTS + 1):
                window_start = recent_attempts[i]
                window_end = recent_attempts[i + _RATE_LIMIT_MAX_ATTEMPTS - 1]
                if (window_end - window_start).total_seconds() <= _RATE_LIMIT_WINDOW_MINUTES * 60:
                    is_blocked = True
                    break

        if is_blocked:
            raise ValidationException(
                details={"email": [ErrorDetail(
                    key="email",
                    message="We are unable to process your request at this time. Please try again later.",
                )]},
                message=ErrorMessage.VALIDATION_ERROR,
            )

        await db.execute(
            update(PasswordResetToken)
            .where(PasswordResetToken.email == email_str)
            .where(PasswordResetToken.used_at.is_(None))
            .where(PasswordResetToken.expires_at > datetime.now(timezone.utc))
            .values(expires_at=datetime.now(timezone.utc))
        )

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

        # Check if new password is the same as the current one
        user_result = await db.execute(
            select(User).where(User.email == email)
        )
        user = user_result.scalar_one_or_none()

        if user:
            cred_result = await db.execute(
                select(AuthCredential).where(AuthCredential.user_id == user.id)
            )
            cred = cred_result.scalar_one_or_none()

            if cred and cred.permanent_password_hash:
                is_same = await asyncio.to_thread(
                    pwd_context.verify, new_password, str(cred.permanent_password_hash)
                )
                if is_same:
                    raise ValidationException(
                        details={"newPassword": [ErrorDetail(
                            key="newPassword",
                            message="New password must be different from the current password.",
                        )]},
                        message=ErrorMessage.VALIDATION_ERROR,
                    )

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
