"""
Profile Service Layer.

Encapsulates business logic for profile creation and management.
Separates view layer (routes) from business logic (domain operations).
Database operations delegated to Repository layer.
"""

from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.profile.models import ProfileType
from app.profile.schemas.profile_agreement import (
    CreateProfileRequest,
    CreateProfileResponse,
)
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
<<<<<<< HEAD
<<<<<<< HEAD
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Email already registered")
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
>>>>>>> 5f24c21 (PRETTY2-603/refactoring)
=======
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST, "Email already registered"
            )
>>>>>>> 76e6fb7 (PRETTY02-603/changes_in_model)

        # Generate temporary password locally (US 1.1.5 triggers generation)
        # Do NOT implement email sending here per US 1.1.5.
        temp_pass = generate_password()
        # Hash the temporary password for storage
        temp_hash = await hash_password(temp_pass)
        expires_at = datetime.utcnow() + timedelta(
            hours=settings.TEMP_PASSWORD_EXPIRE_HOURS
        )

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

        # Create user (through Repository - hides DB details)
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
<<<<<<< HEAD
            user_id=int(user.id),  # type: ignore[arg-type]
            email=str(user.email),  # type: ignore[arg-type]
=======
            user_id=str(user.id),
            email=str(user.email),
>>>>>>> 76e6fb7 (PRETTY02-603/changes_in_model)
            message="Temporary password has been sent to your email",
=======
            user_id=str(user.id),
            email=str(user.email),
            message=(
                "Temporary password has been generated "
            ),
>>>>>>> 5f24c21 (PRETTY2-603/refactoring)
            expires_at=expires_at,
        )


# Singleton instance
profile_service = ProfileService()
