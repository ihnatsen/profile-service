import secrets
import string
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, EmailStr
from passlib.context import CryptContext

from app.db.deps import get_db
from app.db.models.models import User, AuthCredential, Consent, ProfileType

router = APIRouter()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# Schemas
class ConsentRequest(BaseModel):
    consent_type: str


class CreateProfileRequest(BaseModel):
    email: EmailStr
    phone: str
    consents: list[ConsentRequest]


class CreateProfileResponse(BaseModel):
    user_id: int
    email: str
    temporary_password: str
    expires_at: datetime


class SetPasswordRequest(BaseModel):
    permanent_password: str


@router.post("/registration/profiles", response_model=CreateProfileResponse)
async def create_profile(
    data: CreateProfileRequest,
    db: AsyncSession = Depends(get_db),
):
    """Create temporary profile with consents"""
    # Check existing user
    result = await db.execute(select(User).where(User.email == data.email))
    if result.scalar_one_or_none():
        raise HTTPException(400, "Email already registered")

    # Validate consents
    required = {
        "BANKING_AGREEMENT",
        "PRIVACY_POLICY",
        "TERMS_AND_CONDITIONS",
    }
    provided = {c.consent_type for c in data.consents}
    if not required.issubset(provided):
        raise HTTPException(400, f"Missing consents: {required - provided}")

    # Create user
    user = User(
        email=data.email,
        phone=data.phone,
        profile_type=ProfileType.TEMPORARY,
    )
    db.add(user)
    await db.flush()

    # Generate temp password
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
        db.add(Consent(user_id=user.id, consent_type=c.consent_type))

    await db.commit()

    return CreateProfileResponse(
        user_id=int(user.id),
        email=str(user.email),
        temporary_password=temp_pass,
        expires_at=expires_at,
    )


@router.put("/profiles/{user_id}/password")
async def set_permanent_password(
    user_id: int,
    data: SetPasswordRequest,
    db: AsyncSession = Depends(get_db),
):
    """Set permanent password and activate profile"""
    # Get user
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(404, "User not found")

    # Get credentials
    cred_result = await db.execute(
        select(AuthCredential).where(AuthCredential.user_id == user_id)
    )
    cred = cred_result.scalar_one_or_none()
    if not cred:
        raise HTTPException(404, "Credentials not found")

    # Check expiration
    if cred.temporary_expires_at and cred.temporary_expires_at < datetime.utcnow():
        raise HTTPException(400, "Temporary password expired")

    # Set permanent password
    if hasattr(cred, "permanent_password_hash"):
        perm_pass_hash = pwd_context.hash(data.permanent_password)
        cred.permanent_password_hash = perm_pass_hash  # type: ignore[assignment]
    user.profile_type = ProfileType.PERMANENT  # type: ignore[assignment]

    await db.commit()

    return {"message": "Password set, profile activated"}
