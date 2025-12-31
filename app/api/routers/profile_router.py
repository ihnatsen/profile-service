import secrets
import string
from datetime import datetime, timedelta
from enum import Enum
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, EmailStr, field_validator
from passlib.context import CryptContext

from app.db.deps import get_db
from app.db.models.models import User, AuthCredential, Consent, ProfileType

router = APIRouter()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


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

    Args:
        data: Profile creation request with email, phone, and 3 consents
        db: Database session

    Returns:
        Profile creation response with temporary password

    Raises:
        HTTPException 400: Email already registered
        HTTPException 422: Missing required consents (Pydantic validation)
    """
    # Check existing user
    result = await db.execute(select(User).where(User.email == data.email))
    if result.scalar_one_or_none():
        raise HTTPException(400, "Email already registered")

    # Create user with temporary profile
    user = User(
        email=data.email,
        phone=data.phone,
        profile_type=ProfileType.TEMPORARY,
    )
    db.add(user)
    await db.flush()

    # Generate temporary password (24 hours)
    temp_pass = "".join(
        secrets.choice(string.ascii_letters + string.digits) for _ in range(12)
    )
    temp_hash = pwd_context.hash(temp_pass)
    expires_at = datetime.utcnow() + timedelta(hours=24)

    # Create credentials
    cred = AuthCredential(
        user_id=user.id,
        temporary_password_hash=temp_hash,
        temporary_expires_at=expires_at,
    )
    db.add(cred)

    # Create consents
    for c in data.consents:
        db.add(Consent(user_id=user.id, consent_type=c.consent_type.value))

    await db.commit()

    return CreateProfileResponse(
        user_id=int(user.id),
        email=str(user.email),
        temporary_password=temp_pass,
        expires_at=expires_at,
    )


# NOTE: Password activation endpoint removed from US 1.1.5
# (belongs to a different User Story for password management)
# See original implementation in git history if needed for future US
