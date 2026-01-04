from datetime import datetime
from enum import Enum
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, EmailStr, field_validator

from app.db.deps import get_db
from app.services.profile_service import profile_service

router = APIRouter()


# Schemas
class ConsentTypeEnum(str, Enum):
    """Valid consent types for user agreements."""

    BANKING_AGREEMENT = "BANKING_AGREEMENT"
    PRIVACY_POLICY = "PRIVACY_POLICY"
    TERMS_AND_CONDITIONS = "TERMS_AND_CONDITIONS"


class ConsentRequest(BaseModel):
    """User consent for a specific agreement."""

    consent_type: ConsentTypeEnum

    class Config:
        use_enum_values = True


class CreateProfileRequest(BaseModel):
    """Request to create temporary user profile."""

    email: EmailStr
    phone: str
    consents: list[ConsentRequest]

    @field_validator("consents")
    @classmethod
    def validate_all_consents_present(
        cls, v: list[ConsentRequest]
    ) -> list[ConsentRequest]:
        """Validate that all 3 required consent types are provided."""
        required = {
            ConsentTypeEnum.BANKING_AGREEMENT,
            ConsentTypeEnum.PRIVACY_POLICY,
            ConsentTypeEnum.TERMS_AND_CONDITIONS,
        }
        provided = {c.consent_type for c in v}
        missing = required - provided

        if missing:
            missing_names = ", ".join(c.value for c in missing)
            raise ValueError(f"Missing required consents: {missing_names}")

        return v


class CreateProfileResponse(BaseModel):
    """Response after successful profile creation."""

    user_id: int
    email: str
    temporary_password: str
    expires_at: datetime


@router.post("/registration/profiles", response_model=CreateProfileResponse)
async def create_profile(
    data: CreateProfileRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Create temporary user profile with 24-hour password.

    Implements US 1.1.5 Scenario 2: Visitor accepts banking agreement.
    Delegates business logic to ProfileService.

    Args:
        data: Profile creation request with email, phone, and 3 consents
        db: Database session

    Returns:
        Profile creation response with temporary password

    Raises:
        HTTPException 400: Email already registered
        HTTPException 422: Missing required consents (Pydantic validation)
    """
    # Convert Pydantic models to dict for service layer
    consents_data = [{"consent_type": c.consent_type.value} for c in data.consents]

    # Delegate to service
    result = await profile_service.create_temporary_profile(
        email=data.email,
        phone=data.phone,
        consents=consents_data,
        db=db,
    )

    return CreateProfileResponse(**result)
