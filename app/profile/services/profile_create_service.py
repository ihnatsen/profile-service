"""
Profile Service Layer.

Encapsulates business logic for profile creation and management.
Separates view layer (routes) from business logic (domain operations).
Database operations delegated to Repository layer.
"""

from datetime import datetime, timedelta
from typing import Optional

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from app.core.config import settings
from app.profile.models import ProfileType
from app.profile.schemas.profile_agreement import CreateProfileRequest, CreateProfileResponse
from app.auth.schemas.base import UserProfileInfo
from app.profile.services.user_repository_service import user_repository
from app.core.utils.user_utils import generate_auth_password, hash_password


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
            CreateProfileResponse with user_id, email, message,
            expires_at

        Raises:
            HTTPException 400: Email already registered
        """
        # Check existing user (through Repository)
        existing = await user_repository.find_by_email(db, profile_data.email)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )

        # Generate temporary password and hash it
        temp_pass = await generate_auth_password()
        temp_hash = await hash_password(temp_pass)
        expires_at = datetime.utcnow() + timedelta(hours=settings.TEMP_PASSWORD_EXPIRE_HOURS)

        # Prepare consents data
        consents = [
            (consent.consent_type.value, datetime.utcnow())
            for consent in profile_data.consents
        ]

        # Create user via repository (abstracts DB logic)
        user = await user_repository.create_user_with_credentials(
            db=db,
            email=profile_data.email,
            phone=profile_data.phone,
            profile_type=ProfileType.TEMPORARY,
            temp_password_hash=temp_hash,
            temp_expires_at=expires_at,
            consents=consents,
        )

        return CreateProfileResponse(
            user_id=str(user.id),
            email=str(user.email),
            message="Temporary password has been sent to your email",
            expires_at=expires_at,
        )

    async def get_user_by_email(
        self, email: str, db: Optional[AsyncSession] = None
    ) -> Optional[UserProfileInfo]:
        """
        Fetch user profile by email.

        Returns UserProfileInfo schema or None if not found.
        """
        assert db is not None, "Database session is required"

        user = await user_repository.find_by_email(db, email)
        if not user:
            return None

        return UserProfileInfo(
            email=str(user.email),
            type=getattr(user.profile_type, "value", "unknown"),
            is_blocked=getattr(user, "is_blocked", False),
        )


# Singleton instance
profile_service = ProfileService()
