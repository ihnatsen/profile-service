"""
Profile Service Layer.

Handles profile creation and management.
Separates view layer from business logic.
Database operations delegated to Repository layer.
"""

from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.profile.models import ProfileType
from app.profile.schemas.profile_agreement import CreateProfileRequest, CreateProfileResponse
from app.auth.schemas.base import UserProfileInfo
from app.profile.services.user_repository_service import user_repository
from app.core.utils.user_utils import generate_password, hash_password
from app.core.exceptions.custom_exceptions import ConflictException
from app.core.error_handling.error_builder import ErrorDetailBuilder
from app.core.enums.errors import ErrorCategory, ErrorField, ErrorReason


class ProfileService:
    """Service for handling profile business logic."""

    async def create_temporary_profile(
        self,
        profile_data: CreateProfileRequest,
        db: AsyncSession,
    ) -> CreateProfileResponse:
        """
        Create a temporary user profile with a 24-hour password.

        Raises HTTPException 400 if email is already registered.
        """
        # Check if user exists
        existing = await user_repository.find_by_email(db, profile_data.email)
        if existing:
<<<<<<< HEAD
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered",
            )
=======
            details = {
                "email": [
                    ErrorDetailBuilder.create(
                        ErrorCategory.CONFLICT,
                        ErrorField.EMAIL,
                        ErrorReason.ALREADY_EXISTS,
                        "Email already registered",
                    )
                ]
            }
            raise ConflictException(details=details)
>>>>>>> ca588beae543c1e4fd91ac76f11fecb8c959a8ae

        # Generate temporary password
        temp_pass = generate_password()
        temp_hash = await hash_password(temp_pass)
        expires_at = datetime.utcnow() + timedelta(hours=settings.TEMP_PASSWORD_EXPIRE_HOURS)

<<<<<<< HEAD
        # Prepare consents data
        consents = [(consent.consent_type.value, datetime.utcnow()) for consent in profile_data.consents]
=======
        # Prepare consents data (consent.consent_type may be Enum or raw str)
        consents = []
        for consent in profile_data.consents:
            ct = consent.consent_type
            # If Pydantic returned enum instances, take .value;
            # if str, use as-is
            try:
                value = ct.value  # type: ignore[attr-defined]
            except Exception:
                value = str(ct)
            consents.append((value, datetime.utcnow()))
>>>>>>> ca588beae543c1e4fd91ac76f11fecb8c959a8ae

        # Create user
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
<<<<<<< HEAD
            user_id=int(user.id),
            email=str(user.email),
            message="Temporary password has been sent to your email",
=======
            user_id=str(user.id),
            email=str(user.email),
            message=(
                "Temporary password has been generated "
            ),
>>>>>>> ca588beae543c1e4fd91ac76f11fecb8c959a8ae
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
            email=user.email,
            type=getattr(user.profile_type, "value", "unknown"),
            is_blocked=getattr(user, "is_blocked", False),
        )


# Singleton instance
profile_service = ProfileService()
