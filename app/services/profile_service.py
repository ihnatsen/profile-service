"""
Profile Service Layer.

Encapsulates business logic for profile creation and management.
Separates view layer (routes) from business logic (DB operations, password generation).
"""

from datetime import datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from app.core.config import settings
from app.db.models import User, AuthCredential, Consent, ProfileType
from app.db.schemas.profile import (
    CreateProfileRequest,
    CreateProfileResponse,
)
from app.utils.user_utils import generate_password, hash_password


class ProfileService:
    """Service for handling profile business logic."""

    async def create_temporary_profile(
        self,
        profile_data: CreateProfileRequest,
        db: AsyncSession,
    ) -> CreateProfileResponse:
        """
        Create temporary user profile with 24-hour password.

        Implements US 1.1.5 Scenario 2: Visitor accepts banking agreement.

        Args:
            profile_data: Profile creation request data
            db: Database session

        Returns:
            CreateProfileResponse with user_id, email, temporary_password,
            expires_at

        Raises:
            HTTPException 400: Email already registered
        """
        # Check existing user
        result = await db.execute(select(User).where(User.email == profile_data.email))
        if result.scalar_one_or_none():
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Email already registered")

        # Create user with temporary profile
        user = User(
            email=profile_data.email,
            phone=profile_data.phone,
            profile_type=ProfileType.TEMPORARY,
        )
        db.add(user)
        await db.flush()

        # Generate temporary password using US-1.1.6 implementation
        temp_pass = generate_password()
        temp_hash = await hash_password(temp_pass)
        expires_at = datetime.utcnow() + timedelta(
            hours=settings.TEMP_PASSWORD_EXPIRE_HOURS
        )

        # Create credentials
        cred = AuthCredential(
            user_id=user.id,
            temporary_password_hash=temp_hash,
            temporary_expires_at=expires_at,
        )
        db.add(cred)

        # Create consents
        for consent in profile_data.consents:
            consent_record = Consent(user_id=user.id, consent_type=consent.consent_type)
            db.add(consent_record)

        await db.commit()
        await db.refresh(user)

        return CreateProfileResponse(
            user_id=int(user.id),  # type: ignore[arg-type]
            email=str(user.email),  # type: ignore[arg-type]
            temporary_password=temp_pass,
            expires_at=expires_at,
        )


# Singleton instance
profile_service = ProfileService()
