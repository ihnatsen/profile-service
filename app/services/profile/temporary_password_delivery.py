"""Shared Cognito + RDS + email flow for temporary passwords."""

from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.services.api.auth_service import AuthService
from app.core.config import settings
from app.core.utils.user_utils import generate_auth_password, hash_password
from app.core.validators.user import validate_password
from app.services.profile.user_repository_service import user_repository


async def deliver_new_temporary_password(
    db: AsyncSession,
    *,
    email: str,
    user_id: UUID,
) -> str:
    """Rotate temporary password in Cognito and RDS, then email it.

    Returns the generated plaintext password (for tests/logging only).
    """
    password = await generate_auth_password()
    validate_password(password)

    await AuthService.set_temporary_password(email, password)

    hashed = await hash_password(password)
    expires_at = datetime.now(timezone.utc) + timedelta(
        hours=settings.TEMP_PASSWORD_EXPIRE_HOURS
    )
    await user_repository.update_temporary_credentials(
        db,
        user_id=user_id,
        temp_password_hash=hashed,
        temp_expires_at=expires_at,
    )

    await AuthService.send_temporary_password_email(email, password)
    return password
